-- 01_assignment_check.sql
-- Проверка корректности рандомизации: размеры групп, SRM, баланс по ключевым атрибутам.
-- Допущения по схеме:
--   users(user_id, signup_date, ab_group, platform, age_group, city_tier)
-- Период теста: 2024-09-01 .. 2024-09-28.

-- 1.1. Размеры групп и доли
WITH cohort AS (
    SELECT *
    FROM users
    WHERE signup_date BETWEEN DATE '2024-09-01' AND DATE '2024-09-28'
      AND ab_group IN ('control', 'treatment')
)
SELECT
    ab_group,
    COUNT(*) AS users,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_pct
FROM cohort
GROUP BY ab_group
ORDER BY ab_group;


-- 1.2. Балансировка по платформе (визуальная проверка перед SRM)
SELECT
    platform,
    ab_group,
    COUNT(*) AS users,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY platform), 2) AS share_in_platform_pct
FROM users
WHERE signup_date BETWEEN DATE '2024-09-01' AND DATE '2024-09-28'
  AND ab_group IN ('control', 'treatment')
GROUP BY platform, ab_group
ORDER BY platform, ab_group;


-- 1.3. Балансировка по возрастной группе
SELECT
    age_group,
    ab_group,
    COUNT(*) AS users,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY age_group), 2) AS share_in_age_pct
FROM users
WHERE signup_date BETWEEN DATE '2024-09-01' AND DATE '2024-09-28'
  AND ab_group IN ('control', 'treatment')
GROUP BY age_group, ab_group
ORDER BY age_group, ab_group;


-- 1.4. Динамика регистраций по дням и группам — ищем разовые сбои сплита
SELECT
    signup_date,
    ab_group,
    COUNT(*) AS users
FROM users
WHERE signup_date BETWEEN DATE '2024-09-01' AND DATE '2024-09-28'
  AND ab_group IN ('control', 'treatment')
GROUP BY signup_date, ab_group
ORDER BY signup_date, ab_group;
