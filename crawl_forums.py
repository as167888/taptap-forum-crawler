import requests
from bs4 import BeautifulSoup
import time

from db import init_db, insert_forums_batch, get_forum_count

BASE_URL = "https://www.taptap.cn"
FORUM_LIST_URL = "https://www.taptap.cn/forum/groups/game"
MAX_PAGES = 101

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def fetch_page(url: str) -> str | None:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        print(f"[HTTP {resp.status_code}, {len(resp.text)} bytes]", end=" ", flush=True)
        return resp.text
    except requests.RequestException as e:
        print(f"[ERROR] {e}", end=" ", flush=True)
        return None


def parse_forum_list(html: str) -> list[dict]:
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
            results.append({"name": name, "topic_url": full_url})
    return results


def extract_group_url(html: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    a_tag = soup.select_one("a.info-stat")
    if a_tag:
        href = a_tag.get("href", "").strip()
        if href:
            return f"{BASE_URL}{href}"
    return None


def run() -> int:
    """阶段一：爬取论坛列表 + 提取详情页地址 → 存入数据库。返回新增数量。"""
    init_db()

    # 1. 爬取论坛列表
    all_forums = []
    for page in range(1, MAX_PAGES + 1):
        url = FORUM_LIST_URL if page == 1 else f"{FORUM_LIST_URL}?page={page}"
        print(f"[{page:03d}/{MAX_PAGES}] GET {url}", flush=True)
        html = fetch_page(url)
        if html is None:
            print(f"    -> 失败，跳过\n")
            continue
        forums = parse_forum_list(html)
        all_forums.extend(forums)
        dups_this_page = len(all_forums) - len(set(f["topic_url"] for f in all_forums))
        print(f"    -> 本页 {len(forums)} 条，累计 {len(all_forums)} 条（含 {dups_this_page} 条重复）\n")

        if page < MAX_PAGES:
            time.sleep(2)

    print(f"列表爬取完成: 共 {len(all_forums)} 条（去重前）")

    seen = set()
    unique = []
    dup_count = 0
    for f in all_forums:
        if f["topic_url"] not in seen:
            seen.add(f["topic_url"])
            unique.append(f)
        else:
            dup_count += 1
    print(f"去重: 移除 {dup_count} 条重复，保留 {len(unique)} 条\n")

    # 2. 逐个打开话题页，提取详情页地址
    results = []
    ok_count = 0
    fail_count = 0
    for i, forum in enumerate(unique):
        name = forum["name"]
        topic_url = forum["topic_url"]
        print(f"[{i+1:04d}/{len(unique)}] {name}")
        print(f"    话题页: {topic_url}")

        html = fetch_page(topic_url)
        if html is None:
            fail_count += 1
            print(f"    -> 失败（话题页请求失败）[成功:{ok_count} 失败:{fail_count}]")
            continue

        group_url = extract_group_url(html)
        if group_url is None:
            fail_count += 1
            print(f"    -> 失败（未找到 a.info-stat 元素）[成功:{ok_count} 失败:{fail_count}]")
            continue
        print(f"    详情页: {group_url}")
        print(f"    -> 成功 [成功:{ok_count + 1} 失败:{fail_count}]")

        results.append({
            "name": name,
            "topic_url": topic_url,
            "group_url": group_url,
        })
        ok_count += 1

        if i < len(unique) - 1:
            time.sleep(1.5)

    print(f"\n详情页提取完成: 成功 {ok_count}/{len(unique)}，失败 {fail_count}/{len(unique)}")

    # 3. 存入数据库（按 group_url 去重）
    inserted, skipped_names = insert_forums_batch(results)
    total = get_forum_count()
    if skipped_names:
        print(f"数据库去重: 以下 {len(skipped_names)} 条已存在，跳过 ->")
        for name in skipped_names:
            print(f"    [~] {name}")
    print(f"数据库: 新增 {inserted} 条，跳过 {len(skipped_names)} 条，累计 {total} 条论坛")

    return inserted


if __name__ == "__main__":
    run()
