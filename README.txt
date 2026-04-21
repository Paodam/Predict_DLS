# 机械设备实时故障诊断与RUL预测系统

本项目是一个用于机械设备健康监测的实时系统。它包含一个 Python 模拟客户端、一个 Flask 后端服务器和一个 H5 动态网页前端。

系统通过一个 Python 客户端（`python调用模型和数据集.py`）模拟设备传感器（振动、温度、电压等）数据的生成，该客户端**在本地使用 SVM 模型进行实时故障诊断**，并将诊断结果与原始特征一同发送到 Flask 后端服务器。

服务器（`转发器集成RUL.py`）负责：
1.  接收数据并使用 **LSTM (Keras/TensorFlow) 模型进行剩余使用寿命 (RUL) 预测**。
2.  通过 Socket.IO 将诊断结果和 RUL 预测结果实时推送到 Web 仪表盘。
3.  在检测到故障警报时，通过 PushPlus 发送通知。

## 📍 主要功能

* **实时数据模拟 (客户端):** `python调用模型和数据集.py` 脚本从 `simulatedMultiSourceData.npz` 加载数据，提取 RMS、峭度等特征。
* **故障诊断 (客户端):** 客户端在本地加载 SVM 模型 (`best_trained_model.joblib`) 和编码器 (`label_encoder.joblib`)，对模拟数据进行实时故障分类。
* **RUL 预测 (服务器):** 服务器接收数据流，并使用 Keras LSTM 模型 (`rul_lstm_model.keras`) 对一个30个时间步的序列窗口进行剩余使用寿命预测。
* **Web 动态仪表盘:** `logo.html` 提供了一个基于 TailwindCSS 和 Chart.js 的动态前端，实时显示特征值、诊断结果、RUL 预测健康度和历史日志。
* **报警与通知:** 服务器在检测到高置信度故障时，会通过 PushPlus API 发送 Markdown 格式的推送通知。
* **可配置阈值:** 可在网页的“系统配置”页面动态调整 RMS、温度等警报阈值。

## 📦 项目文件结构 (核心文件)

```
.
├── venv/                         # (Python 虚拟环境)
├── 转发器集成RUL.py                # 【核心】Flask-SocketIO 服务器 (包含 RUL 预测)
├── python调用模型和数据集.py         # 【核心】Python 客户端 (包含 SVM 诊断)
├── logo.html                     # 【核心】Web 前端仪表盘页面
├── requirements.txt              # 【核心】Python 依赖项列表
│
├── best_trained_model.joblib     # SVM 故障诊断模型 (客户端使用)
├── label_encoder.joblib          # SVM 标签编码器 (客户端使用)
│
├── rul_lstm_model.keras          # Keras LSTM RUL 预测模型 (服务器使用)
├── scaler_features.gz            # RUL 特征缩放器 (服务器使用)
├── scaler_rul.gz                 # RUL 目标缩放器 (服务器使用)
│
├── simulatedMultiSourceData.npz  # 客户端模拟数据源
│
├── 8故障.png                     # (前端引用的图片)
├── (其他图片...)
└── (其他模型文件如 .onnx, .pth)    # (本项目未使用的备份模型)
```

## 🚀 安装与设置

### 1. 创建并激活虚拟环境

为了避免包冲突，强烈建议使用 Python 虚拟环境。

```bash
# 1. 在项目根目录打开终端 (CMD 或 PowerShell)
# 2. 创建一个名为 venv 的虚拟环境
python -m venv venv

# 3. 激活虚拟环境
#    在 Windows CMD:
.\venv\Scripts\activate
#    在 Windows PowerShell:
.\venv\Scripts\Activate.ps1
#    在 macOS / Linux:
#    source venv/bin/activate

# 激活成功后，你的终端提示符前会出现 (venv)
```
```

### 2. 安装依赖

在**已激活**的 `(venv)` 环境中，运行：

```bash
# 如果你的 requirements.txt 包含中文注释并遇到 GBK 编码错误
# 请先运行: $env:PYTHONIOENCODING = "UTF-8"
# 或者，直接使用上面不含中文的精简版 requirements.txt

pip install -r requirements.txt
```


## 🏃‍♂️ 如何运行

您需要**打开两个**终端，并确保它们都**激活了虚拟环境** (`(venv)`)。

### 终端 1：启动 Flask 服务器

```bash
(venv) > python 转发器集成RUL.py
```
您应该会看到服务器启动，并提示 Keras 模型和缩放器加载成功。

### 终端 2：启动 Python 客户端 (模拟器)

```bash
(venv) > python python调用模型和数据集.py
```
您应该会看到客户端开始加载 SVM 模型，然后逐条生成数据、进行预测，并发送到服务器。

### 步骤 3：查看 Web 仪表盘

打开您的浏览器（推荐使用 Chrome 或 Edge），访问：

**`http://127.0.0.1:5000`**

您将看到 `logo.html` 渲染的动态仪表盘，数据会从客户端流经服务器，实时显示在网页上。

## 🛠️ 技术栈

* **后端:** Flask, Flask-SocketIO
* **机器学习:** TensorFlow/Keras, Scikit-learn, Joblib
* **数据处理:** Pandas, Numpy, Scipy
* **前端:** HTML5, TailwindCSS, Chart.js, Socket.IO-Client
* **通信:** Requests (HTTP Post), WebSocket