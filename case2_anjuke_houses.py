# -*- coding: utf-8 -*-
"""
实验3 案例2：安居客二手房信息爬取并存入 MySQL（教材 5.4 节，P113）

目标网页：http://www.bspider.top/anjuke/
实现思路：requests 获取网页 HTML 源码 -> BeautifulSoup(lxml) 解析页面
          -> CSS 选择器 div.property 定位全部房源卡片
          -> 提取标题、户型、面积、朝向、楼层、建造年份、小区、地址、
             总价、单价、经纪人等信息
          -> pymysql 连接 MySQL，将数据写入 spider.anjuke_houses 表

运行方式：python case2_anjuke_houses.py
"""
import re
import time

import pymysql
import requests
from bs4 import BeautifulSoup

from db_utils import DB_NAME, create_database, get_connection, pad

URL = "http://www.bspider.top/anjuke/"
HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"),
    # 目标站点有访问验证，带上 Referer 模拟从站内页面跳转访问
    "Referer": "http://www.bspider.top/",
}

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS anjuke_houses (
    id           INT AUTO_INCREMENT PRIMARY KEY COMMENT '编号',
    title        VARCHAR(255) NOT NULL COMMENT '房源标题',
    community    VARCHAR(100) COMMENT '小区名称',
    district     VARCHAR(30)  COMMENT '所在区域',
    biz_area     VARCHAR(50)  COMMENT '商圈',
    address      VARCHAR(150) COMMENT '详细地址',
    house_type   VARCHAR(30)  COMMENT '户型（如 3室2厅1卫）',
    area         DECIMAL(8,2) COMMENT '建筑面积（㎡）',
    orientation  VARCHAR(20)  COMMENT '朝向',
    floor_info   VARCHAR(50)  COMMENT '楼层（如 低层(共27层)）',
    build_year   SMALLINT     COMMENT '建造年份',
    total_price  DECIMAL(10,2) COMMENT '总价（万元）',
    unit_price   INT          COMMENT '单价（元/㎡）',
    broker       VARCHAR(50)  COMMENT '经纪人',
    broker_score DECIMAL(2,1) DEFAULT NULL COMMENT '经纪人评分',
    agency       VARCHAR(100) COMMENT '中介公司',
    url          VARCHAR(255) NOT NULL COMMENT '房源详情页链接',
    created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '入库时间',
    UNIQUE KEY uk_anjuke_houses_url (url)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='安居客二手房信息'
"""

# 以房源详情页链接 url 作为唯一键：已存在的房源则更新，避免重复入库
UPSERT_SQL = """
INSERT INTO anjuke_houses
    (title, community, district, biz_area, address, house_type, area, orientation,
     floor_info, build_year, total_price, unit_price, broker, broker_score, agency, url)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
ON DUPLICATE KEY UPDATE
    title = VALUES(title), community = VALUES(community), district = VALUES(district),
    biz_area = VALUES(biz_area), address = VALUES(address), house_type = VALUES(house_type),
    area = VALUES(area), orientation = VALUES(orientation), floor_info = VALUES(floor_info),
    build_year = VALUES(build_year), total_price = VALUES(total_price),
    unit_price = VALUES(unit_price), broker = VALUES(broker),
    broker_score = VALUES(broker_score), agency = VALUES(agency)
"""


def get_html(url, headers=None, timeout=10, retry=3):
    """GET 请求通用函数：发送请求、修正编码、检查状态码、失败重试。"""
    for i in range(1, retry + 1):
        try:
            resp = requests.get(url, headers=headers, timeout=timeout)
            resp.raise_for_status()
            resp.encoding = resp.apparent_encoding
            return resp.text
        except requests.RequestException as err:
            print(f"[第 {i} 次请求失败] {err}")
            if i < retry:
                time.sleep(2)
    print("[请求失败] 已达到最大重试次数，返回空结果")
    return None


def to_float(text):
    """从文本中提取第一个数字并转为浮点数，提取失败返回 None。"""
    match = re.search(r"\d+(?:\.\d+)?", text or "")
    return float(match.group()) if match else None


def parser(html):
    """解析安居客二手房列表页，返回房源信息列表（元素为字典）。"""
    houses = []
    if not html:
        return houses

    soup = BeautifulSoup(html, "lxml")
    items = soup.select("div.property")             # 每个 div.property 是一张房源卡片
    print(f"CSS 选择器 div.property 共匹配到 {len(items)} 个房源卡片")

    for item in items:
        # 标题与详情页链接（去掉链接中的追踪参数，保留规范的详情页地址）
        h3 = item.select_one("h3.property-content-title-name")
        link = item.select_one("a.property-ex")
        if h3 is None or link is None:
            continue
        title = (h3.get("title") or h3.get_text(strip=True)).strip()
        url = link.get("href", "").split("?")[0].strip()

        # 房屋基本信息：5 个 p.property-content-info-text
        # 依次为：户型、面积、朝向、楼层、建造年份
        info = [" ".join(p.get_text(" ", strip=True).split())
                for p in item.select("p.property-content-info-text")]
        if len(info) < 5:
            continue
        house_type = "".join(info[0].split())        # “3 室 2 厅 1 卫” -> “3室2厅1卫”
        area = to_float(info[1].replace("㎡", ""))
        orientation = info[2]
        floor_info = info[3]
        year = to_float(info[4])
        build_year = int(year) if year else None

        # 小区、区域、商圈、详细地址
        comm_name = item.select_one("p.property-content-info-comm-name")
        community = comm_name.get_text(strip=True) if comm_name else ""
        addr_spans = [s.get_text(strip=True)
                      for s in item.select("p.property-content-info-comm-address span")]
        district = addr_spans[0] if len(addr_spans) > 0 else ""
        biz_area = addr_spans[1] if len(addr_spans) > 1 else ""
        address = "".join(addr_spans[2:]) if len(addr_spans) > 2 else ""

        # 价格：总价（万）与单价（元/㎡）
        total_num = item.select_one(".property-price-total-num")
        avg_p = item.select_one(".property-price-average")
        total_price = to_float(total_num.get_text(strip=True)) if total_num else None
        unit_price = to_float(avg_p.get_text(strip=True)) if avg_p else None
        unit_price = int(unit_price) if unit_price else None

        # 经纪人信息：姓名、评分、所属中介公司
        extra = [x.get_text(strip=True) for x in item.select(".property-extra-text")]
        broker = extra[0] if len(extra) > 0 else ""
        broker_score = to_float(extra[1]) if len(extra) > 1 else None
        agency = extra[2] if len(extra) > 2 else ""

        houses.append({
            "title": title,
            "community": community,
            "district": district,
            "biz_area": biz_area,
            "address": address,
            "house_type": house_type,
            "area": area,
            "orientation": orientation,
            "floor_info": floor_info,
            "build_year": build_year,
            "total_price": total_price,
            "unit_price": unit_price,
            "broker": broker,
            "broker_score": broker_score,
            "agency": agency,
            "url": url,
        })

    return houses


def save_to_mysql(houses):
    """将房源数据写入 MySQL 数据库 spider 的 anjuke_houses 表。"""
    create_database(DB_NAME)
    conn = get_connection(DB_NAME)
    try:
        with conn.cursor() as cursor:
            cursor.execute(CREATE_TABLE_SQL)
        conn.commit()

        rows = [
            (h["title"], h["community"], h["district"], h["biz_area"], h["address"],
             h["house_type"], h["area"], h["orientation"], h["floor_info"],
             h["build_year"], h["total_price"], h["unit_price"], h["broker"],
             h["broker_score"], h["agency"], h["url"])
            for h in houses
        ]
        with conn.cursor() as cursor:
            affected = cursor.executemany(UPSERT_SQL, rows)
        conn.commit()
        print(f"[OK] 已向 spider.anjuke_houses 写入 {len(rows)} 条房源数据（受影响行数：{affected}）")
    finally:
        conn.close()


def show_summary(limit=8):
    """查询数据库，打印入库统计与部分记录，用于验证存储结果。"""
    conn = get_connection(DB_NAME)
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT COUNT(*) FROM anjuke_houses")
            total = cursor.fetchone()[0]
            cursor.execute(
                "SELECT ROUND(AVG(total_price), 2), ROUND(AVG(area), 2), "
                "ROUND(AVG(unit_price)) FROM anjuke_houses"
            )
            avg_price, avg_area, avg_unit = cursor.fetchone()
            cursor.execute(
                "SELECT district, COUNT(*) AS c FROM anjuke_houses "
                "GROUP BY district ORDER BY c DESC LIMIT 5"
            )
            districts = cursor.fetchall()
            cursor.execute(
                "SELECT id, title, community, house_type, area, total_price, unit_price "
                "FROM anjuke_houses ORDER BY id LIMIT %s", (limit,)
            )
            rows = cursor.fetchall()
    finally:
        conn.close()

    print(f"\n数据表 anjuke_houses 当前共 {total} 条记录：")
    print(f"  平均总价：{avg_price} 万元，平均面积：{avg_area} ㎡，平均单价：{avg_unit} 元/㎡")
    print("  房源数量前 5 的区域：" + "，".join(f"{d} {c} 套" for d, c in districts))
    print(f"\n前 {len(rows)} 条记录预览：")
    print(f"{pad('id', 4)}{pad('小区', 24)}{pad('户型', 12)}"
          f"{pad('面积(㎡)', 10, 'right')}  {pad('总价(万)', 10, 'right')}  "
          f"{pad('单价(元/㎡)', 12, 'right')}")
    print("-" * 80)
    for r in rows:
        print(f"{pad(r[0], 4)}{pad(r[2], 24)}{pad(r[3], 12)}"
              f"{pad(r[4], 10, 'right')}  {pad(r[5], 10, 'right')}  "
              f"{pad(r[6], 12, 'right')}")


def main():
    print("=" * 60)
    print("案例2：安居客二手房信息爬取并存入 MySQL")
    print("=" * 60)
    try:
        html = get_html(URL, headers=HEADERS)
        houses = parser(html)
        if houses:
            save_to_mysql(houses)
            show_summary()
        else:
            print("[提示] 未解析到房源数据，请检查网络或页面结构是否变化")
    except pymysql.MySQLError as err:
        print(f"[数据库错误] {err}")


if __name__ == "__main__":
    main()
