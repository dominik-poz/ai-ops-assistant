import os
import sqlite3

from fastapi import FastAPI, Query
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


# =========================
# DATABASE HELPERS
# =========================

def get_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def get_latest_metric(cursor):
    cursor.execute("""
        SELECT *
        FROM metrics
        ORDER BY id DESC
        LIMIT 1
    """)

    return cursor.fetchone()


def get_anomaly_count(cursor, hours=None):

    if hours is None:

        cursor.execute("""
            SELECT COUNT(*) AS count
            FROM anomalies
        """)

    else:

        cursor.execute("""
            SELECT COUNT(*) AS count
            FROM anomalies
            WHERE timestamp >= datetime(
                'now',
                ?
            )
        """, (f"-{hours} hours",))

    return cursor.fetchone()["count"]

def get_critical_anomaly_count(
    cursor,
    hours=1,
    threshold=-0.10
):
    cursor.execute("""
        SELECT COUNT(*) AS count
        FROM anomalies
        WHERE timestamp >= datetime(
            'now',
            ?
        )
        AND score <= ?
    """, (
        f"-{hours} hours",
        threshold
    ))

    return cursor.fetchone()["count"]

def get_statistics(cursor, hours=None):

    if hours is not None and hours <= 0:
        raise ValueError(
            "hours must be greater than 0"
        )

    if hours is None:

        cursor.execute("""
            SELECT
                AVG(cpu) AS avg_cpu,
                MAX(cpu) AS max_cpu,

                AVG(memory) AS avg_memory,
                MAX(memory) AS max_memory,

                AVG(load) AS avg_load,
                MAX(load) AS max_load

            FROM metrics
        """)

    else:

        cursor.execute("""
            SELECT
                AVG(cpu) AS avg_cpu,
                MAX(cpu) AS max_cpu,

                AVG(memory) AS avg_memory,
                MAX(memory) AS max_memory,

                AVG(load) AS avg_load,
                MAX(load) AS max_load

            FROM metrics
            WHERE timestamp >= datetime(
                'now',
                ?
            )
        """, (f"-{hours} hours",))

    return cursor.fetchone()



# =========================
# ROOT
# =========================

@app.get("/")
def root():

    return {
        "application": "AI Cloud Operations Assistant",
        "version": "1.0.0",
        "status": "running"
    }


# =========================
# METRICS
# =========================

@app.get("/metrics/latest")
def latest_metrics():

    conn = get_connection()
    cursor = conn.cursor()

    row = get_latest_metric(cursor)

    conn.close()

    if not row:
        return {
            "message": "No metrics available"
        }

    return dict(row)


@app.get("/metrics/history")
def metrics_history(limit: int = Query(default=1000,ge=1,le=10000)):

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


@app.get("/metrics/history_by_hours")
def history_by_hours(
    hours: int = Query(default=24, ge=1),
    limit: int = Query(default=10000, ge=1, le=100000)
):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM (
            SELECT *
            FROM metrics
            WHERE timestamp >= datetime('now', ?)
            ORDER BY timestamp DESC
            LIMIT ?
        )
        ORDER BY timestamp
    """, (f"-{hours} hours", limit))

    rows = cursor.fetchall()

    conn.close()

    return [dict(row) for row in rows]


# =========================
# HEALTH
# =========================

@app.get("/health")
def health():

    conn = get_connection()
    cursor = conn.cursor()

    metric = get_latest_metric(cursor)

    if not metric:

        conn.close()

        return {
            "status": "UNKNOWN",
            "message": "No metrics available"
        }

    critical_count = get_critical_anomaly_count(
        cursor,
        hours=1
    )

    conn.close()

    if critical_count > 5:
        status = "CRITICAL"
    elif critical_count > 3: 
        status = "WARNING"
    else:
        status = "HEALTHY"

    return {
        "status": status,
        "recent_anomalies": critical_count,
        "cpu": metric["cpu"],
        "memory": metric["memory"],
        "disk": metric["disk"],
        "timestamp": metric["timestamp"]
    }


# =========================
# OVERVIEW
# =========================

@app.get("/overview")
def overview(hours: int = Query(default=24, ge=1)):

    conn = get_connection()
    cursor = conn.cursor()

    latest = get_latest_metric(cursor)

    anomaly_count = get_anomaly_count(
        cursor,
        hours
    )

    conn.close()

    if not latest:
        return {
            "message": "No metrics available"
        }

    return {
        "cpu": latest["cpu"],
        "memory": latest["memory"],
        "disk": latest["disk"],
        "load": latest["load"],
        "timestamp": latest["timestamp"],
        "anomalies_in_period": anomaly_count
    }


# =========================
# STATISTICS
# =========================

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


@app.get("/summary")
def summary(hours: int = Query(default=24, ge=1)):

    conn = get_connection()
    cursor = conn.cursor()

    stats = get_statistics(
        cursor,
        hours
    )

    anomaly_count = get_anomaly_count(
        cursor,
        hours
    )

    conn.close()

    has_metrics = stats["avg_cpu"] is not None
    return {
        "status": "healthy" if has_metrics else "unknown",
        "avg_cpu": round(stats["avg_cpu"], 2) if has_metrics else None,
        "max_cpu": round(stats["max_cpu"], 2) if has_metrics else None,
        "avg_memory": round(stats["avg_memory"], 2) if has_metrics else None,
        "max_memory": round(stats["max_memory"], 2) if has_metrics else None,
        "avg_load": round(stats["avg_load"], 2) if has_metrics else None,
        "max_load": round(stats["max_load"], 2) if has_metrics else None,
        "anomalies_in_period": anomaly_count
    }


# =========================
# ANOMALIES
# =========================

@app.get("/anomalies")
def anomalies(limit: int = Query(default=1000, ge=1, le=100000)):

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


@app.get("/anomaly/top")
def top_anomaly():

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM anomalies
        ORDER BY score ASC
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

    count = get_anomaly_count(cursor)

    conn.close()

    return {
        "anomalies": count
    }


# =========================
# AI DEMO ENDPOINT
# =========================

@app.get("/ask")
def ask_ai(question: str):

    question = question.lower()

    conn = get_connection()
    cursor = conn.cursor()

    try:

        if "anomal" in question:

            total = get_anomaly_count(cursor)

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

            if row["avg_cpu"] is None:
                return {"answer": "No metrics available."}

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

            if row["avg_ram"] is None:
                return {"answer": "No metrics available."}

            return {
                "answer":
                f"Average RAM usage is {row['avg_ram']:.2f}% and peak RAM usage is {row['max_ram']:.2f}%."
            }

        elif "health" in question or "status" in question:

            row = get_latest_metric(cursor)

            if not row:
                return {"answer": "No metrics available."}

            return {
                "answer":
                f"Current CPU is {row['cpu']}%, RAM is {row['memory']}%, DISK is {row['disk']}%."
            }

        elif "summary" in question or "24h" in question:

            stats = get_statistics(
                cursor,
                hours=24
            )

            anomaly_count = get_anomaly_count(
                cursor,
                hours=24
            )

            if stats["avg_cpu"] is None:
                return {"answer": "No metrics available for the last 24 hours."}

            return {
                "answer":
                (
                    f"During the last 24 hours average CPU was "
                    f"{stats['avg_cpu']:.2f}%. "
                    f"Maximum CPU was "
                    f"{stats['max_cpu']:.2f}%. "
                    f"Average RAM was "
                    f"{stats['avg_memory']:.2f}%. "
                    f"I detected "
                    f"{anomaly_count} anomalies."
                )
            }

        else:

            return {
                "answer":
                (
                    "Try: cpu, ram, health, anomalies, "
                    "summary 24h."
                )
            }

    finally:

        conn.close()
