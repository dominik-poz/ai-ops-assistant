# =========================
# Script name: detect_anomalies.py
# =========================
# 
# Description: Anomaly detection script for AI Cloud Operations Assistant
# 
# Inputs: Refer to the database schema for input structure.
#
# Outputs: Refers to the database schema for output structure.
#
# Activation: This script is designed to be executed as a standalone process 
# or integrated into a larger system. It can be triggered by a scheduler, 
# an API call, or any other event-driven mechanism.
#
# =========================
# Author:               Date:          Version:     Description:
# Dominik Dembicki      2026-11-16     1.0.0        Initial release
# =========================

import sqlite3
import pandas as pd
import joblib
from datetime import datetime

DB_FILE = "metrics.db"
MODEL_FILE = "anomaly_model.pkl"

def get_last_processed_metric_id():

    conn = sqlite3.connect(DB_FILE)

    cursor = conn.cursor()

    cursor.execute("""
        SELECT MAX(metric_id)
        FROM anomalies
    """)

    result = cursor.fetchone()[0]

    conn.close()

    return result or 0

def load_metrics():

    conn = sqlite3.connect(DB_FILE)

    query = """
    SELECT
        id,
        timestamp,
        cpu,
        memory,
        load,
        disk,
        process_count
    FROM metrics
    ORDER BY id DESC
    LIMIT 1000
    """

    df = pd.read_sql_query(query, conn)

    df = df.sort_values("id")

    df["process_count"] = df["process_count"].fillna(0)

    conn.close()

    return df

def find_anomalies(df):
    try:
        model = joblib.load(MODEL_FILE)
    except Exception as e:
        print(f"Model load error: {e}")
        return pd.DataFrame()

    # Select the exact features the model was trained on
    feature_cols = ["cpu", "memory", "load", "disk", "process_count"]
    features = df[feature_cols]

    # Note: If using a Pipeline, it will automatically handle StandardScaler().transform() here
    df["prediction"] = model.predict(features)
    df["score"] = model.decision_function(features)

    anomalies = df[df["prediction"] == -1].copy()
    return anomalies

def save_anomalies(anomalies):
    if anomalies.empty:
        return 0

    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Prepare data for bulk insertion
    db_data = anomalies[[
        "id", "timestamp", "cpu", "memory", "load", "disk", "process_count", "score"
    ]].copy()
    
    # Enforce data types for SQLite compatibility
    db_data["id"] = db_data["id"].astype(int)
    db_data["process_count"] = db_data["process_count"].astype(int)
    db_data["score"] = db_data["score"].astype(float)

    # Use INSERT OR IGNORE for optimal bulk processing performance
    # REQUIREMENT: The 'metric_id' column in 'anomalies' table must have a UNIQUE constraint
    query = """
        INSERT OR IGNORE INTO anomalies 
        (metric_id, timestamp, cpu, memory, load, disk, process_count, score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """
    
    # Execute batch insert operation
    cursor.executemany(query, db_data.values.tolist())
    inserted = cursor.rowcount
    
    conn.commit()
    conn.close()
    return inserted

def main():
    print(f"Started: {datetime.now()}")
    print("Loading metrics...")
    df = load_metrics()

    if len(df) == 0:
        print("No metrics available")
        return

    print(f"Metrics loaded: {len(df)}")
    anomalies = find_anomalies(df)
    print(f"Anomalies detected: {len(anomalies)}")

    inserted = save_anomalies(anomalies)
    print(f"Inserted into database: {inserted}")
    print(f"Finished: {datetime.now()}")

if __name__ == "__main__":
    main()
