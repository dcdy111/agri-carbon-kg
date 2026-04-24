-- 门户大屏等 JSON 载荷：首次读取时由后端按默认值写入，之后一律从库中读取
CREATE TABLE IF NOT EXISTS `portal_visual_payload` (
  `payload_key` VARCHAR(64) NOT NULL PRIMARY KEY,
  `payload_json` LONGTEXT NOT NULL,
  `updated_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
