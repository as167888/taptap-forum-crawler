import requests
import pandas as pd
from datetime import datetime
import json
import os
import time
import re

from db import init_db, get_all_forums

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
    """阶段二：从数据库读取论坛详情页 → 抓取关注量和发帖量 → 导出 Excel"""
    init_db()

    forums = get_all_forums()
    total_forums = len(forums)
    print(f"从数据库读取 {total_forums} 个论坛\n")

    crawled_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    results = []
    for i, forum in enumerate(forums):
        forum_id = forum["id"]
        name = forum["name"]
        group_url = forum["group_url"]
        topic_url = forum["topic_url"]

        print(f"[{i+1:04d}/{total_forums}] {name}")

        if not group_url:
            print("    跳过（无详情页地址）")
            continue
        print(f"    详情页: {group_url}")

        html = fetch_page(group_url)
        if html is None:
            print("    跳过（详情页请求失败）")
            continue

        nuxt_data = extract_nuxt_data(html)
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

        results.append({
            "name": name,
            "topic_url": topic_url,
            "group_url": group_url,
            "followers": followers,
            "posts": posts,
        })

        if i < total_forums - 1:
            time.sleep(2)

    print(f"\n成功抓取 {len(results)}/{total_forums} 个论坛")

    # 导出到 Excel
    if results:
        os.makedirs(EXPORT_DIR, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{timestamp}_taptap_forum_details.xlsx"
        filepath = os.path.join(EXPORT_DIR, filename)

        df_out = pd.DataFrame(results)
        df_out.insert(0, "爬取时间", crawled_at)
        df_out = df_out.rename(
            columns={
                "name": "论坛名称",
                "topic_url": "话题链接",
                "group_url": "详情页链接",
                "followers": "关注量",
                "posts": "发帖量",
            }
        )
        df_out = df_out[["论坛名称", "详情页链接", "关注量", "发帖量", "爬取时间"]]
        df_out.to_excel(filepath, index=False, engine="openpyxl")
        print(f"已导出到: {filepath}")


if __name__ == "__main__":
    run()
