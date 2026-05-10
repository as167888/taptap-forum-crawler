import os
import json
import csv
import sys

from db import init_db, insert_forum, get_forum_count


SUPPORTED_EXTENSIONS = {".csv", ".json", ".xlsx", ".xls"}

COLUMN_ALIASES = {
    "name": ["name", "论坛名称", "名称", "forum_name"],
    "topic_url": ["topic_url", "论坛地址", "话题链接", "话题页链接", "forum_url", "topic_link"],
    "group_url": ["group_url", "论坛详情页地址", "详情页链接", "详情页地址", "detail_url", "group_link"],
}


def detect_format(filepath: str) -> str:
    ext = os.path.splitext(filepath)[1].lower()
    if ext == ".csv":
        return "CSV"
    elif ext == ".json":
        return "JSON"
    elif ext in (".xlsx", ".xls"):
        return "Excel"
    return f"未知({ext})"


def normalize_columns(headers: list[str]) -> dict:
    mapping = {}
    for h in headers:
        h_lower = h.strip().lower()
        for std_name, aliases in COLUMN_ALIASES.items():
            if h.strip() in aliases or h_lower in [a.lower() for a in aliases]:
                mapping[std_name] = h.strip()
                break
    return mapping


def read_csv(filepath: str) -> list[dict]:
    with open(filepath, "r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames
        if headers is None:
            print("  无法读取CSV表头")
            return []

        mapping = normalize_columns(headers)
        required = ["name", "topic_url", "group_url"]
        missing = [k for k in required if k not in mapping]
        if missing:
            print(f"  缺少必要列: {missing}")
            print(f"  文件列名: {headers}")
            return []

        print(f"  原始列名: {headers}")
        print(f"  列名映射: {mapping}")

        results = []
        for row in reader:
            item = {
                "name": row[mapping["name"]].strip(),
                "topic_url": row[mapping["topic_url"]].strip(),
                "group_url": row[mapping["group_url"]].strip(),
            }
            if item["name"] and item["topic_url"] and item["group_url"]:
                results.append(item)
        return results


def read_json(filepath: str) -> list[dict]:
    with open(filepath, "r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, list):
        items = data
        print(f"  JSON 结构: 顶层数组，共 {len(items)} 个元素")
    elif isinstance(data, dict):
        items = data.get("data") or data.get("forums") or data.get("items") or []
        print(f"  JSON 结构: 顶层对象，键: {list(data.keys())}，提取 {len(items)} 条")
    else:
        print("  JSON 格式不支持（需要数组或包含数组的对象）")
        return []

    mapping = {
        "name": ["name", "论坛名称", "名称"],
        "topic_url": ["topic_url", "论坛地址", "话题链接", "topic_link"],
        "group_url": ["group_url", "论坛详情页地址", "详情页链接", "group_link", "detail_url"],
    }

    if items and isinstance(items[0], dict):
        sample_keys = list(items[0].keys())
        print(f"  首条键名: {sample_keys}")

    results = []
    for item in items:
        if not isinstance(item, dict):
            continue
        parsed = {}
        for std_name, aliases in mapping.items():
            for alias in aliases:
                if alias in item:
                    parsed[std_name] = str(item[alias]).strip()
                    break

        if all(k in parsed and parsed[k] for k in ["name", "topic_url", "group_url"]):
            results.append(parsed)
    return results


def read_excel(filepath: str) -> list[dict]:
    try:
        import pandas as pd
    except ImportError:
        print("  需要安装 pandas 和 openpyxl 来读取 Excel 文件")
        return []

    df = pd.read_excel(filepath)
    print(f"  Excel 行列: {df.shape[0]} 行 x {df.shape[1]} 列")

    headers = list(df.columns)
    mapping = normalize_columns(headers)
    required = ["name", "topic_url", "group_url"]
    missing = [k for k in required if k not in mapping]
    if missing:
        print(f"  缺少必要列: {missing}")
        print(f"  文件列名: {headers}")
        return []

    print(f"  原始列名: {headers}")
    print(f"  列名映射: {mapping}")

    results = []
    for _, row in df.iterrows():
        item = {
            "name": str(row[mapping["name"]]).strip(),
            "topic_url": str(row[mapping["topic_url"]]).strip(),
            "group_url": str(row[mapping["group_url"]]).strip(),
        }
        if item["name"] and item["topic_url"] and item["group_url"]:
            results.append(item)
    return results


def read_file(filepath: str) -> list[dict]:
    fmt = detect_format(filepath)
    ext = os.path.splitext(filepath)[1].lower()

    print(f"\n  {'='*50}")
    print(f"  导入文件")
    print(f"  {'='*50}")
    print(f"  文件路径: {filepath}")
    print(f"  文件名:   {os.path.basename(filepath)}")
    print(f"  扩展名:   {ext}")
    print(f"  识别格式: {fmt}")
    print(f"  {'='*50}")

    if fmt == "CSV":
        return read_csv(filepath)
    elif fmt == "JSON":
        return read_json(filepath)
    elif fmt == "Excel":
        return read_excel(filepath)
    else:
        print(f"  不支持的文件格式，支持: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
        return []


def manual_input() -> list[dict]:
    print("\n  手动输入论坛数据（输入空行结束）")
    results = []
    i = 1
    while True:
        print(f"\n  --- 第 {i} 条 ---")
        name = input("  论坛名称: ").strip()
        if not name:
            break
        topic_url = input("  论坛地址(话题页): ").strip()
        if not topic_url:
            break
        group_url = input("  论坛详情页地址: ").strip()
        if not group_url:
            break
        results.append({"name": name, "topic_url": topic_url, "group_url": group_url})
        i += 1
    return results


def run(filepath: str | None = None):
    init_db()

    if filepath:
        data = read_file(filepath)
    else:
        print("\n" + "=" * 60)
        print("  导入论坛数据")
        print("=" * 60)
        print("  文件需包含以下 3 列（支持中英文列名）:")
        print("    1. 论坛名称  / name")
        print("    2. 论坛地址  / topic_url")
        print("    3. 论坛详情页地址 / group_url")
        print("=" * 60)
        print("  [1] 从文件导入  (CSV / JSON / Excel)")
        print("  [2] 手动输入")
        print("  [0] 返回")
        choice = input("  请选择: ").strip()

        if choice == "1":
            path = input("  文件路径: ").strip()
            if not os.path.exists(path):
                print(f"  文件不存在: {path}")
                return
            data = read_file(path)
        elif choice == "2":
            data = manual_input()
        elif choice == "0":
            return
        else:
            print(f"  无效选项: {choice}")
            return

    if not data:
        print("\n  未读取到有效数据")
        return

    print(f"\n  解析完成，有效记录: {len(data)} 条")

    inserted = 0
    skipped = 0
    for item in data:
        if insert_forum(item["name"], item["topic_url"], item["group_url"]):
            inserted += 1
            print(f"    [+] {item['name']}")
        else:
            skipped += 1
            print(f"    [~] {item['name']} (已存在，跳过)")

    total = get_forum_count()
    print(f"\n  导入完成: 新增 {inserted} 条，跳过(重复) {skipped} 条，累计 {total} 条")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run(sys.argv[1])
    else:
        run()
