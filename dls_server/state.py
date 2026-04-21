from collections import deque

SEQUENCE_LENGTH = 30
FEATURES_COLS = ['RMS', 'Kurtosis', 'Temperature', 'Voltage']

feature_buffers_rul = {}
latest_data_packets = {}
latest_rul_data_dict = {}
device_online_status = {}

def ensure_device_buffers(device_id):
    if device_id not in feature_buffers_rul:
        feature_buffers_rul[device_id] = deque(maxlen=SEQUENCE_LENGTH)
        return True
    return False