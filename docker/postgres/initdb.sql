CREATE EXTENSION IF NOT EXISTS citext;

CREATE TABLE IF NOT EXISTS amazon_reviews (
  id           bigserial PRIMARY KEY,
  user_id      text NOT NULL,
  product_id   text NOT NULL,
  rating       double precision NOT NULL,
  ts_unix      bigint NOT NULL
);

ALTER TABLE amazon_reviews
  ADD COLUMN IF NOT EXISTS ts_utc timestamptz
  GENERATED ALWAYS AS (to_timestamp(ts_unix)) STORED;

ALTER TABLE amazon_reviews
  ADD COLUMN IF NOT EXISTS user_id_lower text
  GENERATED ALWAYS AS (lower(user_id)) STORED;

ANALYZE amazon_reviews;
