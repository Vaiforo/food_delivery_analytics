CREATE TABLE
    IF NOT EXISTS order_events (LIKE replay_source INCLUDING ALL);

INSERT INTO
    order_events
SELECT
    *
FROM
    replay_source
WHERE
    event_at < '2022-10-24 00:00:00+08' ON CONFLICT (order_id, event_type) DO NOTHING;