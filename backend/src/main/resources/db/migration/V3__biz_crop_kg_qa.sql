-- 业务表：农田碳计算记录、知识图谱三元组、关系边、问答模板

CREATE TABLE IF NOT EXISTS crop_record (
  crop_id BIGINT PRIMARY KEY AUTO_INCREMENT,
  crop_name VARCHAR(64) NULL,
  month VARCHAR(32) NULL,
  fertilizer DOUBLE NULL,
  pesticide DOUBLE NULL,
  area DOUBLE NULL,
  irrigate DOUBLE NULL,
  film DOUBLE NULL,
  wm DOUBLE NULL,
  gs DOUBLE NULL,
  coefficient DOUBLE NULL,
  absorption DOUBLE NULL,
  output DOUBLE NULL,
  emission_intensity DOUBLE NULL,
  absorption_intensity DOUBLE NULL,
  carbon_sink DOUBLE NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS kg_fact (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  domain VARCHAR(32) NOT NULL,
  cname VARCHAR(128) NOT NULL,
  rship VARCHAR(128) NULL,
  pname VARCHAR(128) NULL,
  property VARCHAR(512) NULL,
  KEY idx_domain (domain),
  KEY idx_cname (cname(64))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS kg_edge (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  entity1 VARCHAR(128) NOT NULL,
  relation VARCHAR(128) NOT NULL,
  entity2 VARCHAR(128) NOT NULL,
  KEY idx_e1 (entity1(64)),
  KEY idx_e2 (entity2(64))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS qa_template (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  example VARCHAR(256) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 示例农田数据（与前端计算演示一致）
INSERT INTO crop_record (crop_name, month, fertilizer, pesticide, area, irrigate, film, wm, gs, coefficient, absorption, output,
  emission_intensity, absorption_intensity, carbon_sink)
VALUES
('小麦', '3月份', 10, 2, 100, 5, 1, 0, 0, 0.400, 0.485, 500, 120.5, 600.2, 479.7),
('玉米', '4月份', 8, 1, 80, 4, 0, 0, 0, 0.400, 0.485, 400, 95.0, 480.0, 385.0);

-- kg_fact：三类领域共用结构 cname/rship/pname/property
INSERT INTO kg_fact (domain, cname, rship, pname, property) VALUES
('crops', '水稻', '属于', '禾本科', '一年生水田作物，主要分布于南方'),
('crops', '小麦', '属于', '禾本科', '旱作粮食作物，冬小麦与春小麦为主'),
('crops', '玉米', '属于', '禾本科', 'C4 作物，生物量大'),
('crops', '大豆', '属于', '豆科', '固氮作物，可与禾本科轮作'),
('carbon', '稻田', '吸收', 'CO2', '稻田生态系统是重要的碳汇单元'),
('carbon', '水稻', '关联', '甲烷排放', '淹水条件下需关注 CH4 排放'),
('carbon', '小麦', '关联', '土壤碳', '旱作农田土壤有机碳变化'),
('knowledge', '水稻', '需水', '灌溉', '分蘖期与灌浆期需保证水分'),
('knowledge', '玉米', '养分', '氮肥', '大喇叭口期追肥关键');

INSERT INTO kg_edge (entity1, relation, entity2) VALUES
('水稻', '属于', '谷物'),
('小麦', '属于', '谷物'),
('玉米', '属于', '谷物'),
('大豆', '属于', '豆类'),
('谷物', '轮作', '豆类'),
('水稻', '种植于', '稻田'),
('小麦', '种植于', '旱地'),
('玉米', '种植于', '旱地'),
('大豆', '种植于', '旱地'),
('稻田', '位于', '南方'),
('旱地', '位于', '北方');

INSERT INTO qa_template (example) VALUES
('什么是水稻？'),
('小麦有什么特点？'),
('玉米属于什么类别？'),
('大豆是什么？'),
('稻田碳汇如何理解？');
