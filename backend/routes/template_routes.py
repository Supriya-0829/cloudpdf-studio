"""Template catalog and live preview endpoints."""

from __future__ import annotations

from flask import Blueprint, Response, jsonify, request

from backend.auth import login_required
from backend.pdf_engine import TEMPLATE_CATALOG, render_pdf

template_bp = Blueprint("templates", __name__, url_prefix="/api/templates")


@template_bp.get("")
def list_templates():
    """Return public catalog of all available PDF templates and metadata."""
    items = list(TEMPLATE_CATALOG.values())
    categories = sorted({item["category"] for item in items})
    return jsonify({"templates": items, "categories": categories})


@template_bp.get("/<template_id>")
def get_template(template_id: str):
    tpl = TEMPLATE_CATALOG.get(template_id.lower())
    if not tpl:
        return jsonify({"error": f"Template '{template_id}' not found"}), 404
    return jsonify({"template": tpl})


@template_bp.post("/<template_id>/preview")
@login_required
def preview_template(template_id: str):
    """Render an inline PDF preview without polluting the job queue or object storage."""
    tpl_id = template_id.lower()
    if tpl_id not in TEMPLATE_CATALOG:
        return jsonify({"error": f"Template '{template_id}' not found"}), 404
    body = request.get_json(silent=True) or {}
    payload = body.get("payload", TEMPLATE_CATALOG[tpl_id]["sample_payload"])
    if not isinstance(payload, dict):
        return jsonify({"error": "'payload' must be a JSON object"}), 400

    result = render_pdf(tpl_id, payload)
    resp = Response(result.pdf_bytes, mimetype="application/pdf")
    resp.headers["Content-Disposition"] = f'inline; filename="preview-{tpl_id}.pdf"'
    resp.headers["X-Page-Count"] = str(result.page_count)
    return resp
