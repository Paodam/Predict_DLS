
USE monitoring_db;
DROP TABLE IF EXISTS scrap_detail;
DROP TABLE IF EXISTS process_report;
DROP TABLE IF EXISTS work_order_operation;
DROP TABLE IF EXISTS work_order;
DROP TABLE IF EXISTS person_master;
DROP TABLE IF EXISTS team_master;
DROP TABLE IF EXISTS shift_master;
DROP TABLE IF EXISTS item_master;

CREATE TABLE item_master (
    item_id VARCHAR(255) PRIMARY KEY,
    item_code VARCHAR(255) UNIQUE NOT NULL,
    item_name VARCHAR(255) NOT NULL,
    spec VARCHAR(255),
    uom VARCHAR(50),
    category VARCHAR(100),
    brand VARCHAR(100),
    make_flag TINYINT(1),
    purchase_flag TINYINT(1),
    default_supplier VARCHAR(100),
    status VARCHAR(50),
    barcode VARCHAR(255) UNIQUE,
    net_weight DECIMAL(10, 2),
    length_mm DECIMAL(10, 2),
    width_mm DECIMAL(10, 2),
    height_mm DECIMAL(10, 2),
    created_at DATE NOT NULL,
    updated_at DATETIME NOT NULL,
    remark TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO item_master (item_id, item_code, item_name, spec, uom, category, brand, make_flag, purchase_flag, default_supplier, status, barcode, net_weight, length_mm, width_mm, height_mm, created_at, updated_at, remark) VALUES
('ITM0001', 'A-PUMP-100', 'A型水泵总成', 'DN100 1.5kW', 'PCS', '成品', 'DELUSHAN', 1, 0, NULL, 'Active', '690000000001', 12.40, 260, 180, 180, '2025-01-05', '2025-10-28 09:12:00', '—'),
('ITM0002', 'B-VALVE-32', 'B型阀门', 'DN32 PN16', 'PCS', '成品', 'DELUSHAN', 1, 0, NULL, 'Active', '690000000002', 3.10, 110, 60, 60, '2025-02-10', '2025-10-30 14:21:33', '—'),
('ITM0003', 'M-ROTOR-01', '电机转子', '1.5kW', 'PCS', '半成品', 'DLS-MOTO', 1, 0, NULL, 'Release', '690000000003', 4.60, 140, 70, 70, '2025-03-01', '2025-10-20 08:01:22', '—'),
('ITM0004', 'O-BOLT-M10', '外购螺栓 M10', 'SUS304', 'PCS', '采购件', 'FASTCO', 0, 1, 'SUP001', 'Active', '690000000004', 0.02, 60, 10, 10, '2025-03-12', '2025-11-01 16:45:00', '批量采购'),
('ITM0005', 'O-SEAL-25', '密封圈 φ25', 'NBR70', 'PCS', '采购件', 'SEALTEK', 0, 1, 'SUP002', 'Active', '690000000005', 0.01, 25, 25, 3, '2025-04-02', '2025-10-29 10:10:10', '常备库存'),
('ITM0006', 'C-HOUS-01', '泵壳体', '铸铁 HT250', 'PCS', '半成品', 'DELUSHAN', 1, 0, NULL, 'Active', '690000000006', 6.80, 200, 150, 120, '2025-05-08', '2025-10-15 12:00:00', '—'),
('ITM0007', 'O-GREASE-1K', '润滑脂 1kg', 'NLGI-2', 'KG', '辅料', 'LUBECO', 0, 1, 'SUP003', 'Active', '690000000007', 1.00, NULL, NULL, NULL, '2025-06-01', '2025-10-26 11:11:11', '—'),
('ITM0008', 'A-PUMP-200', 'A型水泵总成', 'DN200 3.0kW', 'PCS', '成品', 'DELUSHAN', 1, 0, NULL, 'Draft', '690000000008', 18.90, 360, 220, 220, '2025-07-02', '2025-10-18 09:00:00', '新品立项'),
('ITM0009', 'O-VALVE-50', '外购阀门 DN50', 'PN16', 'PCS', '采购件', 'FLOWMAX', 0, 1, 'SUP004', 'Active', '690000000009', 5.20, 150, 80, 80, '2025-07-15', '2025-10-31 15:00:00', '—'),
('ITM0010', 'PACK-BOX-L', '运输箱 大号', '600×400×400', 'SET', '备件', 'PACKPRO', 0, 1, 'SUP005', 'Active', '690000000010', 1.20, 600, 400, 400, '2025-08-10', '2025-10-27 10:20:00', '包材');


CREATE TABLE shift_master (
    shift_code VARCHAR(10) PRIMARY KEY,
    shift_name VARCHAR(100) NOT NULL,
    start_time TIME,
    end_time TIME,
    break_min INT,
    paid_hours DECIMAL(5, 2),
    is_night TINYINT(1),
    workdays VARCHAR(100),
    status VARCHAR(50)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO shift_master (shift_code, shift_name, start_time, end_time, break_min, paid_hours, is_night, workdays, status) VALUES
('S', '行政班', '09:00', '18:00', 60, 8.0, 0, 'Mon–Fri', 'Active'),
('D', '白班', '08:00', '16:30', 60, 7.5, 0, 'Mon–Sun', 'Active'),
('E', '中班', '16:00', '00:30', 45, 7.75, 0, 'Mon–Sun', 'Active'),
('N', '夜班', '00:00', '08:30', 45, 7.75, 1, 'Mon–Sun', 'Active');


CREATE TABLE team_master (
    team_code VARCHAR(100) PRIMARY KEY,
    team_name VARCHAR(255) NOT NULL,
    leader_id VARCHAR(255),
    work_center VARCHAR(100),
    staffing_plan INT,
    shift_pref VARCHAR(10),
    status VARCHAR(50),
    remark TEXT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO team_master (team_code, team_name, leader_id, work_center, staffing_plan, shift_pref, status, remark) VALUES
('TEAM-MACH', '机加班组', 'P0003', 'WC-MACH-01', 12, 'D', 'Active', 'CNC/车削'),
('TEAM-ASSY', '装配班组', 'P0024', 'WC-ASSY-01', 14, 'D', 'Active', '装配/紧固');


CREATE TABLE person_master (
    person_id VARCHAR(255) PRIMARY KEY,
    person_code VARCHAR(255) UNIQUE NOT NULL,
    person_name VARCHAR(255) NOT NULL,
    role VARCHAR(100),
    team_code VARCHAR(100),
    default_work_center VARCHAR(100),
    skill_tags TEXT,
    skill_grade VARCHAR(10),
    shift_code VARCHAR(10),
    certs TEXT,
    cert_valid_to DATE,
    overtime_eligible TINYINT(1),
    status VARCHAR(50),
    hire_date DATE NOT NULL,
    updated_at DATETIME NOT NULL,
    remark TEXT,
    
    CONSTRAINT fk_person_shift FOREIGN KEY (shift_code) REFERENCES shift_master(shift_code),
    CONSTRAINT fk_person_team FOREIGN KEY (team_code) REFERENCES team_master(team_code)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO person_master (person_id, person_code, person_name, role, team_code, default_work_center, skill_tags, skill_grade, shift_code, certs, cert_valid_to, overtime_eligible, status, hire_date, updated_at, remark) VALUES
('P0001', 'EMP-PLT01-0001', '张强', 'Operator', 'TEAM-MACH', 'WC-MACH-01', '车削;CNC;量具', 'A', 'D', '-', NULL, 1, 'Active', '2022-03-01', '2025-10-31 09:00:00', '—'),
('P0002', 'EMP-PLT01-0002', '李敏', 'Operator', 'TEAM-ASSY', 'WC-ASSY-01', '装配;紧固;读图', 'A', 'D', '-', NULL, 1, 'Active', '2021-11-15', '2025-10-31 09:00:00', '—'),
('P0003', 'EMP-PLT01-0003', '王博', 'Supervisor', 'TEAM-MACH', 'WC-MACH-02', 'CNC;治具;调机', 'A', 'D', '-', NULL, 1, 'Active', '2019-07-10', '2025-10-31 09:00:00', '机加组长'),
('P0004', 'EMP-PLT01-0004', '赵蕾', 'QC', NULL, 'WC-QC-01', 'IPQC;尺寸;硬度', 'A', 'D', 'NDT II', '2026-06-30', 1, 'Active', '2020-01-05', '2025-10-31 09:00:00', '-'),
('P0005', 'EMP-PLT01-0005', '高宁', 'Technician', NULL, 'WC-ELEC-01', '接线;调试;PLC', 'B', 'E', 'Electrician', '2027-03-31', 1, 'Active', '2023-04-01', '2025-10-31 09:00:00', '—'),
('P0006', 'EMP-PLT01-0006', '周扬', 'Operator', NULL, 'WC-WELD-01', '焊接;气保;WPS', 'A', 'E', 'Welder', '2026-12-31', 1, 'Active', '2020-09-20', '2025-10-31 09:00:00', '-'),
('P0007', 'EMP-PLT01-0007', '孙凯', 'Operator', NULL, 'WC-PAINT-01', '涂装;表面;膜厚', 'B', 'E', '-', NULL, 1, 'Active', '2024-02-18', '2025-10-31 09:00:00', '-'),
('P0008', 'EMP-PLT01-0008', '钱浩', 'Operator', 'TEAM-MACH', 'WC-MACH-03', '磨削;公差;粗糙度', 'B', 'D', '-', NULL, 0, 'Active', '2022-08-08', '2025-10-31 09:00:00', '仅平时'),
('P0009', 'EMP-PLT01-0009', '吴倩', 'Operator', 'TEAM-ASSY', 'WC-ASSY-02', '扭矩;紧固;装配', 'B', 'D', '-', NULL, 1, 'Active', '2023-05-06', '2025-10-31 09:00:00', '-'),
('P0010', 'EMP-PLT01-0010', '郑一', 'Technician', NULL, 'WC-ELEC-02', '上电;测试;示波', 'A', 'E', 'Electrician', '2027-01-31', 1, 'Active', '2018-12-12', '2025-10-31 09:00:00', '调试骨干'),
('P0011', 'EMP-PLT01-0011', '沈科', 'Operator', NULL, 'WC-TEST-01', '水压;绝缘;测试', 'A', 'D', '-', NULL, 1, 'Active', '2021-03-19', '2025-10-31 09:00:00', '-'),
('P0013', 'EMP-PLT01-0013', '胡静', 'QC', NULL, 'WC-QC-01', 'FQC;外观;水压', 'A', 'D', '-', NULL, 1, 'Active', '2022-10-10', '2025-10-31 09:00:00', '-'),
('P0020', 'EMP-PLT01-0020', '杨浩', 'Operator', 'TEAM-MACH', 'WC-MACH-02', 'CNC;探头;编程', 'A', 'D', '-', NULL, 1, 'Active', '2017-09-01', '2025-10-31 09:00:00', '关键'),
('P0021', 'EMP-PLT01-0021', '于可', 'Operator', 'TEAM-ASSY', 'WC-ASSY-01', '装配;定位;量具', 'B', 'D', '-', NULL, 0, 'Active', '2024-03-01', '2025-10-31 09:00:00', '新人'),
('P0024', 'EMP-PLT01-0024', '宋可', 'Supervisor', 'TEAM-ASSY', 'WC-ASSY-01', '装配;扭矩;质检', 'A', 'D', '-', NULL, 1, 'Active', '2018-06-06', '2025-10-31 09:00:00', '装配班组');



CREATE TABLE work_order (
    wo_id VARCHAR(255) PRIMARY KEY,
    mps_id VARCHAR(255),
    parent_wo_id VARCHAR(255),
    item_id VARCHAR(255) NOT NULL,
    item_code VARCHAR(255) NOT NULL,
    plant VARCHAR(100),
    order_type VARCHAR(50),
    order_qty DECIMAL(10, 2) NOT NULL,
    uom VARCHAR(50),
    priority VARCHAR(50),
    plan_start_date DATE NOT NULL,
    plan_finish_date DATE NOT NULL,
    routing_rev VARCHAR(255),
    bom_rev VARCHAR(255),
    work_center_primary VARCHAR(100),
    equipment_reserved VARCHAR(100),
    shift_plan VARCHAR(10),
    status VARCHAR(50),
    actual_start_date DATE,
    actual_finish_date DATE,
    remark TEXT,
    
    CONSTRAINT fk_wo_item FOREIGN KEY (item_id) REFERENCES item_master(item_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO work_order (wo_id, mps_id, parent_wo_id, item_id, item_code, plant, order_type, order_qty, uom, priority, plan_start_date, plan_finish_date, routing_rev, bom_rev, work_center_primary, equipment_reserved, shift_plan, status, actual_start_date, actual_finish_date, remark) VALUES
('WO-2025W45-001', 'MPS-2025W45-01', NULL, 'ITM0001', 'A-PUMP-100', 'PLT01', 'MTS', 20, 'PCS', 'High', '2025-11-04', '2025-11-08', 'RT-A/2025-10', 'BOM-A/2025-09', 'WC-ASSY-01', 'EQP0011', 'D', 'Released', '2025-11-05', NULL, '成品总成'),
('WO-2025W45-002', 'MPS-2025W45-02', NULL, 'ITM0002', 'B-VALVE-32', 'PLT01', 'MTS', 10, 'PCS', 'Normal', '2025-11-04', '2025-11-07', 'RT-V/2025-10', 'BOM-V/2025-09', 'WC-ASSY-01', NULL, 'D', 'InProcess', '2025-11-05', NULL, '—'),
('WO-2025W45-003', 'MPS-2025W45-03', NULL, 'ITM0008', 'A-PUMP-200', 'PLT01', 'MTS', 10, 'PCS', 'High', '2025-11-04', '2025-11-09', 'RT-A/2025-10', 'BOM-A/2025-09', 'WC-ASSY-02', NULL, 'D', 'Released', NULL, NULL, '新品'),
('WO-2025W46-004', 'MPS-2025W46-01', NULL, 'ITM0001', 'A-PUMP-100', 'PLT01', 'MTS', 30, 'PCS', 'High', '2025-11-11', '2025-11-16', 'RT-A/2025-10', 'BOM-A/2025-09', 'WC-ASSY-01', 'EQP0011', 'D', 'Planned', NULL, NULL, '—'),
('WO-2025W46-005', 'MPS-2025W46-02', NULL, 'ITM0002', 'B-VALVE-32', 'PLT01', 'MTS', 25, 'PCS', 'Normal', '2025-11-11', '2025-11-15', 'RT-V/2025-10', 'BOM-V/2025-09', 'WC-ASSY-01', NULL, 'D', 'Planned', NULL, NULL, '—'),
('WO-2025W47-006', 'MPS-2025W47-01', NULL, 'ITM0001', 'A-PUMP-100', 'PLT01', 'MTS', 40, 'PCS', 'High', '2025-11-18', '2025-11-23', 'RT-A/2025-10', 'BOM-A/2025-09', 'WC-ASSY-01', NULL, 'D', 'Planned', NULL, NULL, '—'),
('WO-2025W45-007', NULL, 'WO-2025W45-001', 'ITM0006', 'C-HOUS-01', 'PLT01', 'MTS', 20, 'PCS', 'High', '2025-11-04', '2025-11-06', 'RT-MACH/25-10', 'BOM-MACH/25-09', 'WC-MACH-01', 'EQP0001', 'D', 'Released', '2025-11-04', NULL, '壳体子工单'),
('WO-2025W45-008', NULL, 'WO-2025W45-001', 'ITM0003', 'M-ROTOR-01', 'PLT01', 'MTS', 20, 'PCS', 'High', '2025-11-04', '2025-11-06', 'RT-ROT/25-10', 'BOM-ROT/25-09', 'WC-MACH-02', 'EQP0002', 'D', 'Released', '2025-11-04', NULL, '转子子工单'),
('WO-2025W45-009', NULL, 'WO-2025W45-003', 'ITM0006', 'C-HOUS-01', 'PLT01', 'MTS', 10, 'PCS', 'High', '2025-11-04', '2025-11-06', 'RT-MACH/25-10', 'BOM-MACH/25-09', 'WC-MACH-01', 'EQP0001', 'D', 'Released', '2025-11-04', NULL, '壳体子工单'),
('WO-2025W45-010', NULL, 'WO-2025W45-003', 'ITM0003', 'M-ROTOR-01', 'PLT01', 'MTS', 10, 'PCS', 'High', '2025-11-04', '2025-11-06', 'RT-ROT/25-10', 'BOM-ROT/25-09', 'WC-MACH-02', 'EQP0002', 'D', 'Released', '2025-11-04', NULL, '转子子工单');


CREATE TABLE work_order_operation (
    op_id VARCHAR(255) PRIMARY KEY,
    wo_id VARCHAR(255) NOT NULL,
    op_seq INT NOT NULL,
    op_code VARCHAR(100) NOT NULL,
    work_center VARCHAR(100) NOT NULL,
    equipment_id VARCHAR(100),
    plan_start_ts DATETIME NOT NULL,
    plan_end_ts DATETIME NOT NULL,
    std_cycle_min DECIMAL(10, 2),
    plan_hours DECIMAL(10, 2),
    queue_min INT,
    move_min INT,
    status VARCHAR(50),
    next_op_seq INT,
    remark TEXT,

    CONSTRAINT fk_op_wo FOREIGN KEY (wo_id) REFERENCES work_order(wo_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO work_order_operation (op_id, wo_id, op_seq, op_code, work_center, equipment_id, plan_start_ts, plan_end_ts, std_cycle_min, plan_hours, queue_min, move_min, status, next_op_seq, remark) VALUES
('WOOP-0001', 'WO-2025W45-001', 10, 'MACH', 'WC-MACH-01', 'EQP0001', '2025-11-04 08:00:00', '2025-11-04 16:30:00', 20, 7.5, 30, 15, 'Done', 20, '壳体配合加工'),
('WOOP-0002', 'WO-2025W45-001', 20, 'ASSY', 'WC-ASSY-01', 'EQP0011', '2025-11-05 08:00:00', '2025-11-05 16:30:00', 25, 7.5, 30, 15, 'InProcess', 30, '总成装配'),
('WOOP-0003', 'WO-2025W45-001', 30, 'TEST', 'WC-TEST-01', 'EQP0009', '2025-11-06 08:00:00', '2025-11-06 16:30:00', 15, 7.5, 20, 15, 'Planned', NULL, '水压测试'),
('WOOP-0004', 'WO-2025W45-002', 10, 'ASSY', 'WC-ASSY-01', NULL, '2025-11-05 08:00:00', '2025-11-05 16:30:00', 18, 7.5, 30, 15, 'InProcess', 20, '阀体装配'),
('WOOP-0005', 'WO-2025W45-002', 20, 'TEST', 'WC-TEST-01', 'EQP0009', '2025-11-06 08:00:00', '2025-11-06 16:30:00', 12, 7.5, 30, 15, 'Planned', NULL, '气密/水压'),
('WOOP-0007', 'WO-2025W45-003', 20, 'ASSY', 'WC-ASSY-02', NULL, '2025-11-05 08:00:00', '2025-11-05 16:30:00', 28, 7.5, 30, 15, 'Released', 30, '新品装配'),
('WOOP-0008', 'WO-2025W45-003', 30, 'PAINT', 'WC-PAINT-01', 'EQP0020', '2025-11-06 08:00:00', '2025-11-06 16:30:00', 10, 7.5, 20, 20, 'Planned', 40, '工艺烘干'),
('WOOP-0009', 'WO-2025W45-003', 40, 'TEST', 'WC-TEST-01', 'EQP0017', '2025-11-07 08:00:00', '2025-11-07 16:30:00', 15, 7.5, 20, 15, 'Planned', NULL, '水压/气密'),
('WOOP-0010', 'WO-2025W45-007', 10, 'MACH', 'WC-MACH-01', 'EQP0001', '2025-11-04 08:00:00', '2025-11-04 16:30:00', 18, 7.5, 20, 15, 'Done', NULL, '子件壳体'),
('WOOP-0011', 'WO-2025W45-008', 10, 'MACH', 'WC-MACH-02', 'EQP0002', '2025-11-04 08:00:00', '2025-11-04 16:30:00', 16, 7.5, 20, 15, 'Done', NULL, '子件转子'),
('WOOP-0012', 'WO-2025W45-009', 10, 'MACH', 'WC-MACH-01', 'EQP0001', '2025-11-04 08:00:00', '2025-11-04 12:00:00', 20, 4.0, 10, 10, 'Done', NULL, '子件壳体（10台）'),
('WOOP-0013', 'WO-2025W45-010', 10, 'MACH', 'WC-MACH-02', 'EQP0002', '2025-11-04 08:00:00', '2025-11-04 12:00:00', 18, 4.0, 10, 10, 'Done', NULL, '子件转子（10台）'),
('WOOP-0014', 'WO-2025W46-004', 10, 'ASSY', 'WC-ASSY-01', 'EQP0011', '2025-11-12 08:00:00', '2025-11-12 16:30:00', 25, 7.5, 30, 15, 'Planned', 20, '下周排程'),
('WOOP-0015', 'WO-2025W46-005', 10, 'ASSY', 'WC-ASSY-01', NULL, '2025-11-12 08:00:00', '2025-11-12 16:30:00', 18, 7.5, 30, 15, 'Planned', 20, '下周排程');


CREATE TABLE process_report (
    pr_id VARCHAR(255) PRIMARY KEY,
    wo_id VARCHAR(255) NOT NULL,
    op_id VARCHAR(255) NOT NULL,
    op_seq INT,
    op_code VARCHAR(100) NOT NULL,
    item_id VARCHAR(255) NOT NULL,
    item_code VARCHAR(255) NOT NULL,
    work_center VARCHAR(100) NOT NULL,
    equipment_id VARCHAR(100),
    shift_code VARCHAR(10) NOT NULL,
    operator_id VARCHAR(255) NOT NULL,
    inspector_id VARCHAR(255),
    start_ts DATETIME NOT NULL,
    end_ts DATETIME NOT NULL,
    good_qty DECIMAL(10, 2) DEFAULT 0,
    scrap_qty DECIMAL(10, 2) DEFAULT 0,
    rework_qty DECIMAL(10, 2) DEFAULT 0,
    defect_codes TEXT,
    lot_no VARCHAR(255),
    labor_hours DECIMAL(10, 2),
    status VARCHAR(50),
    remark TEXT,
    
    CONSTRAINT fk_pr_wo FOREIGN KEY (wo_id) REFERENCES work_order(wo_id),
    CONSTRAINT fk_pr_op FOREIGN KEY (op_id) REFERENCES work_order_operation(op_id),
    CONSTRAINT fk_pr_person FOREIGN KEY (operator_id) REFERENCES person_master(person_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO process_report (pr_id, wo_id, op_id, op_seq, op_code, item_id, item_code, work_center, equipment_id, shift_code, operator_id, inspector_id, start_ts, end_ts, good_qty, scrap_qty, rework_qty, defect_codes, lot_no, labor_hours, status, remark) VALUES
('PR-2025-11-04-001', 'WO-2025W45-001', 'WOOP-0001', 10, 'MACH', 'ITM0001', 'A-PUMP-100', 'WC-MACH-01', 'EQP0001', 'D', 'P0001', NULL, '2025-11-04 08:10:00', '2025-11-04 12:00:00', 10, 0, 0, NULL, 'LOT-2025W45-A100-01', 3.8, 'Completed', '壳体配合'),
('PR-2025-11-04-002', 'WO-2025W45-001', 'WOOP-0001', 10, 'MACH', 'ITM0001', 'A-PUMP-100', 'WC-MACH-01', 'EQP0001', 'D', 'P0001', NULL, '2025-11-04 13:00:00', '2025-11-04 16:10:00', 10, 0, 0, NULL, 'LOT-2025W45-A100-02', 3.2, 'Completed', '—'),
('PR-2025-11-05-001', 'WO-2025W45-001', 'WOOP-0002', 20, 'ASSY', 'ITM0001', 'A-PUMP-100', 'WC-ASSY-01', 'EQP0011', 'D', 'P0002', 'P0004', '2025-11-05 08:05:00', '2025-11-05 12:00:00', 12, 1, 0, 'D05', 'LOT-2025W45-A100-03', 3.8, 'Completed', '密封圈装配'),
('PR-2025-11-05-002', 'WO-2025W45-001', 'WOOP-0002', 20, 'ASSY', 'ITM0001', 'A-PUMP-100', 'WC-ASSY-01', 'EQP0011', 'D', 'P0002', 'P0004', '2025-11-05 13:00:00', '2025-11-05 16:20:00', 8, 0, 0, NULL, 'LOT-2025W45-A100-04', 3.3, 'Completed', '—'),
('PR-2025-11-06-001', 'WO-2025W45-001', 'WOOP-0003', 30, 'TEST', 'ITM0001', 'A-PUMP-100', 'WC-TEST-01', 'EQP0009', 'D', 'P0011', 'P0013', '2025-11-06 08:10:00', '2025-11-06 12:00:00', 18, 0, 0, NULL, 'LOT-2025W45-A100-05', 3.7, 'Completed', '水压合格'),
('PR-2025-11-06-002', 'WO-2025W45-001', 'WOOP-0003', 30, 'TEST', 'ITM0001', 'A-PUMP-100', 'WC-TEST-01', 'EQP0009', 'D', 'P0011', 'P0013', '2025-11-06 13:00:00', '2025-11-06 15:30:00', 2, 0, 0, NULL, 'LOT-2025W45-A100-06', 2.5, 'Completed', '—'),
('PR-2025-11-05-003', 'WO-2025W45-002', 'WOOP-0004', 10, 'ASSY', 'ITM0002', 'B-VALVE-32', 'WC-ASSY-01', NULL, 'D', 'P0009', 'P0013', '2025-11-05 08:10:00', '2025-11-05 12:00:00', 6, 1, 1, 'D02', 'LOT-2025W45-V32-01', 3.7, 'Completed', '1件返修尺寸复测'),
('PR-2025-11-05-004', 'WO-2025W45-002', 'WOOP-0004', 10, 'ASSY', 'ITM0002', 'B-VALVE-32', 'WC-ASSY-01', NULL, 'D', 'P0009', 'P0013', '2025-11-05 13:00:00', '2025-11-05 16:10:00', 4, 0, 0, NULL, 'LOT-2025W45-V32-02', 3.2, 'Completed', '—'),
('PR-2025-11-06-003', 'WO-2025W45-002', 'WOOP-0005', 20, 'TEST', 'ITM0002', 'B-VALVE-32', 'WC-TEST-01', 'EQP0009', 'D', 'P0011', 'P0013', '2025-11-06 08:10:00', '2025-11-06 12:00:00', 9, 0, 0, NULL, 'LOT-2025W45-V32-03', 3.6, 'Completed', '气密/水压'),
('PR-2025-11-04-003', 'WO-2025W45-007', 'WOOP-0010', 10, 'MACH', 'ITM0006', 'C-HOUS-01', 'WC-MACH-01', 'EQP0001', 'D', 'P0001', NULL, '2025-11-04 08:15:00', '2025-11-04 12:00:00', 10, 0, 0, NULL, 'LOT-2025W45-HOUS-01', 3.7, 'Completed', '子件壳体'),
('PR-2025-11-04-004', 'WO-2025W45-008', 'WOOP-0011', 10, 'MACH', 'ITM0003', 'M-ROTOR-01', 'WC-MACH-02', 'EQP0002', 'D', 'P0020', NULL, '2025-11-04 08:10:00', '2025-11-04 12:00:00', 10, 0, 0, NULL, 'LOT-2025W45-ROTOR-01', 3.6, 'Completed', '子件转子'),
('PR-2025-11-04-005', 'WO-2025W45-009', 'WOOP-0012', 10, 'MACH', 'ITM0006', 'C-HOUS-01', 'WC-MACH-01', 'EQP0001', 'D', 'P0001', NULL, '2025-11-04 13:00:00', '2025-11-04 16:00:00', 10, 0, 0, NULL, 'LOT-2025W45-HOUS-02', 3.0, 'Completed', '子件壳体(新品)'),
('PR-2025-11-04-006', 'WO-2025W45-010', 'WOOP-0013', 10, 'MACH', 'ITM0003', 'M-ROTOR-01', 'WC-MACH-02', 'EQP0002', 'D', 'P0020', NULL, '2025-11-04 13:10:00', '2025-11-04 16:00:00', 10, 0, 0, NULL, 'LOT-2025W45-ROTOR-02', 2.9, 'Completed', '子件转子(新品)'),
('PR-2025-11-05-005', 'WO-2025W45-003', 'WOOP-0007', 20, 'ASSY', 'ITM0008', 'A-PUMP-200', 'WC-ASSY-02', NULL, 'D', 'P0021', 'P0013', '2025-11-05 08:10:00', '2025-11-05 12:00:00', 6, 0, 0, NULL, 'LOT-2025W45-A200-01', 3.6, 'Completed', '新品装配'),
('PR-2025-11-05-006', 'WO-2025W45-003', 'WOOP-0007', 20, 'ASSY', 'ITM0008', 'A-PUMP-200', 'WC-ASSY-02', NULL, 'D', 'P0021', 'P0013', '2025-11-05 13:00:00', '2025-11-05 16:20:00', 4, 1, 0, 'D06', 'LOT-2025W45-A200-02', 3.3, 'Completed', '涂层刮伤'),
('PR-2025-11-06-004', 'WO-2025W45-003', 'WOOP-0008', 30, 'PAINT', 'ITM0008', 'A-PUMP-200', 'WC-PAINT-01', 'EQP0020', 'D', 'P0007', 'P0013', '2025-11-06 08:20:00', '2025-11-06 12:00:00', 9, 0, 0, NULL, 'LOT-2025W45-A200-03', 3.5, 'Completed', '喷涂'),
('PR-2025-11-07-001', 'WO-2025W45-003', 'WOOP-0009', 40, 'TEST', 'ITM0008', 'A-PUMP-200', 'WC-TEST-01', 'EQP0017', 'D', 'P0011', 'P0013', '2025-11-07 08:05:00', '2025-11-07 12:00:00', 10, 0, 0, NULL, 'LOT-2025W45-A200-04', 3.7, 'Completed', '气密/水压'),
('PR-2025-11-06-005', 'WO-2025W46-004', 'WOOP-0014', 10, 'ASSY', 'ITM0001', 'A-PUMP-100', 'WC-ASSY-01', 'EQP0011', 'D', 'P0002', 'P0013', '2025-11-12 08:05:00', '2025-11-12 12:00:00', 12, 0, 0, NULL, 'LOT-2025W46-A100-01', 3.7, 'Draft', '下周计划预报'),
('PR-2025-11-06-006', 'WO-2025W46-005', 'WOOP-0015', 10, 'ASSY', 'ITM0002', 'B-VALVE-32', 'WC-ASSY-01', NULL, 'D', 'P0009', 'P0013', '2025-11-12 08:10:00', '2025-11-12 12:00:00', 10, 0, 0, NULL, 'LOT-2025W46-V32-01', 3.6, 'Draft', '下周计划预报');

CREATE TABLE scrap_detail (
    sd_id VARCHAR(255) PRIMARY KEY,
    pr_id VARCHAR(255) NOT NULL,
    defect_code VARCHAR(100) NOT NULL,
    defect_desc TEXT,
    qty DECIMAL(10, 2) NOT NULL,
    disposition VARCHAR(100),
    nc_doc_id VARCHAR(255),
    remark TEXT,
    
    CONSTRAINT fk_scrap_pr FOREIGN KEY (pr_id) REFERENCES process_report(pr_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


INSERT INTO scrap_detail (sd_id, pr_id, defect_code, defect_desc, qty, disposition, nc_doc_id, remark) VALUES
('SD-001', 'PR-2025-11-05-001', 'D05', '密封不良', 1, 'Rework', 'NC-2025-0001', '返修合格已放行'),
('SD-002', 'PR-2025-11-05-003', 'D02', '尺寸超差', 1, 'Rework', 'NC-2025-0002', '复测合格'),
('SD-003', 'PR-2025-11-05-006', 'D06', '涂层刮伤', 1, 'Scrap', 'NC-2025-0003', '报废');

SELECT '成功：已创建并插入所有 MES 核心表 (Item, Person, WorkOrder, ProcessReport 及其依赖项)。' AS Status;
