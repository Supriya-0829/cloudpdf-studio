"""Automated pytest suite verifying CloudPDF Studio end-to-end."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.app import create_app
from backend.config import Settings
from backend.pdf_engine import TEMPLATE_CATALOG, render_pdf


@pytest.fixture()
def app(tmp_path: Path):
    settings = Settings(
        data_dir=tmp_path / "data",
        secret_key="test-secret-key",
        worker_concurrency=1,
    )
    flask_app = create_app(settings=settings, start_workers=False, seed_data=True)
    flask_app.config["TESTING"] = True
    yield flask_app


@pytest.fixture()
def client(app):
    return app.test_client()


def test_public_pages(client):
    assert client.get("/").status_code == 200
    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200
    # Unauthenticated access to /app redirects to /login
    resp = client.get("/app")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_all_10_templates_render_valid_pdf():
    assert len(TEMPLATE_CATALOG) == 10
    for tpl_id, meta in TEMPLATE_CATALOG.items():
        result = render_pdf(tpl_id, meta["sample_payload"])
        assert result.pdf_bytes.startswith(b"%PDF-1.4"), f"{tpl_id} did not emit PDF header"
        assert result.pdf_bytes.rstrip().endswith(b"%%EOF"), f"{tpl_id} missing EOF trailer"
        assert result.page_count >= 1
        assert len(result.pdf_bytes) > 800


def test_register_login_and_logout(client):
    r = client.post(
        "/api/auth/register",
        json={"name": "Test User", "email": "test@example.com", "password": "password123"},
    )
    assert r.status_code == 201
    assert r.get_json()["user"]["api_key"].startswith("cpdf_")

    assert client.get("/app").status_code == 200
    assert client.get("/api/auth/me").status_code == 200
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/me").status_code == 401

    login_r = client.post("/api/auth/login", json={"email": "test@example.com", "password": "password123"})
    assert login_r.status_code == 200


def test_dashboards_and_role_guards(client):
    # Sign in as standard user
    r = client.post("/api/auth/login", json={"email": "supriya@cloudpdf.io", "password": "demo123"})
    assert r.status_code == 200
    assert client.get("/api/dashboard/overview").status_code == 200
    assert client.get("/api/dashboard/analytics").status_code == 200
    assert client.get("/api/dashboard/analytics/export").status_code == 200
    assert client.get("/api/dashboard/admin").status_code == 403

    # Sign in as admin
    r_admin = client.post("/api/auth/login", json={"email": "admin@cloudpdf.io", "password": "admin123"})
    assert r_admin.status_code == 200
    admin_data = client.get("/api/dashboard/admin")
    assert admin_data.status_code == 200
    payload = admin_data.get_json()
    assert payload["system"]["total_users"] >= 2
    assert payload["system"]["templates_count"] == 10


def test_async_queue_worker_and_presigned_download(app, client):
    client.post("/api/auth/login", json={"email": "supriya@cloudpdf.io", "password": "demo123"})

    # Submit async job with idempotency key
    r1 = client.post(
        "/api/jobs",
        headers={"Idempotency-Key": "idem-001"},
        json={"template": "ticket", "payload": TEMPLATE_CATALOG["ticket"]["sample_payload"]},
    )
    r2 = client.post(
        "/api/jobs",
        headers={"Idempotency-Key": "idem-001"},
        json={"template": "ticket", "payload": TEMPLATE_CATALOG["ticket"]["sample_payload"]},
    )
    assert r1.status_code == 202
    job_id = r1.get_json()["job"]["job_id"]
    assert r2.get_json()["job"]["job_id"] == job_id

    # Process via worker pool
    assert app.extensions["worker_pool"].process_one() is True

    status_resp = client.get(f"/api/jobs/{job_id}").get_json()["job"]
    assert status_resp["status"] == "COMPLETED"
    dl_url = status_resp["download_url"]

    # Download via presigned URL even after logout (signature grants temp access)
    client.post("/api/auth/logout")
    pdf_resp = client.get(dl_url)
    assert pdf_resp.status_code == 200
    assert pdf_resp.mimetype == "application/pdf"
    assert pdf_resp.data.startswith(b"%PDF-1.4")

    # Tampered signature rejected
    bad_resp = client.get(dl_url + "tamper")
    assert bad_resp.status_code == 403


def test_api_key_sync_render_and_preview(client):
    login = client.post("/api/auth/login", json={"email": "supriya@cloudpdf.io", "password": "demo123"})
    api_key = login.get_json()["user"]["api_key"]
    client.post("/api/auth/logout")

    # Sync render using X-API-Key header
    resp = client.post(
        "/api/pdf/render",
        headers={"X-API-Key": api_key},
        json={"template": "resume", "payload": TEMPLATE_CATALOG["resume"]["sample_payload"]},
    )
    assert resp.status_code == 200
    assert resp.mimetype == "application/pdf"
    assert resp.data.startswith(b"%PDF-1.4")

    # Live preview endpoint
    prev = client.post(
        "/api/templates/proposal/preview",
        headers={"X-API-Key": api_key},
        json={"payload": TEMPLATE_CATALOG["proposal"]["sample_payload"]},
    )
    assert prev.status_code == 200
    assert prev.data.startswith(b"%PDF-1.4")
