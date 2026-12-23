SELECT DISTINCT
    order_id,
    event_type,
    event_at,
    area_id,
    merchant_id,
    promised_at
FROM
    {{ source('delivery', 'raw_events') }}