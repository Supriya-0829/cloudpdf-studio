"""Flask application factory wiring backend APIs, worker pool, and frontend pages."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from flask import Flask, jsonify, redirect, render_template, session, url_for

from backend.auth import TokenBucketRateLimiter
from backend.config import Settings
from backend.database import Database
from backend.pdf_engine import TEMPLATE_CATALOG, render_pdf
from backend.queue import JobQueue
from backend.routes.auth_routes import auth_bp
from backend.routes.dashboard_routes import dashboard_bp
from backend.routes.job_routes import job_bp
from backend.routes.storage_routes import storage_bp
from backend.routes.template_routes import template_bp
from backend.storage import CloudObjectStorage
from backend.worker import WorkerPool


def create_app(settings: Settings | None = None, start_workers: bool = True, seed_data: bool = True) -> Flask:
    cfg = settings or Settings()
    cfg.ensure_dirs()

    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
    app = Flask(
        __name__,
        template_folder=str(frontend_dir / "templates"),
        static_folder=str(frontend_dir / "static"),
        static_url_path="/static",
    )
    app.secret_key = cfg.secret_key
    app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=7)
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 MB upload cap

    db = Database(cfg.db_path)
    storage = CloudObjectStorage(cfg.storage_dir, cfg.bucket_name, cfg.secret_key)
    queue = JobQueue(db)
    rate_limiter = TokenBucketRateLimiter(default_rpm=cfg.rate_limit_rpm)
    worker_pool = WorkerPool(queue=queue, storage=storage, concurrency=cfg.worker_concurrency)

    if seed_data:
        db.seed_demo_data(storage=storage, render_fn=render_pdf, sample_templates=TEMPLATE_CATALOG)

    if start_workers:
        worker_pool.start()

    app.extensions["settings"] = cfg
    app.extensions["db"] = db
    app.extensions["storage"] = storage
    app.extensions["queue"] = queue
    app.extensions["rate_limiter"] = rate_limiter
    app.extensions["worker_pool"] = worker_pool

    # Register REST API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(template_bp)
    app.register_blueprint(job_bp)
    app.register_blueprint(storage_bp)
    app.register_blueprint(dashboard_bp)

    # ------------------------------------------------------------------
    # Website & App Pages
    # ------------------------------------------------------------------

    @app.get("/")
    def landing():
        is_signed_in = bool(session.get("user_id"))
        templates = list(TEMPLATE_CATALOG.values())
        return render_template(
            "landing.html",
            app_name=cfg.app_name,
            templates=templates,
            is_signed_in=is_signed_in,
        )

    @app.get("/login")
    def login_page():
        if session.get("user_id") and db.get_user_by_id(session["user_id"]):
            return redirect(url_for("app_console"))
        return render_template("login.html", app_name=cfg.app_name)

    @app.get("/register")
    def register_page():
        if session.get("user_id") and db.get_user_by_id(session["user_id"]):
            return redirect(url_for("app_console"))
        return render_template("login.html", app_name=cfg.app_name, initial_mode="register")

    @app.get("/app")
    def app_console():
        user_id = session.get("user_id")
        if not user_id or not db.get_user_by_id(user_id):
            return redirect(url_for("login_page"))
        return render_template("app.html", app_name=cfg.app_name)

    @app.get("/health")
    def health():
        return jsonify(
            {
                "status": "healthy",
                "service": cfg.app_name,
                "workers": worker_pool.health(),
                "templates": len(TEMPLATE_CATALOG),
            }
        )

    return app
