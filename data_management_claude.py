import sqlite3
import pandas as pd
import numpy as np
from datetime import datetime


DB_PATH = "hot_capacitance.db"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS measurements (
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
        )
    """)
    conn.commit()
    return conn


def save_measurement(conn, setup_id, timestamp, voltage, capacitance, loss,
                     power, ah_raw, time, sig, current, get_raw_scope):
    """
    timestamp should be generated once per run (outside the voltage loop)
    using new_run_timestamp(), so all points in one sweep share the same value.
    """
    if not get_raw_scope:
        time    = np.empty(0)
        sig     = np.empty(0)
        current = np.empty(0)

    print(f"Saving: setup_id={setup_id}, timestamp={timestamp}, voltage={voltage}")

    conn.execute("""
        INSERT OR REPLACE INTO measurements
            (setup_id, timestamp, voltage, capacitance, loss, power, ah_raw, time, sig, current)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        setup_id,
        timestamp,
        float(voltage),
        float(capacitance) if capacitance is not None else None,
        float(loss)        if loss        is not None else None,
        float(power),
        ah_raw,
        np.asarray(time,    dtype=np.float64).tobytes(),
        np.asarray(sig,     dtype=np.float64).tobytes(),
        np.asarray(current, dtype=np.float64).tobytes(),
    ))
    conn.commit()


def new_run_timestamp() -> str:
    """Call once before your voltage loop; pass the result to every save_measurement."""
    return _now()


def load_measurement_arrays(setup_id, timestamp, input_voltage):
    """Load scope waveforms for one voltage point in a specific run."""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("""
        SELECT time, sig, current
        FROM measurements
        WHERE setup_id = ? AND timestamp = ? AND voltage = ?
    """, conn, params=(setup_id, timestamp, input_voltage))
    conn.close()

    if df.empty:
        raise ValueError(
            f"No measurement found for setup_id='{setup_id}', "
            f"timestamp={timestamp}, voltage={input_voltage}"
        )
    if len(df) > 1:
        print(f"WARNING: {len(df)} rows matched; using the first.")

    row = df.iloc[0]
    return {
        "time":    np.frombuffer(row["time"],    dtype=np.float64),
        "sig":     np.frombuffer(row["sig"],     dtype=np.float64),
        "current": np.frombuffer(row["current"], dtype=np.float64),
    }


def print_all():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("""
        SELECT id, setup_id, timestamp, voltage, capacitance, loss, power, ah_raw
        FROM measurements
        ORDER BY setup_id, timestamp, voltage
    """, conn)
    conn.close()
    pd.set_option("display.max_rows", None)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", None)
    return df


def print_trial_rows(setup_id):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("""
        SELECT id, setup_id, timestamp, voltage, capacitance, loss, power, ah_raw
        FROM measurements
        WHERE setup_id = ?
        ORDER BY timestamp, voltage
    """, conn, params=(setup_id,))
    conn.close()
    pd.set_option("display.max_rows", None)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", None)
    return df


def get_trial_data(setup_id, timestamp=None):
    """
    Return scalar data for a run. If timestamp is given, returns only that run.
    If omitted, returns the most recent run for that setup_id.
    """
    conn = sqlite3.connect(DB_PATH)

    if timestamp is None:
        # pick the latest run automatically
        row = conn.execute("""
            SELECT MAX(timestamp) FROM measurements WHERE setup_id = ?
        """, (setup_id,)).fetchone()
        timestamp = row[0]
        if timestamp is None:
            conn.close()
            raise ValueError(f"No data found for setup_id='{setup_id}'")
        print(f"get_trial_data: using latest timestamp={timestamp}")

    df = pd.read_sql("""
        SELECT id, setup_id, timestamp, voltage, capacitance, loss, power
        FROM measurements
        WHERE setup_id = ? AND timestamp = ?
        ORDER BY voltage
    """, conn, params=(setup_id, timestamp))
    conn.close()

    return {col: df[col].to_numpy() for col in df.columns}


def get_trial_data_id(setup_id):
    """
    Return scalar data for a run. If timestamp is given, returns only that run.
    If omitted, returns the most recent run for that setup_id.
    """
    conn = sqlite3.connect(DB_PATH)

    # if timestamp is None:
    #     # pick the latest run automatically
    #     row = conn.execute("""
    #         SELECT MAX(timestamp) FROM measurements WHERE setup_id = ?
    #     """, (setup_id,)).fetchone()
    #     timestamp = row[0]
    #     if timestamp is None:
    #         conn.close()
    #         raise ValueError(f"No data found for setup_id='{setup_id}'")

    df = pd.read_sql("""
        SELECT id, setup_id, timestamp, voltage, capacitance, loss, power
        FROM measurements
        WHERE setup_id = ?
        ORDER BY voltage
    """, conn, params=(setup_id,))
    conn.close()
   
    return {col: df[col].to_numpy() for col in df.columns}