WITH
    totals AS (
        SELECT
            (
                SELECT
                    count()
                FROM
                    {{ ref('mart_orders') }}
            ) AS original_orders,
            (
                SELECT
                    sum(orders)
                FROM
                    {{ ref('mart_hourly_orders') }}
            ) AS hourly_orders
    )
SELECT
    *
FROM
    totals
WHERE
    original_orders != hourly_orders