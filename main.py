import sys

from db import init_db, get_forum_count
import crawl_forums
import crawl_forum_details
import view_db
import import_forums


INTRO = """
  TapTap 论坛爬虫 — 两阶段数据采集系统

  阶段一 [爬取论坛地址]:
    1. 从热门游戏论坛列表页(1~101页)抓取论坛名称和话题链接
    2. 逐个打开话题页，提取论坛详情页地址(/group/xxx/info)
    3. 将论坛名称、话题链接、详情页地址存入数据库(去重)

  阶段二 [爬取论坛数据]:
    1. 从数据库读取已存储的论坛详情页地址
    2. 逐个打开详情页，解析 __NUXT_DATA__ 提取关注量和发帖量
    3. 导出 Excel

  数据库: SQLite (taptap.db) — forums 表存储论坛基本信息(名称、话题链接、详情页地址)
"""

MENU = """
  [1] 爬取论坛地址    — 阶段一：抓取论坛列表 + 提取详情页地址，存入数据库
  [2] 抓取论坛数据    — 阶段二：从数据库读取，抓取关注量和发帖量
  [3] 查看数据库      — 显示数据库记录概览（二级菜单）
  [4] 完整流程        — 依次执行 [1] → [2]
  [5] 导入本地文件    — 从本地文件读取论坛数据导入数据库
  [0] 退出
"""

VIEW_MENU = """
  [1] 数据库概览      — 显示论坛信息和统计数据
  [0] 返回主菜单
"""


def main():
    init_db()

    while True:
        print("=" * 60)
        print("  TapTap 论坛爬虫")
        print("=" * 60)
        print(INTRO)

        forum_count = get_forum_count()
        print(f"  数据库中已保存 {forum_count} 条论坛信息")
        print(MENU)

        if len(sys.argv) > 1:
            choice = sys.argv[1]
            one_shot = True
        else:
            choice = input("  请选择: ").strip()
            one_shot = False

        if choice == "1":
            crawl_forums.run()
        elif choice == "2":
            crawl_forum_details.run()
        elif choice == "3":
            _view_submenu()
        elif choice == "4":
            crawl_forums.run()
            print()
            crawl_forum_details.run()
        elif choice == "5":
            import_forums.run()
        elif choice == "0":
            print("  退出")
            break
        else:
            print(f"  无效选项: {choice}")

        if one_shot:
            break

        if choice in ("1", "2", "4", "5"):
            input("\n按回车返回主菜单...")


def _view_submenu():
    while True:
        print("\n" + "=" * 60)
        print("  查看数据库 - 二级菜单")
        print("=" * 60)
        print(VIEW_MENU)
        choice = input("  请选择: ").strip()

        if choice == "1":
            view_db.run()
        elif choice == "0":
            break
        else:
            print(f"  无效选项: {choice}")


if __name__ == "__main__":
    main()
