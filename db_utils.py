# -*- coding: utf-8 -*-
"""数据库通用工具：创建数据库、获取 pymysql 连接。

pymysql 连接 MySQL 的基本步骤：
    1. 创建 Connection 连接对象（host、port、user、password、database、charset）
    2. 通过连接对象获取 Cursor 游标对象
    3. 使用游标执行 SQL：execute() / executemany()
    4. 提交事务 commit()，最后关闭游标与连接 close()
"""
import unicodedata

import pymysql

from config import DB_NAME, MYSQL_CONFIG


def text_width(text):
    """计算字符串在终端中的显示宽度：中文等全角字符占 2 格，其余占 1 格。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
               for ch in str(text))


def pad(text, width, align="left"):
    """按显示宽度补齐空格，使中英文混排的终端表格能够对齐。"""
    text = str(text)
    spaces = " " * max(0, width - text_width(text))
    return spaces + text if align == "right" else text + spaces


def get_connection(database=None, autocommit=False):
    """获取 MySQL 连接。database 为 None 时表示不指定默认数据库。"""
    cfg = dict(MYSQL_CONFIG)
    if database:
        cfg["database"] = database
    return pymysql.connect(**cfg, autocommit=autocommit)


def create_database(db_name=DB_NAME):
    """创建数据库（若不存在），字符集使用 utf8mb4 以支持中文和 emoji。"""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
            )
        conn.commit()
        print(f"[OK] 数据库 `{db_name}` 已就绪")
    finally:
        conn.close()
