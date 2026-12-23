import os

import clickhouse_connect
from sqlalchemy import text
from database import engine

BATCH_SIZE = 50_000

client = clickhouse_connect.get_client(
    host="127.0.0.1",
    port=8123,
    username=os.environ["CLICKHOUSE_USER"],
    password=os.environ["CLICKHOUSE_PASSWORD"],
    database=os.environ["CLICKHOUSE_DB"]
)

query = text(
    """
    SELECT
        order_id,
        event_type,
        event_at,
        area_id,
        merchant_id,
        promised_at
    FROM order_events
"""
)

total = 0

try:
    if client.command("SELECT count() FROM raw_events") != 0:
        raise RuntimeError("Таблица raw_events уже содержит данные")

    with engine.connect() as conn:
        result = conn.execution_options(
            yield_per=BATCH_SIZE
        ).execute(query)

        columns = list(result.keys())

        for batch in result.partitions():
            client.insert(
                "raw_events",
                [tuple(row) for row in batch],
                column_names=columns
            )
            total += len(batch)
            print(f"Перенесено: {total:,}", flush=True)
finally:
    client.close()
