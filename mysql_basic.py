# -*- coding: utf-8 -*-
"""
实验3 基础任务（教材 7.2 节）：创建数据库 spider 和表 info，
使用 pymysql 连接数据库后向表中新增数据，并查询验证。

运行方式：python mysql_basic.py
"""
import pymysql

from db_utils import DB_NAME, create_database, get_connection, pad

CREATE_INFO_SQL = """
CREATE TABLE IF NOT EXISTS info (
    id    INT AUTO_INCREMENT PRIMARY KEY COMMENT '编号',
    name  VARCHAR(50) NOT NULL COMMENT '姓名',
    age   INT COMMENT '年龄',
    major VARCHAR(50) COMMENT '专业'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生信息表'
"""

INSERT_ONE_SQL = "INSERT INTO info (name, age, major) VALUES (%s, %s, %s)"


def create_table(conn):
    """在 spider 数据库中创建表 info（先删除旧表，保证脚本可重复运行）。"""
    with conn.cursor() as cursor:
        cursor.execute("DROP TABLE IF EXISTS info")
        cursor.execute(CREATE_INFO_SQL)
    conn.commit()
    print("[OK] 数据表 info 创建成功")


def insert_data(conn):
    """新增数据：演示单条 execute() 与批量 executemany() 两种写法。"""
    with conn.cursor() as cursor:
        # 方式一：execute() 插入单条数据（占位符 %s，防止 SQL 注入）
        affected = cursor.execute(INSERT_ONE_SQL, ("张三", 20, "软件工程"))
        print(f"[OK] execute() 插入单条数据，受影响行数：{affected}")

        # 方式二：executemany() 批量插入多条数据
        students = [
            ("李四", 21, "计算机科学与技术"),
            ("王五", 19, "数据科学与大数据技术"),
            ("赵六", 22, "软件工程"),
        ]
        affected = cursor.executemany(INSERT_ONE_SQL, students)
        print(f"[OK] executemany() 批量插入 {len(students)} 条数据，受影响行数：{affected}")

    # 插入、更新、删除操作必须提交事务，否则数据不会真正写入数据库
    conn.commit()


def query_data(conn):
    """查询 info 表并打印结果。"""
    with conn.cursor() as cursor:
        cursor.execute("SELECT id, name, age, major FROM info ORDER BY id")
        rows = cursor.fetchall()

    print(f"\n表 info 中共有 {len(rows)} 条记录：")
    print(f"{pad('id', 4)}{pad('姓名', 10)}{pad('年龄', 8)}专业")
    print("-" * 48)
    for row in rows:
        print(f"{pad(row[0], 4)}{pad(row[1], 10)}{pad(row[2], 8)}{row[3]}")


def main():
    try:
        # 第 1 步：创建数据库 spider
        create_database(DB_NAME)
        # 第 2 步：连接 spider 数据库
        conn = get_connection(DB_NAME)
        try:
            create_table(conn)
            insert_data(conn)
            query_data(conn)
        finally:
            conn.close()
    except pymysql.MySQLError as err:
        print(f"[数据库错误] {err}")


if __name__ == "__main__":
    main()
