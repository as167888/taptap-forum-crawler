import sys

from db import init_db
import crawl_forums
import crawl_forum_details
import view_db


MENU = """
  [1] 爬取论坛列表    — 从 TapTap 热门游戏论坛列表页抓取，录入数据库
  [2] 抓取论坛详情    — 读取数据库中待处理的链接，抓取关注量和发帖量
  [3] 查看数据库      — 显示当前数据库记录概览
  [4] 完整流程        — 依次执行 [1] → [2]
  [0] 退出
"""


def main():
    init_db()
    print("=" * 50)
    print("  TapTap 论坛爬虫")
    print("=" * 50)

    if len(sys.argv) > 1:
        choice = sys.argv[1]
    else:
        print(MENU)
        choice = input("  请选择: ").strip()

    if choice == "1":
        crawl_forums.run()
    elif choice == "2":
        crawl_forum_details.run()
    elif choice == "3":
        view_db.run()
    elif choice == "4":
        crawl_forums.run()
        print()
        crawl_forum_details.run()
    elif choice == "0":
        print("  退出")
    else:
        print(f"  无效选项: {choice}")


if __name__ == "__main__":
    main()
