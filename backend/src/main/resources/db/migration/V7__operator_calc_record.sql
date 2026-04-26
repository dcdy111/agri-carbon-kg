CREATE TABLE IF NOT EXISTS operator_calc_record (
  `id` BIGINT PRIMARY KEY AUTO_INCREMENT,
  `user_id` BIGINT NOT NULL,
  `operator_key` VARCHAR(128) NOT NULL,
  `operator_name` VARCHAR(128) NOT NULL,
  `category` VARCHAR(64) NULL,
  `input_params_json` LONGTEXT NULL,
  `result_value` DOUBLE NULL,
  `result_unit` VARCHAR(64) NULL,
  `result_formula` LONGTEXT NULL,
  `result_description` LONGTEXT NULL,
  `result_reasoning` LONGTEXT NULL,
  `summary` VARCHAR(512) NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY `idx_operator_calc_record_user_id` (`user_id`),
  KEY `idx_operator_calc_record_operator_name` (`operator_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
