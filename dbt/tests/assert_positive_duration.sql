SELECT
    order_id,
    pickup_minutes,
    travel_minutes,
    delivery_minutes
FROM
    {{ ref('mart_orders') }}
WHERE
    pickup_minutes < 0
    OR travel_minutes < 0
    OR delivery_minutes < 0