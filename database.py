"""
SQLite persistence layer for CampusFind.
Stores items, claims, and deleted-items undo history so state survives restarts.
Note: All DSA operations (search, sort, match, FIFO queue, LIFO stack) run inside
dsa_engine.py rather than relying on SQL ORDER BY / LIKE shortcuts.
"""

from __future__ import annotations
import json
import os
import sqlite3
from typing import List, Optional

DB_PATH = os.environ.get("CAMPUSFIND_DB", os.path.join(os.path.dirname(__file__), "campusfind.db"))


def get_connection(db_path: str = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS items (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                location TEXT NOT NULL,
                date TEXT NOT NULL,
                report_type TEXT NOT NULL CHECK(report_type IN ('lost', 'found')),
                status TEXT NOT NULL DEFAULT 'Active',
                created_seq INTEGER PRIMARY KEY AUTOINCREMENT
            )
            """.replace("id TEXT PRIMARY KEY,", "id TEXT UNIQUE NOT NULL,")
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS claims (
                claim_id TEXT PRIMARY KEY,
                item_id TEXT NOT NULL,
                claimant_label TEXT NOT NULL,
                verification_note TEXT NOT NULL,
                submitted_at TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'Pending',
                reviewer_note TEXT DEFAULT ''
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS deleted_stack (
                stack_seq INTEGER PRIMARY KEY AUTOINCREMENT,
                item_json TEXT NOT NULL,
                deleted_at TEXT NOT NULL
            )
            """
        )
        conn.commit()


def _row_to_item(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "name": row["name"],
        "category": row["category"],
        "description": row["description"],
        "location": row["location"],
        "date": row["date"],
        "report_type": row["report_type"],
        "status": row["status"],
    }


def _row_to_claim(row: sqlite3.Row) -> dict:
    return {
        "claim_id": row["claim_id"],
        "item_id": row["item_id"],
        "claimant_label": row["claimant_label"],
        "verification_note": row["verification_note"],
        "submitted_at": row["submitted_at"],
        "status": row["status"],
        "reviewer_note": row["reviewer_note"] or "",
    }


def fetch_all_items(db_path: str = DB_PATH) -> List[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM items ORDER BY created_seq ASC").fetchall()
        return [_row_to_item(r) for r in rows]


def insert_item(item: dict, db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO items (id, name, category, description, location, date, report_type, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["id"],
                item["name"],
                item["category"],
                item["description"],
                item["location"],
                item["date"],
                item["report_type"],
                item["status"],
            ),
        )
        conn.commit()


def update_item_db(item_id: str, item: dict, db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE items
            SET name = ?, category = ?, description = ?, location = ?, date = ?, report_type = ?, status = ?
            WHERE id = ?
            """,
            (
                item["name"],
                item["category"],
                item["description"],
                item["location"],
                item["date"],
                item["report_type"],
                item["status"],
                item_id,
            ),
        )
        conn.commit()


def delete_item_db(item_id: str, deleted_record: dict, deleted_at: str, db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute("DELETE FROM items WHERE id = ?", (item_id,))
        conn.execute(
            "INSERT INTO deleted_stack (item_json, deleted_at) VALUES (?, ?)",
            (json.dumps(deleted_record), deleted_at),
        )
        conn.commit()


def fetch_deleted_stack(db_path: str = DB_PATH) -> List[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT item_json FROM deleted_stack ORDER BY stack_seq ASC").fetchall()
        return [json.loads(r["item_json"]) for r in rows]


def pop_deleted_stack_db(db_path: str = DB_PATH) -> Optional[dict]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT stack_seq, item_json FROM deleted_stack ORDER BY stack_seq DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        item = json.loads(row["item_json"])
        conn.execute("DELETE FROM deleted_stack WHERE stack_seq = ?", (row["stack_seq"],))
        conn.execute(
            """
            INSERT OR REPLACE INTO items (id, name, category, description, location, date, report_type, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item["id"],
                item["name"],
                item["category"],
                item["description"],
                item["location"],
                item["date"],
                item["report_type"],
                item["status"],
            ),
        )
        conn.commit()
        return item


def fetch_all_claims(db_path: str = DB_PATH) -> List[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute("SELECT * FROM claims ORDER BY rowid ASC").fetchall()
        return [_row_to_claim(r) for r in rows]


def fetch_pending_claims(db_path: str = DB_PATH) -> List[dict]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM claims WHERE status = 'Pending' ORDER BY rowid ASC"
        ).fetchall()
        return [_row_to_claim(r) for r in rows]


def insert_claim(claim: dict, db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO claims (claim_id, item_id, claimant_label, verification_note, submitted_at, status, reviewer_note)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                claim["claim_id"],
                claim["item_id"],
                claim["claimant_label"],
                claim["verification_note"],
                claim["submitted_at"],
                claim["status"],
                claim.get("reviewer_note", ""),
            ),
        )
        conn.commit()


def update_claim_status(claim_id: str, status: str, reviewer_note: str = "", db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE claims SET status = ?, reviewer_note = ? WHERE claim_id = ?",
            (status, reviewer_note, claim_id),
        )
        conn.commit()


def update_item_status(item_id: str, status: str, db_path: str = DB_PATH) -> None:
    with get_connection(db_path) as conn:
        conn.execute("UPDATE items SET status = ? WHERE id = ?", (status, item_id))
        conn.commit()
