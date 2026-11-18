# =========================
# Script name: train_model.py
# =========================
# 
# Description: Model training script for AI Cloud Operations Assistant
# 
# Inputs: Historical metrics data from the SQLite database.
#
# Outputs: Trained anomaly detection model saved to a file.
#
# Activation: This script is designed to be executed as a standalone process.
#
# =========================
# Author:               Date:          Version:     Description:
# Dominik Dembicki      2026-11-16     1.0.0        Initial release
# =========================

import sqlite3
import pandas as pd
import joblib
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline


DB_FILE = "metrics.db"
MODEL_FILE = "anomaly_model.pkl"


def load_data():

    conn = sqlite3.connect(DB_FILE)

    query = """
    SELECT
        cpu,
        memory,
        load,
        disk,
        process_count
    FROM metrics
    WHERE timestamp >= datetime(
        'now',
        '-7 days'
    )
    """

    df = pd.read_sql_query(query, conn)
    df = df.iloc[::-1]

    conn.close()

    return df


def train_model(df):

    model = make_pipeline(
        StandardScaler(),
        IsolationForest(contamination=0.01, random_state=42, n_estimators=200)
    )

    model.fit(df)

    return model


def main():

    print("Loading data...")

    df = load_data()

    print(f"Records loaded: {len(df)}")

    if len(df) < 50:
        print(
            "WARNING: Very few records available. "
            "Collect more data for better results."
        )

    model = train_model(df)

    joblib.dump(model, MODEL_FILE)

    print(
        f"Model saved successfully: {MODEL_FILE}"
    )


if __name__ == "__main__":
    main()
