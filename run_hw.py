import os
import time
import psycopg2
from tabulate import tabulate

PG_HOST = os.getenv("PG_HOST", "localhost")
PG_PORT = int(os.getenv("PG_PORT", "5432"))
PG_DB   = os.getenv("PG_DB", "hw")
PG_USER = os.getenv("PG_USER", "postgres")
PG_PASS = os.getenv("PG_PASS", "postgres")

DSN_ADMIN = f"host={PG_HOST} port={PG_PORT} dbname=postgres user={PG_USER} password={PG_PASS}"
DSN_DB    = f"host={PG_HOST} port={PG_PORT} dbname={PG_DB} user={PG_USER} password={PG_PASS}"

def wait_for_pg(dsn: str, attempts: int = 40, delay: float = 0.5):
    last = None
    for _ in range(attempts):
        try:
            c = psycopg2.connect(dsn)
            c.close()
            return
        except Exception as e:
            last = e
            time.sleep(delay)
    raise last

def run(conn, sql: str, title: str = "", fetch: bool = True):
    with conn.cursor() as cur:
        cur.execute(sql)
        rows = cur.fetchall() if fetch and cur.description else None
        cols = [d[0] for d in cur.description] if fetch and cur.description else None

    if title:
        print("\n" + "="*len(title))
        print(title)
        print("="*len(title))

    if rows is None:
        print("OK")
    else:
        print(tabulate(rows, headers=cols, tablefmt="github"))

def main():
    print(f"Connecting to {PG_HOST}:{PG_PORT} ...")
    wait_for_pg(DSN_ADMIN)

    with psycopg2.connect(DSN_ADMIN) as admin:
        admin.autocommit = True
        with admin.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname=%s", (PG_DB,))
            exists = cur.fetchone() is not None
            if not exists:
                cur.execute(f'CREATE DATABASE "{PG_DB}";')
                print(f"Created database: {PG_DB}")
            else:
                print(f"Database exists: {PG_DB}")

    with psycopg2.connect(DSN_DB) as conn:
        conn.autocommit = True

        init_sql = r"""
        DROP TABLE IF EXISTS messages;

        CREATE TABLE messages (
          id SERIAL PRIMARY KEY,
          phone TEXT,
          body  TEXT
        );

        INSERT INTO messages (phone, body) VALUES
        ('+7(999)123-45-67', 'Пиши на email: User.Name+tag@Example.COM, встреча 01.02.2024. Хештеги: #привет #sql_2025'),
        ('+7(495)000-00-00', 'Отчет готов. Дата: 31.12.2025. Скидка 15% на всё! email: admin@domain.ru #отчет'),
        ('8(999)123-45-67',  'Неверный формат, но email есть: test@test.io и дата 05.11.2023 #ошибка'),
        ('+7(999)1234567',   'Тут сломанный телефон и проценты: 100% гарантия, 50% скидка. #sale'),
        (NULL,               'Текст без телефона. Почта: MAIL@EXAMPLE.ORG, дата 09.09.1999, хештег #дата'),
        ('+7(123)456-78-90', 'LIKE-поиск процента: хочу найти знак % буквально. И еще #процент');
        """
        run(conn, init_sql, title="Init: create table + insert", fetch=False)
        run(conn, "SELECT id, phone, body FROM messages ORDER BY id;", title="Data preview")


        # 1) Проверить формат телефона +7(XXX)XXX-XX-XX
        q1 = r"""
        SELECT
          id,
          phone,
          (phone ~ '^\+7\(\d{3}\)\d{3}-\d{2}-\d{2}$') AS is_valid
        FROM messages
        ORDER BY id;
        """
        run(conn, q1, title="Task 1: validate phone +7(XXX)XXX-XX-XX")

        # 2) Найти все email в тексте, игнорируя регистр
        q2 = r"""
        SELECT
          m.id,
          e.email
        FROM messages m
        CROSS JOIN LATERAL regexp_matches(
          m.body,
          '([A-Z0-9._%+\-]+@[A-Z0-9.\-]+\.[A-Z]{2,})',
          'gi'
        ) AS e(email)
        ORDER BY m.id;
        """

        run(conn, q2, title="Task 2: extract emails (case-insensitive)")

        # 3) Извлечь все хештеги
        q3 = r"""
        SELECT
          m.id,
          h.tag
        FROM messages m
        CROSS JOIN LATERAL regexp_matches(
          m.body,
          '#[[:alnum:]_]+',
          'g'
        ) AS h(tag)
        ORDER BY m.id;
        """
        run(conn, q3, title="Task 3: extract hashtags")

        # 4) Заменить даты DD.MM.YYYY -> YYYY-MM-DD
        q4 = r"""
        SELECT
          id,
          regexp_replace(
            body,
            '\m(\d{2})\.(\d{2})\.(\d{4})\M',
            '\3-\2-\1',
            'g'
          ) AS body_fixed
        FROM messages
        ORDER BY id;
        """

        run(conn, q4, title="Task 4: replace dates DD.MM.YYYY -> YYYY-MM-DD")

        # 5) Найти строки, содержащие символ % с LIKE
        q5 = r"""
        SELECT id, body
        FROM messages
        WHERE body LIKE '%\%%' ESCAPE '\'
        ORDER BY id;
        """
        run(conn, q5, title="Task 5: LIKE search for literal %")

    print("\nDone")

if __name__ == "__main__":
    main()
