"""Authentication and profile management routes."""

from __future__ import annotations

from flask import Blueprint, current_app, g, jsonify, request, session

from backend.auth import login_required
from backend.database import Database, verify_password

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register():
    body = request.get_json(silent=True) or {}
    name = str(body.get("name", "")).strip()
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    if len(name) < 2:
        return jsonify({"error": "Please enter your full name (at least 2 characters)."}), 400
    if "@" not in email or "." not in email.split("@")[-1]:
        return jsonify({"error": "Please provide a valid email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters long."}), 400

    db: Database = current_app.extensions["db"]
    if db.get_user_by_email(email) is not None:
        return jsonify({"error": "An account with this email already exists."}), 409

    user = db.create_user(name=name, email=email, password=password, role="user", plan="Free", rpm_limit=60)
    session.clear()
    session["user_id"] = user["id"]
    session.permanent = True
    return jsonify({"user": db.public_user(user, include_api_key=True)}), 201


@auth_bp.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    email = str(body.get("email", "")).strip().lower()
    password = str(body.get("password", ""))

    if not email or not password:
        return jsonify({"error": "Email and password are required."}), 400

    db: Database = current_app.extensions["db"]
    user = db.get_user_by_email(email)
    if user is None or not verify_password(password, user["password_hash"]):
        return jsonify({"error": "Invalid email or password."}), 401
    if not user["is_active"]:
        return jsonify({"error": "This account has been suspended. Contact an administrator."}), 403

    session.clear()
    session["user_id"] = user["id"]
    session.permanent = True
    return jsonify({"user": db.public_user(user, include_api_key=True)})


@auth_bp.post("/logout")
def logout():
    session.clear()
    return jsonify({"status": "signed_out"})


@auth_bp.get("/me")
@login_required
def me():
    db: Database = current_app.extensions["db"]
    return jsonify({"user": db.public_user(g.user, include_api_key=True)})


@auth_bp.post("/api-key/regenerate")
@login_required
def regenerate_key():
    db: Database = current_app.extensions["db"]
    new_key = db.regenerate_api_key(g.user["id"])
    return jsonify({"api_key": new_key})
