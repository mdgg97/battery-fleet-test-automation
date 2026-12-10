"""Battery Fleet Monitor - a small web app + REST API used as the system under test.

Run locally:  python -m app.app   ->  http://127.0.0.1:5000  (user: tester / pass: battery123)
"""

from __future__ import annotations

import copy
import secrets
from datetime import UTC, datetime
from functools import wraps

from flask import Flask, jsonify, redirect, render_template, request, session, url_for

from app.domain import ValidationError, calculate_soh, classify_soh

USERS = {"tester": "battery123", "viewer": "readonly1"}
ROLES = {"tester": "editor", "viewer": "viewer"}

SEED_RECORDED_AT = "2026-11-02T08:00:00+00:00"

SEED_BATTERIES = [
    {"id": "BAT-001", "model": "NMC 18650", "nominal_capacity_ah": 3.0, "measured_capacity_ah": 2.85},
    {"id": "BAT-002", "model": "LFP 32700", "nominal_capacity_ah": 6.0, "measured_capacity_ah": 4.5},
    {"id": "BAT-003", "model": "NMC 21700", "nominal_capacity_ah": 5.0, "measured_capacity_ah": 3.2},
    {"id": "BAT-004", "model": "LFP Prismatic", "nominal_capacity_ah": 100.0, "measured_capacity_ah": 92.0},
]


def _with_status(battery: dict) -> dict:
    soh = calculate_soh(battery["measured_capacity_ah"], battery["nominal_capacity_ah"])
    return {**battery, "soh_percent": soh, "status": classify_soh(soh)}


def _history_entry(battery: dict, capacity: float, recorded_at: str) -> dict:
    soh = calculate_soh(capacity, battery["nominal_capacity_ah"])
    return {"measured_capacity_ah": capacity, "soh_percent": soh,
            "status": classify_soh(soh), "recorded_at": recorded_at}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _seed_history() -> dict:
    """Every battery starts with its initial measurement (REQ-011)."""
    return {b["id"]: [_history_entry(b, b["measured_capacity_ah"], SEED_RECORDED_AT)]
            for b in SEED_BATTERIES}


def create_app(testing: bool = False) -> Flask:
    app = Flask(__name__)
    app.config["TESTING"] = testing
    app.secret_key = secrets.token_hex(16)
    state = {"batteries": copy.deepcopy(SEED_BATTERIES), "history": _seed_history(), "tokens": {}}

    def find(battery_id: str) -> dict | None:
        return next((b for b in state["batteries"] if b["id"] == battery_id), None)

    def save_measurement(battery: dict, capacity: float) -> None:
        """Store a validated measurement and put it on top of the history (newest first)."""
        battery["measured_capacity_ah"] = capacity
        state["history"][battery["id"]].insert(0, _history_entry(battery, capacity, _now()))

    # ---------- REST API ----------
    def token_required(editor_only: bool = False):
        def decorator(view):
            @wraps(view)
            def wrapper(*args, **kwargs):
                header = request.headers.get("Authorization", "")
                token = header.removeprefix("Bearer ").strip()
                user = state["tokens"].get(token)
                if not user:
                    return jsonify(error="unauthorized"), 401
                if editor_only and ROLES[user] != "editor":
                    return jsonify(error="forbidden"), 403
                return view(*args, **kwargs)
            return wrapper
        return decorator

    @app.post("/api/login")
    def api_login():
        body = request.get_json(silent=True) or {}
        user, pw = body.get("username"), body.get("password")
        if USERS.get(user) != pw or user is None:
            return jsonify(error="invalid credentials"), 401
        token = secrets.token_hex(16)
        state["tokens"][token] = user
        return jsonify(token=token, role=ROLES[user])

    @app.get("/api/batteries")
    @token_required()
    def api_list():
        items = [_with_status(b) for b in state["batteries"]]
        wanted = request.args.get("status")
        if wanted:
            items = [b for b in items if b["status"] == wanted.upper()]
        return jsonify(items)

    @app.get("/api/batteries/<battery_id>")
    @token_required()
    def api_get(battery_id):
        battery = find(battery_id)
        if not battery:
            return jsonify(error="not found"), 404
        return jsonify(_with_status(battery))

    @app.post("/api/batteries/<battery_id>/measurements")
    @token_required(editor_only=True)
    def api_measure(battery_id):
        battery = find(battery_id)
        if not battery:
            return jsonify(error="not found"), 404
        body = request.get_json(silent=True) or {}
        value = body.get("measured_capacity_ah")
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            return jsonify(error="measured_capacity_ah must be a number"), 400
        try:
            calculate_soh(value, battery["nominal_capacity_ah"])
        except ValidationError as exc:
            return jsonify(error=str(exc)), 422
        save_measurement(battery, float(value))
        return jsonify(_with_status(battery)), 201

    @app.get("/api/batteries/<battery_id>/measurements")
    @token_required()
    def api_history(battery_id):
        if not find(battery_id):
            return jsonify(error="not found"), 404
        return jsonify(state["history"][battery_id])

    if testing:
        @app.post("/api/test/reset")
        def api_reset():
            state["batteries"] = copy.deepcopy(SEED_BATTERIES)
            state["history"] = _seed_history()
            state["tokens"].clear()
            return jsonify(status="reset")

    # ---------- Web UI ----------
    @app.route("/", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            user = request.form.get("username", "")
            if USERS.get(user) == request.form.get("password"):
                session["user"] = user
                return redirect(url_for("dashboard"))
            error = "Invalid username or password"
        return render_template("login.html", error=error)

    @app.get("/logout")
    def logout():
        session.clear()
        return redirect(url_for("login"))

    @app.get("/dashboard")
    def dashboard():
        if "user" not in session:
            return redirect(url_for("login"))
        items = [_with_status(b) for b in state["batteries"]]
        wanted = request.args.get("status", "")
        if wanted:
            items = [b for b in items if b["status"] == wanted]
        return render_template("dashboard.html", batteries=items, status=wanted, user=session["user"])

    @app.route("/battery/<battery_id>", methods=["GET", "POST"])
    def detail(battery_id):
        if "user" not in session:
            return redirect(url_for("login"))
        battery = find(battery_id)
        if not battery:
            return "Battery not found", 404
        error = message = None
        can_edit = ROLES[session["user"]] == "editor"
        if request.method == "POST" and can_edit:
            try:
                value = float(request.form.get("measured_capacity_ah", ""))
                calculate_soh(value, battery["nominal_capacity_ah"])
                save_measurement(battery, value)
                message = "Measurement saved"
            except (ValueError, ValidationError) as exc:
                error = str(exc) if isinstance(exc, ValidationError) else "Please enter a number"
        return render_template("detail.html", b=_with_status(battery), error=error,
                               message=message, can_edit=can_edit,
                               history=state["history"][battery_id])

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
