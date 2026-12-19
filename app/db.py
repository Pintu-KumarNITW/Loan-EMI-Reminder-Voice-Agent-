import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

def _db_path():
    """Resolve the path at runtime so values loaded from .env are respected."""
    return os.getenv("DATABASE_PATH", "data/emi_agent.db")

def _connect():
    db_path = _db_path()
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                phone_number TEXT NOT NULL,
                loan_id TEXT NOT NULL,
                due_date TEXT NOT NULL,
                emi_amount REAL NOT NULL,
                notes TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS call_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                call_sid TEXT,
                call_status TEXT,
                from_number TEXT,
                to_number TEXT,
                payload TEXT NOT NULL,
                received_at TEXT NOT NULL
            )
        """)

def create_reminder(data):
    with _connect() as conn:
        cur = conn.execute("""
            INSERT INTO reminders
            (customer_name, phone_number, loan_id, due_date, emi_amount, notes, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            data["customer_name"], data["phone_number"], data["loan_id"],
            data["due_date"], data["emi_amount"], data.get("notes"),
            datetime.now(timezone.utc).isoformat()
        ))
        return cur.lastrowid

def list_reminders():
    with _connect() as conn:
        rows = conn.execute("SELECT * FROM reminders ORDER BY id DESC").fetchall()
        return [dict(row) for row in rows]

def save_call_event(data):
    payload = dict(data)
    with _connect() as conn:
        cur = conn.execute("""
            INSERT INTO call_events (call_sid, call_status, from_number, to_number, payload, received_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            payload.get("CallSid") or payload.get("call_sid"),
            payload.get("CallStatus") or payload.get("call_status"),
            payload.get("From") or payload.get("from"),
            payload.get("To") or payload.get("to"),
            json.dumps(payload, default=str),
            datetime.now(timezone.utc).isoformat()
        ))
        return cur.lastrowid

def get_stats():
    with _connect() as conn:
        reminder_count = conn.execute("SELECT COUNT(*) FROM reminders").fetchone()[0]
        call_count = conn.execute("SELECT COUNT(*) FROM call_events").fetchone()[0]
    return {"reminders": reminder_count, "call_events": call_count}
