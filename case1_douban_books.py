# -*- coding: utf-8 -*-
"""
实验3 案例1：豆瓣图书（新书速递）爬取并存入 MySQL（教材 5.3 节，P106）

目标网页：http://www.bspider.top/doubanbook/
实现思路：requests 获取网页 HTML 源码 -> BeautifulSoup(lxml) 解析页面
          -> CSS 选择器定位“虚构类 / 非虚构类”两个图书列表
          -> 逐本提取书名、作者、出版社、出版时间、评分、简介、详情页链接
          -> pymysql 连接 MySQL，将数据写入 spider.douban_books 表

运行方式：python case1_douban_books.py
"""
import time

import pymysql
import requests
from bs4 import BeautifulSoup

from db_utils import DB_NAME, create_database, get_connection, pad

URL = "http://www.bspider.top/doubanbook/"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
}
# 页面中两个 ul.cover-col-4 依次为“虚构类”和“非虚构类”
CATEGORIES = ["虚构类", "非虚构类"]

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS douban_books (
    id         INT AUTO_INCREMENT PRIMARY KEY COMMENT '编号',
    title      VARCHAR(200) NOT NULL COMMENT '书名',
    author     VARCHAR(300) COMMENT '作者',
    publisher  VARCHAR(150) COMMENT '出版社',
    pub_date   VARCHAR(50)  COMMENT '出版时间',
    rating     DECIMAL(3,1) DEFAULT NULL COMMENT '评分（暂无评分时为 NULL）',
    category   VARCHAR(20)  COMMENT '分类：虚构类 / 非虚构类',
    summary    TEXT         COMMENT '内容简介',
    url        VARCHAR(255) NOT NULL COMMENT '图书详情页链接',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '入库时间',
    UNIQUE KEY uk_douban_books_url (url)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='豆瓣读书·新书速递'
"""

# 以详情页链接 url 作为唯一键：已存在的图书记录则更新，避免重复入库
UPSERT_SQL = """
INSERT INTO douban_books
    (title, author, publisher, pub_date, rating, category, summary, url)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    title = VALUES(title), author = VALUES(author), publisher = VALUES(publisher),
    pub_date = VALUES(pub_date), rating = VALUES(rating), category = VALUES(category),
    summary = VALUES(summary)
"""


def get_html(url, headers=None, timeout=10, retry=3):
    """GET 请求通用函数：发送请求、修正编码、检查状态码、失败重试。"""
    for i in range(1, retry + 1):
        try:
            resp = requests.get(url, headers=headers, timeout=timeout)
            resp.raise_for_status()                 # 状态码非 200 时抛出 HTTPError
            resp.encoding = resp.apparent_encoding  # 自动识别编码，避免中文乱码
            return resp.text
        except requests.RequestException as err:
            print(f"[第 {i} 次请求失败] {err}")
            if i < retry:
                time.sleep(2)
    print("[请求失败] 已达到最大重试次数，返回空结果")
    return None


def parse_rating(text):
    """评分文本转浮点数；空字符串、“评价人数不足”等无法评分的情况返回 None。"""
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def parser(html):
    """解析豆瓣新书速递页面，返回图书信息列表（元素为字典）。"""
    books = []
    if not html:
        return books

    soup = BeautifulSoup(html, "lxml")
    uls = soup.select("ul.cover-col-4")             # 第一次查找：定位两个分区列表
    print(f"CSS 选择器 ul.cover-col-4 共匹配到 {len(uls)} 个图书分区")

    for index, ul in enumerate(uls):
        category = CATEGORIES[index] if index < len(CATEGORIES) else "其他"
        count = 0
        for li in ul.find_all("li", recursive=False):   # 第二次查找：每个 li 是一本书
            frame = li.select_one("div.detail-frame")
            if frame is None:
                continue
            link = frame.select_one("h2 a")
            if link is None:
                continue

            title = link.get_text(strip=True)
            url = link.get("href", "").strip()

            # 评分：p.rating 中的 span.font-small
            rating_span = frame.select_one("p.rating span.font-small")
            rating = parse_rating(rating_span.get_text(strip=True) if rating_span else "")

            # 作者 / 出版社 / 出版时间：p.color-gray，例如
            # “[古巴] 吉列尔莫·卡夫雷拉·因凡特 / 四川人民出版社 / 2021-7”
            # 多位作者（译者）之间也用 “ / ” 分隔，因此最后两项固定为出版社和出版时间
            meta_p = frame.select_one("p.color-gray")
            meta = meta_p.get_text(strip=True) if meta_p else ""
            parts = [p.strip() for p in meta.split("/") if p.strip()]
            if len(parts) >= 3:
                author = " / ".join(parts[:-2])
                publisher, pub_date = parts[-2], parts[-1]
            else:
                author, publisher, pub_date = meta, "", ""

            # 内容简介：虚构类有 p.detail，非虚构类页面没有简介
            detail_p = frame.select_one("p.detail")
            summary = detail_p.get_text(strip=True) if detail_p else ""

            books.append({
                "title": title,
                "author": author,
                "publisher": publisher,
                "pub_date": pub_date,
                "rating": rating,
                "category": category,
                "summary": summary,
                "url": url,
            })
            count += 1
        print(f"  {category}：解析到 {count} 本图书")

    return books


def save_to_mysql(books):
    """将图书数据写入 MySQL 数据库 spider 的 douban_books 表。"""
    create_database(DB_NAME)
    conn = get_connection(DB_NAME)
    try:
        with conn.cursor() as cursor:
            cursor.execute(CREATE_TABLE_SQL)        # 表不存在时创建
        conn.commit()

        rows = [
            (b["title"], b["author"], b["publisher"], b["pub_date"],
             b["rating"], b["category"], b["summary"], b["url"])
            for b in books
        ]
        with conn.cursor() as cursor:
            affected = cursor.executemany(UPSERT_SQL, rows)
        conn.commit()                               # 提交事务，数据真正写入
        print(f"[OK] 已向 spider.douban_books 写入 {len(rows)} 条图书数据（受影响行数：{affected}）")
    finally:
        conn.close()


def show_summary(limit=8):
    """查询数据库，打印入库统计与部分记录，用于验证存储结果。"""
    conn = get_connection(DB_NAME)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM douban_books")
            total = cursor.fetchone()[0]
            cursor.execute(
                "SELECT category, COUNT(*) FROM douban_books GROUP BY category ORDER BY category"
            )
            groups = cursor.fetchall()
            cursor.execute(
                "SELECT id, title, author, publisher, rating, category "
                "FROM douban_books ORDER BY id LIMIT %s", (limit,)
            )
            rows = cursor.fetchall()
    finally:
        conn.close()

    print(f"\n数据表 douban_books 当前共 {total} 条记录：")
    for category, count in groups:
        print(f"  {category}：{count} 条")
    print(f"\n前 {len(rows)} 条记录预览：")
    print(f"{pad('id', 4)}{pad('书名', 20)}{pad('评分', 7)}{pad('分类', 10)}出版社")
    print("-" * 68)
    for r in rows:
        rating = "-" if r[4] is None else str(r[4])
        print(f"{pad(r[0], 4)}{pad(r[1], 20)}{pad(rating, 7)}{pad(r[5], 10)}{r[3]}")


def main():
    print("=" * 60)
    print("案例1：豆瓣图书（新书速递）爬取并存入 MySQL")
    print("=" * 60)
    try:
        html = get_html(URL, headers=HEADERS)
        books = parser(html)
        if books:
            save_to_mysql(books)
            show_summary()
        else:
            print("[提示] 未解析到图书数据，请检查网络或页面结构是否变化")
    except pymysql.MySQLError as err:
        print(f"[数据库错误] {err}")


if __name__ == "__main__":
    main()
