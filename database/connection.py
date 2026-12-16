import os
from decimal import Decimal

import mysql.connector
from dotenv import load_dotenv

load_dotenv()

DB_NAME = os.getenv('DB_NAME', 'studybalance')


def connect(database=DB_NAME):
    """Open a new MySQL connection using the settings in .env."""
    return mysql.connector.connect(host=os.getenv('DB_HOST', '127.0.0.1'),
        port=int(os.getenv('DB_PORT', '3306')), database=database,
        user=os.environ['DB_USER'], password=os.environ['DB_PASSWORD'], connection_timeout=5)


def query(sql, params=(), *, write=False):
    """Return rows as dictionaries, or last inserted ID for writes."""
    conn = connect()
    try:
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(sql, params)
            if write:
                conn.commit()
                return cur.lastrowid
            # MySQL sends DECIMAL columns (hours, percentages) as Decimal objects, which
            # charts can't plot. Turn them into ordinary numbers.
            return [{column: float(value) if isinstance(value, Decimal) else value
                     for column, value in row.items()} for row in cur.fetchall()]
        finally:
            cur.close()
    finally:
        conn.close()
