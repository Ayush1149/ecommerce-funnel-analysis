-- Ecommerce Funnel Analysis — SQL Reference
-- These queries assume an events table: (user_id, event, ts, segment, cohort)

-- ── 1. Funnel step counts ────────────────────────────────────────────────────
SELECT
    event,
    COUNT(DISTINCT user_id)                                    AS users,
    ROUND(
        COUNT(DISTINCT user_id) * 100.0
        / FIRST_VALUE(COUNT(DISTINCT user_id)) OVER (ORDER BY
            CASE event
                WHEN 'visit'        THEN 1
                WHEN 'product_view' THEN 2
                WHEN 'add_to_cart'  THEN 3
                WHEN 'checkout'     THEN 4
                WHEN 'purchase'     THEN 5
            END),
    2)                                                         AS overall_pct
FROM events
WHERE event IN ('visit','product_view','add_to_cart','checkout','purchase')
GROUP BY event
ORDER BY overall_pct DESC;


-- ── 2. Step-over-step drop-off ───────────────────────────────────────────────
WITH funnel AS (
    SELECT
        event,
        COUNT(DISTINCT user_id) AS users,
        CASE event
            WHEN 'visit'        THEN 1
            WHEN 'product_view' THEN 2
            WHEN 'add_to_cart'  THEN 3
            WHEN 'checkout'     THEN 4
            WHEN 'purchase'     THEN 5
        END AS step_order
    FROM events
    GROUP BY event
)
SELECT
    event,
    users,
    LAG(users) OVER (ORDER BY step_order) AS prev_users,
    ROUND(users * 100.0 / LAG(users) OVER (ORDER BY step_order), 2) AS step_rate_pct
FROM funnel
ORDER BY step_order;


-- ── 3. Conversion rate by acquisition segment ────────────────────────────────
SELECT
    segment,
    COUNT(DISTINCT CASE WHEN event = 'visit'    THEN user_id END) AS visitors,
    COUNT(DISTINCT CASE WHEN event = 'purchase' THEN user_id END) AS purchasers,
    ROUND(
        COUNT(DISTINCT CASE WHEN event = 'purchase' THEN user_id END) * 100.0
        / NULLIF(COUNT(DISTINCT CASE WHEN event = 'visit' THEN user_id END), 0),
    2) AS conversion_rate_pct
FROM events
GROUP BY segment
ORDER BY conversion_rate_pct DESC;


-- ── 4. Monthly cohort retention ───────────────────────────────────────────────
WITH first_purchase AS (
    SELECT user_id, DATE_TRUNC('month', MIN(ts)) AS cohort_month
    FROM events
    WHERE event = 'purchase'
    GROUP BY user_id
),
monthly_activity AS (
    SELECT
        e.user_id,
        fp.cohort_month,
        DATE_TRUNC('month', e.ts) AS activity_month
    FROM events e
    JOIN first_purchase fp ON e.user_id = fp.user_id
    WHERE e.event = 'purchase'
)
SELECT
    cohort_month,
    DATEDIFF('month', cohort_month, activity_month) AS period,
    COUNT(DISTINCT user_id)                          AS retained_users,
    ROUND(
        COUNT(DISTINCT user_id) * 100.0
        / FIRST_VALUE(COUNT(DISTINCT user_id)) OVER (
            PARTITION BY cohort_month ORDER BY activity_month
        ),
    2)                                               AS retention_pct
FROM monthly_activity
GROUP BY cohort_month, activity_month
ORDER BY cohort_month, period;


-- ── 5. Users who added to cart but never purchased (recovery candidates) ─────
SELECT
    user_id,
    MAX(ts) AS last_cart_event,
    DATEDIFF('day', MAX(ts), CURRENT_DATE) AS days_since_cart
FROM events
WHERE event = 'add_to_cart'
  AND user_id NOT IN (
      SELECT DISTINCT user_id FROM events WHERE event = 'purchase'
  )
GROUP BY user_id
HAVING days_since_cart BETWEEN 1 AND 30
ORDER BY last_cart_event DESC;
