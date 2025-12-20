import re
import sys
import time
from typing import Optional, Tuple

import requests
import psycopg2
from psycopg2.extras import execute_values

PG_DSN = "dbname=gutenberg_search user=postgres password=postgres host=localhost port=5432"

START_RE = re.compile(r"\*\*\*\s*START OF (THIS|THE) PROJECT GUTENBERG EBOOK.*\*\*\*", re.IGNORECASE)
END_RE = re.compile(r"\*\*\*\s*END OF (THIS|THE) PROJECT GUTENBERG EBOOK.*\*\*\*", re.IGNORECASE)

def fetch_book_text(gid: int, timeout: int = 30) -> Optional[str]:
    url = f"https://www.gutenberg.org/files/{gid}/{gid}-0.txt"
    r = requests.get(url, timeout=timeout)
    if r.status_code != 200:
        url2 = f"https://www.gutenberg.org/files/{gid}/{gid}.txt"
        r2 = requests.get(url2, timeout=timeout)
        if r2.status_code != 200:
            return None
        r = r2
    r.encoding = r.apparent_encoding or "utf-8"
    return r.text

def strip_gutenberg_boilerplate(text: str) -> str:
    start = START_RE.search(text)
    end = END_RE.search(text)
    if start and end and start.end() < end.start():
        return text[start.end(): end.start()].strip()
    return text.strip()

def guess_title_author(text: str) -> Tuple[str, Optional[str]]:
    head = "\n".join(text.splitlines()[:80])
    title = None
    author = None

    m = re.search(r"^Title:\s*(.+)\s*$", head, re.MULTILINE | re.IGNORECASE)
    if m:
        title = m.group(1).strip()

    m = re.search(r"^Author:\s*(.+)\s*$", head, re.MULTILINE | re.IGNORECASE)
    if m:
        author = m.group(1).strip()

    if not title:
        title = "Unknown title"
    return title, author

def main():
    if len(sys.argv) < 2:
        print("Usage: python load_gutenberg.py 1342 11 1661 ...")
        sys.exit(1)

    ids = []
    for a in sys.argv[1:]:
        try:
            ids.append(int(a))
        except ValueError:
            print(f"Skip non-int id: {a}")

    rows = []
    for gid in ids:
        raw = fetch_book_text(gid)
        if not raw:
            print(f"[{gid}] not found")
            continue

        title, author = guess_title_author(raw)
        content = strip_gutenberg_boilerplate(raw)


        language_code = "en"

        rows.append((gid, title, author, language_code, content))
        print(f"[{gid}] ok: {title} / {author}")
        time.sleep(0.3)  

    if not rows:
        print("No rows to insert.")
        return

    conn = psycopg2.connect(PG_DSN)
    try:
        with conn, conn.cursor() as cur:
            cur.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS books_gutenberg_id_uq
                ON books (gutenberg_id);
            """)
            execute_values(
                cur,
                """
                INSERT INTO books (gutenberg_id, title, author, language_code, content)
                VALUES %s
                ON CONFLICT (gutenberg_id) DO UPDATE SET
                  title = EXCLUDED.title,
                  author = EXCLUDED.author,
                  language_code = EXCLUDED.language_code,
                  content = EXCLUDED.content
                """,
                rows,
                page_size=50
            )
        print(f"Inserted/updated: {len(rows)}")
    finally:
        conn.close()

if __name__ == "__main__":
    main()