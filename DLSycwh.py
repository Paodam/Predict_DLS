# -*- coding: utf-8 -*-
import sys
import os
# Add parent directory to path to allow importing DLS_ycwh package
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
# 【【【DB-修改：V2 - 导入 'g' 对象】】】
from flask import Flask, request, jsonify, render_template, send_file, send_from_directory, g
from flask_socketio import SocketIO, emit
from datetime import datetime, time, timedelta
import json
import threading
import random
# --- 【【【RUL 相关导入】】】 ---
import numpy as np
import pandas as pd
import joblib
import tensorflow as tf
from tensorflow.keras.models import load_model
from collections import deque
import logging
import os
import logging
import pandas as pd
import io
from flask import send_file
from DLS_ycwh.dls_server.db import get_db_conn as _get_db_conn, close_db as _close_db, init_database as _init_database

# --- 【【【DB-修改：MySQL 相关导入】】】 ---
import mysql.connector
from mysql.connector import errorcode
import math
from decimal import Decimal
# ---------------------------------------------

app = Flask(__name__, template_folder='.')  # 指定 template_folder 为当前目录
socketio = SocketIO(app, cors_allowed_origins="*")

from DLS_ycwh.dls_server.config import PUSHPLUS_TOKEN, PUSHPLUS_URL, DEEPSEEK_API_KEY, DEEPSEEK_API_URL, current_settings, MES_TO_PDM_DEVICE_MAP
from DLS_ycwh.dls_server.faults import FAULT_DATABASE, data_lock, load_fault_library, save_fault_library
from DLS_ycwh.dls_server.model import lstm_model, scaler_features, scaler_rul, load_models
from DLS_ycwh.dls_server.tsdb_manager import tsdb_manager  # 【【【TSDB-新增：导入 TSDB 管理器】】】
from DLS_ycwh.dls_server.state import SEQUENCE_LENGTH, FEATURES_COLS, feature_buffers_rul, latest_data_packets, latest_rul_data_dict, device_online_status, ensure_device_buffers
from DLS_ycwh.dls_server.utils import convert_to_json_safe

if DEEPSEEK_API_KEY == 'sk-2fa792921ff74eeca4c80b67070163b4a':
    print("⚠️ 警告：尚未配置 DEEPSEEK_API_KEY 环境变量，AI 助手功能将无法使用。")
# ------------------------------------


loaded_faults = load_fault_library()
if loaded_faults:
    print("✅ 成功加载故障库")
else:
    print("❌ 严重错误：加载故障库失败")


load_fault_library()
# ------------------------------------

# --- 动态阈值配置 ---
current_settings = {
    'rms_threshold': 0.25,
    'kurtosis_threshold': 4.0,
    'temp_threshold': 55.0,
    'notifications_enabled': True,
    'confidence_threshold': 0.90
}

# --- 【【【加载 LSTM 模型和缩放器】】】 ---
SEQUENCE_LENGTH = 30
N_FEATURES = 4
FEATURES_COLS = ['RMS', 'Kurtosis', 'Temperature', 'Voltage']
MODEL_PATH = 'rul_lstm_model.keras'
SCALER_FEATURES_PATH = 'scaler_features.gz'
SCALER_RUL_PATH = 'scaler_rul.gz'
lstm_model = None
scaler_features = None
scaler_rul = None

try:
    print("-----------------------------------------")
    print("正在加载 LSTM RUL 预测模型和缩放器...")
    lstm_model = load_model(MODEL_PATH)
    scaler_features = joblib.load(SCALER_FEATURES_PATH)
    scaler_rul = joblib.load(SCALER_RUL_PATH)
    print(f"✅ LSTM 模型 '{MODEL_PATH}' 加载成功！")
    # ... (其他打印)
    print("-----------------------------------------")
except Exception as e:
    print(f"❌ 严重错误：加载 LSTM 模型或缩放器时发生未知错误: {e}")
    print("❌ RUL 预测功能将不可用。")
    print("-----------------------------------------")


pass

pass


def get_db_conn():
    return _get_db_conn()


@app.teardown_appcontext
def close_db(e=None):
    _close_db(e)


def init_database():
    print("-----------------------------------------")
    print("⏳ 正在初始化/检查 MySQL 数据库...")
    _init_database()
    print("✅ 数据库表 'logs' 初始化/检查完毕。")
    print("-----------------------------------------")


init_database()
# --------------------------------------------------


def _generate_fake_mes_logs(batch_id):
    """
    【【【DEMO 演示：新增】】】
    如果 MES 视图中查不到批次号，则动态生成假的工序数据。
    """
    print(f"⚠️  [DEMO] 未在 MES 视图中找到批次 {batch_id}。正在生成虚假工序日志...")
    fake_logs_raw = []

    # 1. 随机选择产品和操作员
    fake_item_name = random.choice(
        ['高精度齿轮箱 (DEMO)', '伺服电机外壳 (DEMO)', '涡轮叶片 (DEMO)'])
    operators = ['张伟', '李娜', '王强', '刘芳']

    # 2. 定义工序、设备、时长
    # (设备ID 必须是 MES_TO_PDM_DEVICE_MAP 中的 key，以便步骤2可以联动)
    steps = [
        {'name': '机加 (CNC)', 'equip': 'EQP0001',
         'duration_min': 60},  # 对应 DLS-001
        {'name': '装配 (A线)', 'equip': 'EQP0011',
         'duration_min': 90},  # 对应 DLS-001
        {'name': '质检 (QA)', 'equip': 'EQP0002',
         'duration_min': 30}   # 对应 DLS-002
    ]

    # 3. 设置基准时间（例如：今天的 9:00 AM）
    # (我们必须生成 datetime 对象, 后续的 "Fix 3" 流程会自动将其转换为字符串)
    current_time = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)

    for i, step in enumerate(steps):
        start_time = current_time
        end_time = start_time + timedelta(minutes=step['duration_min'])

        log_entry = {
            'pr_id': f'DEMO-PR-{i+1}',
            'batch_id': batch_id,
            'wo_id': 'DEMO-WO-001',
            'op_code': step['name'][:4],  # e.g., '机加'
            'item_code': f'DEMO-ITM-{i+1}',
            'item_name': fake_item_name,  # 产品名称在批次中保持一致
            'operator_id': f'P-00{i+1}',
            'operator_name': random.choice(operators),
            'operator_role': 'Operator',
            'equipment_id': step['equip'],  # 关键：使用映射中存在的ID
            'start_time': start_time,  # 关键：datetime 对象
            'end_time': end_time,   # 关键：datetime 对象
            'good_qty': random.randint(95, 100),
            'scrap_qty': 0,
            'defect_codes': None
        }

        # 为下一次循环准备时间 (增加 5 分钟间隔)
        current_time = end_time + timedelta(minutes=5)

        fake_logs_raw.append(log_entry)

    print(f"   [DEMO] 已生成 {len(fake_logs_raw)} 条虚假工序日志。")
    return fake_logs_raw


def _generate_fake_pdm_logs(device_id, start_ts, end_ts, num_logs=5):
    """
    【【【DEMO 演示：V2 - 随机故障或全健康】】】
    为演示目的，在指定时间范围内生成假的 PdM 日志。
    有 30% 几率全部健康，70% 几率随机产生一个故障。
    """
    print(
        f"⚠️  [DEMO] 未找到真实日志。正在为 {device_id} 在 {datetime.fromtimestamp(start_ts)} 和 {datetime.fromtimestamp(end_ts)} 之间生成 {num_logs} 条虚假日志...")
    fake_logs = []

    # 防止开始时间晚于或等于结束时间
    if start_ts >= end_ts:
        return []

    # 在时间窗口内均匀分布日志
    time_step = (end_ts - start_ts) / (num_logs + 1)

    # --- 新增：随机决策 ---

    # 1. 决定是否要生成故障 (50% 几率有故障, 50% 几率全健康)
    should_generate_fault = random.random() < 0.5

    faulty_log_index = -1  # -1 表示没有故障
    fault_info = {}

    # 2. 如果决定生成故障，则选择哪个故障、在何时发生
    if should_generate_fault and FAULT_DATABASE:
        # 从故障库中随机选择一个故障
        # (我们过滤掉 'Healthy' 键，以防万一它存在于库中)
        possible_fault_keys = [
            k for k in FAULT_DATABASE.keys() if k.lower() != 'healthy']

        if possible_fault_keys:
            random_fault_key = random.choice(possible_fault_keys)
            fault_info = FAULT_DATABASE[random_fault_key]

            # 随机选择第几条日志是故障日志
            faulty_log_index = random.randint(1, num_logs)
            print(
                f"   [DEMO] 随机决策：将在第 {faulty_log_index} 条日志插入 '{fault_info.get('name')}' 故障。")
        else:
            print("   [DEMO] 警告：故障库为空，无法生成随机故障，将全部生成 Healthy。")

    else:
        print("   [DEMO] 随机决策：全部生成 Healthy 日志。")

    # --- 循环生成日志 ---

    for i in range(1, num_logs + 1):

        # 检查当前日志是否是那个被选中的故障日志
        is_alarm_event = (i == faulty_log_index)

        fake_timestamp = start_ts + (i * time_step)

        if is_alarm_event:
            # --- 生成随机故障日志 ---

            # 从随机选择的故障信息中获取详情
            fault_code = fault_info.get('code', 'F-DEMO')
            fault_name = fault_info.get('name', '演示故障')
            # 随机取一条建议作为描述
            fault_desc = fault_info.get('description', '这是一个随机生成的演示故障。')

            # 生成通用的“异常”特征值
            features = {
                'RMS': round(random.uniform(0.30, 0.45), 4),
                'Kurtosis': round(random.uniform(4.0, 5.0), 4),
                'Temperature': round(random.uniform(50.0, 60.0), 2),
                'Voltage': round(random.uniform(218.0, 221.0), 2)
            }

            # 随机决定哪个特征“触发”了警报
            triggers = random.sample(
                ['RMS', 'Kurtosis', 'Temperature'], k=random.randint(1, 3))

            log_entry = {
                'timestamp': fake_timestamp,
                'features': features,
                'prediction': fault_name,
                'fault_code': fault_code,
                'score': round(random.uniform(0.90, 0.99), 2),
                'is_alarm': 1,
                'suggestions': [f"<strong>{fault_code} ({fault_name}):</strong> {fault_desc}"],
                'triggered_by': triggers,
                'ack_info': {'status': 'Pending', 'user': None, 'time': None}
            }
        else:
            # --- 生成正常的 Healthy 日志 ---
            log_entry = {
                'timestamp': fake_timestamp,
                'features': {
                    'RMS': round(random.uniform(0.15, 0.25), 4),
                    'Kurtosis': round(random.uniform(2.8, 3.5), 4),
                    'Temperature': round(random.uniform(40.0, 45.0), 2),
                    'Voltage': round(random.uniform(220.0, 222.0), 2)
                },
                'prediction': 'Healthy',
                'fault_code': 'N/A',
                'score': round(random.uniform(0.95, 0.99), 2),
                'is_alarm': 0,
                'suggestions': [],
                'triggered_by': [],
                'ack_info': None
            }
        fake_logs.append(log_entry)

    return fake_logs


# (在 溯源.py 中，例如 init_database() 函数之后)


def convert_to_json_safe(obj):
    """
    【【【DB-新增：修复 5 辅助函数】】】
    递归地将 dict/list 中的 Decimal 转换为 float，datetime 转换为 isoformat 字符串。
    """
    if isinstance(obj, dict):
        return {k: convert_to_json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [convert_to_json_safe(v) for v in obj]
    if isinstance(obj, Decimal):
        # 核心修复：将 Decimal 转换为 float
        return float(obj)
    if isinstance(obj, datetime):
        # 备用修复：确保所有 datetime 都被转换 (即使 Fix 3 漏掉了)
        return obj.isoformat()
    return obj

# ==================================================
# === 1. AI 助手与格式化辅助函数 (无修改)
# ==================================================

# ==================================================
# === 1. AI 助手与格式化辅助函数 (无修改)
# ==================================================


def _generate_ai_fault_report(fault_data, rul_data):
    """
    【【【新增：内部函数】】】
    一个可重用的、阻塞的函数，用于调用 DeepSeek API 生成详细报告。
    它被异步任务所调用。
    """
    try:
        current_fault = fault_data.get('prediction', 'Healthy')
        if current_fault == 'Healthy':
            return None  # 理论上不应该调用它，但作为安全检查

        # 1. 组装上下文 (专注于故障和 RUL)
        context_summary = {
            "设备ID": fault_data.get('deviceID'),
            "当前诊断故障": current_fault,
            "故障置信度": f"{fault_data.get('score', 0) * 100:.2f}%",
            "故障编号": fault_data.get('fault_code'),
            "触发报警的特征": fault_data.get('triggered_by'),
            "实时特征值": fault_data.get('features'),
            "数据库初步建议": FAULT_DATABASE.get(current_fault, {}).get('suggestion', '无'),
            "预测剩余寿命(RUL)": f"{rul_data.get('rul'):.0f} 周期" if rul_data.get('rul') is not None else "N/A",
        }

        # 2. 构建专业 Prompt (使用我们之前设计的“特级维修工程师” Prompt)
        system_prompt = (
            "你是 '得鹿山科技' 的一名**特级维修工程师 (Level 5 Master Engineer)**。\n"
            "你的任务是基于我提供的 JSON 格式的【当前故障数据摘要】，为现场操作员提供一份**专业、详细、步骤化**的维修和故障排查指南。\n"
            "规则：\n"
            "1. **安全第一**：在所有步骤之前，必须先强调相关的**安全注意事项**（例如：断电、锁止、穿戴PPE等）。\n"
            "2. **结构清晰**：你的回答必须使用 Markdown 格式，并严格包含以下几个部分：\n"
            "   - `### 🚨 1. 立即行动与安全须知` (必须包含)\n"
            "   - `### 🛠️ 2. 故障排查与维修步骤` (详细、按序号排列)\n"
            "   - `### 🔧 3. 可能需要的工具与备件`\n"
            "   - `### 💡 4. 维修后验证` (例如：开机试运行、检查振动是否恢复正常等)\n"
            "3. **结合数据**：在“故障排查”部分，要利用【实时特征值】和【触发报警的特征】来指导排查的优先级。\n"
            "4. **结合RUL**：在“工具与备件”部分，如果 RUL 较低，应**强烈建议**准备更换而不是仅仅维修。\n"
        )
        user_prompt = (
            f"【当前故障数据摘要】:\n"
            f"```json\n{context_summary}\n```\n\n"
            f"请根据上述数据摘要，生成详细的维修指南。"
        )

        # 3. 调用 API
        if DEEPSEEK_API_KEY == 'sk-2fa792921ff74eeca4c80b67070163b41':
            logging.warning("AI 自动报告失败：未配置 DEEPSEEK_API_KEY。")
            return None

        headers = {'Content-Type': 'application/json',
                   'Authorization': f'Bearer {DEEPSEEK_API_KEY}'}
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        }

        response = requests.post(
            DEEPSEEK_API_URL, headers=headers, json=payload, timeout=50)  # 允许30秒超时
        response.raise_for_status()
        ai_answer = response.json()['choices'][0]['message']['content']
        return ai_answer

    except Exception as e:
        logging.exception("❌ [Error] 在 _generate_ai_fault_report 期间发生错误:")
        return None


def _trigger_automatic_ai_report(data_packet, rul_packet):
    """
    【【【新增：内部函数】】】
    这是由 socketio.start_background_task 调用的“后台任务”函数。
    它负责调用阻塞的 AI 函数，然后将结果推送给客户端和 PushPlus。
    """
    try:
        fault_code = data_packet.get('fault_code', 'F-UNK')
        print(f"🤖 [后台任务]：开始为 {fault_code} 生成 AI 深度报告...")

        # 1. 调用阻塞的 AI 生成函数
        ai_report = _generate_ai_fault_report(data_packet, rul_packet)

        if ai_report:
            print(f"✅ [后台任务]：AI 报告生成成功 (故障: {fault_code})。")

            # 2. (推送网页) 向所有网页客户端广播这份自动报告
            socketio.emit('automatic_fault_report', {
                'report_title': f"AI 自动研判报告: {fault_code} ({data_packet.get('prediction')})",
                'report_content': ai_report,
                'fault_data': data_packet  # 附上原始数据包
            })

            # 3. (推送 PushPlus) 发送一个“第二阶段”的、更详细的推送
            if current_settings['notifications_enabled'] and PUSHPLUS_TOKEN != 'e45eed69759a4cfdb26c919955c6a3da1':
                print(f"▶️ [后台任务]：正在发送 AI 深度报告到 PushPlus...")
                # 我们复用同一个格式化函数，但传入 ai_report 和 follow_up=True
                title, content = format_message_for_pushplus(
                    data_packet,
                    ai_report=ai_report,
                    is_follow_up=True
                )
                push_payload = {'token': PUSHPLUS_TOKEN, 'title': title,
                                'content': content, 'template': 'markdown'}
                try:
                    requests.post(PUSHPLUS_URL, json=push_payload, timeout=5)
                    print(f"✅ [后台任务]：AI 深度报告已发送到 PushPlus。")
                except requests.RequestException as req_e:
                    print(f"❌ [后台任务]：推送 AI 报告到 PushPlus 失败: {req_e}")

        else:
            print(f"⚠️ [后台任务]：AI 报告生成失败或被跳过 (故障: {fault_code})。")
            # 也可以向前端发送一个失败通知
            socketio.emit('automatic_fault_report', {
                'error': f'AI 报告自动生成失败 (故障: {fault_code})，请检查服务器日志。'
            })

    except Exception as e:
        logging.exception(
            "❌ [Fatal Error] 在 _trigger_automatic_ai_report 后台任务中发生严重错误:")


def format_message_for_pushplus(data, ai_report=None, is_follow_up=False):
    """
    【【【修改 V2 版】】】 
    将格式化后的 JSON 数据格式化为 PushPlus 消息。
    - 增加 ai_report 和 is_follow_up 参数
    """
    try:
        fault_code = data.get('fault_code', 'F-UNK')

        if is_follow_up:
            title = f"🤖 AI 深度研判: {fault_code} ({data['deviceID']})"
        else:
            title = f"🚨 {fault_code} 故障: 设备 {data['deviceID']} 警报"

        content_parts = []
        features = data['features']
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if is_follow_up:
            content_parts.append(
                f"**这是针对 {data['deviceID']} ({fault_code}) 故障的 AI 自动深度研判报告。**")
        else:
            content_parts.append(f"⏰ **故障时间**: `{current_time}`")

        content_parts.append(f"⚙️ **设备ID**: `{data['deviceID']}`")
        content_parts.append(f"🆔 **故障编号**: `{fault_code}`")
        content_parts.append(f"🔢 **监测批次**: 第 {data['step']} 次")
        content_parts.append("\n---")
        content_parts.append("📊 **核心诊断**")
        prediction = data['prediction']
        score = data['score'] * 100
        content_parts.append(f"- **预测结果**: **`{prediction}`**")
        content_parts.append(f"- **置信度**: **`{score:.1f}%`**")
        content_parts.append("\n---")
        content_parts.append("📈 **实时特征数据**")
        content_parts.append(
            f"- **RMS**: `{features['RMS']:.4f}` (阈值: {current_settings['rms_threshold']})")
        content_parts.append(
            f"- **峭度**: `{features['Kurtosis']:.4f}` (阈值: {current_settings['kurtosis_threshold']})")
        content_parts.append(
            f"- **温度**: `{features['Temperature']:.2f} °C` (阈值: {current_settings['temp_threshold']})")
        content_parts.append(f"- **电压**: `{features['Voltage']:.2f} V`")
        content_parts.append("\n---")

        suggestions = data.get('suggestions', [])
        if suggestions and not is_follow_up:  # 如果是 AI 报告，则跳过简单的建议
            content_parts.append("🩺 **智能诊断建议**")
            for i, sug in enumerate(suggestions):
                sug_text = sug.replace(
                    '<strong>', '**').replace('</strong>', '**')
                sug_text = sug_text.replace('<em>', '_').replace('</em>', '_')
                content_parts.append(f"{i+1}. {sug_text}")
            content_parts.append("\n---")

        # --- 【【【新增：插入 AI 报告】】】 ---
        if ai_report:
            content_parts.append("🤖 **AI 自动研判与维修SOP**")
            # 简单清理一下 Markdown，防止 PushPlus 格式混乱
            ai_report_formatted = ai_report.replace('### ', '#### ')  # 降级标题
            content_parts.append(ai_report_formatted)
            content_parts.append("\n---")
        # ---------------------------------

        content_parts.append("> 📌 **综合行动建议**")
        if is_follow_up:
            content_parts.append("> 请根据 AI 提供的详细SOP步骤，结合现场情况执行排查。")
        else:
            content_parts.append(
                "> 结合设备传感器实时数据和宽神经网络模型综合诊断，当前设备可能出现早期故障，为防止故障进一步加深导致设备停摆，得鹿山科技提醒您：请安排人员检查。**（AI 详细报告将在稍后自动生成并推送）**")

        return title, "\n".join(content_parts)

    except Exception as e:
        print(f"[Error] 格式化 PushPlus 消息时出错: {e}")
        return "MATLAB 数据推送", f"数据解析失败: {str(data)}"
# ==================================================
# === 2. Flask API 路由 (数据入口)
# ==================================================


@app.route('/data', methods=['POST'])
def receive_data_from_matlab():
    global latest_data_packets, latest_rul_data_dict, feature_buffers_rul, device_online_status
    try:
        data = request.json
        device_id = data.get('deviceID', 'DLS-001')  # 【【【多设备支持：获取设备ID】】】

        # 【【【多设备支持：更新设备在线状态】】】
        current_timestamp = datetime.now().timestamp()
        if device_id not in device_online_status:
            device_online_status[device_id] = {
                'last_update': current_timestamp, 'is_online': True}
        else:
            device_online_status[device_id]['last_update'] = current_timestamp
            device_online_status[device_id]['is_online'] = True

        # 【【【多设备支持：初始化设备的RUL缓冲区（如果不存在）】】】
        if device_id not in feature_buffers_rul:
            feature_buffers_rul[device_id] = deque(maxlen=SEQUENCE_LENGTH)
            print(f"✅ 为设备 {device_id} 初始化 RUL 缓冲区")

        # --- 【【【TSDB-新增：写入时序数据库】】】 ---
        # 将高频传感器数据写入 InfluxDB
        features = data.get('features', {})
        if features:
             tsdb_manager.write_sensor_data(device_id, features)
        # -----------------------------------------

        # --- 智能诊断引擎 (SVM 部分) ---
        # ... (这部分处理逻辑保持不变)
        prediction = data.get('prediction', 'Healthy')
        score = data.get('score', 0.0)
        features = data.get('features', {})
        suggestions_list = []
        fault_code = 'N/A'
        is_alarm = False
        triggered_by = []

        # 检查是否达到警报条件
        if prediction != 'Healthy' and score >= current_settings['confidence_threshold']:
            is_alarm = True
            if prediction in FAULT_DATABASE:
                info = FAULT_DATABASE[prediction]
                fault_code = info['code']
                suggestions_list.append(
                    f"<strong>{fault_code} ({prediction}):</strong> {info['description']}")
            else:
                fault_code = 'F-UNK'
                suggestions_list.append(
                    f"<strong>未知故障 ({fault_code}):</strong> AI 预测为 '{prediction}'，但数据库中无此编号。")

            # 附加特征分析
            if features.get('RMS', 0) > current_settings['rms_threshold']:
                suggestions_list.append(
                    f"<em>特征分析:</em> RMS <strong>{features.get('RMS', 0):.4f}</strong> 超阈值 <strong>{current_settings['rms_threshold']}</strong>。")
                triggered_by.append('RMS')
            if features.get('Kurtosis', 0) > current_settings['kurtosis_threshold']:
                suggestions_list.append(
                    f"<em>特征分析:</em> 峭度 <strong>{features.get('Kurtosis', 0):.4f}</strong> 超阈值 <strong>{current_settings['kurtosis_threshold']}</strong>。")
                triggered_by.append('Kurtosis')
            if features.get('Temperature', 0) > current_settings['temp_threshold']:
                suggestions_list.append(
                    f"<em>特征分析:</em> 温度 <strong>{features.get('Temperature', 0):.2f}°C</strong> 超阈值 <strong>{current_settings['temp_threshold']}</strong>。")
                triggered_by.append('Temperature')

        elif prediction != 'Healthy':
            fault_code = 'LOW_CONF'

        # 将处理结果打包回 data 对象
        data['suggestions'] = suggestions_list
        data['fault_code'] = fault_code
        data['is_alarm'] = is_alarm
        data['triggered_by'] = triggered_by
        data['timestamp'] = current_timestamp

        # --- 【【【多设备支持：获取当前设备的RUL数据】】】 ---
        current_device_rul_data = latest_rul_data_dict.get(
            device_id, {}).copy() if device_id in latest_rul_data_dict else {}

        # --- 【【【新增：在 RUL 预测之前，先触发 AI 异步任务】】】 ---
        # 必须在 RUL 预测之前，因为 RUL 预测（下一步）会修改 latest_rul_data_dict
        # 我们需要把【当前】的 RUL 状态传给 AI
        if is_alarm:
            print(
                f"▶️ 警报 {fault_code} (设备: {device_id})：正在启动后台任务以自动生成 AI 研判报告...")
            # 我们必须传入 .copy()，防止多线程数据污染
            socketio.start_background_task(
                _trigger_automatic_ai_report,
                data.copy(),
                current_device_rul_data.copy()
            )
        # ---------------------------------------------

        # --- 【【【多设备支持：LSTM RUL 预测逻辑（按设备）】】】 ---
        predicted_rul = None
        rul_status = None

        # 获取当前设备的RUL缓冲区
        device_buffer = feature_buffers_rul[device_id]

        if lstm_model and scaler_features and scaler_rul:
            try:
                # a. 检查传入的 features 是否包含所有需要的键
                missing_keys = [
                    col for col in FEATURES_COLS if col not in features]
                if missing_keys:
                    raise KeyError(
                        f"输入 features 缺少以下键: {', '.join(missing_keys)}")

                # b. 按 FEATURES_COLS 规定的顺序提取当前周期的特征值
                current_features_values = [features[col]
                                           for col in FEATURES_COLS]

                # c. 添加到当前设备的 RUL 预测的缓冲区
                device_buffer.append(current_features_values)

                # d. 检查 RUL 缓冲区是否已满
                if len(device_buffer) == SEQUENCE_LENGTH:
                    input_data_np = np.array(device_buffer)
                    input_data_df = pd.DataFrame(
                        input_data_np, columns=FEATURES_COLS)

                    # e. 使用加载的 scaler_features 进行归一化
                    input_data_scaled = scaler_features.transform(
                        input_data_df)

                    # f. 重塑形状以匹配 LSTM 输入 (1, 30, 4)
                    input_data_reshaped = np.expand_dims(
                        input_data_scaled, axis=0)

                    # g. 进行预测
                    pred_scaled = lstm_model.predict(
                        input_data_reshaped, verbose=0)

                    # h. 使用加载的 scaler_rul 反归一化
                    pred_actual = scaler_rul.inverse_transform(
                        pred_scaled)
                    predicted_rul = pred_actual[0][0]

                    # i. 修剪负数
                    predicted_rul = max(0, predicted_rul)
                    rul_status = "预测完成"

                else:
                    # RUL 缓冲区未满
                    rul_status = f"正在缓冲 RUL 数据 {len(device_buffer)}/{SEQUENCE_LENGTH}"

            except KeyError as ke:
                logging.error(
                    f"RUL 预测错误（设备: {device_id}）：输入的 features 缺少键: {ke}。")
                rul_status = f"错误：缺少特征 {ke}"
            except Exception as e:
                logging.exception(f"RUL 预测时发生未知错误（设备: {device_id}）:")
                rul_status = f"错误: {type(e).__name__}"
        else:
            rul_status = "RUL 模型未加载"
        # --- 【【【数据存储、广播、推送逻辑】】】 ---

        # 【【【修改：为告警和手动日志添加初始确认状态】】】
        if data.get('is_alarm') or data.get('fault_code') == 'LOW_CONF':
            data['ack_info'] = {'status': 'Pending',
                                'user': None, 'time': None}
        else:
            data['ack_info'] = None

        prev_packet = latest_data_packets.get(device_id)
        prev_pred = prev_packet.get('prediction') if prev_packet else None
        prev_alarm = prev_packet.get('is_alarm') if prev_packet else None
        prev_fault = prev_packet.get('fault_code') if prev_packet else None

        should_write = False
        if is_alarm:
            should_write = True
        elif prev_packet is None:
            should_write = True
        elif prediction != prev_pred:
            should_write = True
        elif bool(is_alarm) != bool(prev_alarm):
            should_write = True
        elif fault_code != prev_fault:
            should_write = True

        if should_write:
            cursor = None
            try:
                sql = """
                INSERT INTO logs 
                    (timestamp, device_id, prediction, fault_code, score, is_alarm, 
                     features, suggestions, triggered_by, ack_info)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """

                params = (
                    data['timestamp'],
                    device_id,
                    data.get('prediction'),
                    data.get('fault_code'),
                    data.get('score'),
                    1 if data.get('is_alarm') else 0,
                    json.dumps(data.get('features', {})),
                    json.dumps(data.get('suggestions', [])),
                    json.dumps(data.get('triggered_by', [])),
                    json.dumps(data.get('ack_info'))
                )

                conn = get_db_conn()
                if conn is None:
                    raise Exception("V2-无法连接到数据库。")

                cursor = conn.cursor()
                cursor.execute(sql, params)
                conn.commit()

            except Exception as db_e:
                logging.exception(f"❌ [DB Error] 存入 MySQL 失败:")
                conn = get_db_conn()
                if conn:
                    conn.rollback()
            finally:
                if cursor:
                    cursor.close()
        # 【【【DB-修改完毕】】】
        
        # --- 【【【新增：故障计数器逻辑 (周期 50)】】】 ---
        # 仅在从“健康”跳变到“报警”时计数 +1 (上升沿检测)
        # prev_alarm is from prev_packet fetched earlier
        current_is_alarm = data.get('is_alarm', False)
        # prev_alarm could be None (first packet), False, or True
        # implied: if prev_packet is None, assume it was Healthy (False) for counting purposes?
        # Or default to not counting on startup? Better to count if it IS an alarm.
        prev_was_alarm = prev_packet.get('is_alarm') if prev_packet else False

        if current_is_alarm and not prev_was_alarm:
            fault_counters[device_id] = fault_counters.get(device_id, 0) + 1
            if fault_counters[device_id] > 50:
                fault_counters[device_id] = 1 # Reset to 1? Or 0? User said "reset count". Let's say 1 if it IS a fault. 
                # If we want 0..50 cycle: 50 -> 1 (since current state IS fault). 
                # If we want it to blink 0, we can't because state IS fault. 
                # So next count starts at 1. Correct.
            save_fault_counters()
            print(f"📈 设备 {device_id} 故障计数增加: {fault_counters[device_id]}")
        # ---------------------------------------------

        # 【【【多设备支持：存储最新状态 (SVM)】】】
        latest_data_packets[device_id] = data.copy()

        # 【【【新增：将最新的故障计数注入到数据包中，以便前端实时更新】】】
        data['history_fault_count'] = fault_counters.get(device_id, 0)

        # 【【【多设备支持：广播 SVM 诊断数据（包含设备ID）】】】
        socketio.emit('matlab_data', data)

        # 转换为标准 float
        rul_to_send = float(
            predicted_rul) if predicted_rul is not None else None

        # 【【【多设备支持：存储最新状态 (RUL)】】】
        latest_rul_data_dict[device_id] = {
            'rul': rul_to_send, 'status': rul_status, 'device_id': device_id}

        # 【【【多设备支持：广播 RUL 预测结果（包含设备ID）】】】
        rul_broadcast = {'rul': rul_to_send,
                         'status': rul_status, 'device_id': device_id}
        socketio.emit('rul_prediction', rul_broadcast)

        # --- 【【【PushPlus 转发逻辑】】】 ---
        # ... (这部分保持不变)
        if is_alarm and current_settings['notifications_enabled']:
            if PUSHPLUS_TOKEN and PUSHPLUS_TOKEN != 'e45eed69759a4cfdb26c919955c6a3da':
                # 仅调用（不带 AI 报告）的格式化函数
                title, content = format_message_for_pushplus(
                    data, ai_report=None, is_follow_up=False)
                push_payload = {'token': PUSHPLUS_TOKEN, 'title': title,
                                'content': content, 'template': 'markdown'}
                try:
                    response = requests.post(
                        PUSHPLUS_URL, json=push_payload, timeout=5)
                    if response.json().get('code') == 200:
                        print(f"✅ 成功转发【即时警报】 {fault_code} 到 PushPlus。")
                    else:
                        print(f"❌ PushPlus 转发【即时警报】失败: {response.text}")
                except requests.RequestException as req_e:
                    print(f"❌ 错误: 无法连接到 PushPlus 服务器: {req_e}")

        return jsonify({"status": "success"}), 200

    except Exception as e:
        logging.exception("[Fatal Error] 处理 /data 请求失败:")
        socketio.emit('matlab_data', {'error': f"服务器内部错误: {type(e).__name__}"})
        socketio.emit('rul_prediction', {
                      'rul': None, 'error': f"服务器内部错误: {type(e).__name__}"})
        return jsonify({"status": "error", "message": f"服务器内部错误: {type(e).__name__}"}), 500

# ==================================================
# === 3b. 新增：故障库 API 路由 (无修改)
# ==================================================


# --- 【【【故障计数器逻辑】】】 ---
FAULT_COUNTERS_FILE = 'fault_counters.json'
fault_counters = {}

def load_fault_counters():
    global fault_counters
    try:
        if os.path.exists(FAULT_COUNTERS_FILE):
            with open(FAULT_COUNTERS_FILE, 'r') as f:
                fault_counters = json.load(f)
        else:
            fault_counters = {
                "DLS-001": 0, "DLS-002": 0, "DLS-003": 0,
                "DLS-004": 0, "DLS-005": 0, "DLS-006": 0,
                "DLS-007": 0, "DLS-008": 0
            }
    except Exception as e:
        print(f"Error loading fault counters: {e}")
        fault_counters = {"DLS-001": 0, "DLS-002": 0, "DLS-003": 0}

def save_fault_counters():
    try:
        with open(FAULT_COUNTERS_FILE, 'w') as f:
            json.dump(fault_counters, f)
    except Exception as e:
        print(f"Error saving fault counters: {e}")

load_fault_counters()

@app.route('/device_overview')
def device_overview_page():
    return send_file('device_overview.html')

@app.route('/workshop_overview')
def workshop_overview_page():
    return send_file('workshop_overview.html')

@app.route('/api/devices/status', methods=['GET'])
def get_devices_status():
    """
    Returns the latest status for all tracked devices.
    Merges data from latest_data_packets (SVM/Sensor) and latest_rul_data_dict (RUL).
    Includes persistent cyclic fault counts (0-50).
    """
    # Define the devices we care about for the overview
    target_devices = [
        'DLS-001', 'DLS-002', 'DLS-003',
        'DLS-004', 'DLS-005', 'DLS-006', 'DLS-007', 'DLS-008'
    ]
    
    response_data = {}
    
    for dev_id in target_devices:
        # Get base sensor/SVM data
        packet = latest_data_packets.get(dev_id, {}).copy()
        
        # Get RUL data
        rul_data = latest_rul_data_dict.get(dev_id, {}).copy()
        
        # Get fault count (Memory)
        current_fault_count = fault_counters.get(dev_id, 0)

        # If no data at all, provide a skeleton
        if not packet and not rul_data:
             response_data[dev_id] = {
                 'status': 'offline',
                 'features': {'RMS': 0, 'Kurtosis': 0, 'Temperature': 0, 'Voltage': 0},
                 'prediction': 'Unknown',
                 'rul': None,
                 'history_fault_count': current_fault_count
             }
             continue

        # Merge RUL into packet if needed, or just structure the response cleanly
        # We'll prioritize the packet's features
        features = packet.get('features', {'RMS': 0, 'Kurtosis': 0, 'Temperature': 0, 'Voltage': 0})
        prediction = packet.get('prediction', 'Unknown')
        
        # Determine status color/state based on prediction
        status_state = 'healthy'
        if prediction != 'Healthy' and prediction != 'Unknown':
            status_state = 'alarm'
        elif not packet: # No packet implies offline or no data yet
             status_state = 'offline'

        response_data[dev_id] = {
            'status': status_state,
            'features': features,
            'prediction': prediction,
            'fault_code': packet.get('fault_code', ''),
            'score': packet.get('score', 0),
            'rul': rul_data.get('rul'),
            'timestamp': packet.get('timestamp'),
            'history_fault_count': current_fault_count
        }

    return jsonify(response_data)


@app.route('/api/fault_library', methods=['GET'])
def get_fault_library():
    with data_lock:
        return jsonify(FAULT_DATABASE)


@app.route('/api/fault_library/update', methods=['POST'])
def update_fault_library_item():
    global FAULT_DATABASE
    try:
        data = request.json
        fault_key = data.get('faultKey')

        if not fault_key or fault_key not in FAULT_DATABASE:
            return jsonify({"status": "error", "message": "无效的故障键 (Fault Key)"}), 400

        new_data = FAULT_DATABASE[fault_key].copy()
        new_data['name'] = data.get('name', new_data['name'])
        new_data['description'] = data.get(
            'description', new_data['description'])

        suggestions_text = data.get('suggestions_text', '')
        new_data['suggestions'] = [
            s.strip() for s in suggestions_text.split('\n') if s.strip()
        ]

        with data_lock:
            FAULT_DATABASE[fault_key] = new_data

        if save_fault_library():
            socketio.emit('fault_library_updated', FAULT_DATABASE)
            return jsonify({"status": "success", "message": "故障库已更新并保存。"})
        else:
            return jsonify({"status": "error", "message": "服务器保存文件失败。"}), 500

    except Exception as e:
        logging.exception("❌ [Error] 更新故障库时失败:")
        return jsonify({"status": "error", "message": str(e)}), 500


# --- 【【【多设备支持：设备列表和在线状态API】】】 ---
@app.route('/api/devices', methods=['GET'])
def get_devices():
    """
    获取所有设备列表及其在线状态
    """
    global device_online_status, latest_data_packets
    try:
        current_time = datetime.now().timestamp()
        # 定义超时时间（60秒内无更新视为离线）
        timeout_seconds = 60

        devices = []
        # 从数据库获取所有设备ID
        conn = get_db_conn()
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT DISTINCT device_id FROM logs ORDER BY device_id")
            db_device_ids = [row[0] for row in cursor.fetchall() if row[0]]
            cursor.close()
        else:
            db_device_ids = []

        # 合并数据库中的设备ID和在线状态中的设备ID
        all_device_ids = set(db_device_ids) | set(device_online_status.keys())

        for device_id in sorted(all_device_ids):
            status_info = device_online_status.get(device_id, {})
            last_update = status_info.get('last_update', 0)
            is_online = status_info.get('is_online', False)

            # 检查是否超时
            if current_time - last_update > timeout_seconds:
                is_online = False

            # 检查是否有最新数据
            has_latest_data = device_id in latest_data_packets

            devices.append({
                'device_id': device_id,
                'is_online': is_online,
                'last_update': last_update,
                'has_latest_data': has_latest_data
            })

        return jsonify({
            "status": "success",
            "devices": devices
        })
    except Exception as e:
        logging.exception("❌ [Error] 获取设备列表失败:")
        return jsonify({"status": "error", "message": str(e)}), 500


@socketio.on('get_device_list')
def handle_get_device_list():
    """
    SocketIO事件：获取设备列表
    """
    global device_online_status, latest_data_packets
    try:
        current_time = datetime.now().timestamp()
        timeout_seconds = 60

        devices = []
        # 从数据库获取所有设备ID
        conn = get_db_conn()
        if conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT DISTINCT device_id FROM logs ORDER BY device_id")
            db_device_ids = [row[0] for row in cursor.fetchall() if row[0]]
            cursor.close()
        else:
            db_device_ids = []

        # 合并数据库中的设备ID和在线状态中的设备ID
        # 【【【手动添加：确保 DLS-004 ~ DLS-008 出现在列表中】】】
        manual_devices = {'DLS-001', 'DLS-002', 'DLS-003', 'DLS-004', 'DLS-005', 'DLS-006', 'DLS-007', 'DLS-008'}
        all_device_ids = set(db_device_ids) | set(device_online_status.keys()) | manual_devices

        for device_id in sorted(all_device_ids):
            status_info = device_online_status.get(device_id, {})
            last_update = status_info.get('last_update', 0)
            is_online = status_info.get('is_online', False)

            # 检查是否超时
            if current_time - last_update > timeout_seconds:
                is_online = False

            # 检查是否有最新数据
            has_latest_data = device_id in latest_data_packets

            devices.append({
                'device_id': device_id,
                'is_online': is_online,
                'last_update': last_update,
                'has_latest_data': has_latest_data
            })

        emit('device_list', {"devices": devices})
    except Exception as e:
        logging.exception("❌ [Error] 获取设备列表失败:")
        emit('device_list', {"error": str(e)})
# ==================================================
# === 4. Flask HTML 路由
# ==================================================


@app.route('/')
def index():
    try:
        return send_file('workshop_overview.html')
    except Exception as e:
        print(f"❌ 无法渲染 HTML 模板: {e}")
        return "无法加载界面，请检查 'workshop_overview.html' 文件是否存在。", 500

@app.route('/device_detail')
def device_detail_page():
    try:
        return render_template('logo.html')
    except Exception as e:
        print(f"❌ 无法渲染 HTML 模板: {e}")
        return "无法加载界面，请检查 'logo.html' 文件是否存在。", 500

# --- 【【【DB-修改：Excel 导出路由】】】 ---


@app.route('/download_report')
def download_report():
    """
    【【【修复 2：反序列化 JSON 字段】】】
    """
    start_date_str = request.args.get('start_date')
    end_date_str = request.args.get('end_date')

    # ... (日期检查) ...
    if not start_date_str or not end_date_str:
        return "错误：必须提供 start_date 和 end_date 查询参数。", 400
    try:
        start_dt = datetime.combine(
            datetime.fromisoformat(start_date_str), time.min)
        end_dt = datetime.combine(
            datetime.fromisoformat(end_date_str), time.max)
        start_ts = start_dt.timestamp()
        end_ts = end_dt.timestamp()
    except ValueError:
        return "错误：日期格式无效，请使用 YYYY-MM-DD。", 400

    sql = "SELECT * FROM logs WHERE timestamp BETWEEN %s AND %s ORDER BY timestamp ASC"
    db_rows = []
    cursor = None
    try:
        conn = get_db_conn()
        if conn is None:
            raise Exception("无法连接到数据库。")

        cursor = conn.cursor(dictionary=True)
        cursor.execute(sql, (start_ts, end_ts))
        db_rows = cursor.fetchall()
        print(
            f"▶️ [Excel] 从数据库查询到 {len(db_rows)} 条记录 (从 {start_date_str} 到 {end_date_str})。")
    except Exception as e:
        logging.exception(f"❌ [DB Error] 导出 Excel 时查询数据库失败:")
        return f"服务器数据库查询失败: {e}", 500
    finally:
        if cursor:
            cursor.close()

    processed_data = []
    if not db_rows:
        print(f"提示：在 {start_date_str} 到 {end_date_str} 之间没有找到日志。")

    for row in db_rows:
        record = row

        # 【【【修复 2：反序列化从 DB 读取的 JSON 字符串】】】
        try:
            if record['features'] and isinstance(record['features'], (str, bytes)):
                record['features'] = json.loads(record.get('features', '{}'))
            if record['suggestions'] and isinstance(record['suggestions'], (str, bytes)):
                record['suggestions'] = json.loads(
                    record.get('suggestions', '[]'))
            if record['triggered_by'] and isinstance(record['triggered_by'], (str, bytes)):
                record['triggered_by'] = json.loads(
                    record.get('triggered_by', '[]'))
            if record['ack_info'] and isinstance(record['ack_info'], (str, bytes)):
                record['ack_info'] = json.loads(record.get('ack_info', 'null'))
        except json.JSONDecodeError as json_e:
            print(f"Excel 导出跳过一条记录，JSON 解析失败: {json_e}")
            continue
        # 【【【修复 2 结束】】】

        flat_record = {}
        try:
            flat_record['时间'] = datetime.fromtimestamp(
                record.get('timestamp', 0)).strftime('%Y-%m-%d %H:%M:%S')
            flat_record['设备'] = record.get('device_id')
            flat_record['诊断结果'] = record.get('prediction')
            flat_record['故障编号'] = record.get('fault_code')
            flat_record['是否报警'] = bool(record.get('is_alarm'))

            ack_info = record.get('ack_info')  # 已经是 dict 或 None
            if ack_info and isinstance(ack_info, dict):
                flat_record['确认状态'] = ack_info.get('status', 'Pending')
                flat_record['确认人'] = ack_info.get('user')
                ack_time_str = ack_info.get('time')
                if ack_time_str:
                    flat_record['确认时间'] = datetime.fromisoformat(
                        ack_time_str).strftime('%Y-%m-%d %H:%M:%S')
                else:
                    flat_record['确认时间'] = None

                flat_record['AI 反馈'] = ack_info.get('feedback', 'N/A')
                flat_record['修正故障代码'] = ack_info.get('corrected_fault_code')
                flat_record['修正描述'] = ack_info.get('corrected_description')
            else:
                flat_record['确认状态'] = 'N/A'
                flat_record['确认人'] = 'N/A'
                flat_record['确认时间'] = 'N/A'
                flat_record['AI 反馈'] = 'N/A'
                flat_record['修正故障代码'] = None
                flat_record['修正描述'] = None

            flat_record['触发特征'] = ', '.join(record.get('triggered_by', []))

            features = record.get('features', {})  # 已经是 dict
            if features:
                flat_record['RMS'] = features.get('RMS')
                flat_record['峭度 (Kurtosis)'] = features.get('Kurtosis')
                flat_record['温度 (Temp)'] = features.get('Temperature')
                flat_record['电压 (Voltage)'] = features.get('Voltage')

            suggestions = record.get('suggestions', [])  # 已经是 list
            if suggestions:
                suggestions_text = ' | '.join([
                    s.replace('<strong>', '').replace('</strong>', '')
                     .replace('<em>', '').replace('</em>', '')
                     .replace('<br>', ' ')
                    for s in suggestions
                ])
                flat_record['诊断建议'] = suggestions_text
            else:
                flat_record['诊断建议'] = ""

            processed_data.append(flat_record)
        except Exception as e:
            print(f"处理单条日志时出错: {e} - 记录: {record}")

    df = pd.DataFrame(processed_data)

    # 列顺序（保持不变）
    columns_order = [
        '时间', '设备', '诊断结果', '故障编号', '是否报警',
        '确认状态', '确认人', '确认时间',
        'AI 反馈', '修正故障代码', '修正描述',
        '置信度', 'RMS', '峭度 (Kurtosis)', '温度 (Temp)', '电压 (Voltage)',
        '触发特征', '诊断建议'
    ]

    existing_cols = [col for col in columns_order if col in df.columns]
    df = df[existing_cols]

    output_buffer = io.BytesIO()
    df.to_excel(output_buffer, index=False, engine='openpyxl')
    output_buffer.seek(0)

    filename = f"logs_DLS-001_{start_date_str}_to_{end_date_str}.xlsx"

    return send_file(
        output_buffer,
        as_attachment=True,
        download_name=filename,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )

# --- 可视化数据 API 路由 (不变) ---


@app.route('/api/visualization/<path:filename>')
def get_visualization_data(filename):
    VIS_DATA_DIR = os.path.join(app.root_path, 'static', 'data')
    try:
        return send_from_directory(VIS_DATA_DIR, filename, as_attachment=False)
    except FileNotFoundError:
        logging.warning(f"可视化数据文件未找到: {filename}")
        return jsonify({"error": f"Data file '{filename}' not found."}), 404
    except Exception as e:
        logging.exception(f"Error serving visualization data: {e}")
        return jsonify({"error": "Internal server error"}), 500
# --- 可视化路由结束 ---


# ==================================================
# === 4. SocketIO 事件监听器
# ==================================================

# --- 4.1 基础连接与配置 (不变) ---
@socketio.on('connect')
def handle_connect():
    print('✅ 一个网页客户端已连接')
    try:
        settings_to_send = {
            'rms_threshold': current_settings['rms_threshold'],
            'kurtosis_threshold': current_settings['kurtosis_threshold'],
            'temp_threshold': current_settings['temp_threshold'],
            'notifications_enabled': current_settings['notifications_enabled']
        }
        emit('settings_updated_ack', settings_to_send)
    except Exception as e:
        print(f"❌ 发送初始设置失败: {e}")


@socketio.on('disconnect')
def handle_disconnect():
    print('🔌 一个网页客户端已断开')


@socketio.on('update_settings')
def handle_update_settings(new_settings):
    try:
        print(f"收到来自网页的新配置: {new_settings}")
        current_settings['rms_threshold'] = float(new_settings.get(
            'rms_threshold', current_settings['rms_threshold']))
        current_settings['kurtosis_threshold'] = float(new_settings.get(
            'kurtosis_threshold', current_settings['kurtosis_threshold']))
        current_settings['temp_threshold'] = float(new_settings.get(
            'temp_threshold', current_settings['temp_threshold']))

        notifications_setting = new_settings.get(
            'notifications_enabled', current_settings['notifications_enabled'])
        current_settings['notifications_enabled'] = bool(notifications_setting) if not isinstance(
            notifications_setting, str) else (notifications_setting.lower() == 'true')

        print(f"配置已更新: {current_settings}")
        settings_to_send = {
            'rms_threshold': current_settings['rms_threshold'],
            'kurtosis_threshold': current_settings['kurtosis_threshold'],
            'temp_threshold': current_settings['temp_threshold'],
            'notifications_enabled': current_settings['notifications_enabled']
        }
        socketio.emit('settings_updated_ack', settings_to_send)
        print("已向所有客户端广播新设置。")
    except Exception as e:
        print(f"❌ [Error] 更新设置时失败: {e}")


# --- 4.2 【【【DB-修改：历史数据查询 (图表)】】】 ---
@socketio.on('query_history')
def handle_history_query(query_params):
    """
    【【【修复 2：反序列化 JSON 字段】】】
    【【【多设备支持：支持设备ID过滤】】】
    """
    try:
        start_time_str = query_params.get('start_time')
        end_time_str = query_params.get('end_time')
        device_id = query_params.get('device_id')  # 【【【多设备支持：获取设备ID】】】

        if not start_time_str or not end_time_str:
            emit('history_data', {'error': '查询失败：缺少开始或结束时间。'})
            return

        start_ts = datetime.fromisoformat(start_time_str).timestamp()
        end_ts = datetime.fromisoformat(end_time_str).timestamp()

        print(
            f"▶️ [图表] 收到历史查询: {start_time_str} ({start_ts}) 至 {end_time_str} ({end_ts})" + (f" [设备: {device_id}]" if device_id else ""))

        # 【【【多设备支持：根据设备ID构建查询条件】】】
        if device_id:
            sql = "SELECT timestamp, features FROM logs WHERE device_id = %s AND timestamp BETWEEN %s AND %s ORDER BY timestamp ASC"
            sql_params = (device_id, start_ts, end_ts)
        else:
            sql = "SELECT timestamp, features FROM logs WHERE timestamp BETWEEN %s AND %s ORDER BY timestamp ASC"
            sql_params = (start_ts, end_ts)

        db_rows = []
        cursor = None
        try:
            conn = get_db_conn()
            if conn is None:
                raise Exception("无法连接到数据库。")

            cursor = conn.cursor(dictionary=True)
            cursor.execute(sql, sql_params)
            db_rows = cursor.fetchall()
        except Exception as e:
            logging.exception(f"❌ [DB Error] 查询图表历史数据时失败:")
            emit('history_data', {'error': f'数据库查询失败: {e}'})
            return
        finally:
            if cursor:
                cursor.close()

        if not db_rows:
            print("...[图表] 查询完成，该范围内无数据。")
            emit('history_data', {'error': '该时间范围内没有数据。'})
            return

        print(f"...[图表] 查询到 {len(db_rows)} 条记录。正在处理...")

        labels, rms_data, kurtosis_data, temp_data, voltage_data = [], [], [], [], []

        for row in db_rows:
            try:
                dt_object = datetime.fromtimestamp(row['timestamp'])
                labels.append(dt_object.strftime('%H:%M:%S'))

                # 【【【修复 2：反序列化 JSON 字符串】】】
                features = row['features']
                if features and isinstance(features, (str, bytes)):
                    features = json.loads(features)

                if not features:  # features 现在是 dict 或 None
                    continue
                # 【【【修复 2 结束】】】

                rms_data.append(features.get('RMS'))
                kurtosis_data.append(features.get('Kurtosis'))
                temp_data.append(features.get('Temperature'))
                voltage_data.append(features.get('Voltage'))
            except Exception as e:
                print(f"警告：处理图表数据时跳过一条记录: {e}")

        processed_data = {
            "labels": labels, "rms": rms_data, "kurtosis": kurtosis_data,
            "temp": temp_data, "voltage": voltage_data
        }

        emit('history_data', processed_data)
        print("✅ [图表] 历史数据已发送到客户端。")

    except Exception as e:
        logging.exception("❌ [Error] 处理历史查询时失败:")
        emit('history_data', {'error': f'查询失败: {str(e)}'})

# --- 4.3 【【【DB-修改：AI 助手 (V2)】】】 ---


@socketio.on('ask_ai_assistant')
def handle_ai_query(data):
    """
    【【【修复 2：反序列化 JSON 字段】】】
    【【【多设备支持：从context中获取设备ID】】】
    """
    global latest_data_packets, latest_rul_data_dict
    question = data.get('question')
    context = data.get('context', {})
    time_range_context = context.get('timeRange')
    # 【【【多设备支持：获取设备ID，默认DLS-001】】】
    device_id = context.get('device_id', 'DLS-001')

    if not question:
        emit('ai_assistant_response', {'answer': '抱歉，我没有收到您的问题。'})
        return
    if DEEPSEEK_API_KEY == 'sk-2fa792921ff74eeca4c80b67070163b4a1':
        emit('ai_assistant_response', {
            'answer': '抱歉，AI 助手尚未准备就绪（未配置 API 密钥）。'})
        return

    print(f"▶️ 收到 AI 提问: {question} (上下文: {context})")

    cursor = None

    # -----------------------------------------------------------------
    # === 分支 A：分析特定历史时段 ===
    # -----------------------------------------------------------------
    if time_range_context:
        try:
            print(f"🤖 AI 正在分析历史时段: {time_range_context}")
            start_dt = datetime.fromisoformat(time_range_context['start'])
            end_dt = datetime.fromisoformat(time_range_context['end'])
            start_ts = start_dt.timestamp()
            end_ts = end_dt.timestamp()

            historical_summary = {}
            alarms_found = []
            relevant_records = []

            sql = "SELECT features, fault_code, is_alarm FROM logs WHERE timestamp BETWEEN %s AND %s AND device_id = %s AND features IS NOT NULL ORDER BY timestamp ASC"

            conn = get_db_conn()
            if conn is None:
                raise Exception("无法连接到数据库。")
            cursor = conn.cursor(dictionary=True)
            cursor.execute(sql, (start_ts, end_ts, device_id))
            rows = cursor.fetchall()

            if not rows:
                emit('ai_assistant_response', {
                     'answer': '抱歉，您所查询的指定历史时段内没有任何有效的数据记录。'})
                return

            for row in rows:
                try:
                    # 【【【修复 2a：反序列化 JSON 字符串 (历史分支)】】】
                    features_dict = row['features']
                    if features_dict and isinstance(features_dict, (str, bytes)):
                        features_dict = json.loads(features_dict)
                    # 【【【修复 2a 结束】】】

                    if features_dict and all(k in features_dict for k in FEATURES_COLS):
                        relevant_records.append(features_dict)

                    if row['is_alarm'] or row['fault_code'] == 'LOW_CONF':
                        alarms_found.append({
                            'fault_code': row['fault_code'],
                            'is_alarm': bool(row['is_alarm'])
                        })
                except Exception:
                    pass  # 跳过损坏的记录

            if not relevant_records:
                emit('ai_assistant_response', {
                     'answer': '抱歉，您所查询的指定历史时段内的数据特征值均无效。'})
                return

            # ... (后续的统计与 Prompt 构建逻辑不变) ...
            df = pd.DataFrame(relevant_records)
            stats_cols = ['RMS', 'Kurtosis', 'Temperature']
            df_stats = df[stats_cols].apply(pd.to_numeric, errors='coerce')
            historical_summary = {
                "data_points_in_query": len(df),
                "mean_values": df_stats.mean().round(4).to_dict(),
                "max_values": df_stats.max().round(4).to_dict(),
                "min_values": df_stats.min().round(4).to_dict()
            }

            context_summary = {
                "A_查询时段": {
                    "start": start_dt.strftime('%Y-%m-%d %H:%M:%S'),
                    "end": end_dt.strftime('%Y-%m-%d %H:%M:%S')
                },
                "B_时段统计摘要": historical_summary,
                "C_时段内发生的警报或提示": alarms_found[:20]
            }

            system_prompt = (
                "你是 '得鹿山科技' 的一名**历史数据分析师**。\n"
                "你的任务是基于我提供的 JSON 格式的【历史时段数据摘要】，用专业、简洁、友好的中文回答用户的问题。\n"
                "规则：\n"
                "1. **专注历史**：你正在分析一个**固定的历史时间段** (`A_查询时段`)。你**禁止**提及任何“实时”、“当前”或“最新”的数据，因为你无法访问它们。\n"
                "2. **分析统计**：当用户问“趋势如何”、“是否严重”，你必须使用 `B_时段统计摘要` (均值、最大值) 来回答。\n"
                "3. **分析警报**：当用户问“发生了什么”、“有多少次警报”，你必须使用 `C_时段内发生的警报或提示` 来回答。\n"
                "4. **使用Markdown**：请使用 Markdown 格式化你的回答。"
            )

            user_prompt = (
                f"【历史时段数据摘要】:\n"
                f"```json\n{context_summary}\n```\n\n"
                f"【用户的问题】:\n{question}\n\n"
                f"请严格根据上述【历史时段数据摘要】，回答用户的问题。"
            )

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}'
            }
            payload = {
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "stream": False
            }

            response = requests.post(
                DEEPSEEK_API_URL, headers=headers, json=payload, timeout=20)
            response.raise_for_status()

            response_json = response.json()
            ai_answer = response_json['choices'][0]['message']['content']

            emit('ai_assistant_response', {'answer': ai_answer})
            print(f"✅ AI (历史) 回答已发送。")

        except requests.exceptions.HTTPError as http_err:
            print(f"❌ HTTP 错误 (历史): {http_err}")
            emit('ai_assistant_response', {
                'answer': f'抱歉，调用 AI 服务分析历史数据失败 (HTTP {http_err.response.status_code})。'})
        except Exception as e:
            logging.exception("❌ [Error] 处理 AI (历史) 问答时失败:")
            emit('ai_assistant_response', {
                'answer': f'抱歉，分析历史数据时服务器内部发生错误: {str(e)}'})
        finally:
            if cursor:
                cursor.close()

    # -----------------------------------------------------------------
    # === 分支 B：分析实时状态 (即原有的逻辑) ===
    # -----------------------------------------------------------------
    else:
        # 【【【多设备支持：获取指定设备的最新数据】】】
        latest_data_packet = latest_data_packets.get(device_id)
        latest_rul_data = latest_rul_data_dict.get(device_id, {})

        if not latest_data_packet:
            emit('ai_assistant_response', {
                'answer': f'抱歉，AI 助手尚未准备就绪（设备 {device_id} 可能未收到数据）。'})
            return

        print(f"🤖 AI 正在分析实时状态（设备: {device_id}）...")
        try:
            historical_summary = {}
            MAX_AI_STATS_POINTS = 5000

            try:
                # 【【【多设备支持：查询指定设备的历史数据】】】
                sql = "SELECT features FROM logs WHERE device_id = %s AND features IS NOT NULL ORDER BY timestamp DESC LIMIT %s"
                relevant_records = []

                conn = get_db_conn()
                if conn is None:
                    raise Exception("无法连接到数据库。")
                cursor = conn.cursor(dictionary=True)
                cursor.execute(sql, (device_id, MAX_AI_STATS_POINTS))
                rows = cursor.fetchall()

                for row in rows:
                    try:
                        # 【【【修复 2b：反序列化 JSON 字符串 (实时分支的历史摘要)】】】
                        features_dict = row['features']
                        if features_dict and isinstance(features_dict, (str, bytes)):
                            features_dict = json.loads(features_dict)
                        # 【【【修复 2b 结束】】】

                        if features_dict and all(k in features_dict for k in FEATURES_COLS):
                            relevant_records.append(features_dict)
                    except Exception:
                        pass

                if len(relevant_records) > 10:
                    df = pd.DataFrame(relevant_records)
                    stats_cols = ['RMS', 'Kurtosis', 'Temperature']
                    df_stats = df[stats_cols].apply(
                        pd.to_numeric, errors='coerce')
                    historical_summary = {
                        "data_points_in_db_query": len(df),
                        "mean_values": df_stats.mean().round(4).to_dict(),
                        "max_values": df_stats.max().round(4).to_dict(),
                        "min_values": df_stats.min().round(4).to_dict()
                    }
                else:
                    historical_summary = {"status": "正在收集合适的历史数据..."}

            except Exception as e:
                logging.warning(f"AI 助手计算历史统计时出错（设备: {device_id}）: {e}")
                historical_summary = {"error": f"计算历史统计失败: {str(e)}"}
            finally:
                if cursor:
                    cursor.close()
            # --- 【【【DB-修改结束】】】 ---

            # ... (后续的统计与 Prompt 构建逻辑不变) ...
            current_status_summary = {
                "设备ID": latest_data_packet.get('deviceID'),
                "A_最新状态": {
                    "时间戳": datetime.fromtimestamp(latest_data_packet.get('timestamp')).strftime('%Y-%m-%d %H:%M:%S'),
                    "实时特征值": latest_data_packet.get('features'),
                    "SVM诊断结果": {
                        "预测状态": latest_data_packet.get('prediction'),
                        "置信度": f"{latest_data_packet.get('score', 0) * 100:.2f}%",
                        "是否报警": latest_data_packet.get('is_alarm'),
                        "故障编号": latest_data_packet.get('fault_code'),
                        "触发报警的特征": latest_data_packet.get('triggered_by'),
                    },
                    "LSTM预测结果": {
                        "剩余使用寿命(RUL)": f"{latest_rul_data.get('rul'):.0f} 周期" if latest_rul_data.get('rul') is not None else "N/A",
                        "RUL预测状态": latest_rul_data.get('status')
                    },
                    "当前诊断建议": latest_data_packet.get('suggestions', ['无'])
                },
                "B_历史趋势摘要": historical_summary
            }

            system_prompt = (
                "你是 '得鹿山科技智能诊断助手'。\n"
                "你的任务是基于我提供的 JSON 格式的【设备数据摘要】，用专业、简洁、友好的中文回答用户的问题。\n"
                "【设备数据摘要】包含两部分：\n"
                "1. `A_最新状态`：设备在**刚刚**的瞬时状态（特征、诊断、RUL）。\n"
                "2. `B_历史趋势摘要`：设备在**过去一段时间**（最多5000个点）的特征统计（平均值、最大值、最小值）。\n"
                "规则：\n"
                "1. **严格基于数据**：你**只能**使用我提供的摘要信息来回答，不要编造。\n"
                "2. **区分“最新”与“历史”**：当用户问“现在怎么样？”或“RUL多少？”，你应主要使用 `A_最新状态` 回答。当用户问“最近趋势如何？”、“是否在恶化？”或“平均值多少？”，你必须使用 `B_历史趋势摘要` 来回答，并通过比较 'mean_values'/'max_values' 和 `A_最新状态` 中的 '实时特征值' 来判断趋势。\n"
                "3. **解释依据**：当被问到“为什么报警”，你要重点提及 `A_最新状态` 中的 '预测状态'、'置信度' 和 '触发报警的特征'。\n"
                "4. **使用Markdown**：请使用 Markdown 格式化你的回答，例如使用**粗体**来强调关键信息。"
            )

            user_prompt = (
                f"【设备数据摘要】:\n"
                f"```json\n{current_status_summary}\n```\n\n"
                f"【用户的问题】:\n{question}\n\n"
                f"请根据上述摘要（同时考虑A和B两部分），回答用户的问题。"
            )

            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {DEEPSEEK_API_KEY}'
            }
            payload = {
                "model": "deepseek-chat",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "stream": False
            }

            response = requests.post(
                DEEPSEEK_API_URL, headers=headers, json=payload, timeout=20)
            response.raise_for_status()

            response_json = response.json()
            ai_answer = response_json['choices'][0]['message']['content']

            emit('ai_assistant_response', {'answer': ai_answer})
            print(f"✅ AI (实时) 回答已发送。")

        except requests.exceptions.HTTPError as http_err:
            print(f"❌ HTTP 错误: {http_err}")
            try:
                err_detail = http_err.response.json()
            except:
                err_detail = http_err.response.text
            print(f"❌ 错误详情: {err_detail}")
            emit('ai_assistant_response', {
                'answer': f'抱歉，调用 AI 服务失败 (HTTP {http_err.response.status_code})，请检查 API 密钥或网络。\n详情: {err_detail}'})
        except Exception as e:
            logging.exception("❌ [Error] 处理 AI (V2) 问答时失败:")
            emit('ai_assistant_response', {
                'answer': f'抱歉，处理您的请求时服务器内部发生错误: {str(e)}'})
        finally:
            pass


# --- 4.3 (其他 AI 函数) (不变) ---


@socketio.on('get_detailed_repair_advice')
def handle_detailed_advice(data):
    global latest_data_packets, latest_rul_data_dict
    device_id = data.get('device_id', 'DLS-001')  # 【【【多设备支持：获取设备ID】】】
    latest_data_packet = latest_data_packets.get(device_id)
    latest_rul_data = latest_rul_data_dict.get(device_id, {})

    if not latest_data_packet or DEEPSEEK_API_KEY == 'sk-2fa792921ff74eeca4c80b67070163b41':
        emit('ai_detailed_advice_response', {
             'advice': f'抱歉，AI 助手尚未准备就绪（设备 {device_id} 可能未收到数据或未配置 API 密钥）。'})
        return

    current_fault = latest_data_packet.get('prediction', 'Healthy')
    if current_fault == 'Healthy':
        emit('ai_detailed_advice_response', {
            'advice': f'设备 {device_id} 当前状态**健康**，无需维修建议。'})
        return

    print(f"▶️ 收到 AI 维修建议请求: 针对 {current_fault} (设备: {device_id})")

    try:
        ai_advice = _generate_ai_fault_report(
            latest_data_packet, latest_rul_data)

        if ai_advice:
            emit('ai_detailed_advice_response', {'advice': ai_advice})
            print(f"✅ AI (手动) 维修建议已发送。")
        else:
            emit('ai_detailed_advice_response', {
                 'advice': '抱歉，AI 服务在生成建议时出错，请查看服务器日志。'})

    except Exception as e:
        logging.exception("❌ [Error] 处理 AI (手动) 维修建议时失败:")
        emit('ai_detailed_advice_response', {
             'advice': f'抱歉，服务器内部发生错误: {str(e)}'})


@socketio.on('get_future_prognosis')
def handle_future_prognosis(data):
    global latest_data_packets, latest_rul_data_dict
    device_id = data.get('device_id', 'DLS-001')  # 【【【多设备支持：获取设备ID】】】
    latest_data_packet = latest_data_packets.get(device_id)
    latest_rul_data = latest_rul_data_dict.get(device_id, {})

    if not latest_data_packet or not latest_rul_data or DEEPSEEK_API_KEY == 'sk-2fa792921ff74eeca4c80b67070163b41':
        emit('ai_prognosis_response', {
             'prognosis': f'抱歉，AI 预后功能尚未准备就绪（设备 {device_id} 需等待 RUL 首次成功预测后）。'})
        return

    if latest_rul_data.get('rul') is None:
        emit('ai_prognosis_response', {
             'prognosis': f'正在收集中...（{latest_rul_data.get("status", "N/A")}）。请稍后再试。'})
        return

    print(f"▶️ 收到 AI 未来预后请求（设备: {device_id}）...")

    try:
        context_summary = {
            "设备ID": latest_data_packet.get('deviceID'),
            "当前SVM诊断状态": latest_data_packet.get('prediction', 'Healthy'),
            "当前报警状态": "是" if latest_data_packet.get('is_alarm') else "否",
            "当前实时特征值": latest_data_packet.get('features'),
            "LSTM预测剩余寿命(RUL)": f"{latest_rul_data.get('rul'):.0f} 周期",
            "RUL预测状态": latest_rul_data.get('status')
        }

        system_prompt = (
            "你是 '得鹿山科技' 的一名**高级数据分析师 (Senior Data Analyst)**，专注于预测性维护。\n"
            "你的任务是基于我提供的 JSON 格式的【设备状态与RUL摘要】，为管理人员生成一份**简洁、专业、面向未来**的设备预后（Prognosis）报告。\n"
            "规则：\n"
            "1. **基于RUL**：你的分析必须**强相关**于提供的 '预测剩余寿命(RUL)' 值。\n"
            "2. **结构清晰**：你的回答必须使用 Markdown 格式，并包含以下几个部分：\n"
            "   - `### 📈 1. 综合状态评估` (一句话总结当前健康度)\n"
            "   - `### 🔮 2. 短期（未来10% RUL）展望` (例如：状态是否会快速恶化？需要关注哪些特征？)\n"
            "   - `### ⏳ 3. 长期（接近RUL末期）规划` (例如：可能的最终失效模式？应提前多久准备大修或备件？)\n"
            "   - `### ⚠️ 4. 核心风险提示` (例如：当前最大的风险是过热还是振动？)\n"
            "3. **结合诊断**：如果 '当前SVM诊断状态' 不是 'Healthy'，你必须在报告中**重点说明**该故障对 RUL 的加速影响。\n"
            "4. **简洁易懂**：面向管理人员，避免过多技术术语，重点是**结论和建议**。"
        )

        user_prompt = (
            f"【设备状态与RUL摘要】:\n"
            f"```json\n{context_summary}\n```\n\n"
            f"请根据上述摘要，生成预后报告。"
        )

        headers = {'Content-Type': 'application/json',
                   'Authorization': f'Bearer {DEEPSEEK_API_KEY}'}
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ]
        }

        response = requests.post(
            DEEPSEEK_API_URL, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        ai_answer = response.json()['choices'][0]['message']['content']

        emit('ai_prognosis_response', {'prognosis': ai_answer})
        print(f"✅ AI 预后报告已发送。")

    except requests.exceptions.HTTPError as http_err:
        logging.error(f"❌ AI 预后 API 错误: {http_err}")
        emit('ai_prognosis_response', {
             'prognosis': f'抱歉，调用 AI 服务失败 (HTTP {http_err.response.status_code})。'})
    except Exception as e:
        logging.exception("❌ [Error] 处理 AI 预后时失败:")
        emit('ai_prognosis_response', {'prognosis': f'抱歉，服务器内部发生错误: {str(e)}'})


# --- 4.4 【【【DB-修改：手动日志提报】】】 ---


@socketio.on('submit_manual_log')
def handle_manual_log(data):
    """
    (此函数在 v1 中已正确使用 json.dumps()，无需修改)
    """
    try:
        print(f"▶️ 收到手动日志提报: {data}")
        fault_code = data.get('code')
        description = data.get('description')
        if not fault_code or not description:
            print("❌ 手动日志无效：缺少 code 或 description")
            return

        fault_name = "未知故障"
        if fault_code == 'OTHER':
            fault_name = "其他 (手动提报)"
        else:
            for name, info in FAULT_DATABASE.items():
                if info['code'] == fault_code:
                    fault_name = name.replace('_', ' ')
                    break

        # 【【【多设备支持：从请求中获取设备ID】】】
        device_id = data.get('device_id', 'DLS-001')

        full_data_packet = {
            'deviceID': device_id,  # 【【【多设备支持：使用请求中的设备ID】】】
            'prediction': fault_name,
            'fault_code': fault_code,
            'score': 1.00,
            'is_alarm': True,
            'triggered_by': ['手动提报'],
            'timestamp': datetime.now().timestamp(),
            'features': {'RMS': 'N/A', 'Kurtosis': 'N/A', 'Temperature': 'N/A', 'Voltage': 'N/A'},
            'suggestions': [f"<strong>维修人员手动提报:</strong> {description}"],
            'ack_info': {'status': 'Pending', 'user': None, 'time': None}
        }

        cursor = None
        try:
            sql = """
            INSERT INTO logs 
                (timestamp, device_id, prediction, fault_code, score, is_alarm, 
                 features, suggestions, triggered_by, ack_info)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            params = (
                full_data_packet['timestamp'],
                full_data_packet['deviceID'],
                full_data_packet['prediction'],
                full_data_packet['fault_code'],
                full_data_packet['score'],
                1,  # is_alarm
                json.dumps(full_data_packet['features']),
                json.dumps(full_data_packet['suggestions']),
                json.dumps(full_data_packet['triggered_by']),
                json.dumps(full_data_packet['ack_info'])
            )

            conn = get_db_conn()
            if conn is None:
                raise Exception("无法连接到数据库。")
            cursor = conn.cursor()
            cursor.execute(sql, params)
            conn.commit()

            print(f"✅ 手动日志 {fault_code} 已存入数据库。")
        except Exception as db_e:
            logging.exception(f"❌ [DB Error] 存入手动日志失败:")
            conn = get_db_conn()
            if conn:
                conn.rollback()
        finally:
            if cursor:
                cursor.close()

        broadcast_packet = {
            'time': datetime.now().strftime('%H:%M:%S'),
            'device': full_data_packet['deviceID'],
            'status': f"{fault_code} (手动)",
            'details': description,
            'fullData': full_data_packet
        }

        socketio.emit('new_manual_log', broadcast_packet)
        print(f"✅ 手动日志 {fault_code} 已广播。")

    except Exception as e:
        logging.exception("❌ [Error] 处理手动日志时失败:")


# --- 4.5 【【【DB-修改：告警确认 (V2 - 包含反馈)】】】 ---
@socketio.on('ack_alarm')
def handle_ack_alarm(data):
    """
    (此函数在 v1 中已正确使用 json.dumps()，无需修改)
    """
    report_id_str = data.get('report_id')
    user_name = data.get('user', 'Unknown')
    feedback = data.get('feedback')
    corrected_code = data.get('corrected_fault_code')
    corrected_desc = data.get('corrected_description')

    if not report_id_str:
        print("❌ 收到无效的 'ack_alarm' 请求：缺少 report_id")
        return

    try:
        report_id_float = float(report_id_str)
    except ValueError:
        print(f"❌ 'ack_alarm' 错误：report_id '{report_id_str}' 无法转换为 float。")
        return

    print(f"▶️ 收到来自 {user_name} 的告警确认 (含反馈): {report_id_float}")

    ack_payload = {
        'status': '已确认',
        'user': user_name,
        'time': datetime.now().isoformat(),
        'feedback': feedback,
        'corrected_fault_code': corrected_code,
        'corrected_description': corrected_desc
    }

    sql = "UPDATE logs SET ack_info = %s WHERE timestamp = %s"

    cursor = None
    try:
        conn = get_db_conn()
        if conn is None:
            raise Exception("无法连接到数据库。")

        cursor = conn.cursor()
        cursor.execute(sql, (json.dumps(ack_payload),
                       report_id_float))
        conn.commit()

        if cursor.rowcount > 0:
            print(
                f"✅ [DB] 记录 {report_id_float} 已更新为 '已确认' (含反馈), 确认人: {user_name}")
            emit('alarm_updated', {
                'report_id': report_id_str,
                'ack_info': ack_payload
            }, broadcast=True)
        else:
            print(
                f"⚠️ 'ack_alarm' 警告：在数据库中未找到 report_id {report_id_float}")

    except Exception as e:
        logging.exception(f"❌ [DB Error] 更新 'ack_info' 时出错: {e}")
        conn = get_db_conn()
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()


# --- 【【【DB-修改：分页与筛选 (V3.1)】】】 ---
@socketio.on('get_history_logs')
def handle_get_history_logs(data):
    """
    【【【修复 2：反序列化 JSON 字段】】】
    """
    try:
        page = int(data.get('page', 1))
        limit = int(data.get('limit', 20))
        filters = data.get('filters', {})

        print(
            f"▶️ [分页] 收到历史日志请求: Page={page}, Limit={limit}, Filters={filters}")

        base_query = "FROM logs"
        conditions = []
        params = []

        start_date_str = filters.get('start_date')
        end_date_str = filters.get('end_date')
        if start_date_str:
            start_ts = datetime.combine(datetime.fromisoformat(
                start_date_str), time.min).timestamp()
            conditions.append("timestamp >= %s")
            params.append(start_ts)
        if end_date_str:
            end_ts = datetime.combine(datetime.fromisoformat(
                end_date_str), time.max).timestamp()
            conditions.append("timestamp <= %s")
            params.append(end_ts)

        fault_code = filters.get('fault_code')
        if fault_code:
            conditions.append("fault_code = %s")
            params.append(fault_code)

        # 【【【多设备支持：添加设备ID过滤】】】
        device_id_filter = filters.get('device_id')
        if device_id_filter:
            conditions.append("device_id = %s")
            params.append(device_id_filter)

        alarm_only = filters.get('alarm_only', False)
        if alarm_only:
            conditions.append("(is_alarm = 1 OR fault_code = 'LOW_CONF')")

        where_clause = ""
        if conditions:
            where_clause = " WHERE " + " AND ".join(conditions)

        total_items = 0
        total_pages = 0
        page_logs_rows = []

        cursor = None
        try:
            conn = get_db_conn()
            if conn is None:
                raise Exception("无法连接到数据库。")

            cursor = conn.cursor(dictionary=True)
            count_sql = "SELECT COUNT(id) as total " + \
                base_query + where_clause

            cursor.execute(count_sql, tuple(params))
            total_items = cursor.fetchone()['total']
            total_pages = math.ceil(total_items / limit)

            offset = (page - 1) * limit
            data_sql = "SELECT * " + base_query + where_clause + \
                " ORDER BY timestamp DESC LIMIT %s OFFSET %s"

            query_params = tuple(params + [limit, offset])

            cursor.execute(data_sql, query_params)
            page_logs_rows = cursor.fetchall()

        except Exception as e:
            logging.exception(f"❌ [DB Error] 查询分页日志时失败:")
            emit('history_logs_page', {'error': f'数据库查询失败: {e}', 'logs': []})
            return
        finally:
            if cursor:
                cursor.close()

        formatted_logs = []
        for row in page_logs_rows:
            record = row

            # 【【【修复 2：反序列化所有 JSON 字符串】】】
            try:
                if record['features'] and isinstance(record['features'], (str, bytes)):
                    record['features'] = json.loads(
                        record.get('features', '{}'))
                if record['suggestions'] and isinstance(record['suggestions'], (str, bytes)):
                    record['suggestions'] = json.loads(
                        record.get('suggestions', '[]'))
                if record['triggered_by'] and isinstance(record['triggered_by'], (str, bytes)):
                    record['triggered_by'] = json.loads(
                        record.get('triggered_by', '[]'))
                if record['ack_info'] and isinstance(record['ack_info'], (str, bytes)):
                    record['ack_info'] = json.loads(
                        record.get('ack_info', 'null'))
            except json.JSONDecodeError as json_e:
                print(f"历史分页跳过一条记录，JSON 解析失败: {json_e}")
                continue
            # 【【【修复 2 结束】】】

            record_time = datetime.fromtimestamp(record.get(
                'timestamp', 0)).strftime('%Y-%m-%d %H:%M:%S')

            status = record.get('fault_code', 'N/A')
            if record.get('is_alarm'):
                triggered_by = record.get('triggered_by', [])
                if triggered_by and '手动提报' in triggered_by:
                    status = f"{status} (手动)"
                else:
                    status = f"{status} 故障"
            elif status == 'LOW_CONF':
                status = "提示"
            else:
                status = "正常"

            details = record.get('prediction', 'N/A')
            triggered_by = record.get('triggered_by', [])

            if triggered_by and '手动提报' in triggered_by:
                try:
                    suggestions = record.get('suggestions', [])  # 已经是 list
                    if suggestions:
                        details = suggestions[0].replace(
                            '<strong>维修人员手动提报:</strong>', '').strip()
                    else:
                        details = "手动提报 (详情丢失)"
                except:
                    details = "手动提报 (详情解析失败)"

            formatted_logs.append({
                'time': record_time,
                'device': record.get('device_id', 'DLS-001'),
                'status': status,
                'details': details,
                'fullData': record  # 包含 'ack_info' 等的完整数据包
            })

        emit('history_logs_page', {
            'logs': formatted_logs,
            'current_page': page,
            'total_pages': total_pages,
            'total_items': total_items,
        })
        print(f"✅ [分页] 已发送历史日志: Page {page}/{total_pages} (共 {total_items} 条)")

    except Exception as e:
        logging.exception("❌ [Error] 处理 'get_history_logs' 失败:")
        emit('history_logs_page', {'error': str(e), 'logs': []})


@socketio.on('get_traceability_report')
def handle_traceability_query(data):
    """
    【【【修复 2, 3, 4：JSON, Datetime, 和设备映射】】】
    """
    batch_id = data.get('batch_id')
    if not batch_id:
        emit('traceability_report_data', {'error': '必须提供批次号 (batch_id)。'})
        return

    print(f"▶️ [溯源] 收到批次号查询: {batch_id}")

    conn = None
    cursor = None

    try:
        conn = get_db_conn()
        if conn is None:
            raise Exception("无法连接到数据库。")

        cursor = conn.cursor(dictionary=True)

        # --- 步骤 1: 直接查询我们创建的视图 ---
        sql = """
        SELECT * FROM traceability_report_view 
        WHERE batch_id = %s
        ORDER BY start_time;
        """

        cursor.execute(sql, (batch_id,))
        production_logs_raw = cursor.fetchall()

        if not production_logs_raw:
            emit('traceability_report_data', {
                 'error': f'未找到批次号为 {batch_id} 的生产记录。'})
            return

        # 【【【修复 3：将 datetime 转换为字符串】】】
        production_logs = []
        for log in production_logs_raw:
            if log.get('start_time'):
                log['start_time'] = log['start_time'].isoformat()
            if log.get('end_time'):
                log['end_time'] = log['end_time'].isoformat()
            production_logs.append(log)
        # 【【【修复 3 结束】】】

        # --- 步骤 2: 查询相关的设备监控数据 (PdM 数据) ---
        all_device_logs = []
        for log in production_logs:  # <-- 使用修复后的 list

            # 检查时间是否存在，如果不存在则无法查询
            if not log.get('start_time') or not log.get('end_time'):
                continue

            start_ts = datetime.fromisoformat(log['start_time']).timestamp()
            end_ts = datetime.fromisoformat(log['end_time']).timestamp()
            equipment_id = log['equipment_id']

            # 【【【修复 4：使用动态设备 ID 映射】】】
            pdm_device_id = MES_TO_PDM_DEVICE_MAP.get(equipment_id)

            if not pdm_device_id:
                print(f"⚠️ [溯源警告] 找不到 {equipment_id} 的 PdM 设备映射，跳过查询。")
                continue
            # 【【【修复 4 结束】】】

            device_sql = """
                SELECT timestamp, features, prediction, fault_code, score, is_alarm, suggestions, triggered_by, ack_info
                FROM logs 
                WHERE device_id = %s AND timestamp BETWEEN %s AND %s 
                ORDER BY timestamp ASC
            """
            cursor.execute(device_sql, (pdm_device_id, start_ts, end_ts))
            device_logs_period_raw = cursor.fetchall()

            # 【【【DEMO 修改：创建一个临时列表来存放处理后(或伪造)的日志】】】
            processed_logs_for_period = []

            # 【【【修复 2：反序列化 PdM 日志中的 JSON 字符串】】】
            # 这个循环现在只处理数据库中查到的“真实”日志
            for row in device_logs_period_raw:
                try:
                    if row['features'] and isinstance(row['features'], (str, bytes)):
                        row['features'] = json.loads(row.get('features', '{}'))
                    if row['suggestions'] and isinstance(row['suggestions'], (str, bytes)):
                        row['suggestions'] = json.loads(
                            row.get('suggestions', '[]'))
                    if row['triggered_by'] and isinstance(row['triggered_by'], (str, bytes)):
                        row['triggered_by'] = json.loads(
                            row.get('triggered_by', '[]'))
                    if row['ack_info'] and isinstance(row['ack_info'], (str, bytes)):
                        row['ack_info'] = json.loads(
                            row.get('ack_info', 'null'))

                    # 将处理好的“真实”日志添加到临时列表
                    processed_logs_for_period.append(row)

                except json.JSONDecodeError:
                    print(f"溯源跳过一条记录，JSON 解析失败")
                    continue
            # 【【【修复 2 结束】】】

            # --- 【【【DEMO 演示：如果找不到真实数据，则生成虚假数据】】】 ---
            # 检查临时列表是否为空（即数据库没查到任何数据）
            if not processed_logs_for_period:
                # 触发虚假数据生成
                fake_logs = _generate_fake_pdm_logs(
                    pdm_device_id,
                    start_ts,
                    end_ts,
                    num_logs=5  # 生成5条演示数据
                )
                # 将虚假数据添加到临时列表
                processed_logs_for_period.extend(fake_logs)
            # --- 【【【DEMO 演示结束】】】 ---

            # 将这个工序的日志（无论是真实的还是虚假的）添加到总列表中
            all_device_logs.extend(processed_logs_for_period)

        # --- 步骤 3: 整合数据并返回 ---
        full_report = {
            'production_info': production_logs,    # 包含 ISO 字符串
            'device_pdm_logs': all_device_logs     # 包含 Python 字典
        }

        # --- 【【【修复 5：在 emit 之前清理数据】】】 ---
        # 使用辅助函数将所有 Decimal 转换为 float，并将所有 datetime 转换为 str
        safe_full_report = convert_to_json_safe(full_report)
        # --- 【【【修复 5 结束】】】 ---

        emit('traceability_report_data', safe_full_report)  # 【【【修改：发送清理后的版本】】】
        print(f"✅ [溯源] 已发送批次 {batch_id} 的完整报告。")

    except Exception as e:
        logging.exception(f"❌ [溯源 Error] 处理批次查询 {batch_id} 时失败:")
        emit('traceability_report_data', {'error': f'服务器内部错误: {str(e)}'})
    finally:
        if cursor:
            cursor.close()
# ==================================================
# === 5. 程序入口
# ==================================================


if __name__ == '__main__':
    print(f"=========================================")
    print(f" Flask-SocketIO 智能诊断服务器 (V3.1 - MySQL) ")
    print(f"=========================================")
    print(f"⏳ 正在启动...")
    print(f"▶️ MATLAB 应发送 POST 请求到: http://<你的服务器IP>:5000/data")
    print(f"▶️ 网页客户端应访问: http://<你的服务器IP>:5000")
    print(f"-----------------------------------------")
    logging.basicConfig(level=logging.INFO,
                        format='%(asctime)s - %(levelname)s - %(message)s')

    socketio_run_kwargs = {
        'host': '0.0.0.0',
        'port': int(os.environ.get('PORT', 5000)),
        'debug': False,
        'use_reloader': False  # 必须为 False
    }

    socketio.run(app, **socketio_run_kwargs)
