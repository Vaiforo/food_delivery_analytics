import os
import psycopg2
import clickhouse_connect
from contextlib import closing
from collections import Counter

from airflow.sdk import dag, task
from airflow.exceptions import AirflowSkipException
import pendulum


def get_pg_connection():
    return psycopg2.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"]
    )


def get_ch_client():
    return clickhouse_connect.get_client(
        host="clickhouse",
        port=8123,
        username=os.environ["CLICKHOUSE_USER"],
        password=os.environ["CLICKHOUSE_PASSWORD"],
        database=os.environ["CLICKHOUSE_DB"]
    )


@dag(
    dag_id="replay_events",
    schedule="*/5 * * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    catchup=False,
    max_active_runs=1,
    is_paused_upon_creation=True
)
def replay_events():
    @task
    def read_checkpoint():
        with closing(get_pg_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        next_event_at,
                        EXISTS (
                            SELECT 1
                            FROM replay_source
                            WHERE event_at >= next_event_at
                        ) AS has_more_events
                    FROM replay_state
                    WHERE id = 1
                """)
                row = cur.fetchone()

        if row is None:
            raise RuntimeError("Контрольная точка отсутствует")

        if not row[1]:
            raise AirflowSkipException("Архив полностью обработан")

        checkpoint = row[0].isoformat()
        print(f"Контрольная точка: {checkpoint}")

        return checkpoint

    @task
    def calculate_interval(checkpoint: str):
        start = pendulum.parse(checkpoint)
        end = start.add(minutes=30)

        print(f"Интервал: [{start}, {end})")

        return {
            "start": start.isoformat(),
            "end": end.isoformat()
        }

    @task
    def publish_events(interval: dict):
        with closing(get_pg_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO order_events
                    SELECT *
                    FROM replay_source
                    WHERE event_at >= %s
                    AND event_at < %s
                    ON CONFLICT (order_id, event_type)
                    DO NOTHING
                """, (interval["start"], interval["end"]))

                inserted = cur.rowcount

            conn.commit()

        print(f"Опубликовано событий: {inserted}")

        return interval

    @task
    def load_to_clickhouse(interval: dict):
        with closing(get_pg_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        order_id,
                        event_type,
                        event_at,
                        area_id,
                        merchant_id,
                        promised_at
                    FROM order_events
                    WHERE event_at >= %s
                    AND event_at < %s
                """, (interval["start"], interval["end"]))
                rows = cur.fetchall()
                columns = [col.name for col in cur.description]

            if rows:
                with get_ch_client() as client:
                    client.insert(
                        "raw_events",
                        rows,
                        column_names=columns
                    )

            print(f"Перенесено событий: {len(rows)}")
            return interval

    @task
    def validate_load(interval: dict):
        with closing(get_pg_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT
                        order_id,
                        event_type,
                        EXTRACT(EPOCH FROM event_at),
                        area_id,
                        merchant_id,
                        EXTRACT(EPOCH FROM promised_at)
                    FROM order_events
                    WHERE event_at >= %s
                    AND event_at < %s
                """, (interval["start"], interval["end"]))

                pg_rows = Counter(cur.fetchall())

            with get_ch_client() as client:
                result = client.query("""
                    SELECT
                        order_id,
                        event_type,
                        toUnixTimestamp(event_at),
                        area_id,
                        merchant_id,
                        toUnixTimestamp(promised_at)
                    FROM stg_events
                    WHERE event_at >= {start:DateTime}
                    AND event_at < {end:DateTime}
                """, parameters={
                    "start": pendulum.parse(interval["start"]),
                    "end": pendulum.parse(interval["end"])
                })

                ch_rows = Counter(result.result_rows)

        if pg_rows != ch_rows:
            raise RuntimeError(
                f"Отсутствуют: {(pg_rows - ch_rows).total()}\nЛишние: {(ch_rows - pg_rows).total()}")

        print(f"Проверено событий: {pg_rows.total()}")

        return interval

    @task
    def advance_checkpoint(interval: dict):
        with closing(get_pg_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE replay_state
                    SET next_event_at = %s
                    WHERE id = 1
                    AND next_event_at = %s
                """, (interval["end"], interval["start"]))
                if cur.rowcount != 1:
                    raise RuntimeError(
                        "Контрольная точка отсутствует или изменилась")
            conn.commit()
        print(f"Новая граница: {interval['end']}")

    checkpoint = read_checkpoint()
    interval = calculate_interval(checkpoint)
    published_interval = publish_events(interval)
    loaded_interval = load_to_clickhouse(published_interval)
    validated_interval = validate_load(loaded_interval)
    advance_checkpoint(validated_interval)


replay_events()
