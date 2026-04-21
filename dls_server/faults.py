import json
import threading
from .config import FAULT_LIBRARY_FILE

FAULT_DATABASE = {}
data_lock = threading.Lock()

def load_fault_library():
    try:
        with data_lock:
            with open(FAULT_LIBRARY_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                FAULT_DATABASE.clear()
                FAULT_DATABASE.update(data)
        return True
    except Exception:
        return False

def save_fault_library():
    try:
        with data_lock:
            with open(FAULT_LIBRARY_FILE, 'w', encoding='utf-8') as f:
                json.dump(FAULT_DATABASE, f, indent=4, ensure_ascii=False)
        return True
    except Exception:
        return False