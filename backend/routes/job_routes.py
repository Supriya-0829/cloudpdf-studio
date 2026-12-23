"""PDF generation (sync & async queue) and job management endpoints."""

from __future__ import annotations

import time

from flask import Blueprint, Response, current_app, g, jsonify, request

from backend.auth import login_required
from backend.pdf_engine import TEMPLATE_CATALOG, render_pdf
from backend.queue import JobQueue
from backend.storage import CloudObjectStorage

job_bp = Blueprint("jobs", __name__, url_prefix="/api")


def _extract_title(template_id: str, payload: dict) -> str:
    return str(
        payload.get("title")
        or payload.get("invoice_number")
        or payload.get("full_name")
        or payload.get("event_name")
        or payload.get("employee_name")
        or payload.get("recipient")
        or payload.get("receipt_id")
        or TEMPLATE_CATALOG[template_id]["name"]
    )[:120]


@job_bp.post("/pdf/render")
@login_required
def render_sync():
    body = request.get_json(silent=True) or {}
    template_id = str(body.get("template", "")).strip().lower()
    payload = body.get("payload") or {}
    if template_id not in TEMPLATE_CATALOG:
        return jsonify({"error": f"Unknown template '{template_id}'"}), 400
    if not isinstance(payload, dict):
        return jsonify({"error": "'payload' must be a JSON object"}), 400

    cfg = current_app.extensions["settings"]
    storage: CloudObjectStorage = current_app.extensions["storage"]
    queue: JobQueue = current_app.extensions["queue"]

    start = time.perf_counter()
    result = render_pdf(template_id, payload)
    render_ms = (time.perf_counter() - start) * 1000.0
    title = _extract_title(template_id, payload)

    temp_key = f"{g.user['id']}/{template_id}/sync_{int(time.time() * 1000)}.pdf"
    stored = storage.put_object(
        key=temp_key,
        data=result.pdf_bytes,
        content_type="application/pdf",
        metadata={"user_id": g.user["id"], "template": template_id, "title": title, "mode": "sync"},
    )
    job = queue.record_sync_completed(
        user_id=g.user["id"],
        template=template_id,
        title=title,
        payload=payload,
        object_key=stored.key,
        etag=stored.etag,
        page_count=result.page_count,
        size_bytes=stored.size_bytes,
        render_ms=render_ms,
    )

    if request.args.get("mode") == "json" or body.get("return_mode") == "json":
        data = job.to_dict()
        data["download_url"] = storage.generate_presigned_url(stored.key, cfg.signed_url_ttl_seconds)
        return jsonify(data), 201

    resp = Response(result.pdf_bytes, mimetype="application/pdf")
    resp.headers["Content-Disposition"] = f'attachment; filename="{template_id}-{job.job_id}.pdf"'
    resp.headers["X-Job-Id"] = job.job_id
    resp.headers["X-Render-Ms"] = str(round(render_ms, 2))
    return resp


@job_bp.post("/jobs")
@login_required
def submit_job():
    body = request.get_json(silent=True) or {}
    template_id = str(body.get("template", "")).strip().lower()
    payload = body.get("payload") or {}
    priority = int(body.get("priority", 5))
    idem_key = request.headers.get("Idempotency-Key") or body.get("idempotency_key")

    if template_id not in TEMPLATE_CATALOG:
        return jsonify({"error": f"Unknown template '{template_id}'"}), 400
    if not isinstance(payload, dict):
        return jsonify({"error": "'payload' must be a JSON object"}), 400

    cfg = current_app.extensions["settings"]
    queue: JobQueue = current_app.extensions["queue"]
    title = _extract_title(template_id, payload)
    job = queue.enqueue(
        user_id=g.user["id"],
        template=template_id,
        title=title,
        payload=payload,
        mode="async",
        priority=priority,
        max_retries=cfg.max_job_retries,
        idempotency_key=idem_key,
    )
    return jsonify({"job": job.to_dict()}), 202


@job_bp.get("/jobs")
@login_required
def list_jobs():
    cfg = current_app.extensions["settings"]
    queue: JobQueue = current_app.extensions["queue"]
    storage: CloudObjectStorage = current_app.extensions["storage"]

    status = request.args.get("status", "ALL")
    scope = request.args.get("scope", "mine")
    limit = int(request.args.get("limit", 50))
    user_filter = None if (scope == "all" and g.user["role"] == "admin") else g.user["id"]

    jobs = queue.list_jobs(user_id=user_filter, status=status, limit=limit)
    items = []
    for job in jobs:
        d = job.to_dict()
        if job.status == "COMPLETED" and job.object_key:
            d["download_url"] = storage.generate_presigned_url(job.object_key, cfg.signed_url_ttl_seconds)
        items.append(d)
    return jsonify({"jobs": items, "counts": queue.status_counts(user_id=user_filter)})


@job_bp.get("/jobs/<job_id>")
@login_required
def get_job(job_id: str):
    cfg = current_app.extensions["settings"]
    queue: JobQueue = current_app.extensions["queue"]
    storage: CloudObjectStorage = current_app.extensions["storage"]

    job = queue.get_job(job_id)
    if not job or (job.user_id != g.user["id"] and g.user["role"] != "admin"):
        return jsonify({"error": "Job not found"}), 404
    data = job.to_dict(include_payload=True)
    if job.status == "COMPLETED" and job.object_key:
        data["download_url"] = storage.generate_presigned_url(job.object_key, cfg.signed_url_ttl_seconds)
    return jsonify({"job": data})


@job_bp.post("/jobs/<job_id>/retry")
@login_required
def retry_job(job_id: str):
    queue: JobQueue = current_app.extensions["queue"]
    job = queue.get_job(job_id)
    if not job or (job.user_id != g.user["id"] and g.user["role"] != "admin"):
        return jsonify({"error": "Job not found"}), 404
    queue.retry_job(job_id)
    return jsonify({"status": "requeued", "job_id": job_id})


@job_bp.delete("/jobs/<job_id>")
@login_required
def delete_job(job_id: str):
    queue: JobQueue = current_app.extensions["queue"]
    storage: CloudObjectStorage = current_app.extensions["storage"]
    job = queue.get_job(job_id)
    if not job or (job.user_id != g.user["id"] and g.user["role"] != "admin"):
        return jsonify({"error": "Job not found"}), 404
    deleted = queue.delete_job(job_id)
    if deleted and deleted.object_key:
        storage.delete_object(deleted.object_key)
    return jsonify({"status": "deleted", "job_id": job_id})
