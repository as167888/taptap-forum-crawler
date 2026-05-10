# TapTap 论坛爬虫 · TapTap Forum Crawler

爬取 [TapTap](https://www.taptap.cn) 平台热门游戏论坛数据的两阶段爬虫工具，SQLite 持久化存储。

## 功能

- **论坛地址爬取** — 遍历热门游戏论坛排名（1~101 页），抓取论坛名称与话题链接，提取详情页地址，存入数据库
- **论坛数据爬取** — 从数据库读取详情页地址，抓取关注量和发帖量，导出 Excel
- **去重机制** — 数据库 `group_url` 唯一约束 + 查看时自动去重，多重保障
- **本地导入** — 支持从 CSV / JSON / Excel 文件导入论坛数据，自动识别中英文列名
- **Excel 导出** — 爬取结果按日期时间命名导出

## 项目结构

```
├── main.py                   # 总调度入口（交互菜单 / 命令行参数）
├── db.py                     # SQLite 数据库模块（建表、CRUD、去重）
├── crawl_forums.py           # 阶段一：爬取论坛列表 → 提取详情页地址 → 存入数据库
├── crawl_forum_details.py    # 阶段二：从数据库读取 → 抓取关注量和发帖量 → 导出 Excel
├── import_forums.py          # 子程序：从本地文件导入论坛数据（CSV/JSON/Excel）
├── view_db.py                # 工具：查看数据库记录 + 自动去重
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
python main.py 1      # 爬取论坛地址
python main.py 2      # 抓取论坛数据
python main.py 3      # 查看数据库
python main.py 4      # 完整流程（1 → 2）
python main.py 5      # 导入本地文件
```

## 工作流程

```
  阶段一                              阶段二
  ────────                            ────────
  热门游戏论坛列表页                   从数据库读取论坛记录
  (?page=1~101)                             │
       │                                    ▼
       ▼                             打开详情页（group_url）
  解析论坛名称 + 话题链接                    │
       │                                    ▼
       ▼                             解析 __NUXT_DATA__
  逐个打开话题页                             │
       │                                    ▼
       ▼                             提取 favorite_count + topic_count
  提取详情页链接（a.info-stat）              │
       │                                    ▼
       ▼                             导出 Excel
  INSERT INTO forums（group_url 去重）
```

## 数据库

SQLite 单表设计，`taptap.db` → `forums`：

| 字段 | 说明 |
|------|------|
| id | 主键（自增） |
| name | 论坛名称 |
| topic_url | 话题页链接 |
| group_url | 详情页链接（UNIQUE，去重键） |
| created_at | 录入时间 |

## 导入文件格式

支持 CSV / JSON / Excel（.xlsx / .xls），需包含以下 3 列：

| 中文列名 | 英文列名 | 说明 |
|----------|----------|------|
| 论坛名称 | name | 论坛名称 |
| 论坛地址 | topic_url | 话题页链接 |
| 论坛详情页地址 | group_url | 详情页链接 |

```bash
# 命令行直接导入
python import_forums.py data.xlsx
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
