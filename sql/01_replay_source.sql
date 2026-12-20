CREATE TABLE
    IF NOT EXISTS replay_source (
        order_id BIGINT NOT NULL,
        event_type TEXT NOT NULL,
        event_at TIMESTAMPTZ NOT NULL,
        area_id INTEGER NOT NULL,
        merchant_id BIGINT NOT NULL,
        promised_at TIMESTAMPTZ,
        PRIMARY KEY (order_id, event_type),
        CHECK (
            event_type IN ('created', 'picked_up', 'delivered')
        )
    );

CREATE INDEX IF NOT EXISTS idx_replay_source_event_at ON replay_source (event_at);