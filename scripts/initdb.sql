CREATE TABLE IF NOT EXISTS books (
  id SERIAL PRIMARY KEY,
  gutenberg_id INTEGER,
  title TEXT NOT NULL,
  author TEXT,
  language_code VARCHAR(10),
  content TEXT,
  search_vector TSVECTOR GENERATED ALWAYS AS (
    setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
    setweight(to_tsvector('english', coalesce(author, '')), 'B') ||
    setweight(to_tsvector('english', coalesce(content, '')), 'C')
  ) STORED
);

CREATE INDEX IF NOT EXISTS books_search_idx ON books USING GIN (search_vector);