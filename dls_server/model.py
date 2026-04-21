import joblib
from tensorflow.keras.models import load_model
from .config import MODEL_PATH, SCALER_FEATURES_PATH, SCALER_RUL_PATH

lstm_model = None
scaler_features = None
scaler_rul = None

def load_models():
    global lstm_model, scaler_features, scaler_rul
    try:
        lstm_model = load_model(MODEL_PATH)
        scaler_features = joblib.load(SCALER_FEATURES_PATH)
        scaler_rul = joblib.load(SCALER_RUL_PATH)
        return True
    except Exception:
        lstm_model = None
        scaler_features = None
        scaler_rul = None
        return False