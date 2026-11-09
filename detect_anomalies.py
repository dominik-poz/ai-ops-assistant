import sqlite3
import pandas as pd
import joblib
from datetime import datetime


DB_FILE = "metrics.db"
MODEL_FILE = "anomaly_model.pkl"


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

    df["process_count"]=df["process_count"].fillna(0)

    conn.close()

    return df


def find_anomalies(df):

    try:

        model = joblib.load(MODEL_FILE)

    except Exception as e:

        print(f"Model load error: {e}")

        return pd.DataFrame()

    features = df[
        [
            "cpu",
            "memory",
            "load",
            "disk",
            "process_count"
        ]
    ]

    df["prediction"] = model.predict(features)

    df["score"] = model.decision_function(features)

    anomalies = df[df["prediction"] == -1]

    return anomalies


def save_anomalies(anomalies):

    conn = sqlite3.connect(DB_FILE)

    cursor = conn.cursor()

    inserted = 0

    for _, row in anomalies.iterrows():

        cursor.execute("""
            SELECT COUNT(*)
            FROM anomalies
            WHERE metric_id = ?
        """, (int(row["id"]),))

        exists = cursor.fetchone()[0]

        if exists:
            continue

        cursor.execute("""
            INSERT INTO anomalies
            (
                metric_id,
                timestamp,
                cpu,
                memory,
                load,
                disk,
                process_count,
                score
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            int(row["id"]),
            row["timestamp"],
            float(row["cpu"]),
            float(row["memory"]),
            float(row["load"]),
            float(row["disk"]),
            int(row["process_count"]),
            float(row["score"])
        ))

        inserted += 1

    conn.commit()
    conn.close()

    return inserted


def main():

    print(
        f"Started: {datetime.now()}"
    )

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

    print(
        f"Finished: {datetime.now()}"
    )


if __name__ == "__main__":
    main()
