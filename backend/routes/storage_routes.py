"""Cloud object storage browsing, presigned URL generation, and downloads."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, Response, current_app, g, jsonify, request

from backend.auth import login_required
from backend.storage import CloudObjectStorage

storage_bp = Blueprint("storage", __name__, url_prefix="/api/storage")


@storage_bp.get("/objects")
@login_required
def list_objects():
    cfg = current_app.extensions["settings"]
    storage: CloudObjectStorage = current_app.extensions["storage"]
    scope = request.args.get("scope", "mine")
    prefix = "" if (scope == "all" and g.user["role"] == "admin") else f"{g.user['id']}/"

    objects = storage.list_objects(prefix=prefix)
    items = []
    total_bytes = 0
    for obj in objects:
        total_bytes += obj.size_bytes
        items.append(
            {
                "key": obj.key,
                "filename": Path(obj.key).name,
                "bucket": storage.bucket,
                "etag": obj.etag,
                "size_bytes": obj.size_bytes,
                "content_type": obj.content_type,
                "template": obj.metadata.get("template", "custom"),
                "title": obj.metadata.get("title", Path(obj.key).name),
                "created_at": datetime.fromtimestamp(obj.created_at, tz=timezone.utc).isoformat(),
                "download_url": storage.generate_presigned_url(obj.key, cfg.signed_url_ttl_seconds),
            }
        )
    return jsonify({"bucket": storage.bucket, "total_bytes": total_bytes, "objects": items})


@storage_bp.post("/presign")
@login_required
def create_presigned_url():
    body = request.get_json(silent=True) or {}
    key = str(body.get("key", "")).strip()
    ttl = max(60, min(86400, int(body.get("ttl_seconds", 900))))

    if not key:
        return jsonify({"error": "Object key is required"}), 400
    if g.user["role"] != "admin" and not key.startswith(f"{g.user['id']}/"):
        return jsonify({"error": "Access denied to object key"}), 403

    storage: CloudObjectStorage = current_app.extensions["storage"]
    url = storage.generate_presigned_url(key, ttl_seconds=ttl)
    return jsonify({"key": key, "ttl_seconds": ttl, "url": url})


@storage_bp.delete("/objects")
@login_required
def delete_object():
    key = request.args.get("key", "").strip()
    if not key:
        return jsonify({"error": "Object key is required"}), 400
    if g.user["role"] != "admin" and not key.startswith(f"{g.user['id']}/"):
        return jsonify({"error": "Access denied to object key"}), 403

    storage: CloudObjectStorage = current_app.extensions["storage"]
    try:
        removed = storage.delete_object(key)
    except ValueError:
        return jsonify({"error": "Invalid object key"}), 400
    if not removed:
        return jsonify({"error": "Object not found"}), 404
    return jsonify({"status": "deleted", "key": key})


@storage_bp.get("/download")
def download_signed():
    """Serve a PDF artifact after validating its time-limited HMAC signature."""
    key = request.args.get("key", "")
    signature = request.args.get("signature", "")
    try:
        expires = int(request.args.get("expires", "0"))
    except ValueError:
        return jsonify({"error": "Invalid expires parameter"}), 400

    storage: CloudObjectStorage = current_app.extensions["storage"]
    if not key or not signature or not storage.verify_presigned_token(key, expires, signature):
        return jsonify({"error": "Invalid or expired presigned URL"}), 403

    try:
        data, meta = storage.get_object(key)
    except FileNotFoundError:
        return jsonify({"error": "Object not found"}), 404
    except ValueError:
        return jsonify({"error": "Invalid object key"}), 400

    filename = Path(key).name
    as_download = request.args.get("dl") == "1"
    disposition = "attachment" if as_download else "inline"
    resp = Response(data, mimetype=meta.content_type)
    resp.headers["Content-Disposition"] = f'{disposition}; filename="{filename}"'
    resp.headers["ETag"] = meta.etag
    return resp
