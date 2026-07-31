import sqlite3
import time
import pandas as pd
import numpy as np


DB_PATH = "hot_capacitance.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)     
    conn.execute("""
        CREATE TABLE IF NOT EXISTS measurements (
            setup_id             TEXT,
            voltage          REAL,
            capacitance                 REAL,
            loss           REAL,
            power          REAL, 
            ah_raw             BLOB,
            time             BLOB,
            sig             BLOB,
            current             BLOB,
            UNIQUE(setup_id,voltage)
        )
    """)
    conn.commit()
    return conn

def save_measurement(conn, setup_id, voltage, capacitance, loss, power, ah_raw, time, sig, current, get_raw_scope):

    if not get_raw_scope:
        time = np.empty(0)
        sig = np.empty(0)
        current = np.empty(0)
    print(f"Saving: setup_id={setup_id}, voltage={voltage}")  # add this


    conn.execute("""
        INSERT OR REPLACE INTO measurements
        (setup_id, voltage, capacitance, loss, power, ah_raw, time, sig, current)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        setup_id,
        float(voltage), 
       # fix — guard before inserting
        float(capacitance) if capacitance is not None else None,
        float(loss)        if loss        is not None else None,
        float(power),
        ah_raw, 
        np.asarray(time, dtype=np.float64).tobytes(),
        np.asarray(sig, dtype=np.float64).tobytes(),
        np.asarray(current, dtype=np.float64).tobytes(),
    ))
    conn.commit()
    
    
def load_measurement_arrays(setup_id, input_voltage):
    """Decode the BLOB columns of a matching row back into numpy arrays."""
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("""
        SELECT time, sig, current
        FROM measurements
        WHERE setup_id = ? AND voltage = ?
    """, conn, params=(setup_id, input_voltage))
    conn.close()

    if df.empty:
        raise ValueError(
            f"No measurement found for setup_id='{setup_id}', voltage={input_voltage}, "
        )
    if len(df) > 1:
        print(f"WARNING: {len(df)} rows matched (different cycles?); using the first.")

    row = df.iloc[0]
    return {
        "time": np.frombuffer(row["time"], dtype=np.float64),
        "sig": np.frombuffer(row["sig"], dtype=np.float64),
        "current": np.frombuffer(row["current"], dtype=np.float64),
    }
    
    
def print_all():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM measurements", conn)
    conn.close()

    df = df.sort_values(by=["setup_id", "voltage"])

    pd.set_option("display.max_rows", None)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", None)

    return df

def print_trial_rows(setup_id):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM measurements WHERE setup_id = ?", conn, params=(setup_id,))
    conn.close()

    df = df.sort_values(by=["setup_id", "voltage"])

    pd.set_option("display.max_rows", None)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", None)

    return df

def get_trial_data(setup_id):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql("""
        SELECT setup_id, capacitance, loss, power, voltage
        FROM measurements
        WHERE setup_id = ? 
        ORDER BY voltage
    """, conn, params=(setup_id,))
    conn.close()

    return {col: df[col].to_numpy() for col in df.columns}
