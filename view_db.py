from db import get_conn, get_forum_count, dedup_forums


def run():
    conn = get_conn()

    deleted = dedup_forums()
    if deleted > 0:
        print(f"\n  [去重] 移除了 {deleted} 条重复记录")

    forum_count = get_forum_count()

    print(f"\n{'='*80}")
    print(f"  TapTap 论坛数据库概览")
    print(f"{'='*80}")
    print(f"  数据库文件: taptap.db")
    print(f"  数据表:     forums")
    print(f"  表结构:     id | name | topic_url | group_url | created_at")
    print(f"  记录数:     {forum_count} 条")
    print(f"{'='*80}")

    rows = conn.execute(
        "SELECT id, name, topic_url, group_url, created_at FROM forums ORDER BY id"
    ).fetchall()

    if rows:
        print(f"\n  {'ID':<6} {'名称':<20} {'论坛地址':<45} {'详情页地址':<45} {'创建时间':<20}")
        print(f"  {'-'*140}")
        for r in rows:
            print(
                f"  {r['id']:<6} {r['name']:<20} {r['topic_url']:<45} "
                f"{r['group_url'] or '-':<45} {r['created_at']:<20}"
            )

    conn.close()
    print(f"\n{'='*80}")


if __name__ == "__main__":
    run()
