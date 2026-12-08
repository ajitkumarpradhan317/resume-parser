import os
from contextlib import contextmanager
import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/resumes")


@contextmanager
def get_conn():
    """Commit on success, roll back on error, and always close (psycopg2's own
    `with conn` does not close the connection, which leaks one per request)."""
    conn = psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def init_db():
    with open(os.path.join(os.path.dirname(__file__), "schema.sql")) as f:
        sql = f.read()
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(sql)


def insert_candidate(data: dict) -> int:
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            """INSERT INTO candidates (filename, name, email, phone, skills, education, raw_text)
               VALUES (%(filename)s, %(name)s, %(email)s, %(phone)s, %(skills)s, %(education)s, %(raw_text)s)
               RETURNING id""",
            data,
        )
        return cur.fetchone()["id"]


def search_candidates(q: str = "", skills: list[str] | None = None, limit: int = 50):
    where, params = [], {}
    if q:
        where.append(
            "(to_tsvector('english', raw_text) @@ plainto_tsquery('english', %(q)s) "
            "OR name ILIKE %(like)s)"
        )
        params.update(q=q, like=f"%{q}%")
    if skills:
        # candidate must have ALL requested skills
        where.append("skills @> %(skills)s")
        params["skills"] = [s.lower() for s in skills]
    clause = ("WHERE " + " AND ".join(where)) if where else ""
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute(
            f"""SELECT id, filename, name, email, phone, skills, education, created_at
                FROM candidates {clause} ORDER BY created_at DESC LIMIT %(limit)s""",
            {**params, "limit": limit},
        )
        return cur.fetchall()


def get_candidate(cid: int):
    with get_conn() as conn, conn.cursor() as cur:
        cur.execute("SELECT * FROM candidates WHERE id = %s", (cid,))
        return cur.fetchone()
