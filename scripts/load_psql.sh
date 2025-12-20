#!/usr/bin/env bash
set -euo pipefail

source .env

echo "Truncating table..."
docker exec -i amazon_pg psql \
  -U "${POSTGRES_USER}" \
  -d "${POSTGRES_DB}" \
  -c "TRUNCATE amazon_reviews;"

echo "Loading CSV into Postgres..."
docker exec -i amazon_pg psql \
  -U "${POSTGRES_USER}" \
  -d "${POSTGRES_DB}" \
  -c "\copy amazon_reviews(user_id, product_id, rating, ts_unix) FROM '${CSV_IN_CONTAINER}' WITH (FORMAT csv, HEADER true);"

echo "Analyzing table..."
docker exec -i amazon_pg psql \
  -U "${POSTGRES_USER}" \
  -d "${POSTGRES_DB}" \
  -c "ANALYZE amazon_reviews;"

echo "Rows loaded:"
docker exec -i amazon_pg psql \
  -U "${POSTGRES_USER}" \
  -d "${POSTGRES_DB}" \
  -c "SELECT COUNT(*) FROM amazon_reviews;"
