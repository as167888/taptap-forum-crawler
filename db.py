import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "taptap.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()

    cursor = conn.execute("PRAGMA table_info(forums)")
    columns = [row[1] for row in cursor.fetchall()]

    has_old_table = len(columns) > 0
    has_old_schema = has_old_table and "followers" in columns

    if has_old_schema:
        conn.execute("ALTER TABLE forums RENAME TO forums_old")

    conn.execute("""
        CREATE TABLE IF NOT EXISTS forums (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT    NOT NULL,
            topic_url   TEXT    NOT NULL,
            group_url   TEXT    UNIQUE,
            created_at  TEXT    NOT NULL
        )
    """)

    if has_old_schema:
        conn.executescript("""
            INSERT OR IGNORE INTO forums (name, topic_url, group_url, created_at)
            SELECT name, topic_url, group_url,
                   COALESCE(crawled_at, datetime('now', 'localtime'))
            FROM forums_old
            WHERE group_url IS NOT NULL AND group_url != '';

            DROP TABLE forums_old;
        """)

    conn.commit()
    conn.close()


def insert_forum(name: str, topic_url: str, group_url: str) -> bool:
    conn = get_conn()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        conn.execute(
            "INSERT INTO forums (name, topic_url, group_url, created_at) VALUES (?, ?, ?, ?)",
            (name, topic_url, group_url, created_at),
        )
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        conn.close()
        return False


def insert_forums_batch(forums: list[dict]) -> tuple[int, list[str]]:
    """批量插入论坛基本信息，按 group_url 去重。返回 (新增数, 跳过名称列表)。"""
    conn = get_conn()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inserted = 0
    skipped = []
    for f in forums:
        try:
            conn.execute(
                "INSERT INTO forums (name, topic_url, group_url, created_at) VALUES (?, ?, ?, ?)",
                (f["name"], f["topic_url"], f["group_url"], created_at),
            )
            inserted += 1
        except sqlite3.IntegrityError:
            skipped.append(f["name"])
    conn.commit()
    conn.close()
    return inserted, skipped


def get_all_forums() -> list[dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM forums ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_forum_count() -> int:
    conn = get_conn()
    count = conn.execute("SELECT COUNT(*) FROM forums").fetchone()[0]
    conn.close()
    return count


def dedup_forums() -> int:
    """按 group_url 去重，保留最早记录。返回删除的重复条数。"""
    conn = get_conn()
    cursor = conn.execute("""
        DELETE FROM forums
        WHERE id NOT IN (
            SELECT MIN(id) FROM forums
            WHERE group_url IS NOT NULL AND group_url != ''
            GROUP BY group_url
        )
        AND group_url IS NOT NULL AND group_url != ''
    """)
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    return deleted
