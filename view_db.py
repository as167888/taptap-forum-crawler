from db import get_conn, get_stats


def run():
    conn = get_conn()

    total, done = get_stats()
    pending = total - done

    print(f"{'='*80}")
    print(f"  TapTap 论坛数据库概览")
    print(f"{'='*80}")
    print(f"  总记录: {total}  |  已抓取详情: {done}  |  待抓取: {pending}")
    print(f"{'='*80}")

    if done > 0:
        rows = conn.execute("""
            SELECT id, name, group_url, followers, posts, updated_at
            FROM forums
            WHERE group_url IS NOT NULL
            ORDER BY id
        """).fetchall()
        print(f"\n  已完成 ({done} 条):")
        print(f"  {'ID':<6} {'名称':<24} {'关注量':>10} {'发帖量':>10} {'更新时间':<20}")
        print(f"  {'-'*72}")
        for r in rows:
            print(
                f"  {r['id']:<6} {r['name']:<24} {r['followers'] or 0:>10,} {r['posts'] or 0:>10,} {r['updated_at']:<20}"
            )

    if pending > 0:
        rows = conn.execute("""
            SELECT id, name, topic_url
            FROM forums
            WHERE group_url IS NULL
            ORDER BY id
        """).fetchall()
        print(f"\n  待抓取 ({pending} 条):")
        print(f"  {'ID':<6} {'名称':<32} {'话题链接'}")
        print(f"  {'-'*72}")
        for r in rows:
            print(f"  {r['id']:<6} {r['name']:<32} {r['topic_url']}")

    conn.close()
    print(f"\n{'='*80}")


if __name__ == "__main__":
    run()
