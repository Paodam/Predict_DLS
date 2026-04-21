# -*- coding: utf-8 -*-
import time
from datetime import datetime
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS, ASYNCHRONOUS
from DLS_ycwh.dls_server.tsdb_config import INFLUXDB_URL, INFLUXDB_TOKEN, INFLUXDB_ORG, INFLUXDB_BUCKET

class TSDBManager:
    def __init__(self):
        self.client = None
        self.write_api = None
        self.is_connected = False
        self._connect()

    def _connect(self):
        """Establish connection to InfluxDB."""
        try:
            self.client = InfluxDBClient(url=INFLUXDB_URL, token=INFLUXDB_TOKEN, org=INFLUXDB_ORG)
            # Use ASYNCHRONOUS for better performance in high-frequency data scenarios
            self.write_api = self.client.write_api(write_options=ASYNCHRONOUS)
            self.is_connected = True
            print(f"✅ [TSDB] Successfully connected to InfluxDB at {INFLUXDB_URL}")
        except Exception as e:
            print(f"❌ [TSDB] Failed to connect to InfluxDB: {e}")
            self.is_connected = False

    def write_sensor_data(self, device_id, features):
        """
        Write sensor data points to InfluxDB.
        
        Args:
            device_id (str): The ID of the device (e.g., 'DLS-001').
            features (dict): A dictionary of feature names and values (e.g., {'RMS': 0.5, 'Temperature': 45.2}).
        """
        if not self.is_connected or not self.write_api:
            # Try to reconnect periodically or just log error? 
            # For now, let's just try to reconnect once if disconnected
            self._connect()
            if not self.is_connected:
                return

        try:
            # Create a Point
            # Measurement: "sensor_data"
            # Tags: device_id
            # Fields: RMS, Kurtosis, Temperature, Voltage, etc.
            point = Point("sensor_data") \
                .tag("device_id", device_id) \
                .time(datetime.utcnow(), WritePrecision.NS)

            for key, value in features.items():
                if isinstance(value, (int, float)):
                    point = point.field(key, float(value))
            
            self.write_api.write(bucket=INFLUXDB_BUCKET, org=INFLUXDB_ORG, record=point)
            # print(f"✅ [TSDB] Written data for {device_id}") # Optional: Verbose logging

        except Exception as e:
            print(f"⚠️ [TSDB] Error writing data: {e}")

    def close(self):
        """Close the InfluxDB client."""
        if self.client:
            self.client.close()
            print("ℹ️ [TSDB] Connection closed.")

# Global instance
tsdb_manager = TSDBManager()
