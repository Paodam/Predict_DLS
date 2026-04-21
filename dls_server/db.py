import logging
import mysql.connector
from mysql.connector import errorcode
from flask import g
from .config import MYSQL_CONFIG

def get_db_conn():
    if 'db' not in g:
        try:
            g.db = mysql.connector.connect(**MYSQL_CONFIG)
        except mysql.connector.Error as err:
            if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
                logging.error("数据库连接失败：用户名或密码错误")
            elif err.errno == errorcode.ER_BAD_DB_ERROR:
                logging.error("数据库连接失败：数据库不存在")
            else:
                logging.error(f"数据库连接失败: {err}")
            return None
    return g.db

def close_db(e=None):
    db = g.pop('db', None)
    if db is not None:
        db.close()

def init_database():
    conn = None
    cursor = None
    try:
        conn = mysql.connector.connect(**MYSQL_CONFIG)
        if conn is None:
            raise Exception("无法获取数据库连接。")
        cursor = conn.cursor()
        try:
            cursor.execute("CREATE INDEX idx_timestamp ON logs (timestamp)")
        except mysql.connector.Error as err:
            if err.errno != 1061:
                raise
        try:
            cursor.execute("CREATE INDEX idx_fault_code ON logs (fault_code)")
        except mysql.connector.Error as err:
            if err.errno != 1061:
                raise
        try:
            cursor.execute("CREATE INDEX idx_is_alarm ON logs (is_alarm)")
        except mysql.connector.Error as err:
            if err.errno != 1061:
                raise
        conn.commit()
    except Exception as e:
        logging.error(f"初始化数据库失败: {e}")
        if conn:
            conn.rollback()
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()