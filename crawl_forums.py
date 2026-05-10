import requests
from bs4 import BeautifulSoup
import time

from db import init_db, insert_forums, get_stats

BASE_URL = "https://www.taptap.cn"
FORUM_LIST_URL = "https://www.taptap.cn/forum/groups/game"
MAX_PAGES = 101

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def fetch_page(page_num: int) -> str | None:
    url = FORUM_LIST_URL if page_num == 1 else f"{FORUM_LIST_URL}?page={page_num}"
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        print(f"  [ERROR] 请求失败 page={page_num}: {e}")
        return None


def parse_forums(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    items = soup.select("div.list-item")
    results = []
    for item in items:
        name_div = item.select_one("div.web-aside__app-follow-item-name")
        link_a = item.select_one("a.web-aside__app-follow-item")
        if not name_div or not link_a:
            continue
        name = name_div.get("title", "").strip()
        href = link_a.get("href", "").strip()
        if name and href:
            full_url = f"{BASE_URL}{href}"
            print(f"    {name}  ->  {full_url}")
            results.append({"name": name, "topic_url": full_url})
    return results


def run():
    init_db()
    total_before, _ = get_stats()

    all_forums = []
    for page in range(1, MAX_PAGES + 1):
        print(f"[{page:03d}/{MAX_PAGES}] 正在抓取...", end=" ", flush=True)
        html = fetch_page(page)
        if html is None:
            print("跳过")
            continue
        forums = parse_forums(html)
        all_forums.extend(forums)
        print(f"获取 {len(forums)} 条")

        if page < MAX_PAGES:
            time.sleep(2)

    print(f"\n共爬取 {len(all_forums)} 条（去重前）")

    # 按 topic_url 去重
    seen = set()
    unique = []
    for f in all_forums:
        if f["topic_url"] not in seen:
            seen.add(f["topic_url"])
            unique.append(f)
    print(f"去重后 {len(unique)} 条")

    # 录入数据库（已存在的自动跳过）
    inserted = insert_forums(unique)
    skipped = len(unique) - inserted
    print(f"新增 {inserted} 条，跳过 {skipped} 条（数据库中已存在）")

    total, done = get_stats()
    print(f"数据库状态: {done}/{total} 已抓取详情")


if __name__ == "__main__":
    run()
