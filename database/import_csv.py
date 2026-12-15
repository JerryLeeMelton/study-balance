"""Load the mock CSV files into the studybalance database.

Run from the project root, with the virtual environment active:

    python -m database.import_csv                        # first load, into empty tables
    python -m database.import_csv --reset                # delete ALL existing rows, then load
    python -m database.import_csv --demo-password PICK_ONE   # also make the mock users able to log in

The tables must already exist (run database/schema_demo.sql first).
"""
import argparse
import csv
import os
from pathlib import Path

import mysql.connector
from argon2 import PasswordHasher
from dotenv import load_dotenv

DEFAULT_FOLDER = Path(__file__).resolve().parent.parent / 'data'

# Order matters. A course points at a user, and an assignment points at a course
# and a type, so the rows being pointed at have to exist first.
TABLES = ['assignment_types', 'users', 'courses', 'assignments']

# The CSV says "Pending"; the schema only allows Not Started / In Progress / Completed.
STATUS_MAP = {'Pending': 'Not Started'}


def read_csv(path):
    """Return the CSV as a list of dictionaries, one per row, keyed by column name."""
    with open(path, newline='', encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))


def clean(table, row):
    """Convert one CSV row into values the database will accept."""
    # A CSV can't express "no value", only an empty string. SQL uses NULL, which is None in Python.
    row = {column: (value if value != '' else None) for column, value in row.items()}
    if table == 'assignments':
        row['status'] = STATUS_MAP.get(row['status'], row['status'])
        row['due_date'] = row['due_date'][:10]  # '2026-09-21 23:59:00' -> '2026-09-21'
    return row


def insert_rows(cur, table, rows):
    """Insert every row. The CSV headers match the table's column names."""
    columns = list(rows[0])
    column_list = ', '.join(columns)
    placeholders = ', '.join(['%s'] * len(columns))
    sql = f'INSERT INTO {table} ({column_list}) VALUES ({placeholders})'
    cur.executemany(sql, [tuple(row[c] for c in columns) for row in rows])


def count(cur, table):
    cur.execute(f'SELECT COUNT(*) FROM {table}')
    return cur.fetchone()[0]


def main():
    parser = argparse.ArgumentParser(description='Load the mock CSV files into MySQL.')
    parser.add_argument('folder', nargs='?', type=Path, default=DEFAULT_FOLDER,
                        help='folder containing the four CSV files (default: data/)')
    parser.add_argument('--reset', action='store_true',
                        help='delete ALL existing rows first, including accounts registered in the app')
    parser.add_argument('--demo-password',
                        help='give every mock user this password so they can log in to the app')
    args = parser.parse_args()

    # Read and clean everything before touching the database.
    data = {}
    for table in TABLES:
        path = args.folder / f'{table}.csv'
        if not path.exists():
            raise SystemExit(f'Missing file: {path}')
        data[table] = [clean(table, row) for row in read_csv(path)]

    if args.demo_password:
        # The CSV hashes are PBKDF2, but the app only verifies Argon2 hashes.
        demo_hash = PasswordHasher().hash(args.demo_password)
        for user in data['users']:
            user['password_hash'] = demo_hash

    load_dotenv()
    conn = mysql.connector.connect(  # same settings as database/connection.py
        host=os.getenv('DB_HOST', '127.0.0.1'), port=int(os.getenv('DB_PORT', '3306')),
        database=os.getenv('DB_NAME', 'studybalance'),
        user=os.environ['DB_USER'], password=os.environ['DB_PASSWORD'], connection_timeout=5)
    try:
        cur = conn.cursor()

        # assignment_types is skipped here because schema_demo.sql always pre-fills it.
        in_use = [t for t in ('users', 'courses', 'assignments') if count(cur, t) > 0]
        if in_use and not args.reset:
            raise SystemExit(f'Nothing imported. These tables already have rows: {", ".join(in_use)}.\n'
                             'Use --reset to delete everything in them and load the CSVs.')

        # Delete in reverse order: children before the parents they point at.
        for table in reversed(TABLES):
            cur.execute(f'DELETE FROM {table}')

        for table in TABLES:
            insert_rows(cur, table, data[table])
            print(f'{table}: {count(cur, table)} rows in database, {len(data[table])} in CSV')

        # Nothing is permanent until this line. If anything above fails, the database is unchanged.
        conn.commit()
        print('Import complete.')
    finally:
        conn.close()


if __name__ == '__main__':
    main()
