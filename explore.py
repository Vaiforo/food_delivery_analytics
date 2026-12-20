import csv
from pathlib import Path
from collections import Counter
from datetime import datetime, timezone, timedelta

file_path = Path("data/raw/all_waybill_info_meituan_0322.csv")

waybills = set()
row_count = 0
attempts = Counter()
time_fields = [
    "platform_order_time",
    "fetch_time",
    "arrive_time",
    "estimate_arrived_time",
]
zeros = Counter()
missing = Counter()
deliveries = Counter()
invalid_times = []
late_orders = 0
eligible_orders = 0

with file_path.open(encoding="utf-8", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        row_count += 1
        waybills.add(row["waybill_id"])
        attempts[row["order_id"]] += 1

        for field in time_fields:
            if not row[field]:
                missing[field] += 1
            elif row[field] == "0":
                zeros[field] += 1

        if int(row["arrive_time"]) > 0:
            deliveries[row["order_id"]] += 1

            created = int(row["platform_order_time"])
            picked_up = int(row["fetch_time"])
            delivered = int(row["arrive_time"])

            if not (0 < created <= picked_up <= delivered):
                invalid_times.append(row["order_id"])

            promised = int(row["estimate_arrived_time"])
            if promised > 0:
                eligible_orders += 1

                if delivered > promised:
                    late_orders += 1

repeated_orders = sum(1 for count in attempts.values() if count > 1)

print("Строк:", row_count)
print("Уникальных заказов:", len(attempts))

assert sum(attempts.values()) == row_count

print("Уникальных попыток:", len(waybills))
print("Заказов с повторным назначением:", repeated_orders)
print("Максимум попыток на заказ:", max(attempts.values()))

for field in time_fields:
    print(f"{field}: нулей={zeros[field]}, пропусков={missing[field]}")

without_delivery = [
    order_id for order_id in attempts
    if deliveries[order_id] == 0
]

multiple_deliveries = [
    order_id for order_id in attempts
    if deliveries[order_id] > 1
]

print("Без вручения:", len(without_delivery))
print("Несколько вручений:", len(multiple_deliveries))
print("ID без вручения:", without_delivery[:10])

print("Нарушений хронологии:", len(invalid_times))

late_rate = late_orders / eligible_orders * 100

print("Заказов для расчёта:", eligible_orders)
print("Опозданий:", late_orders)
print(f"Доля опозданий: {late_rate:.2f}%")
