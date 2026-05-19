-- 02_primary_metrics.sql
-- Расчёт первичной (D7 First Transfer Rate) и guardrail-метрик по группам.
-- Допущения по схеме:
--   users(user_id, signup_date, ab_group, platform, age_group, city_tier)
--   transfers(transfer_id, user_id, transfer_date, amount)
--   sessions(user_id, session_date)
--   support_tickets(ticket_id, user_id, ticket_date)

-- 2.1. Первичная метрика: D7 First Transfer Rate
WITH cohort AS (
    SELECT user_id, signup_date, ab_group
    FROM users
    WHERE signup_date BETWEEN DATE '2024-09-01' AND DATE '2024-09-28'
      AND ab_group IN ('control', 'treatment')
),
first_transfer AS (
    SELECT
        c.user_id,
        c.ab_group,
        MIN(t.transfer_date) AS first_transfer_date,
        MIN(t.amount) FILTER (
            WHERE t.transfer_date = (
                SELECT MIN(t2.transfer_date)
                FROM transfers t2
                WHERE t2.user_id = c.user_id
                  AND t2.transfer_date <= c.signup_date + INTERVAL '7 days'
            )
        ) AS first_transfer_amount
    FROM cohort c
    LEFT JOIN transfers t
        ON t.user_id = c.user_id
       AND t.transfer_date BETWEEN c.signup_date AND c.signup_date + INTERVAL '7 days'
    GROUP BY c.user_id, c.ab_group
)
SELECT
    ab_group,
    COUNT(*) AS users,
    COUNT(first_transfer_date) AS converted,
    ROUND(100.0 * COUNT(first_transfer_date) / COUNT(*), 3) AS conversion_rate_pct,
    ROUND(AVG(first_transfer_amount)::numeric, 2) AS avg_first_transfer_amount,
    ROUND(PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY first_transfer_amount)::numeric, 2)
        AS median_first_transfer_amount
FROM first_transfer
GROUP BY ab_group
ORDER BY ab_group;


-- 2.2. Guardrail: D7 Retention (был ли пользователь активен на 7-й день после регистрации)
WITH cohort AS (
    SELECT user_id, signup_date, ab_group
    FROM users
    WHERE signup_date BETWEEN DATE '2024-09-01' AND DATE '2024-09-28'
      AND ab_group IN ('control', 'treatment')
),
retained AS (
    SELECT
        c.user_id,
        c.ab_group,
        CASE WHEN EXISTS (
            SELECT 1 FROM sessions s
            WHERE s.user_id = c.user_id
              AND s.session_date = c.signup_date + INTERVAL '7 days'
        ) THEN 1 ELSE 0 END AS retained_d7
    FROM cohort c
)
SELECT
    ab_group,
    COUNT(*) AS users,
    SUM(retained_d7) AS retained,
    ROUND(100.0 * SUM(retained_d7) / COUNT(*), 3) AS retention_rate_pct
FROM retained
GROUP BY ab_group
ORDER BY ab_group;


-- 2.3. Guardrail: Support Ticket Rate (открыто хотя бы одно обращение в первые 7 дней)
WITH cohort AS (
    SELECT user_id, signup_date, ab_group
    FROM users
    WHERE signup_date BETWEEN DATE '2024-09-01' AND DATE '2024-09-28'
      AND ab_group IN ('control', 'treatment')
)
SELECT
    c.ab_group,
    COUNT(*) AS users,
    COUNT(DISTINCT CASE WHEN st.user_id IS NOT NULL THEN c.user_id END) AS users_with_ticket,
    ROUND(
        100.0 * COUNT(DISTINCT CASE WHEN st.user_id IS NOT NULL THEN c.user_id END) / COUNT(*),
        3
    ) AS ticket_rate_pct
FROM cohort c
LEFT JOIN support_tickets st
    ON st.user_id = c.user_id
   AND st.ticket_date BETWEEN c.signup_date AND c.signup_date + INTERVAL '7 days'
GROUP BY c.ab_group
ORDER BY c.ab_group;
