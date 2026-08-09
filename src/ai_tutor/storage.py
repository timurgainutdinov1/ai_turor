from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sqlite3
import uuid
from datetime import datetime, timedelta, timezone


STATUSES = {"queued", "running", "ready", "failed", "delivered"}


@dataclass(frozen=True)
class Job:
    id: str
    chat_id: int
    request: str
    audience: str | None
    status: str
    workspace: Path | None
    error: str | None
    context: str = ""


class Store:
    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.executescript("""
            CREATE TABLE IF NOT EXISTS conversations (
              chat_id INTEGER PRIMARY KEY, request TEXT NOT NULL, workspace TEXT
            );
            CREATE TABLE IF NOT EXISTS jobs (
              id TEXT PRIMARY KEY, chat_id INTEGER NOT NULL, request TEXT NOT NULL,
              audience TEXT, status TEXT NOT NULL, workspace TEXT, error TEXT,
              created_at TEXT NOT NULL, updated_at TEXT NOT NULL, context TEXT NOT NULL DEFAULT ''
            );
        """)
        self._add_column("conversations", "workspace", "TEXT")
        self._add_column("jobs", "context", "TEXT NOT NULL DEFAULT ''")

    def close(self) -> None:
        self.connection.close()

    def remember_request(self, chat_id: int, request: str, workspace: Path | None = None) -> None:
        self.connection.execute(
            "INSERT INTO conversations (chat_id, request, workspace) VALUES (?, ?, ?) "
            "ON CONFLICT(chat_id) DO UPDATE SET request=excluded.request, workspace=excluded.workspace",
            (chat_id, request, str(workspace) if workspace else None),
        )

    def pending_request(self, chat_id: int) -> str | None:
        row = self.connection.execute("SELECT request FROM conversations WHERE chat_id=?", (chat_id,)).fetchone()
        return row["request"] if row else None

    def pending_workspace(self, chat_id: int) -> Path | None:
        row = self.connection.execute("SELECT workspace FROM conversations WHERE chat_id=?", (chat_id,)).fetchone()
        return Path(row["workspace"]) if row and row["workspace"] else None

    def clear_request(self, chat_id: int) -> None:
        self.connection.execute("DELETE FROM conversations WHERE chat_id=?", (chat_id,))

    def create_job(self, chat_id: int, request: str, audience: str, workspace: Path, context: str = "") -> Job:
        job_id = uuid.uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        self.connection.execute(
            "INSERT INTO jobs (id, chat_id, request, audience, status, workspace, error, created_at, updated_at, context) "
            "VALUES (?, ?, ?, ?, 'queued', ?, NULL, ?, ?, ?)",
            (job_id, chat_id, request, audience, str(workspace), now, now, context),
        )
        return Job(job_id, chat_id, request, audience, "queued", workspace, None, context)

    def jobs_with_status(self, status: str) -> list[Job]:
        return [self._job(row) for row in self.connection.execute("SELECT * FROM jobs WHERE status=?", (status,))]

    def set_status(self, job_id: str, status: str, error: str | None = None) -> None:
        if status not in STATUSES:
            raise ValueError(f"unknown status: {status}")
        self.connection.execute(
            "UPDATE jobs SET status=?, error=?, updated_at=? WHERE id=?",
            (status, error, datetime.now(timezone.utc).isoformat(), job_id),
        )

    def expired_completed(self, hours: int) -> list[Job]:
        before = (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
        return [self._job(row) for row in self.connection.execute(
            "SELECT * FROM jobs WHERE status IN ('failed', 'delivered') AND updated_at < ?", (before,)
        )]

    @staticmethod
    def _job(row: sqlite3.Row | dict) -> Job:
        return Job(row["id"], row["chat_id"], row["request"], row["audience"], row["status"],
                   Path(row["workspace"]) if row["workspace"] else None, row["error"], row["context"])

    def _add_column(self, table: str, column: str, definition: str) -> None:
        columns = {row["name"] for row in self.connection.execute(f"PRAGMA table_info({table})")}
        if column not in columns:
            self.connection.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
