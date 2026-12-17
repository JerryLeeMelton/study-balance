"""Connects the app to MySQL. Almost everything the app reads or saves goes through query()."""
import os
from decimal import Decimal

import mysql.connector
from dotenv import load_dotenv

# Load the database settings, such as the password, from the .env file.
load_dotenv()

DB_NAME = os.getenv('DB_NAME', 'studybalance')


def connect(database=DB_NAME):
    """Open a new MySQL connection using the settings in .env."""
    return mysql.connector.connect(host=os.getenv('DB_HOST', '127.0.0.1'),
        port=int(os.getenv('DB_PORT', '3306')), database=database,
        user=os.environ['DB_USER'], password=os.environ['DB_PASSWORD'], connection_timeout=5)


def query(sql, params=(), *, write=False):
    """Run one SQL command.

    Reading returns a list of rows, each one a dictionary like {'title': 'SQL Quiz'}.
    To add, change or delete something, use write=True. That returns the ID of a newly added row.

    Put %s in the SQL wherever a value goes, and pass the values in params. This keeps text
    typed by users from ever being run as SQL.
    """
    conn = connect()
    try:
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute(sql, params)
            if write:
                conn.commit()  # makes the change permanent
                return cur.lastrowid
            # MySQL sends DECIMAL columns (hours, percentages) as Decimal objects, which
            # charts can't plot. Turn them into ordinary numbers.
            return [{column: float(value) if isinstance(value, Decimal) else value
                     for column, value in row.items()} for row in cur.fetchall()]
        finally:
            cur.close()
    finally:
        # Always close the connection, even if something went wrong.
        conn.close()
