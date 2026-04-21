# 项目文件结构说明 (Project Structure Overview)

本文档详细说明了 `DLS_ycwh` 项目中各个文件和目录的作用。

## 📁 项目根目录 (Project Root)

| 文件名 | 类型 | 作用描述 |
| :--- | :--- | :--- |
| **`DLSycwh.py`** | Python | **核心入口文件**。这是 Flask Web 应用的主程序，负责启动 Web 服务器、处理 HTTP 请求、SocketIO 实时通信、集成 AI 诊断报告以及协调各个模块（数据库、模型、TSDB 等）。 |
| **`wsgi.py`** | Python | **生产环境部署入口**。用于在 Gunicorn 或 uWSGI 等 WSGI 服务器中运行 Flask 应用。它将 `app` 对象暴露为 `application`。 |
| **`data_source.py`** | Python | **数据模拟器**。用于模拟多台设备（DLS-001, DLS-002 等）的传感器数据（振动、温度、电压），并将其发送到 `DLSycwh.py` 服务器，用于开发和测试。 |
| **`create_traceability_view.py`** | Python | **数据库视图脚本**。用于在 MySQL 中创建 `traceability_report_view` 视图，该视图关联了工序报工、人员、工单和物料表，用于实现“瑕疵品溯源”功能。 |
| **`create_mes.sql`** | SQL | **MES 表结构脚本**。包含创建 MES（制造执行系统）相关数据库表（如工单、物料、人员、报工记录等）的 SQL 语句。 |
| **`logs.sql`** | SQL | **日志表结构脚本**。包含创建 `logs` 表的 SQL 语句，用于存储设备的实时运行日志和故障记录。 |
| **`requirements.txt`** | Text | **依赖列表**。列出了项目运行所需的 Python 库（如 flask, tensorflow, mysql-connector 等）。 |
| **`fault_library.json`** | JSON | **故障知识库**。存储了故障代码（如 F-001）对应的故障名称、描述和维修建议。系统会根据预测结果从中读取信息。 |
| **`logo.html`** | HTML | **前端页面**。项目的可视化大屏或主界面文件（具体视内容而定，通常包含实时数据显示和图表）。 |
| **`*.keras` / `*.joblib` / `*.gz`** | Binary | **AI 模型与数据文件**。<br>- `rul_lstm_model.keras`: 训练好的 LSTM 模型，用于预测剩余寿命 (RUL)。<br>- `best_trained_model.joblib`: 训练好的 SVM/分类模型，用于故障诊断。<br>- `scaler_*.gz`: 数据归一化/标准化工具，用于预处理输入数据。 |
| **`simulatedMultiSourceData.npz`** | Binary | **模拟数据集**。包含预生成的振动、温度等数据，供 `data_source.py` 读取并模拟实时流。 |

---

## 📂 服务器核心模块 (`dls_server/`)

该目录包含了 Flask 应用的后端逻辑模块，实现了代码的解耦和模块化。

| 文件名 | 作用描述 |
| :--- | :--- |
| **`config.py`** | **配置中心**。存放所有配置项，包括：<br>- 数据库连接信息 (MySQL)<br>- PushPlus 推送 Token<br>- DeepSeek AI API Key<br>- 报警阈值 (RMS, 温度等)<br>- 设备映射关系 (MES_TO_PDM_DEVICE_MAP) |
| **`db.py`** | **数据库管理**。封装了 MySQL 的连接获取 (`get_db_conn`)、关闭 (`close_db`) 和初始化 (`init_database`) 逻辑。 |
| **`tsdb_manager.py`** | **时序数据库管理**。封装了 InfluxDB 的连接和写入逻辑 (`write_sensor_data`)，用于存储高频传感器数据。 |
| **`tsdb_config.py`** | **TSDB 配置**。存放 InfluxDB 的连接 URL、Token、Org 和 Bucket 配置。 |
| **`model.py`** | **模型加载**。负责加载 LSTM 模型和相关的 Scaler 文件，提供全局模型对象。 |
| **`faults.py`** | **故障库管理**。提供加载 (`load_fault_library`) 和保存 (`save_fault_library`) 故障库 JSON 文件的函数，并处理线程安全。 |
| **`state.py`** | **状态管理**。定义了全局状态变量，如：<br>- `feature_buffers_rul`: 用于 RUL 预测的时间序列缓冲区<br>- `latest_data_packets`: 各设备最新的数据包<br>- `device_online_status`: 设备在线状态 |
| **`utils.py`** | **工具函数**。包含通用的辅助函数，例如 `convert_to_json_safe` (处理 Decimal 和 datetime 的 JSON 序列化)。 |

---

## 📊 数据流向简述

1.  **数据产生**: `data_source.py` 读取 `.npz` 数据，模拟传感器行为，通过 HTTP POST 发送数据到 `/data` 接口。
2.  **数据接收**: `DLSycwh.py` 接收数据。
3.  **数据处理**:
    *   调用 `tsdb_manager.py` 写入 InfluxDB (高频数据)。
    *   调用 `model.py` 中的模型进行 RUL 预测。
    *   根据 `config.py` 中的阈值判断是否报警。
4.  **数据存储**: 报警或状态变更时，通过 `db.py` 写入 MySQL `logs` 表。
5.  **数据展示**: 通过 SocketIO 实时推送到前端 (`logo.html`)。
6.  **智能研判**: 如果发生故障，触发后台任务调用 DeepSeek API 生成维修报告，并通过 PushPlus 推送。
