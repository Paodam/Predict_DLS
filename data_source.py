import joblib
import numpy as np
import pandas as pd
import requests
import time
import datetime
from scipy.stats import kurtosis as scipy_kurtosis


def rms(x):
    """計算 RMS (均方根)"""
    return np.sqrt(np.mean(x**2))


def kurtosis(x):
    """
    計算皮爾遜峭度 (Pearson's Kurtosis)。
    MATLAB 的 kurtosis() 默認返回 3 左右的值 (皮爾遜)。
    scipy.stats.kurtosis() 默認返回 0 左右的值 (費雪)。
    設置 fisher=False 使其與 MATLAB 匹配。
    """
    return scipy_kurtosis(x, fisher=False)


def run_monitoring_single_device(device_id, model, encoder, vibration_data, temperature_data, voltage_data, predictor_names, server_url, headers, start_index=0):
    """
    【【【多设备支持：单设备监控函数】】】
    为单个设备运行监控循环
    """
    i = start_index
    total_len = len(vibration_data)
    step_counter = 0

    while True:
        try:
            if i >= total_len:
                i = 0  # 循環使用數據
                step_counter = 0

            # --- 步驟 A: 模擬數據採集 ---
            current_time = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            print(f'[{device_id}] 時間: {current_time} - 第 {step_counter+1} 組數據')

            # 為不同設備添加一些隨機偏移，使數據略有差異
            device_offset = hash(device_id) % 100
            data_index = (i + device_offset) % total_len

            current_vibration = vibration_data[data_index]
            current_temp = temperature_data[data_index]
            current_voltage = voltage_data[data_index]

            # --- 步驟 B: 實時特徵提取 ---
            rms_val = rms(current_vibration)
            kur_val = kurtosis(current_vibration)
            # 為不同設備添加小的隨機變化
            import random
            temp_val = float(current_temp) + random.uniform(-1, 1)
            volt_val = float(current_voltage) + random.uniform(-0.5, 0.5)

            # --- 步驟 C: 進行預測 ---
            features_df = pd.DataFrame(
                [[rms_val, kur_val, temp_val, volt_val]],
                columns=predictor_names
            )

            prediction_encoded = model.predict(features_df)
            prediction_proba = model.predict_proba(features_df)
            prediction_label = encoder.inverse_transform(prediction_encoded)[0]
            confidence_score = np.max(prediction_proba)

            print(
                f'[{device_id}] 預測: {prediction_label} (置信度: {confidence_score*100:.2f}%)')

            # --- 步驟 D: 打包數據並發送到網頁 ---
            output_data = {
                'step': step_counter + 1,
                'deviceID': device_id,
                'features': {
                    'RMS': rms_val,
                    'Kurtosis': kur_val,
                    'Temperature': temp_val,
                    'Voltage': volt_val
                },
                'prediction': prediction_label,
                'score': confidence_score,
                'suggestions': []
            }

            # 發送數據
            try:
                response = requests.post(
                    server_url, json=output_data, headers=headers, timeout=10)
                if response.status_code == 200:
                    print(f'[{device_id}] 數據點 {step_counter+1} 已發送到伺服器。')
                else:
                    print(f'[{device_id}] !! 伺服器返回錯誤狀態: {response.status_code}')

            except requests.exceptions.RequestException as e:
                print(f'[{device_id}] !!! 錯誤: 無法連接到網頁伺服器 ({server_url})！')
                print(f'[{device_id}] 錯誤信息: {e}')
                break

            i += 1
            step_counter += 1
            time.sleep(6)  # 控制發送速率

        except KeyboardInterrupt:
            print(f'\n[{device_id}] --- 監控被用戶手動中斷。 ---')
            break
        except Exception as e:
            print(f'\n[{device_id}] --- 發生未預料的錯誤，監控中斷！---')
            print(f'[{device_id}] 錯誤信息: {e}')
            break


def run_monitoring():
    """
    【【【多设备支持：主监控函数】】】
    支持多设备同时监控
    """
    print('--- 啟動實時監控系統 (Python 智能診斷版 - 多設備支持) ---')

    # --- 1. 加載"大腦"和"模擬数据源" ---
    model_file = 'best_trained_model.joblib'
    encoder_file = 'label_encoder.joblib'
    data_file = 'simulatedMultiSourceData.npz'

    # 預測器名稱 (必須與訓練時一致)
    predictor_names = ['RMS', 'Kurtosis', 'Temperature', 'Voltage']

    # 加載模型 (在 'train_best_model.py' 中創建)
    try:
        model = joblib.load(model_file)
        encoder = joblib.load(encoder_file)
        print(f'成功加載預訓練模型 "{model_file}" 和編碼器。')
    except FileNotFoundError:
        print(f'!!! 錯誤：找不到模型文件 "{model_file}" 或 "{encoder_file}"。')
        print('請先運行 "train_best_model.py" (複現 new8.m 的腳本) 來生成模型。')
        return

    # 加載數據源 (在 'generate_simulated_data.py' 中創建)
    try:
        data = np.load(data_file, allow_pickle=True)
        vibration_data = data['vibrationData']
        temperature_data = data['temperatureData']
        voltage_data = data['voltageData']
        print(f'模擬數據源 "{data_file}" 已加載。\n')
    except FileNotFoundError:
        print(f'!!! 錯誤：找不到數據源文件 "{data_file}"。')
        print('請先運行 "generate_simulated_data.py" (複現 healthy20loop.m 的腳本)。')
        return

    # --- 2. 多設備配置 ---
    # 【【【多设备支持：定义要监控的设备列表】】】
    device_ids = ['DLS-001', 'DLS-002', 'DLS-003']  # 可以添加更多设备

    # 網頁發送配置
    server_url = 'http://127.0.0.1:5000/data'
    headers = {'Content-Type': 'application/json'}

    print(f'將連接到網頁伺服器: {server_url}')
    print(f'開始監控設備: {", ".join(device_ids)}\n')

    # --- 3. 為每個設備創建獨立的監控線程 ---
    import threading
    threads = []

    for device_id in device_ids:
        # 為每個設備創建不同的起始索引，使數據不同步
        start_index = hash(device_id) % len(vibration_data)

        thread = threading.Thread(
            target=run_monitoring_single_device,
            args=(device_id, model, encoder, vibration_data, temperature_data, voltage_data,
                  predictor_names, server_url, headers, start_index),
            daemon=True
        )
        thread.start()
        threads.append(thread)
        print(f'✅ 設備 {device_id} 監控線程已啟動')

        # 稍微延遲啟動下一個設備，避免同時發送請求
        time.sleep(2)

    print(f'\n--- 所有 {len(device_ids)} 個設備的監控線程已啟動 ---')
    print('按 Ctrl+C 停止監控...\n')

    # --- 4. 等待所有線程（主線程保持運行） ---
    try:
        for thread in threads:
            thread.join()
    except KeyboardInterrupt:
        print('\n--- 監控被用戶手動中斷。 ---')
        print('正在停止所有設備監控線程...')


# --- 主執行流程 ---
if __name__ == "__main__":
    run_monitoring()
