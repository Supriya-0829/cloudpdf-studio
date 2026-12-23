"""SQLite database initialization, repositories, and demo seed data."""

from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
import uuid
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def hash_password(password: str, salt: str | None = None) -> str:
    """Hash a password using PBKDF2-HMAC-SHA256 from Python's stdlib."""
    salt_hex = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 120_000)
    return f"{salt_hex}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    candidate = hash_password(password, salt=salt_hex).split("$", 1)[1]
    return hmac.compare_digest(candidate, expected_hex)


def generate_api_key() -> str:
    return f"cpdf_{secrets.token_hex(18)}"


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'user',
    plan TEXT NOT NULL DEFAULT 'Free',
    rpm_limit INTEGER NOT NULL DEFAULT 60,
    storage_quota_mb INTEGER NOT NULL DEFAULT 100,
    api_key TEXT UNIQUE NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL,
    template TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    payload_json TEXT NOT NULL,
    mode TEXT NOT NULL DEFAULT 'async',
    status TEXT NOT NULL DEFAULT 'QUEUED',
    priority INTEGER NOT NULL DEFAULT 5,
    attempts INTEGER NOT NULL DEFAULT 0,
    max_retries INTEGER NOT NULL DEFAULT 3,
    idempotency_key TEXT,
    object_key TEXT,
    etag TEXT,
    page_count INTEGER NOT NULL DEFAULT 0,
    size_bytes INTEGER NOT NULL DEFAULT 0,
    render_ms REAL NOT NULL DEFAULT 0.0,
    error_message TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    completed_at TEXT,
    FOREIGN KEY (user_id) REFERENCES users (id)
);

CREATE INDEX IF NOT EXISTS idx_jobs_user_created ON jobs (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_status_priority ON jobs (status, priority, created_at);
CREATE UNIQUE INDEX IF NOT EXISTS idx_jobs_idempotency
    ON jobs (user_id, idempotency_key)
    WHERE idempotency_key IS NOT NULL;
"""


class Database:
    """Thread-safe SQLite manager with WAL mode enabled."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            conn = sqlite3.connect(str(self.db_path), timeout=15.0)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA foreign_keys=ON;")
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(SCHEMA_SQL)

    # ------------------------------------------------------------------
    # User Operations
    # ------------------------------------------------------------------

    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (email.strip(),)).fetchone()
            return dict(row) if row else None

    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return dict(row) if row else None

    def get_user_by_api_key(self, api_key: str) -> Optional[Dict[str, Any]]:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE api_key = ?", (api_key.strip(),)).fetchone()
            return dict(row) if row else None

    def create_user(
        self,
        name: str,
        email: str,
        password: str,
        role: str = "user",
        plan: str = "Free",
        rpm_limit: int = 60,
        storage_quota_mb: int = 100,
    ) -> Dict[str, Any]:
        user_id = f"usr_{uuid.uuid4().hex[:10]}"
        api_key = generate_api_key()
        now = utc_now_iso()
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO users (id, name, email, password_hash, role, plan, rpm_limit, storage_quota_mb, api_key, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
                """,
                (
                    user_id,
                    name.strip(),
                    email.strip().lower(),
                    hash_password(password),
                    role,
                    plan,
                    rpm_limit,
                    storage_quota_mb,
                    api_key,
                    now,
                ),
            )
        user = self.get_user_by_id(user_id)
        assert user is not None
        return user

    def regenerate_api_key(self, user_id: str) -> str:
        new_key = generate_api_key()
        with self.connect() as conn:
            conn.execute("UPDATE users SET api_key = ? WHERE id = ?", (new_key, user_id))
        return new_key

    def set_user_active(self, user_id: str, is_active: bool) -> bool:
        with self.connect() as conn:
            cur = conn.execute("UPDATE users SET is_active = ? WHERE id = ?", (1 if is_active else 0, user_id))
            return cur.rowcount > 0

    def list_users_with_stats(self) -> List[Dict[str, Any]]:
        sql = """
        SELECT
            u.id, u.name, u.email, u.role, u.plan, u.rpm_limit,
            u.storage_quota_mb, u.is_active, u.created_at,
            COUNT(j.job_id) AS total_jobs,
            SUM(CASE WHEN j.status = 'COMPLETED' THEN 1 ELSE 0 END) AS completed_jobs,
            COALESCE(SUM(CASE WHEN j.status = 'COMPLETED' THEN j.page_count ELSE 0 END), 0) AS total_pages,
            COALESCE(SUM(CASE WHEN j.status = 'COMPLETED' THEN j.size_bytes ELSE 0 END), 0) AS total_bytes
        FROM users u
        LEFT JOIN jobs j ON j.user_id = u.id
        GROUP BY u.id
        ORDER BY u.created_at ASC
        """
        with self.connect() as conn:
            rows = conn.execute(sql).fetchall()
            return [dict(r) for r in rows]

    @staticmethod
    def public_user(user: Dict[str, Any], include_api_key: bool = False) -> Dict[str, Any]:
        data = {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"],
            "role": user["role"],
            "plan": user["plan"],
            "rpm_limit": user["rpm_limit"],
            "storage_quota_mb": user["storage_quota_mb"],
            "is_active": bool(user["is_active"]),
            "created_at": user["created_at"],
        }
        if include_api_key:
            data["api_key"] = user["api_key"]
        return data

    # ------------------------------------------------------------------
    # Seeding
    # ------------------------------------------------------------------

    def seed_demo_data(self, storage: Any, render_fn: Any, sample_templates: Dict[str, Any]) -> None:
        """Create demo accounts and sample rendered PDFs on first run."""
        admin = self.get_user_by_email("admin@cloudpdf.io")
        if admin is None:
            admin = self.create_user(
                name="Alex Morgan",
                email="admin@cloudpdf.io",
                password="admin123",
                role="admin",
                plan="Enterprise",
                rpm_limit=300,
                storage_quota_mb=2048,
            )

        demo = self.get_user_by_email("supriya@cloudpdf.io")
        if demo is None:
            demo = self.create_user(
                name="Supriya A.",
                email="supriya@cloudpdf.io",
                password="demo123",
                role="user",
                plan="Pro",
                rpm_limit=120,
                storage_quota_mb=500,
            )

        with self.connect() as conn:
            existing_jobs = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        if existing_jobs > 0:
            return

        # Generate a handful of real PDF files so dashboards and storage vault are rich on first login.
        seeds = [
            (demo, "invoice", 0, 14.2),
            (demo, "certificate", 1, 9.8),
            (demo, "resume", 2, 16.5),
            (demo, "report", 3, 21.4),
            (demo, "ticket", 4, 11.1),
            (admin, "proposal", 0, 18.7),
            (admin, "payslip", 1, 10.6),
            (admin, "receipt", 2, 7.4),
            (admin, "letter", 5, 8.9),
        ]
        now = datetime.now(timezone.utc)
        for idx, (user, tpl_id, days_ago, render_ms) in enumerate(seeds):
            tpl = sample_templates.get(tpl_id)
            if not tpl:
                continue
            payload = dict(tpl["sample_payload"])
            result = render_fn(tpl_id, payload)
            job_id = f"job_seed_{idx + 1:02d}"
            object_key = f"{user['id']}/{tpl_id}/{job_id}.pdf"
            stored = storage.put_object(
                key=object_key,
                data=result.pdf_bytes,
                content_type="application/pdf",
                metadata={"user_id": user["id"], "template": tpl_id, "job_id": job_id},
            )
            ts = (now - timedelta(days=days_ago, hours=idx % 6)).isoformat()
            title = str(
                payload.get("title")
                or payload.get("invoice_number")
                or payload.get("full_name")
                or payload.get("receipt_id")
                or tpl["name"]
            )
            with self.connect() as conn:
                conn.execute(
                    """
                    INSERT INTO jobs (
                        job_id, user_id, template, title, payload_json, mode, status, priority,
                        attempts, max_retries, object_key, etag, page_count, size_bytes,
                        render_ms, created_at, updated_at, completed_at
                    )
                    VALUES (?, ?, ?, ?, ?, 'async', 'COMPLETED', 5, 1, 3, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        job_id,
                        user["id"],
                        tpl_id,
                        title,
                        json.dumps(payload),
                        stored.key,
                        stored.etag,
                        result.page_count,
                        stored.size_bytes,
                        render_ms,
                        ts,
                        ts,
                        ts,
                    ),
                )
