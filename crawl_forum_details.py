import requests
from bs4 import BeautifulSoup
import pandas as pd
from datetime import datetime
import os
import time
import json
import re

from db import init_db, get_pending_forums, update_forum_detail, get_all_forums, get_stats

BASE_URL = "https://www.taptap.cn"
EXPORT_DIR = "./export/final"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def fetch_page(url: str) -> str | None:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        return resp.text
    except requests.RequestException as e:
        print(f"    [ERROR] 请求失败: {e}")
        return None


def extract_group_info_link(html: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    a_tag = soup.select_one("a.info-stat")
    if a_tag:
        href = a_tag.get("href", "").strip()
        if href:
            return f"{BASE_URL}{href}"
    return None


def resolve_nuxt_payload(data: list) -> dict:
    def resolve(idx):
        if isinstance(idx, str) or not isinstance(idx, int):
            return idx
        val = data[idx]
        if isinstance(val, dict):
            return {k: resolve(v) for k, v in val.items()}
        elif isinstance(val, list):
            return [resolve(i) if isinstance(i, int) else i for i in val]
        else:
            return val

    return {k: resolve(v) for k, v in data[1].items()}


def extract_nuxt_data(html: str) -> list | None:
    match = re.search(
        r'<script[^>]*id="__NUXT_DATA__"[^>]*>(.*?)</script>', html, re.DOTALL
    )
    if match:
        return json.loads(match.group(1))
    return None


def find_first_stat(obj) -> dict | None:
    if isinstance(obj, dict):
        if "favorite_count" in obj and "topic_count" in obj:
            return obj
        for v in obj.values():
            result = find_first_stat(v)
            if result:
                return result
    elif isinstance(obj, list):
        for item in obj:
            result = find_first_stat(item)
            if result:
                return result
    return None


def run():
    init_db()

    forums = get_pending_forums()
    if not forums:
        total, done = get_stats()
        print(f"所有论坛已处理完毕 ({done}/{total})")
        return

    total, done = get_stats()
    print(f"数据库: {done}/{total} 已处理，{len(forums)} 个待抓取\n")

    for i, forum in enumerate(forums):
        fid = forum["id"]
        name = forum["name"]
        topic_url = forum["topic_url"]
        print(f"[{i+1:04d}/{len(forums)}] {name}")
        print(f"    话题页: {topic_url}")

        # Step 1: 打开话题页，提取论坛详情页链接
        html = fetch_page(topic_url)
        if html is None:
            print("    跳过（话题页请求失败）")
            continue

        group_url = extract_group_info_link(html)
        if group_url is None:
            print("    跳过（未找到详情页链接）")
            continue
        print(f"    详情页: {group_url}")

        # Step 2: 打开论坛详情页，提取关注量和发帖量
        time.sleep(1.5)
        detail_html = fetch_page(group_url)
        if detail_html is None:
            print("    跳过（详情页请求失败）")
            continue

        nuxt_data = extract_nuxt_data(detail_html)
        if nuxt_data is None:
            print("    跳过（未找到 __NUXT_DATA__）")
            continue

        resolved = resolve_nuxt_payload(nuxt_data)
        stat = find_first_stat(resolved)
        if stat is None:
            print("    跳过（未找到 stat 数据）")
            continue

        followers = stat.get("favorite_count", 0)
        posts = stat.get("topic_count", 0)
        print(f"    关注量: {followers}, 发帖量: {posts}")

        # 写入数据库
        update_forum_detail(fid, group_url, followers, posts)

        if i < len(forums) - 1:
            time.sleep(2)

    # 导出完整结果到 Excel
    all_data = get_all_forums()
    os.makedirs(EXPORT_DIR, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{timestamp}_taptap_forum_details.xlsx"
    filepath = os.path.join(EXPORT_DIR, filename)

    df_out = pd.DataFrame(all_data)
    df_out = df_out.rename(
        columns={
            "name": "论坛名称",
            "topic_url": "话题链接",
            "group_url": "详情页链接",
            "followers": "关注量",
            "posts": "发帖量",
        }
    )
    df_out = df_out[["论坛名称", "详情页链接", "关注量", "发帖量"]]
    df_out.to_excel(filepath, index=False, engine="openpyxl")
    print(f"\n已导出到: {filepath}")


if __name__ == "__main__":
    run()
