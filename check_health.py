
import sys
import os
import importlib.util

def log(msg):
    print(msg)
    with open('health_report_utf8.txt', 'a', encoding='utf-8') as f:
        f.write(msg + '\n')

# Add current directory to path
sys.path.append(os.getcwd())

# Clear previous report
with open('health_report_utf8.txt', 'w', encoding='utf-8') as f:
    f.write("")

log("=== SYSTEM HEALTH CHECK STARTED ===")
errors = []
warnings = []

# 1. Check Dependencies
dependencies = [
    'flask', 'flask_socketio', 'numpy', 'pandas', 'joblib', 
    'mysql.connector', 'requests', 'influxdb_client', 'tensorflow'
]

log("\n[Checking Dependencies]")
for dep in dependencies:
    if importlib.util.find_spec(dep) is None:
        import_name = dep
        if dep == 'flask_socketio': import_name = 'flask_socketio'
        if dep == 'mysql.connector': import_name = 'mysql.connector'
        if dep == 'influxdb_client': import_name = 'influxdb_client'
        
        try:
            __import__(import_name)
            log(f"  [OK] {dep}")
        except ImportError:
            try:
                 if dep == 'mysql.connector': __import__('mysql')
                 elif dep == 'influxdb_client': __import__('influxdb_client')
                 else: raise
                 log(f"  [OK] {dep}")
            except ImportError:
                 log(f"  [FAIL] {dep} not found.")
                 errors.append(f"Missing dependency: {dep}")
    else:
        log(f"  [OK] {dep}")

# 2. Check File Existence
log("\n[Checking Critical Files]")
files_to_check = [
    'DLSycwh.py',
    'rul_lstm_model.keras',
    'scaler_features.gz',
    'scaler_rul.gz',
    'fault_library.json',
    'dls_server/config.py',
    'dls_server/tsdb_config.py'
]

for f in files_to_check:
    if os.path.exists(f):
        log(f"  [OK] {f}")
    else:
        log(f"  [FAIL] {f} not found.")
        errors.append(f"Missing file: {f}")

# 3. Check Configurations & Connections
log("\n[Checking Connections]")
try:
    from dls_server.config import MYSQL_CONFIG, PUSHPLUS_TOKEN, DEEPSEEK_API_KEY
    from dls_server.tsdb_config import INFLUXDB_URL, INFLUXDB_TOKEN, INFLUXDB_ORG
    import mysql.connector
    from influxdb_client import InfluxDBClient

    # MySQL
    try:
        log(f"  Connecting to MySQL ({MYSQL_CONFIG['host']})...")
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        if conn.is_connected():
            log("  [OK] MySQL connection successful.")
            conn.close()
        else:
            log("  [FAIL] MySQL connection failed (unknown reason).")
            errors.append("MySQL connection failed")
    except Exception as e:
        log(f"  [FAIL] MySQL connection error: {e}")
        errors.append(f"MySQL error: {e}")

    # InfluxDB
    try:
        log(f"  Connecting to InfluxDB ({INFLUXDB_URL})...")
        client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
        # Ping the server
        if client.ping():
            log("  [OK] InfluxDB connection successful (Ping).")
        else:
            log("  [FAIL] InfluxDB ping failed.")
            errors.append("InfluxDB not reachable")
    except Exception as e:
        log(f"  [FAIL] InfluxDB connection error: {e}")
        errors.append(f"InfluxDB error: {e}")

    # API Keys (Just format check)
    if 'sk-' not in DEEPSEEK_API_KEY and len(DEEPSEEK_API_KEY) < 20:
         warnings.append("DEEPSEEK_API_KEY looks suspicious (short or missing prefix).")
    
except Exception as e:
    log(f"  [FAIL] Could not load dls_server config modules: {e}")
    errors.append(f"Config import error: {e}")

log("\n=== SUMMARY ===")
if not errors:
    log("✅ System seems READY to run.")
    if warnings:
        for w in warnings:
            log(f"⚠️ Warning: {w}")
else:
    log("❌ System has ISSUES:")
    for e in errors:
        log(f"  - {e}")
    if warnings:
        for w in warnings:
            log(f"  - Warning: {w}")

