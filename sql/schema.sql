-- =============================================================
-- 智能日程管理系统 · 数据库结构脚本
-- 环境：MySQL 8.0+
-- 执行：mysql -u root -p < schema.sql
-- 说明：脚本可重复执行，会先删除同名表再重建
-- =============================================================

CREATE DATABASE IF NOT EXISTS schedule_db
    DEFAULT CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE schedule_db;

SET FOREIGN_KEY_CHECKS = 0;
DROP TABLE IF EXISTS tasks;
DROP TABLE IF EXISTS categories;
DROP TABLE IF EXISTS users;
SET FOREIGN_KEY_CHECKS = 1;

-- -------------------------------------------------------------
-- 用户表
-- -------------------------------------------------------------
CREATE TABLE users (
    id            INT          NOT NULL AUTO_INCREMENT COMMENT '用户ID',
    username      VARCHAR(50)  NOT NULL                COMMENT '登录名，全局唯一',
    password_hash VARCHAR(255) NOT NULL                COMMENT 'PBKDF2-SHA256 哈希串',
    nickname      VARCHAR(50)  DEFAULT NULL            COMMENT '显示昵称',
    created_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '注册时间',
    updated_at    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_users_username (username)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '系统用户';

-- -------------------------------------------------------------
-- 任务分类表：与用户一对多，删除用户级联删除分类
-- -------------------------------------------------------------
CREATE TABLE categories (
    id         INT         NOT NULL AUTO_INCREMENT COMMENT '分类ID',
    user_id    INT         NOT NULL                COMMENT '所属用户',
    name       VARCHAR(30) NOT NULL                COMMENT '分类名称',
    color      CHAR(7)     NOT NULL DEFAULT '#409EFF' COMMENT '十六进制颜色值',
    is_default TINYINT     NOT NULL DEFAULT 0      COMMENT '1=注册时自动创建',
    sort_order INT         NOT NULL DEFAULT 0      COMMENT '展示排序',
    created_at DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    UNIQUE KEY uk_category_user_name (user_id, name),
    KEY idx_category_user (user_id),
    CONSTRAINT fk_category_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '任务分类';

-- -------------------------------------------------------------
-- 任务表
-- 删除分类时把任务的 category_id 置空，任务本身保留
-- -------------------------------------------------------------
CREATE TABLE tasks (
    id          INT          NOT NULL AUTO_INCREMENT COMMENT '任务ID',
    user_id     INT          NOT NULL                COMMENT '所属用户',
    category_id INT          DEFAULT NULL            COMMENT '所属分类，可为空',
    title       VARCHAR(200) NOT NULL                COMMENT '任务标题',
    description TEXT         DEFAULT NULL            COMMENT '详细描述',
    location    VARCHAR(200) DEFAULT NULL            COMMENT '地点',
    start_time  DATETIME     NOT NULL                COMMENT '开始时间',
    end_time    DATETIME     NOT NULL                COMMENT '结束时间',
    priority    ENUM ('高', '中', '低')       NOT NULL DEFAULT '中'   COMMENT '优先级',
    status      ENUM ('待办', '进行中', '已完成') NOT NULL DEFAULT '待办' COMMENT '完成状态',
    remark      VARCHAR(500) DEFAULT NULL            COMMENT '备注',
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    PRIMARY KEY (id),
    KEY idx_task_user_start (user_id, start_time),
    KEY idx_task_user_status (user_id, status),
    KEY idx_task_user_priority (user_id, priority),
    KEY idx_task_category (category_id),
    CONSTRAINT fk_task_user FOREIGN KEY (user_id)
        REFERENCES users (id) ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_task_category FOREIGN KEY (category_id)
        REFERENCES categories (id) ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT chk_task_time CHECK (end_time >= start_time)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4 COMMENT = '日程任务';

-- ============================================================
-- 智能体对话历史表（Day4 新增）
-- 保存多轮对话上下文，按用户隔离
-- ============================================================
CREATE TABLE IF NOT EXISTS chat_messages (
  id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT COMMENT '消息ID',
  user_id INT NOT NULL COMMENT '所属用户',
  role VARCHAR(16) NOT NULL COMMENT '角色：user / assistant',
  content TEXT NOT NULL COMMENT '消息内容',
  tasks_json TEXT DEFAULT NULL COMMENT '本轮命中的任务列表(JSON)',
  tool_calls_json TEXT DEFAULT NULL COMMENT '本轮调用的工具名(JSON)',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  PRIMARY KEY (id),
  KEY idx_chat_user_time (user_id, created_at),
  CONSTRAINT fk_chat_user FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='智能体对话历史';
