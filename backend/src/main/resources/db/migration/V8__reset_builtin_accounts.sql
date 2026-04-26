-- 重置内置账号：
-- 1. 管理员：admin / ZhCarbon@2026
-- 2. 测试用户：tester / AgriTest@2026
-- 说明：
-- - 尽量复用历史账号行，避免影响既有 user_id 关联数据
-- - 历史默认 user 账号改造成 tester；若 tester 已存在，则将旧 user 账号封存

UPDATE app_user
SET password_hash = '$2b$12$DijK6D0S3wBfMQBoGpAGxOyBmU11VyUs6vmDM75n/bAcOIUX27JMe',
    realname = '平台管理员',
    role = 'ADMIN',
    tier = 'FREE',
    status = 'ACTIVE'
WHERE account = 'admin';

INSERT INTO app_user (account, password_hash, realname, role, tier, status)
SELECT 'admin',
       '$2b$12$DijK6D0S3wBfMQBoGpAGxOyBmU11VyUs6vmDM75n/bAcOIUX27JMe',
       '平台管理员',
       'ADMIN',
       'FREE',
       'ACTIVE'
WHERE NOT EXISTS (SELECT 1 FROM app_user WHERE account = 'admin');

UPDATE app_user
SET account = 'tester',
    password_hash = '$2b$12$gSIbapbMH1HIoHvbBIbbjOwDJDpHnFuBdwZsLRSLs1GkBeVkQ/Ovi',
    realname = '测试用户',
    role = 'USER',
    tier = 'FREE',
    status = 'ACTIVE'
WHERE account = 'user'
  AND NOT EXISTS (SELECT 1 FROM (SELECT account FROM app_user WHERE account = 'tester') t);

UPDATE app_user
SET password_hash = '$2b$12$gSIbapbMH1HIoHvbBIbbjOwDJDpHnFuBdwZsLRSLs1GkBeVkQ/Ovi',
    realname = '测试用户',
    role = 'USER',
    tier = 'FREE',
    status = 'ACTIVE'
WHERE account = 'tester';

INSERT INTO app_user (account, password_hash, realname, role, tier, status)
SELECT 'tester',
       '$2b$12$gSIbapbMH1HIoHvbBIbbjOwDJDpHnFuBdwZsLRSLs1GkBeVkQ/Ovi',
       '测试用户',
       'USER',
       'FREE',
       'ACTIVE'
WHERE NOT EXISTS (SELECT 1 FROM app_user WHERE account = 'tester');

UPDATE app_user
SET account = 'legacy_user_20260427',
    status = 'DISABLED'
WHERE account = 'user';
