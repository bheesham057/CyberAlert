import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "cyberalert.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS scan_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            scan_type TEXT NOT NULL,
            input_data TEXT NOT NULL,
            risk_level TEXT NOT NULL,
            result TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS device_status (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_name TEXT NOT NULL,
            connection_status TEXT DEFAULT 'Offline',
            last_seen TIMESTAMP,
            led_status TEXT DEFAULT 'OFF',
            buzzer_status TEXT DEFAULT 'OFF'
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS security_alerts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            alert_type TEXT NOT NULL,
            message TEXT NOT NULL,
            risk_level TEXT NOT NULL,
            phone_number TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Migration: add phone_number column if table already exists without it
    cursor.execute("PRAGMA table_info(security_alerts)")
    columns = [col[1] for col in cursor.fetchall()]
    if "phone_number" not in columns:
        cursor.execute("ALTER TABLE security_alerts ADD COLUMN phone_number TEXT")
        print("Migration: phone_number column added to security_alerts.")

    connection.commit()
    connection.close()

    print("CyberAlert database initialized successfully!")


if __name__ == "__main__":
    initialize_database()