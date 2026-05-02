import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "../data/memory.db")


def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("""
        CREATE TABLE IF NOT EXISTS call_history (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            phone        TEXT NOT NULL,
            issue_type   TEXT,
            summary      TEXT,
            resolved     INTEGER DEFAULT 0,
            timestamp    TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("""
        CREATE TABLE IF NOT EXISTS suggestions_log (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id          INTEGER,
            suggestion_text  TEXT,
            was_used         INTEGER DEFAULT 0,
            timestamp        TEXT DEFAULT (datetime('now'))
        )
    """)

    # Full transcript storage — one row per spoken line
    c.execute("""
        CREATE TABLE IF NOT EXISTS transcripts (
            id        INTEGER PRIMARY KEY AUTOINCREMENT,
            call_id   INTEGER NOT NULL,
            phone     TEXT NOT NULL,
            speaker   TEXT NOT NULL,
            text      TEXT NOT NULL,
            timestamp TEXT DEFAULT (datetime('now'))
        )
    """)

    c.execute("CREATE INDEX IF NOT EXISTS idx_phone ON call_history(phone)")
    c.execute("CREATE INDEX IF NOT EXISTS idx_transcript_phone ON transcripts(phone)")

    conn.commit()
    conn.close()
    print("Database initialised at", DB_PATH)


def get_caller_history(phone: str) -> list:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT issue_type, summary, resolved, timestamp
        FROM call_history
        WHERE phone = ?
        ORDER BY timestamp DESC
        LIMIT 5
    """, (phone,))
    rows = c.fetchall()
    conn.close()
    return [
        {"issue": r[0], "summary": r[1], "resolved": bool(r[2]), "time": r[3]}
        for r in rows
    ]


def get_caller_transcript_context(phone: str, last_n_calls: int = 2) -> str:
    """
    Returns the last N calls' full transcripts as a formatted string.
    Used to give LLaMA richer context than just summaries.
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Get call IDs for this phone — last N calls
    c.execute("""
        SELECT id FROM call_history
        WHERE phone = ?
        ORDER BY timestamp DESC
        LIMIT ?
    """, (phone, last_n_calls))
    call_ids = [row[0] for row in c.fetchall()]

    if not call_ids:
        conn.close()
        return ""

    placeholders = ",".join("?" * len(call_ids))
    c.execute(f"""
        SELECT speaker, text, timestamp
        FROM transcripts
        WHERE call_id IN ({placeholders})
        ORDER BY timestamp ASC
    """, call_ids)
    rows = c.fetchall()
    conn.close()

    if not rows:
        return ""

    lines = [f"{r[0]}: {r[1]}" for r in rows]
    return "\n".join(lines)


def save_call(phone: str, issue_type: str, summary: str, resolved: bool) -> int:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO call_history (phone, issue_type, summary, resolved)
        VALUES (?, ?, ?, ?)
    """, (phone, issue_type, summary, int(resolved)))
    call_id = c.lastrowid
    conn.commit()
    conn.close()
    return call_id


def update_call(call_id: int, issue_type: str, summary: str, resolved: bool):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        UPDATE call_history
        SET issue_type = ?, summary = ?, resolved = ?
        WHERE id = ?
    """, (issue_type, summary, int(resolved), call_id))
    conn.commit()
    conn.close()


def save_transcript_line(call_id: int, phone: str, speaker: str, text: str):
    """Save one line of live transcript to the transcripts table."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO transcripts (call_id, phone, speaker, text)
        VALUES (?, ?, ?, ?)
    """, (call_id, phone, speaker, text))
    conn.commit()
    conn.close()


def log_suggestion(call_id: int, suggestion_text: str) -> int:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        INSERT INTO suggestions_log (call_id, suggestion_text, was_used)
        VALUES (?, ?, 0)
    """, (call_id, suggestion_text))
    suggestion_id = c.lastrowid
    conn.commit()
    conn.close()
    return suggestion_id


def mark_suggestion_used(suggestion_id: int):
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("UPDATE suggestions_log SET was_used = 1 WHERE id = ?", (suggestion_id,))
    conn.commit()
    conn.close()


def get_audit_log(call_id: int) -> list:
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("""
        SELECT id, suggestion_text, was_used, timestamp
        FROM suggestions_log
        WHERE call_id = ?
        ORDER BY timestamp
    """, (call_id,))
    rows = c.fetchall()
    conn.close()
    return [
        {"id": r[0], "text": r[1], "used": bool(r[2]), "time": r[3]}
        for r in rows
    ]