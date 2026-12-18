# -*- coding: utf-8 -*-
"""
实验3 辅助脚本：查看 spider 数据库中的表与数据，验证入库结果。

运行方式：python show_tables.py
"""
import pymysql

from db_utils import DB_NAME, get_connection


def show_tables():
    try:
        conn = get_connection(DB_NAME)
    except pymysql.MySQLError as err:
        print(f"[数据库错误] {err}")
        return
    try:
        with conn.cursor() as cursor:
            # 1. 查看数据库中所有数据表
            cursor.execute("SHOW TABLES")
            tables = [row[0] for row in cursor.fetchall()]
            print(f"数据库 `{DB_NAME}` 中的表：{tables}\n")

            # 2. 每张表的结构与记录数
            for table in tables:
                cursor.execute(f"SHOW COLUMNS FROM `{table}`")
                columns = cursor.fetchall()
                cursor.execute(f"SELECT COUNT(*) FROM `{table}`")
                count = cursor.fetchone()[0]
                print(f"表 `{table}`：{count} 条记录，{len(columns)} 个字段")
                for col in columns:
                    print(f"    {col[0]:<14}{col[1]}")
                print()
    finally:
        conn.close()


if __name__ == "__main__":
    show_tables()
