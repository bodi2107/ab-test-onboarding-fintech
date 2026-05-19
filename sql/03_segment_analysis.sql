-- 03_segment_analysis.sql
-- Разбивка первичной метрики по сегментам: платформа, возрастная группа, tier города,
-- неделя регистрации (для контроля стабильности эффекта во времени).

WITH cohort AS (
    SELECT
        user_id,
        signup_date,
        ab_group,
        platform,
        age_group,
        city_tier,
        DATE_TRUNC('week', signup_date)::date AS signup_week
    FROM users
    WHERE signup_date BETWEEN DATE '2024-09-01' AND DATE '2024-09-28'
      AND ab_group IN ('control', 'treatment')
),
converted AS (
    SELECT DISTINCT c.user_id
    FROM cohort c
    JOIN transfers t
      ON t.user_id = c.user_id
     AND t.transfer_date BETWEEN c.signup_date AND c.signup_date + INTERVAL '7 days'
),
user_outcomes AS (
    SELECT
        c.*,
        CASE WHEN cv.user_id IS NOT NULL THEN 1 ELSE 0 END AS first_transfer_d7
    FROM cohort c
    LEFT JOIN converted cv ON cv.user_id = c.user_id
)

-- 3.1. По платформе
SELECT
    'platform'        AS segment_type,
    platform          AS segment,
    ab_group,
    COUNT(*)          AS users,
    SUM(first_transfer_d7) AS converted,
    ROUND(100.0 * SUM(first_transfer_d7) / COUNT(*), 3) AS conversion_rate_pct
FROM user_outcomes
GROUP BY platform, ab_group

UNION ALL

-- 3.2. По возрастной группе
SELECT
    'age_group',
    age_group,
    ab_group,
    COUNT(*),
    SUM(first_transfer_d7),
    ROUND(100.0 * SUM(first_transfer_d7) / COUNT(*), 3)
FROM user_outcomes
GROUP BY age_group, ab_group

UNION ALL

-- 3.3. По tier города
SELECT
    'city_tier',
    city_tier,
    ab_group,
    COUNT(*),
    SUM(first_transfer_d7),
    ROUND(100.0 * SUM(first_transfer_d7) / COUNT(*), 3)
FROM user_outcomes
GROUP BY city_tier, ab_group

UNION ALL

-- 3.4. По неделе регистрации (контроль novelty-эффекта)
SELECT
    'signup_week',
    signup_week::text,
    ab_group,
    COUNT(*),
    SUM(first_transfer_d7),
    ROUND(100.0 * SUM(first_transfer_d7) / COUNT(*), 3)
FROM user_outcomes
GROUP BY signup_week, ab_group

ORDER BY segment_type, segment, ab_group;
