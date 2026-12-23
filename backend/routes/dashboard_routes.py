"""Dashboard aggregation APIs for Overview, Analytics, and Admin Cloud Ops."""

from __future__ import annotations

import csv
import io
from collections import Counter
from datetime import datetime, timedelta, timezone

from flask import Blueprint, Response, current_app, g, jsonify

from backend.auth import admin_required, login_required
from backend.database import Database
from backend.pdf_engine import TEMPLATE_CATALOG
from backend.queue import JobQueue
from backend.storage import CloudObjectStorage
from backend.worker import WorkerPool

dashboard_bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


def _build_daily_series(jobs, days: int = 7):
    today = datetime.now(timezone.utc).date()
    buckets = {(today - timedelta(days=offset)).isoformat(): 0 for offset in range(days - 1, -1, -1)}
    for job in jobs:
        day_key = str(job.created_at)[:10]
        if day_key in buckets:
            buckets[day_key] += 1
    return [{"date": day[5:], "full_date": day, "count": cnt} for day, cnt in buckets.items()]


@dashboard_bp.get("/overview")
@login_required
def overview():
    cfg = current_app.extensions["settings"]
    queue: JobQueue = current_app.extensions["queue"]
    storage: CloudObjectStorage = current_app.extensions["storage"]
    db: Database = current_app.extensions["db"]

    jobs = queue.list_jobs(user_id=g.user["id"], limit=200)
    counts = queue.status_counts(user_id=g.user["id"])
    completed = [j for j in jobs if j.status == "COMPLETED"]
    total_pages = sum(j.page_count for j in completed)
    total_bytes = sum(j.size_bytes for j in completed)
    avg_ms = round(sum(j.render_ms for j in completed) / len(completed), 1) if completed else 0.0
    total_jobs = len(jobs)
    success_rate = round((len(completed) / total_jobs) * 100.0, 1) if total_jobs else 100.0

    recent = []
    for j in jobs[:8]:
        d = j.to_dict()
        if j.status == "COMPLETED" and j.object_key:
            d["download_url"] = storage.generate_presigned_url(j.object_key, cfg.signed_url_ttl_seconds)
        recent.append(d)

    return jsonify(
        {
            "user": db.public_user(g.user),
            "kpis": {
                "total_pdfs": len(completed),
                "total_pages": total_pages,
                "storage_bytes": total_bytes,
                "storage_quota_bytes": g.user["storage_quota_mb"] * 1024 * 1024,
                "avg_render_ms": avg_ms,
                "success_rate": success_rate,
                "queued_jobs": counts["QUEUED"] + counts["PROCESSING"],
            },
            "status_counts": counts,
            "daily_series": _build_daily_series(jobs, days=7),
            "recent_jobs": recent,
        }
    )


@dashboard_bp.get("/analytics")
@login_required
def analytics():
    queue: JobQueue = current_app.extensions["queue"]
    is_admin = g.user["role"] == "admin"
    jobs = queue.list_jobs(user_id=None if is_admin else g.user["id"], limit=200)
    counts = queue.status_counts(user_id=None if is_admin else g.user["id"])

    tpl_counter = Counter(j.template for j in jobs)
    by_template = [
        {
            "id": tpl_id,
            "name": TEMPLATE_CATALOG.get(tpl_id, {}).get("name", tpl_id.title()),
            "accent": TEMPLATE_CATALOG.get(tpl_id, {}).get("accent", "#2563eb"),
            "count": count,
        }
        for tpl_id, count in tpl_counter.most_common()
    ]

    completed = [j for j in jobs if j.status == "COMPLETED"]
    total_pages = sum(j.page_count for j in completed)
    total_bytes = sum(j.size_bytes for j in completed)
    avg_ms = round(sum(j.render_ms for j in completed) / len(completed), 1) if completed else 0.0
    max_ms = round(max((j.render_ms for j in completed), default=0.0), 1)

    return jsonify(
        {
            "scope": "global" if is_admin else "personal",
            "summary": {
                "total_jobs": len(jobs),
                "completed_jobs": len(completed),
                "total_pages": total_pages,
                "total_bytes": total_bytes,
                "avg_render_ms": avg_ms,
                "peak_render_ms": max_ms,
            },
            "status_counts": counts,
            "by_template": by_template,
            "daily_series": _build_daily_series(jobs, days=10),
        }
    )


@dashboard_bp.get("/analytics/export")
@login_required
def export_analytics_csv():
    queue: JobQueue = current_app.extensions["queue"]
    user_filter = None if g.user["role"] == "admin" else g.user["id"]
    jobs = queue.list_jobs(user_id=user_filter, limit=200)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["job_id", "template", "title", "mode", "status", "pages", "size_bytes", "render_ms", "created_at"])
    for j in jobs:
        writer.writerow([j.job_id, j.template, j.title, j.mode, j.status, j.page_count, j.size_bytes, round(j.render_ms, 2), j.created_at])

    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": 'attachment; filename="cloudpdf-usage-report.csv"'},
    )


@dashboard_bp.get("/admin")
@admin_required
def admin_dashboard():
    db: Database = current_app.extensions["db"]
    queue: JobQueue = current_app.extensions["queue"]
    storage: CloudObjectStorage = current_app.extensions["storage"]
    worker_pool: WorkerPool = current_app.extensions["worker_pool"]
    cfg = current_app.extensions["settings"]

    users = db.list_users_with_stats()
    all_jobs = queue.list_jobs(user_id=None, limit=40)
    status_counts = queue.status_counts(user_id=None)
    all_objects = storage.list_objects()
    total_storage_bytes = sum(o.size_bytes for o in all_objects)

    return jsonify(
        {
            "workers": worker_pool.health(),
            "queue_counts": status_counts,
            "storage": {
                "bucket": storage.bucket,
                "object_count": len(all_objects),
                "total_bytes": total_storage_bytes,
            },
            "system": {
                "total_users": len(users),
                "active_users": sum(1 for u in users if u["is_active"]),
                "signed_url_ttl_seconds": cfg.signed_url_ttl_seconds,
                "max_retries": cfg.max_job_retries,
                "templates_count": len(TEMPLATE_CATALOG),
            },
            "users": users,
            "recent_jobs": [j.to_dict() for j in all_jobs[:15]],
        }
    )


@dashboard_bp.post("/admin/users/<user_id>/toggle")
@admin_required
def toggle_user_status(user_id: str):
    if user_id == g.user["id"]:
        return jsonify({"error": "You cannot suspend your own administrator account."}), 400
    db: Database = current_app.extensions["db"]
    target = db.get_user_by_id(user_id)
    if not target:
        return jsonify({"error": "User not found"}), 404
    new_state = not bool(target["is_active"])
    db.set_user_active(user_id, new_state)
    return jsonify({"user_id": user_id, "is_active": new_state})
