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
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS forums (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT    NOT NULL,
            topic_url       TEXT    NOT NULL UNIQUE,
            group_url       TEXT,
            followers       INTEGER,
            posts           INTEGER,
            created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
            updated_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
        );
    """)
    conn.commit()
    conn.close()


def insert_forums(forums: list[dict]):
    """批量插入论坛基础数据（name, topic_url），已存在则跳过"""
    conn = get_conn()
    count = 0
    for f in forums:
        try:
            conn.execute(
                "INSERT INTO forums (name, topic_url) VALUES (?, ?)",
                (f["name"], f["topic_url"]),
            )
            count += 1
        except sqlite3.IntegrityError:
            pass  # topic_url 已存在，跳过
    conn.commit()
    conn.close()
    return count


def get_pending_forums() -> list[dict]:
    """获取尚未抓取详情的论坛（group_url 为空）"""
    conn = get_conn()
    rows = conn.execute(
        "SELECT id, name, topic_url FROM forums WHERE group_url IS NULL ORDER BY id"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_all_forums() -> list[dict]:
    conn = get_conn()
    rows = conn.execute("SELECT * FROM forums ORDER BY id").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_forum_detail(
    forum_id: int, group_url: str, followers: int, posts: int
):
    conn = get_conn()
    conn.execute(
        """UPDATE forums
           SET group_url = ?, followers = ?, posts = ?,
               updated_at = datetime('now', 'localtime')
           WHERE id = ?""",
        (group_url, followers, posts, forum_id),
    )
    conn.commit()
    conn.close()


def get_stats():
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) FROM forums").fetchone()[0]
    done = conn.execute(
        "SELECT COUNT(*) FROM forums WHERE group_url IS NOT NULL"
    ).fetchone()[0]
    conn.close()
    return total, done
