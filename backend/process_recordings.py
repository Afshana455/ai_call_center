
import asyncio
import json
import os
import sys
import sqlite3

sys.path.append(os.path.dirname(__file__))

from database import init_db, DB_PATH
from llama import generate_summary

RECORDINGS_DIR = os.path.join(os.path.dirname(__file__), "../data/recordings")

RECORDING_META = [
    # Priya — 3 calls
    {"file": "call_9876543210_1.wav", "phone": "9876543210", "resolved": False, "timestamp": "2026-03-10 09:00:00"},
    {"file": "call_9876543210_2.wav", "phone": "9876543210", "resolved": False, "timestamp": "2026-03-15 14:00:00"},
    {"file": "call_9876543210_3.wav", "phone": "9876543210", "resolved": True,  "timestamp": "2026-03-18 11:00:00"},
    # Arjun — 2 calls
    {"file": "call_8765432109_1.wav", "phone": "8765432109", "resolved": True,  "timestamp": "2026-03-12 10:00:00"},
    {"file": "call_8765432109_2.wav", "phone": "8765432109", "resolved": True,  "timestamp": "2026-03-19 16:00:00"},
    # Lakshmi — 2 calls
    {"file": "call_7654321098_1.wav", "phone": "7654321098", "resolved": True,  "timestamp": "2026-03-11 08:30:00"},
    {"file": "call_7654321098_2.wav", "phone": "7654321098", "resolved": True,  "timestamp": "2026-03-16 12:00:00"},
    # Kiran — 2 calls
    {"file": "call_6543210987_1.wav", "phone": "6543210987", "resolved": True,  "timestamp": "2026-03-13 15:00:00"},
    {"file": "call_6543210987_2.wav", "phone": "6543210987", "resolved": False, "timestamp": "2026-03-19 17:00:00"},
]


def load_transcript(wav_path: str) -> list:
    """Load transcript JSON saved alongside the WAV by generate_audio.py."""
    json_path = wav_path.replace(".wav", "_transcript.json")
    if not os.path.exists(json_path):
        print(f"  Transcript not found: {json_path}")
        print("  Run generate_audio.py first.")
        return []
    with open(json_path, encoding="utf-8") as f:
        return json.load(f)


def detect_issue_type(transcript: list) -> str:
    """Detect issue type from transcript text using keywords."""
    full_text = " ".join(entry["text"].lower() for entry in transcript)
    if any(w in full_text for w in ["outage", "internet down", "no network", "no signal", "down since"]):
        return "network_outage"
    if any(w in full_text for w in ["charged twice", "billing", "refund", "overcharged", "recharge", "transaction"]):
        return "billing_dispute"
    if any(w in full_text for w in ["slow", "speed", "troubleshoot", "restart", "airplane mode"]):
        return "technical"
    if any(w in full_text for w in ["upgrade", "premium", "plan", "roaming"]):
        return "plan_inquiry"
    if any(w in full_text for w in ["switch", "cancel", "airtel", "jio", "competitor"]):
        return "churn_risk"
    return "general"


async def process_all():
    init_db()

    # Check existing records
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM call_history")
    existing = c.fetchone()[0]
    conn.close()

    if existing > 0:
        print(f"Database already has {existing} records.")
        ans = input("Re-process and overwrite? (y/n): ").strip().lower()
        if ans != "y":
            print("Skipping. Database unchanged.")
            return
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("DELETE FROM call_history")
        c.execute("DELETE FROM suggestions_log")
        c.execute("DELETE FROM transcripts")
        conn.commit()
        conn.close()
        print("Cleared existing records.\n")

    total = len(RECORDING_META)

    for i, meta in enumerate(RECORDING_META):
        wav_path = os.path.join(RECORDINGS_DIR, meta["file"])
        print(f"[{i+1}/{total}] {meta['file']} — phone: {meta['phone']}")

        # Load transcript from JSON — no Whisper, 100% accurate
        transcript = load_transcript(wav_path)
        if not transcript:
            print("  Skipping — transcript file missing.\n")
            continue

        print(f"  Loaded {len(transcript)} lines from transcript JSON.")

        # Generate summary using LLaMA
        print("  Generating summary with LLaMA...")
        summary    = await generate_summary(transcript)
        issue_type = detect_issue_type(transcript)
        print(f"  Issue: {issue_type}")
        print(f"  Summary: {summary[:90]}...")

        # Save to database with correct timestamp
        conn = sqlite3.connect(DB_PATH)
        cur  = conn.cursor()
        cur.execute("""
            INSERT INTO call_history (phone, issue_type, summary, resolved, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (meta["phone"], issue_type, summary, int(meta["resolved"]), meta["timestamp"]))
        call_id = cur.lastrowid

        # Also save full transcript lines for rich context retrieval
        for entry in transcript:
            cur.execute("""
                INSERT INTO transcripts (call_id, phone, speaker, text)
                VALUES (?, ?, ?, ?)
            """, (call_id, meta["phone"], entry["speaker"], entry["text"]))

        conn.commit()
        conn.close()
        print(f"  Saved — call_id: {call_id}, resolved: {meta['resolved']}\n")

    print(f"All {total} recordings processed successfully.")
    print("\nDatabase summary:")
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT phone, COUNT(*) FROM call_history GROUP BY phone ORDER BY phone")
    for phone, count in c.fetchall():
        names = {
            "9876543210": "Priya Sharma",
            "8765432109": "Arjun Mehta",
            "7654321098": "Lakshmi Venkat",
            "6543210987": "Kiran Patel"
        }
        name = names.get(phone, phone)
        print(f"  {phone} ({name}): {count} calls")
    conn.close()
    print("\nReady for live demo.")


if __name__ == "__main__":
    asyncio.run(process_all())