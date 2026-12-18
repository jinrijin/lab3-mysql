# lab3-mysql

大数据采集与处理 · 实验3「MySQL 数据存储」实验代码。

使用 **requests** 获取网页 HTML 源码，用 **BeautifulSoup（lxml 解析器）** + **CSS 选择器**
提取结构化数据，再通过 **PyMySQL** 连接 MySQL 数据库，把数据写入 `spider` 数据库的对应数据表。

## 目录结构

```
lab3-mysql/
├── README.md                  项目说明与运行方法
├── requirements.txt           第三方库清单
├── config.py                  MySQL 连接配置（可用环境变量覆盖）
├── db_utils.py                数据库通用工具：建库、获取连接、中文对齐
├── check_env.py               环境自检：查看 PyMySQL 版本并测试连接
├── mysql_basic.py             基础任务：创建数据库 spider 和表 info，并新增数据（教材 7.2 节）
├── case1_douban_books.py      案例1：豆瓣图书（新书速递）爬取并存入 MySQL（教材 5.3 节 P106）
├── case2_anjuke_houses.py     案例2：安居客二手房信息爬取并存入 MySQL（教材 5.4 节 P113）
├── show_tables.py             查看 spider 数据库中的表结构与记录数
├── sql/
│   └── schema.sql             建库建表 SQL 脚本
├── docs/screenshots/          实验运行结果截图
└── .gitignore
```

## 环境要求

- Python 3.13.9（Python 3.8 及以上均可）
- MySQL 8.0.28（MySQL 5.7 / 8.x 均可）
- requests 2.32.5
- beautifulsoup4 4.13.5
- lxml 5.3.0
- PyMySQL 1.2.0

安装依赖：

```bash
pip install -r requirements.txt
```

数据库连接默认使用 `127.0.0.1:3306`、用户 `root`、密码 `123456`，可在 `config.py` 中修改，
也可以通过环境变量 `MYSQL_HOST`、`MYSQL_PORT`、`MYSQL_USER`、`MYSQL_PASSWORD` 覆盖。

## 快速开始

```bash
# 1. 确认 MySQL 服务已启动，并检查 Python / PyMySQL 环境
python check_env.py

# 2. 基础任务：创建 spider 库和 info 表，并插入数据
python mysql_basic.py

# 3. 案例1：豆瓣图书爬取入库（40 条）
python case1_douban_books.py

# 4. 案例2：安居客二手房爬取入库（60 条）
python case2_anjuke_houses.py

# 5. 查看数据库中各表的字段与记录数
python show_tables.py
```

> 也可以先手动执行 `mysql -u root -p < sql/schema.sql` 建库建表；三个 Python 脚本运行时也会自动执行
> `CREATE TABLE IF NOT EXISTS`，直接运行脚本即可。

## 基础任务：创建数据库 spider 和表 info

对应 `mysql_basic.py`（教材 7.2 节）。

1. `create_database()`：连接 MySQL，执行 `CREATE DATABASE IF NOT EXISTS spider DEFAULT CHARACTER SET utf8mb4`；
2. `create_table()`：在 `spider` 库中创建学生信息表 `info(id, name, age, major)`；
3. `insert_data()`：分别用 `execute()` 插入 1 条、`executemany()` 批量插入 3 条数据，并 `commit()` 提交事务；
4. `query_data()`：执行 `SELECT` 查询并打印 4 条记录。

`info` 表结构：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INT AUTO_INCREMENT | 主键编号 |
| name | VARCHAR(50) | 姓名 |
| age | INT | 年龄 |
| major | VARCHAR(50) | 专业 |

运行结果：成功创建数据库 `spider` 与表 `info`，插入并查询到 4 条学生记录。

![基础任务运行结果](docs/screenshots/03_mysql_basic_run.png)

## 案例1：豆瓣图书（新书速递）爬取并存入 MySQL

- 目标网页：<http://www.bspider.top/doubanbook/>
- 抓取字段：书名、作者、出版社、出版时间、评分、分类（虚构类 / 非虚构类）、内容简介、详情页链接
- 数据表：`spider.douban_books`
- 抓取结果：**40 条**（虚构类 20 条 + 非虚构类 20 条）

```bash
python case1_douban_books.py
```

实现要点：

1. `get_html()`：`requests.get()` 发送请求、`raise_for_status()` 检查状态码、
   `resp.apparent_encoding` 修正编码，异常时最多重试 3 次；
2. `parser()`：CSS 选择器 `ul.cover-col-4` 匹配到 2 个分区列表（依次为虚构类、非虚构类），
   每个 `li` 是一本书，再在 `div.detail-frame` 中二次查找：
   - `h2 a` → 书名、详情页链接；
   - `p.rating span.font-small` → 评分（空字符串或“评价人数不足”存为 `NULL`）；
   - `p.color-gray` → 按 `" / "` 分割，最后两项为出版社和出版时间，其余合并为作者（兼容多作者、译者）；
   - `p.detail` → 内容简介（非虚构类页面没有该标签，存为空字符串）；
3. `save_to_mysql()`：`executemany()` 批量执行 `INSERT ... ON DUPLICATE KEY UPDATE`，
   以 `url` 唯一键去重，脚本可重复运行而不会产生重复记录。

`douban_books` 表结构：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INT AUTO_INCREMENT | 主键编号 |
| title | VARCHAR(200) | 书名 |
| author | VARCHAR(300) | 作者 |
| publisher | VARCHAR(150) | 出版社 |
| pub_date | VARCHAR(50) | 出版时间 |
| rating | DECIMAL(3,1) | 评分，暂无评分为 NULL |
| category | VARCHAR(20) | 虚构类 / 非虚构类 |
| summary | TEXT | 内容简介 |
| url | VARCHAR(255) UNIQUE | 图书详情页链接 |
| created_at | TIMESTAMP | 入库时间 |

![案例1运行结果](docs/screenshots/04_case1_douban_run.png)

![案例1数据库查询](docs/screenshots/05_case1_douban_db.png)

## 案例2：安居客二手房信息爬取并存入 MySQL

- 目标网页：<http://www.bspider.top/anjuke/>
- 抓取字段：标题、小区、区域、商圈、详细地址、户型、面积、朝向、楼层、建造年份、
  总价（万元）、单价（元/㎡）、经纪人、经纪人评分、中介公司、详情页链接
- 数据表：`spider.anjuke_houses`
- 抓取结果：**60 条**（平均总价 155.11 万元，平均面积 89.34 ㎡，平均单价 17386 元/㎡）

```bash
python case2_anjuke_houses.py
```

实现要点：

1. 目标站点有访问验证，直接请求会返回验证页，因此在 `HEADERS` 中带上浏览器的 `User-Agent`
   和 `Referer`，模拟正常浏览器访问；
2. CSS 选择器 `div.property` 定位到 60 张房源卡片，每张卡片内：
   - `h3.property-content-title-name` → 标题（优先取 `title` 属性），`a.property-ex` → 详情页链接，
     去掉 `?` 后的追踪参数作为规范 URL；
   - `p.property-content-info-text` × 5 → 户型、面积、朝向、楼层、建造年份；
     “3 室 2 厅 1 卫”去除空格合并为 “3室2厅1卫”，“89.9㎡”用正则提取数值；
   - `p.property-content-info-comm-name` → 小区，`p.property-content-info-comm-address span` × 3 → 区域、商圈、地址；
   - `.property-price-total-num` → 总价，`p.property-price-average` → 单价；
   - `.property-extra-text` × 3 → 经纪人、评分、中介公司；
3. 同样以 `url` 唯一键配合 `ON DUPLICATE KEY UPDATE` 实现幂等写入。

`anjuke_houses` 表结构：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INT AUTO_INCREMENT | 主键编号 |
| title | VARCHAR(255) | 房源标题 |
| community | VARCHAR(100) | 小区名称 |
| district | VARCHAR(30) | 所在区域 |
| biz_area | VARCHAR(50) | 商圈 |
| address | VARCHAR(150) | 详细地址 |
| house_type | VARCHAR(30) | 户型 |
| area | DECIMAL(8,2) | 建筑面积（㎡） |
| orientation | VARCHAR(20) | 朝向 |
| floor_info | VARCHAR(50) | 楼层 |
| build_year | SMALLINT | 建造年份 |
| total_price | DECIMAL(10,2) | 总价（万元） |
| unit_price | INT | 单价（元/㎡） |
| broker | VARCHAR(50) | 经纪人 |
| broker_score | DECIMAL(2,1) | 经纪人评分 |
| agency | VARCHAR(100) | 中介公司 |
| url | VARCHAR(255) UNIQUE | 房源详情页链接 |
| created_at | TIMESTAMP | 入库时间 |

![案例2运行结果](docs/screenshots/06_case2_anjuke_run.png)

![案例2数据库查询](docs/screenshots/07_case2_anjuke_db.png)

## 环境与数据库验证截图

![MySQL 安装成功](docs/screenshots/01_mysql_install.png)

![PyMySQL 环境验证](docs/screenshots/02_pymysql_env.png)

## 说明

- 两个案例都使用 `utf8mb4` 字符集，保证中文书名、小区名称等不出现乱码；
- 评分、面积、总价等数值字段用 `DECIMAL` 存储，避免浮点误差；
- 以详情页 `url` 作为唯一键，重复运行脚本不会产生重复数据；
- 页面结构可能随站点更新而变化，若解析数量异常请先检查对应 CSS 选择器。
