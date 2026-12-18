# -*- coding: utf-8 -*-
"""数据库连接配置。

默认连接本机 MySQL（root / 123456），可通过环境变量覆盖：
    MYSQL_HOST、MYSQL_PORT、MYSQL_USER、MYSQL_PASSWORD
"""
import os

# MySQL 连接参数
MYSQL_CONFIG = {
    "host": os.getenv("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.getenv("MYSQL_PORT", "3306")),
    "user": os.getenv("MYSQL_USER", "root"),
    "password": os.getenv("MYSQL_PASSWORD", "123456"),
    "charset": "utf8mb4",
}

# 实验要求的数据库名
DB_NAME = "spider"
