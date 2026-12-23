WITH
    hourly AS (
        SELECT
            area_id,
            toStartOfHour (
                toTimeZone (assumeNotNull (created_at), 'Asia/Shanghai')
            ) AS hour_start,
            count() AS orders
        FROM
            {{ ref('mart_orders') }}
        WHERE
            created_at IS NOT NULL
        GROUP BY
            area_id,
            hour_start
    ),
    filled AS (
        SELECT
            *
        FROM
            hourly
        ORDER BY
            area_id,
            hour_start
        WITH
            FILL
        FROM
            assumeNotNull (
                (
                    SELECT
                        min(hour_start)
                    FROM
                        hourly
                )
            ) TO assumeNotNull (
                (
                    SELECT
                        max(hour_start)
                    FROM
                        hourly
                )
            ) + INTERVAL 1 HOUR STEP INTERVAL 1 HOUR
    )
SELECT
    area_id,
    hour_start,
    toDate (hour_start) AS created_date,
    orders
FROM
    filled
ORDER BY
    area_id,
    hour_start