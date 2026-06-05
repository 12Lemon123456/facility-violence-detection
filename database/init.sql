-- MySQL 初始化脚本（可选）。默认运行期使用 SQLite；导入本文件前请先创建库。
CREATE DATABASE IF NOT EXISTS smart_prison DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE smart_prison;

CREATE TABLE IF NOT EXISTS `user` (
  id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(128) NOT NULL UNIQUE,
  password_hash VARCHAR(128) NOT NULL,
  role VARCHAR(32) NOT NULL DEFAULT 'guard',
  created_at VARCHAR(64)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS alert (
  id INT AUTO_INCREMENT PRIMARY KEY,
  video_path TEXT,
  alert_time VARCHAR(64) NOT NULL,
  frame_idx INT,
  prob DOUBLE,
  snapshot_path TEXT,
  prisoner_id INT,
  created_at VARCHAR(64),
  user_id INT
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS prisoner (
  id INT AUTO_INCREMENT PRIMARY KEY,
  prisoner_code VARCHAR(128) UNIQUE,
  name VARCHAR(256) NOT NULL,
  gender VARCHAR(32),
  unit VARCHAR(256),
  risk_level INT,
  remarks TEXT,
  created_at VARCHAR(64)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS video_prisoner_map (
  id INT AUTO_INCREMENT PRIMARY KEY,
  video_key VARCHAR(512) NOT NULL UNIQUE,
  prisoner_id INT,
  created_at VARCHAR(64)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS config (
  `key` VARCHAR(128) PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at VARCHAR(64)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS audit_log (
  id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT,
  username VARCHAR(128),
  role VARCHAR(32),
  action VARCHAR(128) NOT NULL,
  detail TEXT,
  created_at VARCHAR(64)
) ENGINE=InnoDB;
