# TapTap 论坛爬虫 · TapTap Forum Crawler

爬取 [TapTap](https://www.taptap.cn) 平台热门游戏论坛数据的两阶段爬虫工具，支持断点续抓，SQLite 持久化存储。

## 功能

- **论坛列表爬取** — 遍历热门游戏论坛排名（1~101 页），抓取论坛名称与话题链接
- **论坛详情抓取** — 打开每个论坛的详情页，提取精确的关注量和发帖量
- **去重与增量更新** — 以话题链接为唯一键，重复运行只录入新论坛
- **断点续抓** — 已抓取的论坛自动跳过，中断后重新运行从中断处继续
- **Excel 导出** — 最终结果按日期时间命名导出

## 项目结构

```
├── main.py                   # 总调度入口（交互菜单 / 命令行参数）
├── db.py                     # SQLite 数据库模块（建表、CRUD、统计）
├── crawl_forums.py           # 阶段一：爬取论坛列表 → 写入数据库
├── crawl_forum_details.py    # 阶段二：抓取论坛详情 → 更新数据库 → 导出 Excel
├── view_db.py                # 工具：可视化查看数据库记录
├── requirements.txt          # Python 依赖
└── export/                   # 输出目录（Excel 结果）
```

## 快速开始

```bash
# 安装依赖
pip install -r requirements.txt

# 方式一：交互菜单
python main.py

# 方式二：命令行直接执行
python main.py 1      # 爬取论坛列表
python main.py 2      # 抓取论坛详情
python main.py 3      # 查看数据库
python main.py 4      # 完整流程（1 → 2）
```

## 工作流程

```
  阶段一                          阶段二
  ────────                        ────────
  热门游戏论坛列表页               数据库待处理记录
  (?page=1~101)                   (group_url IS NULL)
       │                               │
       ▼                               ▼
  解析论坛名称 + 话题链接            打开话题页 → 提取详情页链接
       │                               │
       ▼                               ▼
  按 topic_url 去重                 打开详情页 → 解析 __NUXT_DATA__
       │                               │
       ▼                               ▼
  INSERT INTO forums              提取 favorite_count + topic_count
  (UNIQUE 约束防重复)                    │
                                     ▼
                                  UPDATE forums + 导出 Excel
```

## 数据提取原理

TapTap 使用 Nuxt.js 渲染，详情页数据存储在 `<script id="__NUXT_DATA__">` 中。数据为扁平数组 + 整数索引引用的结构，递归解析后得到嵌套对象，从中提取：

| 字段 | 含义 |
|------|------|
| `favorite_count` | 论坛关注量 |
| `topic_count` | 论坛发帖量 |

## 依赖

- Python 3.10+
- requests
- BeautifulSoup4
- pandas
- openpyxl

## License

MIT
