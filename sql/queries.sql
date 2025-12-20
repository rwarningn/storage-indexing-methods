-- Q1: Все отзывы конкретного пользователя
SELECT *
FROM amazon_reviews
WHERE user_id = $1;

-- Q2: Фильтрация по пользователю + сортировка по времени (desc)
SELECT *
FROM amazon_reviews
WHERE user_id = $1
ORDER BY ts_unix DESC
LIMIT 200;

-- Q3: Проверка уникальности user_id + ts_unix (в одну секунду)
-- Для демонстрации вставки-дубликата будет в indexes.sql

-- Q4: Низкие рейтинги <= 2.0
SELECT *
FROM amazon_reviews
WHERE rating <= 2.0
ORDER BY ts_unix DESC
LIMIT 500;

-- Q5: Регистронезависимый поиск (пример неэффективности)
-- a) обычное сравнение lower(user_id)=lower($1) -> функциональный подход
SELECT *
FROM amazon_reviews
WHERE lower(user_id) = lower($1);

-- b) ILIKE
SELECT *
FROM amazon_reviews
WHERE user_id ILIKE $1;

-- Q6: Низкая селективность
SELECT COUNT(*)
FROM amazon_reviews
WHERE rating = 5.0;

-- Q7: Пользователи с >100 оценок и средним рейтингом <2.5 (и анализ активности)
SELECT
  user_id,
  COUNT(*) AS n,
  AVG(rating) AS avg_rating,
  MIN(ts_utc) AS first_seen,
  MAX(ts_utc) AS last_seen
FROM amazon_reviews
GROUP BY user_id
HAVING COUNT(*) > 100 AND AVG(rating) < 2.5
ORDER BY n DESC
LIMIT 200;
