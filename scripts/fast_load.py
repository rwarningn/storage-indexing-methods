import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Optional, Tuple, List

import requests
import psycopg2
from psycopg2.extras import execute_values

PG_DSN = "dbname=gutenberg_search user=postgres password=postgres host=localhost port=5432"  

# Gutenberg boilerplate
START_RE = re.compile(r"\*\*\*\s*START OF (THIS|THE) PROJECT GUTENBERG EBOOK.*\*\*\*", re.IGNORECASE)
END_RE   = re.compile(r"\*\*\*\s*END OF (THIS|THE) PROJECT GUTENBERG EBOOK.*\*\*\*", re.IGNORECASE)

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

    return (title or "Unknown title"), author

def fetch_book_text(session: requests.Session, gid: int, timeout: int = 25) -> Optional[str]:
    urls = [
        f"https://www.gutenberg.org/cache/epub/{gid}/pg{gid}.txt",
        f"https://www.gutenberg.org/files/{gid}/{gid}-0.txt",
        f"https://www.gutenberg.org/files/{gid}/{gid}.txt",
    ]

    for url in urls:
        try:
            r = session.get(url, timeout=timeout)
            if r.status_code == 200 and r.text:
                r.encoding = r.apparent_encoding or "utf-8"
                return r.text
        except requests.RequestException:
            continue
    return None

def load_one(gid: int) -> Optional[Tuple[int, str, Optional[str], str, str]]:
    with requests.Session() as s:
        raw = fetch_book_text(s, gid)
        if not raw:
            return None
        title, author = guess_title_author(raw)
        content = strip_gutenberg_boilerplate(raw)
        MAX_CONTENT_CHARS = 300_000 

        if len(content) > MAX_CONTENT_CHARS:
            content = content[:MAX_CONTENT_CHARS]
        language_code = "en"
        return (gid, title, author, language_code, content)

def main():
    if len(sys.argv) < 2:
        print("Usage: python load_gutenberg_fast.py 1342 11 1661 ...")
        sys.exit(1)

    ids: List[int] = []
    for a in sys.argv[1:]:
        try:
            ids.append(int(a))
        except ValueError:
            pass

    workers = 10

    rows = []
    ok = 0
    miss = 0

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = {ex.submit(load_one, gid): gid for gid in ids}
        for fut in as_completed(futures):
            gid = futures[fut]
            try:
                res = fut.result()
            except Exception as e:
                print(f"[{gid}] error: {e}")
                res = None

            if res is None:
                miss += 1
            else:
                ok += 1
                rows.append(res)
                if ok % 10 == 0:
                    print(f"Downloaded OK: {ok}, missed: {miss}")

    if not rows:
        print("No rows to insert.")
        return

    conn = psycopg2.connect(PG_DSN)
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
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
                page_size=200
            )
        print(f"Inserted/updated: {len(rows)} (ok={ok}, missed={miss})")
    finally:
        conn.close()

if __name__ == "__main__":
    main()