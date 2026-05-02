import sqlite3
import os
import sys

sys.path.append(os.path.dirname(__file__))
from database import init_db, DB_PATH

def seed():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Check if already seeded
    c.execute("SELECT COUNT(*) FROM call_history WHERE phone = '9876543210'")
    if c.fetchone()[0] > 0:
        print("Demo data already exists. Skipping seed.")
        conn.close()
        return

    demo_calls = [
        (
            "9876543210",
            "network_outage",
            "Customer reported internet down for 6 hours. Known outage confirmed in area PIN 641001. ETA given as 4pm. Customer dissatisfied.",
            0,
            "2026-03-17 10:30:00"
        ),
        (
            "9876543210",
            "network_outage",
            "Same outage issue reported again. Customer very frustrated. Partial fix applied but issue persisted. Escalated to field team.",
            0,
            "2026-03-18 14:15:00"
        ),
        (
            "9876543210",
            "billing_dispute",
            "Customer overcharged by Rs.200 in February bill. Refund initiated. Resolved successfully.",
            1,
            "2026-03-10 09:00:00"
        ),
    ]

    c.executemany("""
        INSERT INTO call_history
        (phone, issue_type, summary, resolved, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """, demo_calls)

    conn.commit()
    conn.close()
    print("Demo data seeded successfully.")
    print("Phone 9876543210 now has 3 past calls.")
    print("Repeat caller banner will appear in demo.")

if __name__ == "__main__":
    seed()