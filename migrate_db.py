"""
Run this ONCE to migrate hot_capacitance.db to the new schema.
It adds the `timestamp` and `id` columns and updates the UNIQUE constraint.

Safe to re-run — it checks whether migration is already done first.
"""

import sqlite3

DB_PATH = "hot_capacitance.db"
PLACEHOLDER_TIMESTAMP = "2025-01-01T00:00:00"  # assigned to all pre-existing rows


def already_migrated(conn) -> bool:
    cols = [r[1] for r in conn.execute("PRAGMA table_info(measurements)").fetchall()]
    return "timestamp" in cols and "id" in cols


def migrate():
    conn = sqlite3.connect(DB_PATH)

    if already_migrated(conn):
        print("Database already migrated — nothing to do.")
        conn.close()
        return

    print("Starting migration...")

    conn.executescript(f"""
        -- Step 1: add timestamp to old table so data can be copied
        ALTER TABLE measurements ADD COLUMN timestamp TEXT DEFAULT '{PLACEHOLDER_TIMESTAMP}';

        -- Step 2: create new table with correct schema
        CREATE TABLE measurements_new (
            id          INTEGER PRIMARY KEY,
            setup_id    TEXT    NOT NULL,
            timestamp   TEXT    NOT NULL,
            voltage     REAL    NOT NULL,
            capacitance REAL,
            loss        REAL,
            power       REAL,
            ah_raw      TEXT,
            time        BLOB,
            sig         BLOB,
            current     BLOB,
            UNIQUE(setup_id, voltage, timestamp)
        );

        -- Step 3: copy all existing rows into new table
        INSERT INTO measurements_new
            (setup_id, timestamp, voltage, capacitance, loss, power, ah_raw, time, sig, current)
        SELECT
            setup_id, timestamp, voltage, capacitance, loss, power, ah_raw, time, sig, current
        FROM measurements;

        -- Step 4: swap tables
        DROP TABLE measurements;
        ALTER TABLE measurements_new RENAME TO measurements;
    """)

    conn.commit()
    conn.close()

    print(f"Migration complete. Existing rows assigned timestamp='{PLACEHOLDER_TIMESTAMP}'.")
    print("You can update them manually if you know when they were taken.")


if __name__ == "__main__":
    migrate()
