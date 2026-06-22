import sqlite3
import uuid
from datetime import datetime

from config import DB_PATH


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS files (
            id TEXT PRIMARY KEY,
            filename TEXT NOT NULL,
            filepath TEXT NOT NULL,
            size INTEGER NOT NULL,
            uploaded_at TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()


def insert_file(filename, filepath, size):
    file_id = str(uuid.uuid4())
    uploaded_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO files (id, filename, filepath, size, uploaded_at) VALUES (?, ?, ?, ?, ?)',
        (file_id, filename, filepath, size, uploaded_at)
    )
    conn.commit()
    conn.close()
    return file_id, filename


def get_all_files():
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT filename, size, uploaded_at FROM files ORDER BY uploaded_at DESC'
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_files_by_type(file_type):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT filename, size, uploaded_at FROM files WHERE filename LIKE ? ORDER BY uploaded_at DESC",
        (f'%.{file_type}',)
    )
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_file_by_id(file_id):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute(
        'SELECT id, filename, filepath, size, uploaded_at FROM files WHERE id = ?',
        (file_id,)
    )
    row = cursor.fetchone()
    conn.close()
    return dict(row) if row else None


def delete_file(file_id):
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM files WHERE id = ?', (file_id,))
    affected = cursor.rowcount
    conn.commit()
    conn.close()
    return affected > 0
