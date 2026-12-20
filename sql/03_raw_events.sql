CREATE TABLE
    IF NOT EXISTS analytics.raw_events (
        order_id UInt64,
        event_type LowCardinality (String),
        event_at DateTime ('UTC'),
        area_id UInt32,
        merchant_id UInt64,
        promised_at Nullable (DateTime ('UTC')),
        loaded_at DateTime ('UTC') DEFAULT now ()
    ) ENGINE = MergeTree ()
ORDER BY
    (event_at, order_id, event_type);