# -*- coding: utf-8 -*-
import mysql.connector
from mysql.connector import errorcode
import sys

# --- 数据库配置 ---
# 【【【重要】】】
# 请确保此配置与您的 rear_enddb.py 中的 MYSQL_CONFIG 完全一致
MYSQL_CONFIG = {
    'user': 'root',          # 替换为您的数据库用户名
    'password': 'rootpassword',     # 替换为您的数据库密码
    'host': '127.0.0.1',     # 替换为您的数据库主机
    'database': 'monitoring_db',  # 替换为您创建的数据库名称
    'use_pure': True
}

# --- 视图名称 ---
# 这就是您“瑕疵品溯源”功能将要查询的“表”
VIEW_NAME = "traceability_report_view"


def create_view(cursor):
    """
    创建或替换溯源视图。
    这个视图将您多个表中的关键信息“展平”到一个易于查询的结构中。
    """

    # 视图 (View) 的 SQL 语句
    # 它连接了：
    # 1. 12_工序报工 (process_report) - 核心事实表
    # 2. 08_人员主数据 (person_master) - 获取员工姓名
    # 3. 11_生产订单 (work_order) - 获取工单信息
    # 4. 01_物料主数据 (item_master) - 获取产品编码

    # 【【【注意】】】
    # 我们假设您已经按照 markdown 文件创建并填充了这些表。
    # 如果您还没有创建它们，这个脚本会失败。

    create_view_sql = f"""
    CREATE OR REPLACE VIEW {VIEW_NAME} AS
    SELECT
        pr.pr_id,              -- 报工 ID (Process Report ID)
        pr.lot_no AS batch_id, -- 【核心】生产批次号 (来自 12_工序报工)
        pr.wo_id,              -- 工单 ID
        pr.op_code,            -- 工序代码 (例如: ASSY, TEST)
        
        -- 生产信息
        item.item_code,        -- 产品编码 (来自 01_物料主数据)
        item.item_name,        -- 产品名称
        
        -- 人员信息 (来自 08_人员主数据)
        pr.operator_id,        -- 员工 ID
        p.person_name AS operator_name, -- 员工姓名
        p.role AS operator_role, -- 员工角色 (例如: Operator)
        
        -- 设备与时间 (【【【黄金链接】】】)
        pr.equipment_id,       -- 【链接】设备 ID
        pr.start_ts AS start_time,   -- 【链接】开始时间
        pr.end_ts AS end_time,       -- 【链接】结束时间
        
        -- 质量与产出
        pr.good_qty,           -- 合格数
        pr.scrap_qty,          -- 报废数
        pr.defect_codes        -- 缺陷代码 (例如: D05)
        
    FROM
        process_report AS pr
    
    -- 左连接：即使人员/工单信息丢失，报工记录依然可见
    LEFT JOIN
        person_master AS p ON pr.operator_id = p.person_id
    LEFT JOIN
        work_order AS wo ON pr.wo_id = wo.wo_id
    LEFT JOIN
        item_master AS item ON wo.item_id = item.item_id;
    """

    try:
        print(f"⏳ 正在创建/替换数据库视图: {VIEW_NAME}...")
        cursor.execute(create_view_sql)
        print(f"✅ 成功创建/替换视图: {VIEW_NAME}")
        return True
   # ... (在 create_view 函数的 try...except 块中) ...

    except mysql.connector.Error as err:
        print(f"❌ 创建视图失败: {err}")
        if err.errno == errorcode.ER_TABLEACCESS_DENIED_ERROR:
            print("   提示：请检查数据库用户 'root' 是否有 CREATE VIEW 权限。")

        elif err.errno == errorcode.ER_NO_SUCH_TABLE:  # <-- 第 87 行
            # 【【【重要】】】确保下面这行代码有缩进！
            print("   错误：基础表不存在。您是否已创建 {} 表？".format(err.msg.split("'")[1]))

        return False  # 确保这行与 if/elif 对齐


def test_view(cursor):
    """
    演示如何查询这个新视图，实现您的溯源功能。
    """
    print("\n--- 演示查询 ---")
    print("功能：模拟质检员查询 'LOT-2025W45-A100-03' 批次 (来自 12_工序报工.md 样例)")

    # 这就是您在 rear_enddb.py 中 @socketio.on('get_traceability_report') 事件
    # 内部将要执行的核心查询。

    test_sql = f"""
    SELECT
        batch_id,
        item_code,
        operator_name,
        equipment_id,
        start_time,
        end_time,
        good_qty,
        scrap_qty,
        defect_codes
    FROM
        {VIEW_NAME}
    WHERE
        batch_id = %s
    ORDER BY
        start_time;
    """

    # 使用一个来自您 12_工序报工.md 的样例批次号
    example_batch_id = 'LOT-2025W45-A100-03'

    try:
        cursor.execute(test_sql, (example_batch_id,))
        results = cursor.fetchall()

        if not results:
            print(f"未查询到批次 {example_batch_id} 的信息。")
            print("提示：请确保您已将 12_工序报工.md 中的样例数据导入到 process_report 表中。")
            return

        print(f"✅ 成功查询到 {len(results)} 条溯源记录：\n")

        for row in results:
            print(f"  批次: {row['batch_id']}")
            print(f"  产品: {row['item_code']}")
            print(f"  员工: {row['operator_name']}")
            print(f"  设备: {row['equipment_id']}")
            print(f"  时间: {row['start_time']} 至 {row['end_time']}")
            print(
                f"  质量: 合格 {row['good_qty']}, 报废 {row['scrap_qty']} (缺陷: {row['defect_codes']})")
            print("-" * 20)

    except mysql.connector.Error as err:
        print(f"❌ 测试查询失败: {err}")
        if err.errno == errorcode.ER_BAD_TABLE_ERROR:
            print(f"   错误：视图 {VIEW_NAME} 不存在。请先确保创建成功。")


def main():
    """
    主执行函数
    """
    conn = None
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        print(f"✅ 成功连接到数据库: {MYSQL_CONFIG['database']}@{MYSQL_CONFIG['host']}")

        # 使用字典游标，方便按列名访问
        cursor = conn.cursor(dictionary=True)

        # 1. 创建视图
        if create_view(cursor):
            # 2. 测试视图
            test_view(cursor)

    except mysql.connector.Error as err:
        if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
            print("❌ 数据库连接失败：用户名或密码错误")
        elif err.errno == errorcode.ER_BAD_DB_ERROR:
            print("❌ 数据库连接失败：数据库不存在")
        else:
            print(f"❌ 数据库连接失败: {err}")
        sys.exit(1)

    finally:
        if conn and conn.is_connected():
            cursor.close()
            conn.close()
            print("\n...数据库连接已关闭。")


if __name__ == "__main__":
    main()
