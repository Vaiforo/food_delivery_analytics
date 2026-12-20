WITH
    orders AS (
        SELECT
            order_id,
            any (area_id) AS area_id,
            any (merchant_id) AS merchant_id,
            max(promised_at) AS promised_at,
            minOrNullIf (event_at, event_type = 'created') AS created_at,
            minOrNullIf (event_at, event_type = 'picked_up') AS picked_up_at,
            minOrNullIf (event_at, event_type = 'delivered') AS delivered_at
        FROM
            {{ ref('stg_events') }}
        GROUP BY
            order_id
    )
SELECT
    *,
    toDate (created_at, 'Asia/Shanghai') AS created_date,
    toHour (created_at, 'Asia/Shanghai') AS created_hour,
    dateDiff ('second', created_at, picked_up_at) / 60 AS pickup_minutes,
    dateDiff ('second', picked_up_at, delivered_at) / 60 AS travel_minutes,
    dateDiff ('second', created_at, delivered_at) / 60 AS delivery_minutes,
    isNull (delivered_at) AS is_open,
    delivered_at > promised_at AS is_late
FROM
    orders