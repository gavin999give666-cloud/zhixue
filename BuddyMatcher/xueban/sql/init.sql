-- 创建数据库
CREATE DATABASE IF NOT EXISTS buddy_matcher CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE buddy_matcher;

-- 用户表
CREATE TABLE IF NOT EXISTS user (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nickname VARCHAR(20) NOT NULL,
    phone VARCHAR(11) UNIQUE NOT NULL,
    password VARCHAR(128) NOT NULL,
    email VARCHAR(254),
    student_id VARCHAR(20),
    real_name VARCHAR(50),
    major VARCHAR(50),
    college VARCHAR(50),
    is_verified BOOLEAN DEFAULT FALSE,
    study_time_type ENUM('early', 'night', 'flexible'),
    study_pace ENUM('high', 'stable', 'flexible'),
    current_goal ENUM('exam', 'postgraduate', 'certificate', 'interest', 'other'),
    daily_study_duration ENUM('1', '2', '3', '4', '5'),
    mbti VARCHAR(4),
    future_plan ENUM('postgraduate', 'job', 'abroad', 'startup', 'undecided'),
    avatar VARCHAR(255),
    status VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 任务表
CREATE TABLE IF NOT EXISTS task (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    name VARCHAR(100) NOT NULL,
    is_completed BOOLEAN DEFAULT FALSE,
    repeat_type ENUM('daily', 'once') DEFAULT 'once',
    repeat_interval INT DEFAULT 1,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE
);

-- 学习伙伴表
CREATE TABLE IF NOT EXISTS study_partner (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    partner_id INT NOT NULL,
    match_rate INT DEFAULT 0,
    status ENUM('pending', 'accepted', 'rejected') DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    FOREIGN KEY (partner_id) REFERENCES user(id) ON DELETE CASCADE,
    UNIQUE KEY unique_partnership (user_id, partner_id)
);

-- 学习统计表
CREATE TABLE IF NOT EXISTS study_stat (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    week_study_hours INT DEFAULT 0,
    completed_tasks INT DEFAULT 0,
    consecutive_checkins INT DEFAULT 0,
    partner_interactions INT DEFAULT 0,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES user(id) ON DELETE CASCADE,
    UNIQUE KEY unique_user_stat (user_id)
);

-- 话题表
CREATE TABLE IF NOT EXISTS topic (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(100) NOT NULL,
    participant_count INT DEFAULT 0,
    topic_rank INT DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- 插入示例数据（按热门程度递减排列参与人数）
INSERT INTO topic (title, participant_count, topic_rank) VALUES
('如何高效备考研究生？', 1256, 1),
('英语学习经验分享', 892, 2),
('编程入门学习路线', 654, 3),
('数学建模竞赛准备', 423, 4),
('期末复习方法总结', 287, 5);
