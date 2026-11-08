from fastapi import FastAPI
import sqlite3
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="AI Cloud Operations Assistant",
    description="Infrastructure Monitoring and AI Operations API",
    version="1.0.0"
)

app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

DB_FILE = "metrics.db"


def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


@app.get("/")
def root():

    return {
        "application": "AI Cloud Operations Assistant",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/metrics/latest")
def latest_metrics():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM metrics
        ORDER BY id DESC
        LIMIT 1
    """)

    row = cursor.fetchone()

    conn.close()

    if not row:
        return {
            "message": "No metrics available"
        }

    return dict(row)


@app.get("/metrics/history")
def metrics_history(limit: int = 100):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM metrics
        ORDER BY id DESC
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()

    conn.close()

    return [dict(row) for row in rows]


@app.get("/health")
def health():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM metrics
        ORDER BY id DESC
        LIMIT 1
    """)

    metric = cursor.fetchone()

    if not metric:
        conn.close()
        return {
            "status": "unknown",
            "message": "No metrics available"
        }

    cursor.execute("""
        SELECT COUNT(*) as cnt
        FROM anomalies
        WHERE timestamp >= datetime('now', '-1 hour')
    """)

    anomaly_count = cursor.fetchone()["cnt"]

    conn.close()

    if anomaly_count > 5:
        status = "critical"
    elif anomaly_count > 0:
        status = "warning"
    else:
        status = "healthy"

    return {
        "status": status,
        "recent_anomalies": anomaly_count,
        "cpu": metric["cpu"],
        "memory": metric["memory"],
        "disk": metric["disk"],
        "timestamp": metric["timestamp"]
    }


@app.get("/stats")
def stats():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            AVG(cpu) as avg_cpu,
            MAX(cpu) as max_cpu,

            AVG(memory) as avg_memory,
            MAX(memory) as max_memory,

            AVG(load) as avg_load,
            MAX(load) as max_load,

            COUNT(*) as total_records

        FROM metrics
    """)

    row = cursor.fetchone()

    conn.close()

    return dict(row)


@app.get("/anomalies")
def anomalies(limit: int = 50):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM anomalies
        ORDER BY score ASC
        LIMIT ?
    """, (limit,))

    rows = cursor.fetchall()

    conn.close()

    return [dict(row) for row in rows]


@app.get("/anomalies/latest")
def latest_anomaly():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM anomalies
        ORDER BY id DESC
        LIMIT 1
    """)

    row = cursor.fetchone()

    conn.close()

    if not row:
        return {
            "message": "No anomalies found"
        }

    return dict(row)


@app.get("/anomalies/count")
def anomalies_count():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT COUNT(*) as count
        FROM anomalies
    """)

    count = cursor.fetchone()["count"]

    conn.close()

    return {
        "anomalies": count
    }

@app.get("/metrics/history_by_hours")
def history_by_hours(hours: int = 24):

    conn = get_connection()
    cursor = conn.cursor()

    query = f"""
    SELECT *
    FROM metrics
    WHERE timestamp >= datetime(
        'now',
        '-{hours} hours'
    )
    ORDER BY timestamp
    """

    cursor.execute(query)

    rows = cursor.fetchall()

    conn.close()

    return [dict(row) for row in rows]

@app.get("/ask")
def ask_ai(question: str):

    question = question.lower()

    conn = get_connection()
    cursor = conn.cursor()

    try:

        if "anomal" in question:

            cursor.execute("""
                SELECT COUNT(*) as total
                FROM anomalies
            """)

            total = cursor.fetchone()["total"]

            return {
                "answer":
                f"I detected {total} anomalies in the monitored environment."
            }

        elif "cpu" in question:

            cursor.execute("""
                SELECT
                    AVG(cpu) as avg_cpu,
                    MAX(cpu) as max_cpu
                FROM metrics
            """)

            row = cursor.fetchone()

            return {
                "answer":
                f"Average CPU usage is {row['avg_cpu']:.2f}% and peak CPU usage is {row['max_cpu']:.2f}%."
            }

        elif "ram" in question or "memory" in question:

            cursor.execute("""
                SELECT
                    AVG(memory) as avg_ram,
                    MAX(memory) as max_ram
                FROM metrics
            """)

            row = cursor.fetchone()

            return {
                "answer":
                f"Average RAM usage is {row['avg_ram']:.2f}% and peak RAM usage is {row['max_ram']:.2f}%."
            }

        elif "health" in question or "status" in question:

            cursor.execute("""
                SELECT *
                FROM metrics
                ORDER BY id DESC
                LIMIT 1
            """)

            row = cursor.fetchone()

            return {
                "answer":
                f"Current CPU is {row['cpu']}%, RAM is {row['memory']}%, DISK is {row['disk']}%."
            }

        elif "summary" in question or "24h" in question:

            cursor.execute("""
                SELECT
                    AVG(cpu) as avg_cpu,
                    MAX(cpu) as max_cpu,
                    AVG(memory) as avg_ram,
                    MAX(memory) as max_ram
                FROM metrics
                WHERE timestamp >= datetime('now','-24 hours')
            """)

            stats = cursor.fetchone()

            cursor.execute("""
                SELECT COUNT(*) as total
                FROM anomalies
                WHERE timestamp >= datetime('now','-24 hours')
            """)

            anomalies = cursor.fetchone()

            return {
                "answer":
                (
                    f"During the last 24 hours average CPU was "
                    f"{stats['avg_cpu']:.2f}% "
                    f"and maximum CPU was "
                    f"{stats['max_cpu']:.2f}%. "
                    f"Average RAM was "
                    f"{stats['avg_ram']:.2f}%. "
                    f"I detected "
                    f"{anomalies['total']} anomalies."
                )
            }

        else:

            return {
                "answer":
                (
                    "Try questions such as: "
                    "'cpu', "
                    "'ram', "
                    "'health', "
                    "'anomalies', "
                    "'summary 24h'."
                )
            }

    finally:

        conn.close()
