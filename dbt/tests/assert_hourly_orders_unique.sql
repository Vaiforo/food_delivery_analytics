SELECT
    area_id,
    hour_start,
    count() AS row_count
FROM
    {{ ref('mart_hourly_orders') }}
GROUP BY
    area_id,
    hour_start
HAVING
    row_count > 1