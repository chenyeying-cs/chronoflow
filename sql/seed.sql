-- =============================================================
-- 智能日程管理系统 · 测试数据脚本
-- 演示账号：demo / 123456
-- 任务时间全部相对「本周一」生成，任何一天导入都能看到当周数据
-- =============================================================

USE schedule_db;

-- 演示用户，密码 123456
INSERT INTO users (username, password_hash, nickname)
VALUES ('demo',
        'pbkdf2_sha256$260000$c75e33ae8d1c46b00d503d9fbd64a853$67868383e2e16f9d72475702740ed07c90b9a272141fa888b31d1e8c06943f9f',
        '演示用户')
ON DUPLICATE KEY UPDATE nickname = VALUES(nickname);

SET @uid  = (SELECT id FROM users WHERE username = 'demo');
SET @mon  = DATE_SUB(CURDATE(), INTERVAL WEEKDAY(CURDATE()) DAY);

-- 内置分类
INSERT INTO categories (user_id, name, color, is_default, sort_order)
VALUES (@uid, '工作', '#00CCFF', 1, 1),
       (@uid, '学习', '#F79BCF', 1, 2),
       (@uid, '考试', '#9B6BD6', 1, 3),
       (@uid, '个人', '#67C23A', 1, 4),
       (@uid, '其他', '#ECCE38', 1, 5)
ON DUPLICATE KEY UPDATE color = VALUES(color), sort_order = VALUES(sort_order);

SET @work = (SELECT id FROM categories WHERE user_id = @uid AND name = '工作');
SET @life = (SELECT id FROM categories WHERE user_id = @uid AND name = '个人');
SET @study = (SELECT id FROM categories WHERE user_id = @uid AND name = '学习');
SET @other = (SELECT id FROM categories WHERE user_id = @uid AND name = '其他');

-- 清空演示用户的历史任务，保证脚本可重复执行
DELETE FROM tasks WHERE user_id = @uid;

INSERT INTO tasks
(user_id, category_id, title, description, location, start_time, end_time, priority, status, remark)
VALUES
(@uid, @work,  '项目周会',
 '同步各小组进度，确认本周交付物', '会议室 A301', TIMESTAMP(DATE_ADD(@mon, INTERVAL 0 DAY), '09:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 0 DAY), '10:30:00'), '高', '已完成', '会议室 A301'),

(@uid, @work,  '撰写需求分析文档',
 '完成功能清单、ER 图与接口列表初稿', '教学楼 B203', TIMESTAMP(DATE_ADD(@mon, INTERVAL 0 DAY), '14:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 0 DAY), '16:00:00'), '中', '进行中', '参考实践周作业要求'),

(@uid, @work,  '数据库设计评审',
 '评审三张核心表的字段、约束与索引', '会议室 A301', TIMESTAMP(DATE_ADD(@mon, INTERVAL 1 DAY), '10:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 1 DAY), '12:00:00'), '高', '待办', '需带 ER 图'),

(@uid, @study, '雅思听力精听',
 '精听一套真题，整理生词本', '图书馆 3F', TIMESTAMP(DATE_ADD(@mon, INTERVAL 1 DAY), '19:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 1 DAY), '20:30:00'), '中', '待办', NULL),

(@uid, @work,  '后端接口联调',
 '任务 CRUD 与分类接口前后端联调', '实验室 401', TIMESTAMP(DATE_ADD(@mon, INTERVAL 2 DAY), '09:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 2 DAY), '11:00:00'), '高', '待办', 'Swagger 自测'),

(@uid, @life,  '健身私教课',
 '下肢力量训练 + 拉伸', '体育馆健身房', TIMESTAMP(DATE_ADD(@mon, INTERVAL 2 DAY), '15:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 2 DAY), '16:00:00'), '低', '待办', NULL),

(@uid, @study, '高等数学复习',
 '多元函数微分学章节练习', '图书馆 2F', TIMESTAMP(DATE_ADD(@mon, INTERVAL 3 DAY), '08:30:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 3 DAY), '10:00:00'), '中', '待办', NULL),

(@uid, @life,  '给家里打电话',
 '顺便确认寒假回家的车票', '宿舍阳台', TIMESTAMP(DATE_ADD(@mon, INTERVAL 3 DAY), '20:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 3 DAY), '21:00:00'), '低', '已完成', NULL),

(@uid, @work,  '提交实践周阶段成果',
 '上传源码包、数据库脚本与设计文档', '线上提交', TIMESTAMP(DATE_ADD(@mon, INTERVAL 4 DAY), '10:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 4 DAY), '11:30:00'), '高', '待办', '截止当晚 24 点'),

(@uid, @life,  '同学聚餐',
 '校门口火锅，提前订位', '校门口火锅店', TIMESTAMP(DATE_ADD(@mon, INTERVAL 4 DAY), '18:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 4 DAY), '21:00:00'), '低', '待办', NULL),

(@uid, @study, '完成智能体模块开发',
 '封装数据库查询工具，接通大模型，完成多轮对话', '实验室 401', TIMESTAMP(DATE_ADD(@mon, INTERVAL 5 DAY), '09:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 5 DAY), '17:00:00'), '高', '待办', '当天专注开发，不安排其他事'),

(@uid, @other, '一周复盘与下周排期',
 '整理本周完成度，规划下周重点', '宿舍', TIMESTAMP(DATE_ADD(@mon, INTERVAL 6 DAY), '10:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 6 DAY), '11:00:00'), '中', '待办', NULL),

(@uid, @study, '与导师沟通选题',
 '讨论毕业设计方向，准备三个备选题目', '办公楼 512', TIMESTAMP(DATE_ADD(@mon, INTERVAL 7 DAY), '09:30:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 7 DAY), '10:30:00'), '中', '待办', '下周一的会议'),

(@uid, @work,  '月度数据整理',
 '汇总本月任务完成率，输出报表', '实验室 401', TIMESTAMP(DATE_ADD(@mon, INTERVAL 9 DAY), '14:00:00'), TIMESTAMP(DATE_ADD(@mon, INTERVAL 9 DAY), '16:00:00'), '低', '待办', NULL);

SELECT u.username, COUNT(t.id) AS task_count
FROM users u
         LEFT JOIN tasks t ON t.user_id = u.id
WHERE u.username = 'demo'
GROUP BY u.username;
