-- =============================================================================
-- 虚构测试数据（手动执行，勿当作 Flyway 迁移）
-- 数据库：与 application.yml 一致，默认 carbon_v2
-- 用法：mysql -u root -p carbon_v2 < scripts/fictional_test_data.sql
-- 说明：
--   - 不修改 Flyway 历史；可与 V1~V5 迁移共存
--   - 若 V3 已执行，crop/kg 里已有示例行；本脚本会追加更多行便于联调
--   - 账号 fictional01 / fictional02 密码与演示账号相同：admin123（BCrypt 同 V2__seed）
-- =============================================================================

SET NAMES utf8mb4;

-- ---------------------------------------------------------------------------
-- 1) 额外登录账号（密码均为 admin123，与 admin/user 相同哈希）
-- ---------------------------------------------------------------------------
INSERT INTO app_user (account, password_hash, realname, role, tier, status, phone, address)
SELECT 'fictional01',
       '$2b$12$OmeHnNwudn7Yg1T4YgmIEevqKTUeFstRUEiHuatm255r8FtjOokX.',
       '虚构农户甲', 'USER', 'FREE', 'ACTIVE', '13800001001', '河南省郑州市虚构县'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM app_user WHERE account = 'fictional01');

INSERT INTO app_user (account, password_hash, realname, role, tier, status, phone, address)
SELECT 'fictional02',
       '$2b$12$OmeHnNwudn7Yg1T4YgmIEevqKTUeFstRUEiHuatm255r8FtjOokX.',
       '虚构农技员乙', 'USER', 'FREE', 'ACTIVE', '13800001002', '四川省成都市虚构区'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM app_user WHERE account = 'fictional02');

-- ---------------------------------------------------------------------------
-- 2) 农田测算记录 crop_record（分页 / 模糊查询 / 更新对比）
--    emission 等为虚构数值，仅用于界面与接口联调
-- ---------------------------------------------------------------------------
INSERT INTO crop_record (crop_name, month, fertilizer, pesticide, area, irrigate, film, wm, gs,
                         coefficient, absorption, output,
                         emission_intensity, absorption_intensity, carbon_sink)
VALUES
('水稻', '5月份', 120, 8, 200, 120, 15, 0, 50, 0.450, 0.414, 8000, 1850.5, 7360.0, 5509.5),
('油菜', '4月份', 45, 5, 60, 20, 3, 0, 12, 0.250, 0.450, 2200, 420.3, 3960.0, 3539.7),
('花生', '6月份', 30, 4, 45, 10, 2, 0, 8, 0.430, 0.450, 1800, 310.8, 1883.7, 1572.9),
('薯类', '7月份', 20, 2, 55, 8, 1, 0, 5, 0.700, 0.423, 3000, 280.0, 1812.9, 1532.9),
('蔬菜', '8月份', 80, 12, 30, 25, 8, 0, 20, 0.600, 0.450, 25000, 650.0, 18750.0, 18100.0);

-- ---------------------------------------------------------------------------
-- 3) kg_fact（crops/carbon/knowledge 关键字检索）
-- ---------------------------------------------------------------------------
INSERT INTO kg_fact (domain, cname, rship, pname, property) VALUES
('crops', '高粱', '属于', '禾本科', '虚构数据：耐旱杂粮，可用于轮作演示'),
('crops', '谷子', '属于', '禾本科', '虚构数据：小米原粮，北方旱作'),
('carbon', '保护性耕作', '减少', '土壤扰动', '虚构：少免耕有利于土壤固碳'),
('carbon', '秸秆还田', '增加', '土壤有机质', '虚构：还田量与腐解速率影响碳汇'),
('knowledge', '测土配方', '优化', '施肥', '虚构：按土壤养分推荐 NPK 用量'),
('knowledge', '旱地', '种植', '小麦', '虚构：华北平原典型种植场景');

-- ---------------------------------------------------------------------------
-- 4) kg_edge（关系浏览、最短路径：水稻→…→华东 共 4 跳）
-- ---------------------------------------------------------------------------
INSERT INTO kg_edge (entity1, relation, entity2) VALUES
('南方', '毗邻', '华东'),
('华东', '包含', '长江中下游'),
('长江中下游', '主产', '水稻'),
('水稻', '轮作', '油菜'),
('油菜', '接茬', '水稻'),
('玉米', '间作', '大豆'),
('大豆', '固氮', '土壤'),
('土壤', '贮存', '有机碳'),
('虚构农场A', '种植', '小麦'),
('虚构农场A', '种植', '玉米');

-- ---------------------------------------------------------------------------
-- 5) qa_template（问答页模板列表）
-- ---------------------------------------------------------------------------
INSERT INTO qa_template (example) VALUES
('高粱在知识库里有什么描述？'),
('保护性耕作对碳有什么影响？'),
('测土配方施肥是什么？'),
('虚构农场A 种了什么作物？');

-- ---------------------------------------------------------------------------
-- 6) portal_visual_payload（可选：若表为空时后端会自动 seed；此处提供一条最小 JSON 便于你核对“读库”路径）
--    仅当不存在 carbon_map 键时插入，避免覆盖已有大屏数据
-- ---------------------------------------------------------------------------
INSERT INTO portal_visual_payload (payload_key, payload_json)
SELECT 'carbon_map',
       '{"regions":["重庆","四川","贵州","云南","西藏"],"summary":{"totalEmission2019WanTon":12345.67,"intensityKgPerHa":20000},"charts":{"ecosystemEmission":[1,2,3,4,5],"note":"虚构测试载荷"},"_fictional":true}'
FROM DUAL
WHERE NOT EXISTS (SELECT 1 FROM portal_visual_payload WHERE payload_key = 'carbon_map');

-- ---------------------------------------------------------------------------
-- 7) catalogue_node / carbon_knowledge_node
--    若启动过应用且 PortalSeedRunner 已导入，表中已有树；以下为「高 ID」追加节点，避免与种子 ID 冲突
--    若你的库是全新且尚未启动应用，可先启动一次让 Runner 导入，再执行本脚本；或删掉本节
-- ---------------------------------------------------------------------------
INSERT INTO catalogue_node (id, pid, title, url, content_html, sort_order)
SELECT 90001, 0, '虚构根分类-测试', NULL, NULL, 99
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM catalogue_node WHERE id = 90001);

INSERT INTO catalogue_node (id, pid, title, url, content_html, sort_order)
SELECT 90002, 90001, '虚构子项-小麦简介', NULL, '<p>这是<strong>虚构</strong>的目录正文，用于检查 xtree 展示。</p>', 1
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM catalogue_node WHERE id = 90002);

INSERT INTO carbon_knowledge_node (id, parent_id, title, content_html, simple_explain, story_json, sort_order)
SELECT 91001, 0, '虚构碳效大类', NULL, NULL, NULL, 99
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM carbon_knowledge_node WHERE id = 91001);

INSERT INTO carbon_knowledge_node (id, parent_id, title, content_html, simple_explain, story_json, sort_order)
SELECT 91002, 91001, '虚构词条-碳足迹', '<p>虚构：产品全生命周期温室气体排放总和。</p>', '一句话：从原料到废弃的碳账单。', NULL, 1
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM carbon_knowledge_node WHERE id = 91002);

-- 完成
SELECT 'fictional_test_data applied' AS status;
