import json
import os
import sqlite3
from datetime import datetime
from .config import DB_PATH, HISTORY_FILE


def _get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db():
    """Create the applications table if it doesn't exist."""
    conn = _get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT NOT NULL,
            role TEXT NOT NULL,
            location TEXT DEFAULT '',
            job_url TEXT DEFAULT '',
            application_method TEXT DEFAULT '',
            match_score INTEGER DEFAULT 0,
            match_label TEXT DEFAULT '',
            application_date TEXT NOT NULL,
            status TEXT DEFAULT 'Analyzed',
            draft_created INTEGER DEFAULT 0,
            email_draft TEXT DEFAULT '',
            cover_letter TEXT DEFAULT '',
            form_payload TEXT DEFAULT '',
            job_data TEXT DEFAULT '',
            UNIQUE(company, role)
        )
    """)
    conn.commit()
    conn.close()


def migrate_json_history():
    """Migrate legacy JSON history to SQLite."""
    if not os.path.exists(HISTORY_FILE):
        return
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
        for entry in history:
            add_application(
                company=entry.get("company", ""),
                role=entry.get("role", ""),
                match_score=entry.get("match_score", 0),
                status=entry.get("application_status", "Analyzed"),
            )
    except (json.JSONDecodeError, KeyError):
        pass


# --- CRUD Operations ---

def add_application(
    company: str,
    role: str,
    match_score: int = 0,
    status: str = "Analyzed",
    location: str = "",
    job_url: str = "",
    application_method: str = "",
    match_label: str = "",
    email_draft: str = "",
    cover_letter: str = "",
    form_payload: str = "",
    job_data: str = "",
) -> int:
    """Add a new application. Returns the row id, or -1 if duplicate."""
    if has_applied(company, role):
        return -1

    conn = _get_connection()
    cursor = conn.execute(
        """
        INSERT INTO applications
            (company, role, location, job_url, application_method, match_score,
             match_label, application_date, status, draft_created,
             email_draft, cover_letter, form_payload, job_data)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            company, role, location, job_url, application_method,
            match_score, match_label, datetime.now().isoformat(),
            status, 1 if email_draft or cover_letter else 0,
            email_draft, cover_letter, form_payload, job_data,
        ),
    )
    conn.commit()
    row_id = cursor.lastrowid
    conn.close()
    return row_id


def has_applied(company: str, role: str) -> bool:
    conn = _get_connection()
    row = conn.execute(
        "SELECT id FROM applications WHERE LOWER(company) = LOWER(?) AND LOWER(role) = LOWER(?)",
        (company, role),
    ).fetchone()
    conn.close()
    return row is not None


def get_all_applications() -> list:
    conn = _get_connection()
    rows = conn.execute("SELECT * FROM applications ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_applications_by_status(status: str) -> list:
    conn = _get_connection()
    rows = conn.execute(
        "SELECT * FROM applications WHERE status = ? ORDER BY id DESC", (status,)
    ).fetchall()
    conn.close()
    return [dict(row) for row in rows]


def get_application_by_id(app_id: int) -> dict:
    conn = _get_connection()
    row = conn.execute("SELECT * FROM applications WHERE id = ?", (app_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_application_status(app_id: int, status: str) -> bool:
    conn = _get_connection()
    cursor = conn.execute(
        "UPDATE applications SET status = ? WHERE id = ?", (status, app_id)
    )
    conn.commit()
    updated = cursor.rowcount > 0
    conn.close()
    return updated


def update_application_drafts(
    app_id: int, email_draft: str = "", cover_letter: str = "", form_payload: str = ""
):
    conn = _get_connection()
    conn.execute(
        """
        UPDATE applications
        SET email_draft = ?, cover_letter = ?, form_payload = ?, draft_created = 1, status = 'Draft Ready'
        WHERE id = ?
        """,
        (email_draft, cover_letter, form_payload, app_id),
    )
    conn.commit()
    conn.close()


def get_stats() -> dict:
    conn = _get_connection()
    total = conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
    by_status = {}
    for row in conn.execute("SELECT status, COUNT(*) as cnt FROM applications GROUP BY status"):
        by_status[row["status"]] = row["cnt"]
    strong_matches = conn.execute(
        "SELECT COUNT(*) FROM applications WHERE match_score >= 80"
    ).fetchone()[0]
    avg_score = conn.execute(
        "SELECT AVG(match_score) FROM applications WHERE match_score > 0"
    ).fetchone()[0]
    conn.close()
    return {
        "total_applications": total,
        "by_status": by_status,
        "strong_matches": strong_matches,
        "average_score": round(avg_score, 1) if avg_score else 0,
    }


def delete_application(app_id: int) -> bool:
    conn = _get_connection()
    cursor = conn.execute("DELETE FROM applications WHERE id = ?", (app_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    return deleted


# Initialize on import
init_db()
