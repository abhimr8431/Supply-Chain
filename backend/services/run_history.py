#!/usr/bin/env python3
"""
SQLite-based run history storage.
"""

import sqlite3
import json
import hashlib
import uuid
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any


class RunHistory:
    """Stores training runs and results in SQLite."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _init_db(self):
        """Initialize database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    model TEXT NOT NULL,
                    status TEXT NOT NULL,
                    start_time TEXT NOT NULL,
                    end_time TEXT,
                    config TEXT,
                    metrics TEXT,
                    checkpoint_path TEXT
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT PRIMARY KEY,
                    task_type TEXT NOT NULL,
                    status TEXT NOT NULL,
                    progress REAL DEFAULT 0,
                    message TEXT,
                    created_at TEXT NOT NULL
                )
            """)

    def create_run(self, model: str, config: Optional[Dict] = None) -> str:
        """Create a new run entry and return run_id."""
        run_id = str(uuid.uuid4())[:8]
        start_time = datetime.now().isoformat()

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO runs (run_id, model, status, start_time, config)
                   VALUES (?, ?, ?, ?, ?)""",
                (run_id, model, "pending", start_time, json.dumps(config) if config else None)
            )

        return run_id

    def update_run(
        self,
        run_id: str,
        status: Optional[str] = None,
        end_time: Optional[str] = None,
        metrics: Optional[Dict] = None,
        checkpoint_path: Optional[str] = None
    ):
        """Update run status."""
        updates = []
        values = []

        if status:
            updates.append("status = ?")
            values.append(status)

        if end_time:
            updates.append("end_time = ?")
            values.append(end_time)

        if metrics:
            updates.append("metrics = ?")
            values.append(json.dumps(metrics))

        if checkpoint_path:
            updates.append("checkpoint_path = ?")
            values.append(checkpoint_path)

        if not updates:
            return

        values.append(run_id)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                f"UPDATE runs SET {', '.join(updates)} WHERE run_id = ?",
                values
            )

    def get_run(self, run_id: str) -> Optional[Dict]:
        """Get a run by ID."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM runs WHERE run_id = ?", (run_id,))
            row = cursor.fetchone()

            if row is None:
                return None

            columns = ["run_id", "model", "status", "start_time", "end_time",
                       "config", "metrics", "checkpoint_path"]
            run = dict(zip(columns, row))

            if run.get("config"):
                run["config"] = json.loads(run["config"])
            if run.get("metrics"):
                run["metrics"] = json.loads(run["metrics"])

            return run

    def list_runs(self, limit: int = 50) -> List[Dict]:
        """List recent runs."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute(
                "SELECT * FROM runs ORDER BY start_time DESC LIMIT ?",
                (limit,)
            )
            rows = cursor.fetchall()

            columns = ["run_id", "model", "status", "start_time", "end_time",
                       "config", "metrics", "checkpoint_path"]

            runs = []
            for row in rows:
                run = dict(zip(columns, row))
                if run.get("config"):
                    run["config"] = json.loads(run["config"])
                if run.get("metrics"):
                    run["metrics"] = json.loads(run["metrics"])
                runs.append(run)

            return runs

    def create_task(self, task_type: str) -> str:
        """Create a new task and return task_id."""
        task_id = str(uuid.uuid4())[:8]
        created_at = datetime.now().isoformat()

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """INSERT INTO tasks (task_id, task_type, status, progress, created_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (task_id, task_type, "pending", 0, created_at)
            )

        return task_id

    def update_task(
        self,
        task_id: str,
        status: Optional[str] = None,
        progress: Optional[float] = None,
        message: Optional[str] = None
    ):
        """Update task status."""
        updates = []
        values = []

        if status:
            updates.append("status = ?")
            values.append(status)

        if progress is not None:
            updates.append("progress = ?")
            values.append(progress)

        if message:
            updates.append("message = ?")
            values.append(message)

        if not updates:
            return

        values.append(task_id)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                f"UPDATE tasks SET {', '.join(updates)} WHERE task_id = ?",
                values
            )

    def get_task(self, task_id: str) -> Optional[Dict]:
        """Get a task by ID."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,))
            row = cursor.fetchone()

            if row is None:
                return None

            columns = ["task_id", "task_type", "status", "progress", "message", "created_at"]
            return dict(zip(columns, row))