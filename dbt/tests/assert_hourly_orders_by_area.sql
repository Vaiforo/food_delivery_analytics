WITH
    expected AS (
        SELECT
            area_id,
            toStartOfHour (toTimeZone (created_at, 'Asia/Shanghai')) AS hour_start,
            count() AS n
        FROM
            {{ ref('mart_orders') }}
        GROUP BY
            area_id,
            hour_start
    )
SELECT
    area_id,
    hour_start,
    e.n AS expected_orders,
    h.orders AS actual_orders
FROM
    expected e
    FULL OUTER JOIN {{ ref('mart_hourly_orders') }} h USING (area_id, hour_start)
WHERE
    ifNull (e.n, 0) != ifNull (h.orders, 0)