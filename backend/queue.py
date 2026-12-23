"""Persistent SQLite job queue with idempotency, retries, and Dead-Letter Queue."""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from backend.database import Database, utc_now_iso


@dataclass
class PDFJob:
    job_id: str
    user_id: str
    template: str
    title: str
    payload: Dict[str, Any]
    mode: str
    status: str
    priority: int
    attempts: int
    max_retries: int
    idempotency_key: Optional[str]
    object_key: Optional[str]
    etag: Optional[str]
    page_count: int
    size_bytes: int
    render_ms: float
    error_message: Optional[str]
    created_at: str
    updated_at: str
    completed_at: Optional[str]
    user_email: Optional[str] = None
    user_name: Optional[str] = None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "PDFJob":
        keys = set(row.keys())
        return cls(
            job_id=row["job_id"],
            user_id=row["user_id"],
            template=row["template"],
            title=row["title"],
            payload=json.loads(row["payload_json"]),
            mode=row["mode"],
            status=row["status"],
            priority=row["priority"],
            attempts=row["attempts"],
            max_retries=row["max_retries"],
            idempotency_key=row["idempotency_key"],
            object_key=row["object_key"],
            etag=row["etag"],
            page_count=row["page_count"],
            size_bytes=row["size_bytes"],
            render_ms=row["render_ms"],
            error_message=row["error_message"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            completed_at=row["completed_at"],
            user_email=row["user_email"] if "user_email" in keys else None,
            user_name=row["user_name"] if "user_name" in keys else None,
        )

    def to_dict(self, include_payload: bool = False) -> Dict[str, Any]:
        data: Dict[str, Any] = {
            "job_id": self.job_id,
            "user_id": self.user_id,
            "template": self.template,
            "title": self.title,
            "mode": self.mode,
            "status": self.status,
            "priority": self.priority,
            "attempts": self.attempts,
            "max_retries": self.max_retries,
            "object_key": self.object_key,
            "etag": self.etag,
            "page_count": self.page_count,
            "size_bytes": self.size_bytes,
            "render_ms": round(self.render_ms, 2),
            "error_message": self.error_message,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "completed_at": self.completed_at,
        }
        if self.user_email:
            data["user_email"] = self.user_email
        if self.user_name:
            data["user_name"] = self.user_name
        if include_payload:
            data["payload"] = self.payload
        return data


class JobQueue:
    """Durable SQLite-backed producer-consumer queue for PDF render jobs."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def enqueue(
        self,
        user_id: str,
        template: str,
        title: str,
        payload: Dict[str, Any],
        mode: str = "async",
        priority: int = 5,
        max_retries: int = 3,
        idempotency_key: str | None = None,
    ) -> PDFJob:
        now = utc_now_iso()
        job_id = f"job_{uuid.uuid4().hex[:12]}"
        clean_idem = idempotency_key.strip() if idempotency_key else None

        with self.db.connect() as conn:
            if clean_idem:
                existing = conn.execute(
                    "SELECT * FROM jobs WHERE user_id = ? AND idempotency_key = ?",
                    (user_id, clean_idem),
                ).fetchone()
                if existing:
                    return PDFJob.from_row(existing)

            conn.execute(
                """
                INSERT INTO jobs (
                    job_id, user_id, template, title, payload_json, mode, status,
                    priority, attempts, max_retries, idempotency_key, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, 'QUEUED', ?, 0, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    user_id,
                    template,
                    title[:120],
                    json.dumps(payload),
                    mode,
                    max(1, min(10, priority)),
                    max_retries,
                    clean_idem,
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            assert row is not None
            return PDFJob.from_row(row)

    def record_sync_completed(
        self,
        user_id: str,
        template: str,
        title: str,
        payload: Dict[str, Any],
        object_key: str,
        etag: str,
        page_count: int,
        size_bytes: int,
        render_ms: float,
    ) -> PDFJob:
        now = utc_now_iso()
        job_id = f"sync_{uuid.uuid4().hex[:10]}"
        with self.db.connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    job_id, user_id, template, title, payload_json, mode, status, priority,
                    attempts, max_retries, object_key, etag, page_count, size_bytes,
                    render_ms, created_at, updated_at, completed_at
                )
                VALUES (?, ?, ?, ?, ?, 'sync', 'COMPLETED', 5, 1, 1, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    user_id,
                    template,
                    title[:120],
                    json.dumps(payload),
                    object_key,
                    etag,
                    page_count,
                    size_bytes,
                    round(render_ms, 2),
                    now,
                    now,
                    now,
                ),
            )
            row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            assert row is not None
            return PDFJob.from_row(row)

    def claim_next(self) -> Optional[PDFJob]:
        now = utc_now_iso()
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM jobs
                WHERE status = 'QUEUED'
                ORDER BY priority ASC, created_at ASC
                LIMIT 1
                """
            ).fetchone()
            if not row:
                return None
            cur = conn.execute(
                """
                UPDATE jobs
                SET status = 'PROCESSING', attempts = attempts + 1, updated_at = ?
                WHERE job_id = ? AND status = 'QUEUED'
                """,
                (now, row["job_id"]),
            )
            if cur.rowcount == 0:
                return None
            updated = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (row["job_id"],)).fetchone()
            return PDFJob.from_row(updated) if updated else None

    def mark_completed(
        self,
        job_id: str,
        object_key: str,
        etag: str,
        page_count: int,
        size_bytes: int,
        render_ms: float,
    ) -> None:
        now = utc_now_iso()
        with self.db.connect() as conn:
            conn.execute(
                """
                UPDATE jobs
                SET status = 'COMPLETED', object_key = ?, etag = ?, page_count = ?,
                    size_bytes = ?, render_ms = ?, error_message = NULL,
                    updated_at = ?, completed_at = ?
                WHERE job_id = ?
                """,
                (object_key, etag, page_count, size_bytes, round(render_ms, 2), now, now, job_id),
            )

    def mark_failed(self, job: PDFJob, error_message: str) -> str:
        now = utc_now_iso()
        next_status = "DEAD_LETTER" if job.attempts >= job.max_retries else "QUEUED"
        with self.db.connect() as conn:
            conn.execute(
                """
                UPDATE jobs
                SET status = ?, error_message = ?, updated_at = ?
                WHERE job_id = ?
                """,
                (next_status, error_message[:500], now, job.job_id),
            )
        return next_status

    def retry_job(self, job_id: str) -> bool:
        now = utc_now_iso()
        with self.db.connect() as conn:
            cur = conn.execute(
                """
                UPDATE jobs
                SET status = 'QUEUED', attempts = 0, error_message = NULL, updated_at = ?
                WHERE job_id = ?
                """,
                (now, job_id),
            )
            return cur.rowcount > 0

    def delete_job(self, job_id: str) -> Optional[PDFJob]:
        job = self.get_job(job_id)
        if not job:
            return None
        with self.db.connect() as conn:
            conn.execute("DELETE FROM jobs WHERE job_id = ?", (job_id,))
        return job

    def get_job(self, job_id: str) -> Optional[PDFJob]:
        with self.db.connect() as conn:
            row = conn.execute(
                """
                SELECT j.*, u.email AS user_email, u.name AS user_name
                FROM jobs j
                LEFT JOIN users u ON u.id = j.user_id
                WHERE j.job_id = ?
                """,
                (job_id,),
            ).fetchone()
            return PDFJob.from_row(row) if row else None

    def list_jobs(
        self,
        user_id: str | None = None,
        status: str | None = None,
        limit: int = 50,
    ) -> List[PDFJob]:
        clauses: List[str] = []
        params: List[Any] = []
        if user_id:
            clauses.append("j.user_id = ?")
            params.append(user_id)
        if status and status.upper() != "ALL":
            clauses.append("j.status = ?")
            params.append(status.upper())

        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
        SELECT j.*, u.email AS user_email, u.name AS user_name
        FROM jobs j
        LEFT JOIN users u ON u.id = j.user_id
        {where}
        ORDER BY j.created_at DESC
        LIMIT ?
        """
        params.append(max(1, min(200, limit)))
        with self.db.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [PDFJob.from_row(r) for r in rows]

    def status_counts(self, user_id: str | None = None) -> Dict[str, int]:
        counts = {"QUEUED": 0, "PROCESSING": 0, "COMPLETED": 0, "FAILED": 0, "DEAD_LETTER": 0}
        with self.db.connect() as conn:
            if user_id:
                rows = conn.execute(
                    "SELECT status, COUNT(*) AS cnt FROM jobs WHERE user_id = ? GROUP BY status", (user_id,)
                ).fetchall()
            else:
                rows = conn.execute("SELECT status, COUNT(*) AS cnt FROM jobs GROUP BY status").fetchall()
            for row in rows:
                counts[row["status"]] = row["cnt"]
        return counts
