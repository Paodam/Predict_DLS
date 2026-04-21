import os

PUSHPLUS_TOKEN = os.environ.get('PUSHPLUS_TOKEN', 'e45eed69759a4cfdb26c919955c6a3da')
PUSHPLUS_URL = 'http://www.pushplus.plus/send'

DEEPSEEK_API_KEY = os.environ.get('DEEPSEEK_API_KEY', 'sk-69dcd63adf0b47b49a777601f8f4fdea')
DEEPSEEK_API_URL = 'https://api.deepseek.com/chat/completions'

MODEL_PATH = 'rul_lstm_model.keras'
SCALER_FEATURES_PATH = 'scaler_features.gz'
SCALER_RUL_PATH = 'scaler_rul.gz'

FAULT_LIBRARY_FILE = 'fault_library.json'

MYSQL_CONFIG = {
    'user': 'root',
    'password': 'rootpassword',
    'host': '115.120.248.123',
    'database': 'monitoring_db',
    'raise_on_warnings': True,
    'use_pure': True,
    'auth_plugin': 'mysql_native_password'
}

MES_TO_PDM_DEVICE_MAP = {
    'EQP0001': 'DLS-001',
    'EQP0011': 'DLS-001',
    'EQP0002': 'DLS-002',
    'EQP0009': 'DLS-003',
    'EQP0017': 'DLS-003',
    'EQP0020': 'DLS-001',
}

current_settings = {
    'rms_threshold': 0.25,
    'kurtosis_threshold': 4.0,
    'temp_threshold': 55.0,
    'notifications_enabled': True,
    'confidence_threshold': 0.90
}