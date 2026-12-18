# -*- coding: utf-8 -*-
"""
实验3 环境自检：查看 Python / PyMySQL 版本，并测试能否连接 MySQL。

运行方式：python check_env.py
"""
import platform
from importlib.metadata import version

from db_utils import get_connection, MYSQL_CONFIG


def main():
    print("Python version:", platform.python_version())
    print("PyMySQL version:", version("pymysql"))
    conn = None
    try:
        conn = get_connection()
        print("MySQL connected, server version:", conn.get_server_info())
        print("MySQL user:", MYSQL_CONFIG["user"], "| host:", MYSQL_CONFIG["host"], "| port:", MYSQL_CONFIG["port"])
    finally:
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    main()
