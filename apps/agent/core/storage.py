"""SQLite 存储（手写 SQL）"""
import json
import os
import sqlite3
import threading
from typing import Any

from application.ports.infrastructure import IStorage


class Storage(IStorage):
    def __init__(self, db_path: str = "data/keep_reading.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._db_path = db_path
        self._local = threading.local()

    def _get_connection(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(self._db_path, check_same_thread=False)
            self._local.conn.row_factory = sqlite3.Row
        return self._local.conn

    def execute(self, sql: str, params: tuple = ()) -> int:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        lastrowid = cursor.lastrowid
        cursor.close()
        return lastrowid

    def fetchall(self, sql: str, params: tuple = ()) -> list[dict]:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        rows = cursor.fetchall()
        cursor.close()
        return [dict(row) for row in rows]

    def fetchone(self, sql: str, params: tuple = ()) -> dict | None:
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute(sql, params)
        row = cursor.fetchone()
        cursor.close()
        return dict(row) if row else None

    def close(self) -> None:
        if hasattr(self._local, "conn") and self._local.conn:
            self._local.conn.close()
            self._local.conn = None

    def init_schema(self, sql_file: str) -> None:
        if not os.path.exists(sql_file):
            return
        with open(sql_file, "r", encoding="utf-8") as f:
            sql = f.read()
        conn = self._get_connection()
        cursor = conn.cursor()
        for statement in sql.split(";"):
            stmt = statement.strip()
            if not stmt:
                continue
            try:
                cursor.execute(stmt)
            except sqlite3.OperationalError as e:
                if "duplicate column name" in str(e) or "already exists" in str(e):
                    continue
                raise
        conn.commit()

    @staticmethod
    def json_dumps(obj: Any) -> str:
        return json.dumps(obj, ensure_ascii=False, default=str)

    @staticmethod
    def json_loads(text: str) -> Any:
        return json.loads(text) if text else None
