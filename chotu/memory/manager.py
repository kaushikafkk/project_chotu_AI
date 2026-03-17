"""Persistent memory system using SQLite."""
import sqlite3
import json
import time
from pathlib import Path
from typing import Optional
from chotu.config import get_config


class MemoryManager:
    """Stores task history, feedback, and developer preferences."""

    def __init__(self):
        self.db_path = Path(get_config().database.path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    task_type TEXT,
                    input TEXT,
                    output TEXT,
                    accepted INTEGER DEFAULT NULL,
                    project_path TEXT
                );
                CREATE TABLE IF NOT EXISTS preferences (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    key TEXT UNIQUE,
                    value TEXT,
                    updated_at REAL
                );
                CREATE TABLE IF NOT EXISTS errors (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    error_text TEXT,
                    fix_applied TEXT,
                    success INTEGER,
                    project_path TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_tasks_type ON tasks(task_type);
                CREATE INDEX IF NOT EXISTS idx_tasks_time ON tasks(timestamp);
            """)

    # ── Tasks ──────────────────────────────────────────────────────────────────

    def store_task(self, task_type: str, input_text: str, output: str,
                   project_path: str = "") -> int:
        with self._conn() as conn:
            cur = conn.execute(
                "INSERT INTO tasks (timestamp, task_type, input, output, project_path) VALUES (?,?,?,?,?)",
                (time.time(), task_type, input_text[:2000], output[:4000], project_path),
            )
            return cur.lastrowid

    def mark_feedback(self, task_id: int, accepted: bool):
        with self._conn() as conn:
            conn.execute("UPDATE tasks SET accepted=? WHERE id=?", (int(accepted), task_id))

    def recent_tasks(self, limit: int = 10, task_type: Optional[str] = None) -> list[dict]:
        with self._conn() as conn:
            if task_type:
                rows = conn.execute(
                    "SELECT * FROM tasks WHERE task_type=? ORDER BY timestamp DESC LIMIT ?",
                    (task_type, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM tasks ORDER BY timestamp DESC LIMIT ?", (limit,)
                ).fetchall()
            return [dict(r) for r in rows]

    # ── Preferences ────────────────────────────────────────────────────────────

    def set_preference(self, key: str, value: str):
        with self._conn() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO preferences (key, value, updated_at) VALUES (?,?,?)",
                (key, value, time.time()),
            )

    def get_preference(self, key: str, default: str = "") -> str:
        with self._conn() as conn:
            row = conn.execute("SELECT value FROM preferences WHERE key=?", (key,)).fetchone()
            return row["value"] if row else default

    def all_preferences(self) -> dict:
        with self._conn() as conn:
            rows = conn.execute("SELECT key, value FROM preferences").fetchall()
            return {r["key"]: r["value"] for r in rows}

    # ── Errors ─────────────────────────────────────────────────────────────────

    def store_error(self, error_text: str, fix: str, success: bool, project_path: str = ""):
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO errors (timestamp, error_text, fix_applied, success, project_path) VALUES (?,?,?,?,?)",
                (time.time(), error_text[:2000], fix[:4000], int(success), project_path),
            )

    def similar_errors(self, error_text: str, limit: int = 3) -> list[dict]:
        """Simple keyword match for past errors."""
        words = error_text.split()[:5]
        with self._conn() as conn:
            results = []
            for word in words:
                rows = conn.execute(
                    "SELECT * FROM errors WHERE error_text LIKE ? AND success=1 LIMIT ?",
                    (f"%{word}%", limit),
                ).fetchall()
                results.extend([dict(r) for r in rows])
            seen = set()
            unique = []
            for r in results:
                if r["id"] not in seen:
                    seen.add(r["id"])
                    unique.append(r)
            return unique[:limit]

    # ── Context builder ────────────────────────────────────────────────────────

    def build_memory_context(self) -> str:
        prefs = self.all_preferences()
        if not prefs:
            return ""
        lines = ["Developer preferences (learned from past sessions):"]
        for k, v in prefs.items():
            lines.append(f"- {k}: {v}")
        return "\n".join(lines)

    def clear(self):
        with self._conn() as conn:
            conn.executescript("DELETE FROM tasks; DELETE FROM preferences; DELETE FROM errors;")

    def stats(self) -> dict:
        with self._conn() as conn:
            tasks = conn.execute("SELECT COUNT(*) as n FROM tasks").fetchone()["n"]
            errors = conn.execute("SELECT COUNT(*) as n FROM errors").fetchone()["n"]
            prefs = conn.execute("SELECT COUNT(*) as n FROM preferences").fetchone()["n"]
            return {"tasks": tasks, "errors": errors, "preferences": prefs}
