import sqlite3
import pandas as pd
import joblib

from sklearn.ensemble import IsolationForest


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
    """

    df = pd.read_sql_query(query, conn)

    conn.close()

    return df


def train_model(df):

    model = IsolationForest(
        contamination=0.02,
        random_state=42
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
