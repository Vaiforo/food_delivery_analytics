WITH
    bounds AS (
        SELECT
            toStartOfHour (assumeNotNull (min(created_at))) AS first_hour,
            toStartOfHour (assumeNotNull (max(created_at))) AS last_hour
        FROM
            {{ ref('mart_orders') }}
    ),
    hours AS (
        SELECT
            addHours (
                first_hour,
                arrayJoin (
                    range (
                        toUInt32 (dateDiff ('hour', first_hour, last_hour) + 1)
                    )
                )
            ) AS hour_start
        FROM
            bounds
    ),
    grid AS (
        SELECT
            area_id,
            hour_start
        FROM
            (
                SELECT DISTINCT
                    area_id
                FROM
                    {{ ref('mart_orders') }}
            ) AS areas
            CROSS JOIN hours
    )
SELECT
    *
FROM
    grid LEFT ANTI
    JOIN {{ ref('mart_hourly_orders') }} USING (area_id, hour_start)