-- 农业目录（用户端 xtree + 管理端扁平维护）
CREATE TABLE IF NOT EXISTS catalogue_node (
  id BIGINT PRIMARY KEY,
  pid BIGINT NOT NULL DEFAULT 0,
  title VARCHAR(255) NOT NULL,
  url VARCHAR(512) NULL,
  content_html LONGTEXT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  KEY idx_catalogue_pid (pid)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 碳效知识词条（树形）
CREATE TABLE IF NOT EXISTS carbon_knowledge_node (
  id BIGINT PRIMARY KEY,
  parent_id BIGINT NOT NULL DEFAULT 0,
  title VARCHAR(255) NOT NULL,
  content_html LONGTEXT NULL,
  simple_explain VARCHAR(1024) NULL,
  story_json LONGTEXT NULL,
  sort_order INT NOT NULL DEFAULT 0,
  KEY idx_ck_parent (parent_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
