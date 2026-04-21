/*
 * =================================================================
 * 手动创建 `logs` 表 (修复 1146 (42S02) 错误)
 * =================================================================
 */

-- 步骤 1：确保您在正确的数据库中
USE monitoring_db;

-- 步骤 2：【【【关键】】】
-- 创建 `logs` 表（如果它尚不存在）
-- 这将为您的 PdM (预测性维护) 数据提供存储位置
CREATE TABLE IF NOT EXISTS logs (
    id INT PRIMARY KEY AUTO_INCREMENT,
    timestamp DOUBLE NOT NULL,
    device_id VARCHAR(100),
    prediction VARCHAR(255),
    fault_code VARCHAR(50),
    score DOUBLE,
    is_alarm TINYINT,

    -- 使用原生 JSON 类型存储复杂数据
    features JSON,
    suggestions JSON,
    triggered_by JSON,
    ack_info JSON
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 步骤 3：为该表添加索引（提高查询速度）
-- (使用 IGNORE 来避免 "索引已存在" 的错误)
CREATE INDEX IGNORE idx_timestamp ON logs (timestamp);
CREATE INDEX IGNORE idx_fault_code ON logs (fault_code);
CREATE INDEX IGNORE idx_is_alarm ON logs (is_alarm);

SELECT '成功：`logs` 表已创建或已确认存在。' AS Status;