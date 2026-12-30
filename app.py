"""
CampusFind — Flask Web Application
"""

from __future__ import annotations
import json
import os
import secrets
from datetime import datetime
from functools import wraps
from flask import Flask, jsonify, render_template, request, session

import database
from benchmarks import run_benchmarks
from dsa_engine import CampusFindEngine, bubble_sort, insertion_sort, linear_search
from seed_data import CATEGORIES, LOCATIONS, get_seed_claims, get_seed_items

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", secrets.token_hex(24))
REVIEWER_PIN = os.environ.get("REVIEWER_PIN", "2026")

engine = CampusFindEngine(hash_capacity=64)


def bootstrap() -> None:
    database.init_db()
    items = database.fetch_all_items()
    if not items:
        for item in get_seed_items():
            database.insert_item(item)
        for claim in get_seed_claims():
            database.insert_claim(claim)
        items = database.fetch_all_items()
    pending_claims = database.fetch_pending_claims()
    deleted_stack = database.fetch_deleted_stack()
    engine.load_from_records(items, pending_claims, deleted_stack)


bootstrap()


def _next_item_id() -> str:
    max_num = 0
    for item in engine.items.to_list() + engine.undo_stack.to_list():
        raw = str(item.get("id", ""))
        if raw.startswith("CF-"):
            try:
                max_num = max(max_num, int(raw.split("-")[1]))
            except ValueError:
                pass
    return f"CF-{max_num + 1:04d}"


def _next_claim_id() -> str:
    max_num = 1000
    for c in database.fetch_all_claims():
        raw = str(c.get("claim_id", ""))
        if raw.startswith("CLM-"):
            try:
                max_num = max(max_num, int(raw.split("-")[1]))
            except ValueError:
                pass
    return f"CLM-{max_num + 1}"


def reviewer_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("is_reviewer"):
            return jsonify({"error": "Reviewer authentication required."}), 401
        return fn(*args, **kwargs)
    return wrapper


@app.route("/")
def index():
    return render_template("index.html", categories=CATEGORIES, locations=LOCATIONS, is_reviewer=bool(session.get("is_reviewer")))


@app.route("/api/summary", methods=["GET"])
def api_summary():
    items = engine.items.to_list()
    return jsonify({
        "total_items": len(items),
        "lost_items": sum(1 for x in items if x["report_type"] == "lost"),
        "found_items": sum(1 for x in items if x["report_type"] == "found"),
        "returned_items": sum(1 for x in items if x["status"] == "Returned"),
        "pending_claims": len(engine.claim_queue),
        "undo_stack_size": len(engine.undo_stack),
        "id_hash_stats": engine.id_index.stats(),
        "name_hash_stats": engine.name_index.stats(),
        "category_hash_stats": engine.found_category_index.stats(),
        "is_reviewer": bool(session.get("is_reviewer")),
    })


@app.route("/api/items", methods=["GET"])
def api_get_items():
    report_type = request.args.get("type", "").strip().lower()
    items = engine.items.to_list()
    if report_type in ("lost", "found"):
        items = [x for x in items if x["report_type"] == report_type]
    return jsonify({"items": items, "count": len(items), "structure": "Singly Linked List"})


@app.route("/api/items", methods=["POST"])
def api_create_item():
    data = request.get_json(silent=True) or {}
    required = ["name", "category", "description", "location", "date", "report_type"]
    missing = [k for k in required if not str(data.get(k, "")).strip()]
    if missing:
        return jsonify({"error": f"Missing required fields: {', '.join(missing)}"}), 400
    rtype = str(data["report_type"]).strip().lower()
    if rtype not in ("lost", "found"):
        return jsonify({"error": "report_type must be 'lost' or 'found'"}), 400
    item = {
        "id": _next_item_id(), "name": str(data["name"]).strip(),
        "category": str(data["category"]).strip(), "description": str(data["description"]).strip(),
        "location": str(data["location"]).strip(), "date": str(data["date"]).strip()[:10],
        "report_type": rtype, "status": "Active",
    }
    database.insert_item(item)
    engine.index_item(item)
    match_info = engine.match_lost_item(item["id"]) if rtype == "lost" else None
    return jsonify({"item": item, "match_suggestions": match_info}), 201


@app.route("/api/items/<item_id>", methods=["PUT"])
def api_update_item(item_id: str):
    data = request.get_json(silent=True) or {}
    allowed = {"name", "category", "description", "location", "date", "report_type", "status"}
    updates = {k: str(v).strip() for k, v in data.items() if k in allowed and str(v).strip()}
    if not updates:
        return jsonify({"error": "No valid fields to update."}), 400
    if "report_type" in updates:
        updates["report_type"] = updates["report_type"].lower()
        if updates["report_type"] not in ("lost", "found"):
            return jsonify({"error": "report_type must be 'lost' or 'found'"}), 400
    updated = engine.update_item(item_id, updates)
    if updated is None:
        return jsonify({"error": "Item not found."}), 404
    database.update_item_db(item_id, updated)
    return jsonify({"item": updated})


@app.route("/api/items/<item_id>", methods=["DELETE"])
def api_delete_item(item_id: str):
    removed = engine.delete_item(item_id)
    if removed is None:
        return jsonify({"error": "Item not found."}), 404
    database.delete_item_db(item_id, removed, datetime.now().isoformat(timespec="seconds"))
    return jsonify({"deleted": removed, "undo_stack_size": len(engine.undo_stack)})


@app.route("/api/search", methods=["GET"])
def api_search():
    query = request.args.get("q", "").strip()
    mode = request.args.get("mode", "linear_name").strip()
    if not query:
        return jsonify({"error": "Please provide a search query."}), 400
    items = engine.items.to_list()
    if mode == "hash_id":
        return jsonify(engine.hash_lookup_by_id(query))
    if mode == "hash_name":
        return jsonify(engine.hash_lookup_by_name(query))
    if mode == "linear_category":
        return jsonify(linear_search(items, query, field="category"))
    return jsonify(linear_search(items, query, field="name"))


@app.route("/api/sort", methods=["GET"])
def api_sort():
    key = request.args.get("by", "name").strip().lower()
    if key not in ("name", "date"):
        key = "name"
    reverse = request.args.get("order", "asc").strip().lower() == "desc"
    items = engine.items.to_list()
    bubble_res = bubble_sort(items, key_name=key, reverse=reverse)
    insertion_res = insertion_sort(items, key_name=key, reverse=reverse)
    same_order = [x[key].lower() for x in bubble_res["items"]] == [x[key].lower() for x in insertion_res["items"]]
    return jsonify({
        "sort_by": key, "order": "desc" if reverse else "asc",
        "results_identical": same_order,
        "bubble_sort": {k: v for k, v in bubble_res.items() if k != "items"},
        "insertion_sort": {k: v for k, v in insertion_res.items() if k != "items"},
        "items": insertion_res["items"],
    })


@app.route("/api/matches/<item_id>", methods=["GET"])
def api_matches(item_id: str):
    result = engine.match_lost_item(item_id)
    if result is None:
        return jsonify({"error": "Item not found."}), 404
    return jsonify(result)


@app.route("/api/reviewer/login", methods=["POST"])
def api_reviewer_login():
    data = request.get_json(silent=True) or {}
    if secrets.compare_digest(str(data.get("pin", "")).strip(), REVIEWER_PIN):
        session["is_reviewer"] = True
        return jsonify({"ok": True, "is_reviewer": True})
    return jsonify({"error": "Invalid reviewer PIN."}), 403


@app.route("/api/reviewer/logout", methods=["POST"])
def api_reviewer_logout():
    session.pop("is_reviewer", None)
    return jsonify({"ok": True, "is_reviewer": False})


@app.route("/api/claims", methods=["GET"])
def api_list_claims():
    is_rev = bool(session.get("is_reviewer"))
    pending = engine.claim_queue.to_list()
    all_claims = database.fetch_all_claims()

    def sanitize(c: dict) -> dict:
        if is_rev:
            return c
        return {
            "claim_id": c["claim_id"], "item_id": c["item_id"],
            "claimant_label": c["claimant_label"], "submitted_at": c["submitted_at"],
            "status": c["status"], "verification_note": "[Private — reviewer sign-in required]",
            "reviewer_note": c.get("reviewer_note", ""),
        }

    return jsonify({
        "queue_fifo": [sanitize(c) for c in pending],
        "history": [sanitize(c) for c in all_claims if c["status"] != "Pending"],
        "queue_size": len(pending), "is_reviewer": is_rev,
    })


@app.route("/api/claims", methods=["POST"])
def api_submit_claim():
    data = request.get_json(silent=True) or {}
    item_id = str(data.get("item_id", "")).strip()
    claimant_label = str(data.get("claimant_label", "")).strip()
    verification_note = str(data.get("verification_note", "")).strip()
    if not item_id or not claimant_label or not verification_note:
        return jsonify({"error": "item_id, claimant_label, and verification_note are required."}), 400
    item = engine.id_index.get(item_id)[0]
    if item is None:
        return jsonify({"error": "Found item ID does not exist."}), 404
    if item["report_type"] != "found":
        return jsonify({"error": "Claims can only be submitted for found items."}), 400
    if item["status"] == "Returned":
        return jsonify({"error": "This item has already been returned."}), 400
    claim = {
        "claim_id": _next_claim_id(), "item_id": item_id,
        "claimant_label": claimant_label, "verification_note": verification_note,
        "submitted_at": datetime.now().isoformat(timespec="seconds"),
        "status": "Pending", "reviewer_note": "",
    }
    database.insert_claim(claim)
    engine.claim_queue.enqueue(claim)
    return jsonify({"claim": claim, "queue_size": len(engine.claim_queue)}), 201


@app.route("/api/claims/process", methods=["POST"])
@reviewer_required
def api_process_next_claim():
    if engine.claim_queue.is_empty():
        return jsonify({"error": "Claim queue is empty."}), 400
    data = request.get_json(silent=True) or {}
    decision = str(data.get("decision", "")).strip().lower()
    reviewer_note = str(data.get("reviewer_note", "")).strip()
    if decision not in ("approve", "reject"):
        return jsonify({"error": "decision must be 'approve' or 'reject'"}), 400
    claim = engine.claim_queue.dequeue()
    assert claim is not None
    new_status = "Approved" if decision == "approve" else "Rejected"
    claim["status"] = new_status
    claim["reviewer_note"] = reviewer_note
    database.update_claim_status(claim["claim_id"], new_status, reviewer_note)
    if decision == "approve":
        engine.update_item(claim["item_id"], {"status": "Returned"})
        database.update_item_status(claim["item_id"], "Returned")
    return jsonify({"processed_claim": claim, "remaining_queue_size": len(engine.claim_queue)})


@app.route("/api/undo", methods=["GET"])
def api_get_undo_stack():
    return jsonify({"stack_size": len(engine.undo_stack), "stack_lifo": engine.undo_stack.to_list()})


@app.route("/api/undo", methods=["POST"])
def api_undo_delete():
    if engine.undo_stack.is_empty():
        return jsonify({"error": "Nothing to undo — stack is empty."}), 400
    restored = engine.undo_last_delete()
    database.pop_deleted_stack_db()
    return jsonify({"restored": restored, "undo_stack_size": len(engine.undo_stack)})


@app.route("/api/benchmarks", methods=["GET"])
def api_benchmarks():
    refresh = request.args.get("refresh", "0") == "1"
    bench_path = os.path.join(os.path.dirname(__file__), "docs", "benchmark_results.json")
    if not refresh and os.path.exists(bench_path):
        with open(bench_path, "r", encoding="utf-8") as f:
            return jsonify(json.load(f))
    return jsonify(run_benchmarks(sizes=[50, 100, 500], repeats=3))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
