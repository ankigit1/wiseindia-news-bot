import os, sqlite3, json, datetime
from pathlib import Path

DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
DB_PATH = DATA_DIR / "news.db"
DATA_DIR.mkdir(parents=True, exist_ok=True)

DDL = """
CREATE TABLE IF NOT EXISTS articles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  url TEXT UNIQUE,
  title TEXT,
  source TEXT,
  published TEXT,
  content TEXT,
  summary TEXT,
  style TEXT,
  content_hash TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS embeddings (
  article_id INTEGER,
  vector BLOB,
  FOREIGN KEY(article_id) REFERENCES articles(id)
);
"""

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn

def init_db():
    with get_conn() as con:
        for stmt in DDL.strip().split(";\n\n"):
            if stmt.strip():
                con.execute(stmt)

def upsert_article(url, title, source, published, content, content_hash, summary=None, style=None):
    with get_conn() as con:
        cur = con.cursor()
        cur.execute("SELECT id FROM articles WHERE url=?", (url,))
        row = cur.fetchone()
        if row:
            aid = row[0]
            cur.execute("UPDATE articles SET title=?, source=?, published=?, content=?, content_hash=?, summary=COALESCE(?, summary), style=COALESCE(?, style) WHERE id=?",
                        (title, source, published, content, content_hash, summary, style, aid))
            con.commit()
            return aid, False
        cur.execute("INSERT INTO articles (url, title, source, published, content, content_hash, summary, style) VALUES (?,?,?,?,?,?,?,?)",
                    (url, title, source, published, content, content_hash, summary, style))
        con.commit()
        return cur.lastrowid, True

def set_summary(article_id, summary, style):
    with get_conn() as con:
        con.execute("UPDATE articles SET summary=?, style=? WHERE id=?", (summary, style, article_id))
        con.commit()

def put_embedding(article_id, vector: bytes):
    with get_conn() as con:
        # delete previous if any
        con.execute("DELETE FROM embeddings WHERE article_id=?", (article_id,))
        con.execute("INSERT INTO embeddings (article_id, vector) VALUES (?,?)", (article_id, vector))
        con.commit()

def get_recent(limit=10):
    with get_conn() as con:
        cur = con.cursor()
        cur.execute("SELECT id, url, title, source, published, summary, style, created_at FROM articles ORDER BY datetime(created_at) DESC LIMIT ?", (limit,))
        rows = cur.fetchall()
        return [{
            "id": r[0], "url": r[1], "title": r[2], "source": r[3], "published": r[4],
            "summary": r[5], "style": r[6], "created_at": r[7]
        } for r in rows]

def get_all_with_content():
    with get_conn() as con:
        cur = con.cursor()
        cur.execute("SELECT id, title, url, source, published, content FROM articles WHERE content IS NOT NULL")
        return cur.fetchall()

def get_by_ids(ids):
    q = f"SELECT id, title, url, source, published, summary FROM articles WHERE id IN ({','.join('?'*len(ids))})"
    with get_conn() as con:
        cur = con.cursor()
        cur.execute(q, ids)
        return cur.fetchall()
