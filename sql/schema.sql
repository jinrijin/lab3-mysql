-- 实验3 MySQL 数据存储：建库建表脚本
-- 用法：mysql -u root -p < sql/schema.sql
-- 说明：三个 Python 脚本运行时也会自动执行对应的 CREATE TABLE IF NOT EXISTS，
--       因此直接运行脚本即可，本文件用于手动建表或查看表结构。

CREATE DATABASE IF NOT EXISTS `spider`
    DEFAULT CHARACTER SET utf8mb4
    COLLATE utf8mb4_general_ci;

USE `spider`;

-- 教材 7.2 节：基础表 info
CREATE TABLE IF NOT EXISTS `info` (
    `id`    INT AUTO_INCREMENT PRIMARY KEY COMMENT '编号',
    `name`  VARCHAR(50) NOT NULL COMMENT '姓名',
    `age`   INT COMMENT '年龄',
    `major` VARCHAR(50) COMMENT '专业'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='学生信息表';

-- 案例1：豆瓣读书·新书速递
CREATE TABLE IF NOT EXISTS `douban_books` (
    `id`         INT AUTO_INCREMENT PRIMARY KEY COMMENT '编号',
    `title`      VARCHAR(200) NOT NULL COMMENT '书名',
    `author`     VARCHAR(300) COMMENT '作者',
    `publisher`  VARCHAR(150) COMMENT '出版社',
    `pub_date`   VARCHAR(50)  COMMENT '出版时间',
    `rating`     DECIMAL(3,1) DEFAULT NULL COMMENT '评分（暂无评分时为 NULL）',
    `category`   VARCHAR(20)  COMMENT '分类：虚构类 / 非虚构类',
    `summary`    TEXT         COMMENT '内容简介',
    `url`        VARCHAR(255) NOT NULL COMMENT '图书详情页链接',
    `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '入库时间',
    UNIQUE KEY `uk_douban_books_url` (`url`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='豆瓣读书·新书速递';

-- 案例2：安居客二手房
CREATE TABLE IF NOT EXISTS `anjuke_houses` (
    `id`           INT AUTO_INCREMENT PRIMARY KEY COMMENT '编号',
    `title`        VARCHAR(255) NOT NULL COMMENT '房源标题',
    `community`    VARCHAR(100) COMMENT '小区名称',
    `district`     VARCHAR(30)  COMMENT '所在区域',
    `biz_area`     VARCHAR(50)  COMMENT '商圈',
    `address`      VARCHAR(150) COMMENT '详细地址',
    `house_type`   VARCHAR(30)  COMMENT '户型（如 3室2厅1卫）',
    `area`         DECIMAL(8,2) COMMENT '建筑面积（㎡）',
    `orientation`  VARCHAR(20)  COMMENT '朝向',
    `floor_info`   VARCHAR(50)  COMMENT '楼层（如 低层(共27层)）',
    `build_year`   SMALLINT     COMMENT '建造年份',
    `total_price`  DECIMAL(10,2) COMMENT '总价（万元）',
    `unit_price`   INT          COMMENT '单价（元/㎡）',
    `broker`       VARCHAR(50)  COMMENT '经纪人',
    `broker_score` DECIMAL(2,1) DEFAULT NULL COMMENT '经纪人评分',
    `agency`       VARCHAR(100) COMMENT '中介公司',
    `url`          VARCHAR(255) NOT NULL COMMENT '房源详情页链接',
    `created_at`   TIMESTAMP DEFAULT CURRENT_TIMESTAMP COMMENT '入库时间',
    UNIQUE KEY `uk_anjuke_houses_url` (`url`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='安居客二手房信息';
