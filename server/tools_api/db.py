import sqlite3
from pathlib import Path

from server.common.config import get_settings

SEED_APPOINTMENTS = [
    (1001, "Priya Sharma", "Dental Checkup", "2026-09-02", "10:30", "confirmed"),
    (1002, "Rahul Verma", "Eye Test", "2026-09-05", "15:00", "confirmed"),
    (1003, "Anjali Singh", "Physiotherapy", "2026-09-01", "09:00", "confirmed"),
    (1004, "Karan Mehta", "General Checkup", "2026-09-08", "11:15", "confirmed"),
    (1005, "Sneha Iyer", "Dental Checkup", "2026-09-10", "16:45", "confirmed"),
]


def get_connection() -> sqlite3.Connection:
    db_path = Path(get_settings().tools_api_db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    db_path = Path(get_settings().tools_api_db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    conn = get_connection()
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY,
                customer_name TEXT NOT NULL,
                service TEXT NOT NULL,
                date TEXT NOT NULL,
                time TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
        if count == 0:
            conn.executemany(
                "INSERT INTO appointments (id, customer_name, service, date, time, status) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                SEED_APPOINTMENTS,
            )
        conn.commit()
    finally:
        conn.close()
