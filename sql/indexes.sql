-- Чистим индексы (кроме PK)
DROP INDEX IF EXISTS idx_user;
DROP INDEX IF EXISTS idx_user_ts;
DROP INDEX IF EXISTS ux_user_ts;
DROP INDEX IF EXISTS idx_low_rating_partial;
DROP INDEX IF EXISTS idx_user_lower;
DROP INDEX IF EXISTS idx_rating;

-- 1) Одностолбцовый индекс для поиска отзывов пользователя
CREATE INDEX idx_user ON amazon_reviews(user_id);

-- 2) Многостолбцовый индекс: фильтр по user_id + сортировка по времени
CREATE INDEX idx_user_ts ON amazon_reviews(user_id, ts_unix DESC);

-- 3) Уникальный индекс: запрет повторов user_id+ts_unix (в одну секунду)
CREATE UNIQUE INDEX ux_user_ts ON amazon_reviews(user_id, ts_unix);

-- 4) Частичный индекс: только низкие рейтинги <= 2.0
CREATE INDEX idx_low_rating_partial
ON amazon_reviews(ts_unix DESC)
WHERE rating <= 2.0;

-- 5) Решение для регистронезависимого поиска:
CREATE INDEX idx_user_lower ON amazon_reviews (lower(user_id));

-- 6) Демонстрация низкой селективности:
CREATE INDEX idx_rating ON amazon_reviews(rating);
