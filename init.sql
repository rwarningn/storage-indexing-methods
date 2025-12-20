CREATE EXTENSION IF NOT EXISTS postgis;

DROP TABLE IF EXISTS cafes;
CREATE TABLE cafes (
  id SERIAL PRIMARY KEY,
  name VARCHAR(100),
  geom GEOMETRY(Point, 4326)
);

-- 50,000 случайных кафе в пределах Москвы
INSERT INTO cafes (name, geom)
SELECT
  'Кафе_' || generate_series,
  ST_SetSRID(
    ST_MakePoint(
      37.3 + random() * 0.6,
      55.6 + random() * 0.4
    ),
    4326
  )
FROM generate_series(1, 50000);

DROP TABLE IF EXISTS buildings;
CREATE TABLE buildings (
  id SERIAL PRIMARY KEY,
  name VARCHAR(100),
  is_historic BOOLEAN,
  geom GEOMETRY(Polygon, 4326)
);

-- 20,000 зданий (10% исторических)
INSERT INTO buildings (name, is_historic, geom)
SELECT
  'Здание_' || generate_series,
  (random() < 0.1),
  ST_SetSRID(
    ST_Buffer(
      ST_MakePoint(
        37.3 + random() * 0.6,
        55.6 + random() * 0.4
      ),
      0.0005 + random() * 0.001
    ),
    4326
  )
FROM generate_series(1, 20000);

VACUUM (ANALYZE) cafes;
VACUUM (ANALYZE) buildings;
