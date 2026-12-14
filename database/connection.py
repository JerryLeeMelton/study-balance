import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()

def query(sql, params=(), *, write=False):
    """Return rows as dictionaries, or last inserted ID for writes."""
    conn = mysql.connector.connect(host=os.getenv('DB_HOST', '127.0.0.1'),
        port=int(os.getenv('DB_PORT', '3306')), database=os.getenv('DB_NAME', 'studybalance'),
        user=os.environ['DB_USER'], password=os.environ['DB_PASSWORD'], connection_timeout=5)
    try:
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(sql, params)
            if write:
                conn.commit()
                return cur.lastrowid
            return cur.fetchall()
        finally:
            cur.close()
    finally:
        conn.close()
