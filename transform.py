import csv
from pathlib import Path
from collections import Counter
from sqlalchemy import text
from database import engine


FILE_PATH = Path("data/raw/all_waybill_info_meituan_0322.csv")
SAMPLE_SIZE = None
BATCH_SIZE = 10_000


def get_successful_orders():
    with FILE_PATH.open(encoding="utf8", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            order_id = int(row["order_id"])

            if delivery_counts[order_id] != 1:
                continue

            if int(row["arrive_time"]) > 0:
                yield order_id, row


delivery_counts = Counter()

with FILE_PATH.open(encoding="utf8", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        order_id = int(row["order_id"])

        if (
            SAMPLE_SIZE is not None
            and len(delivery_counts) >= SAMPLE_SIZE
            and order_id not in delivery_counts
        ):
            continue

        delivery_counts[order_id] += int(row["arrive_time"]) > 0

undelivered = sum(n == 0 for n in delivery_counts.values())
conflict_ids = [
    order_id
    for order_id, count in delivery_counts.items()
    if count > 1
]

conflicts = len(conflict_ids)

Path("data/conflicts.txt").write_text(
    "\n".join(map(str, conflict_ids)),
    encoding="utf8",
)

print("Заказов:", len(delivery_counts))
print("Без вручения:", undelivered)
print("Конфликтов:", conflicts)

insert_query = text("""
    INSERT INTO replay_source (
        order_id, event_type, event_at,
        area_id, merchant_id, promised_at
    )
    VALUES (
        :order_id,
        :event_type,
        to_timestamp(:event_at),
        :area_id,
        :merchant_id,
        to_timestamp(NULLIF(:promised_at, 0))
    )
    ON CONFLICT (order_id, event_type) DO NOTHING
""")

events = []
event_count = 0
invalid_timeline = 0

with engine.begin() as conn:
    for order_id, row in get_successful_orders():
        created = int(row["platform_order_time"])
        picked_up = int(row["fetch_time"])
        delivered = int(row["arrive_time"])

        if not (0 < created <= picked_up <= delivered):
            invalid_timeline += 1
            continue

        for event_type, event_at in (
            ("created", created),
            ("picked_up", picked_up),
            ("delivered", delivered),
        ):
            events.append({
                "order_id": int(order_id),
                "event_type": event_type,
                "event_at": event_at,
                "area_id": int(row["da_id"]),
                "merchant_id": int(row["poi_id"]),
                "promised_at": int(row["estimate_arrived_time"]),
            })

            if len(events) >= BATCH_SIZE:
                conn.execute(insert_query, events)
                event_count += len(events)
                print(f"Обработано: {event_count:,}", flush=True)
                events.clear()

    if events:
        conn.execute(insert_query, events)
        event_count += len(events)
        events.clear()


print("Обработано событий:", event_count)
print("Нарушений хронологии:", invalid_timeline)

# assert len(set((event["order_id"], event["event_type"])
#            for event in events)) == len(events)
# print("Событий:", len(events))
