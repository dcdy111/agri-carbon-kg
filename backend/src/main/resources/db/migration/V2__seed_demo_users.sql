-- 演示账号（密码均为 admin123，BCrypt）
-- admin：管理员（前端 role 映射为 0）
-- user：普通用户（前端 role 映射为 1）

INSERT INTO app_user (account, password_hash, realname, role, tier, status)
SELECT s.account, s.password_hash, s.realname, s.role, s.tier, s.status
FROM (
  SELECT 'admin' AS account,
         '$2b$12$OmeHnNwudn7Yg1T4YgmIEevqKTUeFstRUEiHuatm255r8FtjOokX.' AS password_hash,
         '演示管理员' AS realname,
         'ADMIN' AS role,
         'FREE' AS tier,
         'ACTIVE' AS status
) s
WHERE NOT EXISTS (SELECT 1 FROM app_user WHERE account = 'admin');

INSERT INTO app_user (account, password_hash, realname, role, tier, status)
SELECT s.account, s.password_hash, s.realname, s.role, s.tier, s.status
FROM (
  SELECT 'user' AS account,
         '$2b$12$OmeHnNwudn7Yg1T4YgmIEevqKTUeFstRUEiHuatm255r8FtjOokX.' AS password_hash,
         '演示用户' AS realname,
         'USER' AS role,
         'FREE' AS tier,
         'ACTIVE' AS status
) s
WHERE NOT EXISTS (SELECT 1 FROM app_user WHERE account = 'user');
