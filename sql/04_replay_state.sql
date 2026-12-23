CREATE TABLE
    IF NOT EXISTS replay_state (
        id SMALLINT PRIMARY KEY CHECK (id = 1),
        next_event_at TIMESTAMPTZ NOT NULL
    );

INSERT INTO
    replay_state (id, next_event_at)
VALUES
    (1, '2022-10-24 00:00:00+08') ON CONFLICT (id) DO NOTHING;