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
    allow_origins=[
    "http://localhost:5173",
    "http://89.168.126.166:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_FILE = "metrics.db"


# =========================
# DATABASE HELPERS
# =========================
# Shared SQLite helpers for metric and anomaly access.

def get_connection():
    """Open a SQLite connection with row dictionaries enabled."""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def get_latest_metric(cursor):
    """Return the latest metric row."""
    cursor.execute("""
        SELECT *
        FROM metrics
        ORDER BY id DESC
        LIMIT 1
    """)

    return cursor.fetchone()


def get_anomaly_count(cursor, hours=None):
    """Count anomalies for all time or the recent time window."""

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
    """Count severe anomalies in the recent window."""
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
    """Fetch aggregate CPU, memory, and load values."""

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


def get_health_status(critical_count):
    """Map the recent critical anomaly count to a health state."""
    if critical_count > 5:
        return "CRITICAL"
    if critical_count > 3:
        return "WARNING"
    return "HEALTHY"


def get_summary_snapshot(cursor, hours=None):
    """Build a reusable stats/anomaly summary for a time window."""
    stats = get_statistics(cursor, hours)
    anomaly_count = get_anomaly_count(cursor, hours)
    has_metrics = stats["avg_cpu"] is not None

    return {
        "stats": stats,
        "anomaly_count": anomaly_count,
        "has_metrics": has_metrics,
    }


def with_db_cursor(operation):
    """Run a DB operation with a cursor and always close the connection."""
    conn = get_connection()
    cursor = conn.cursor()
    try:
        return operation(conn, cursor)
    finally:
        conn.close()


def get_recent_metric_summary(cursor, hours=24):
    """Return the 24-hour summary for the AI response text."""
    snapshot = get_summary_snapshot(cursor, hours)
    stats = snapshot["stats"]

    if stats["avg_cpu"] is None:
        return None

    return {
        "avg_cpu": stats["avg_cpu"],
        "max_cpu": stats["max_cpu"],
        "avg_memory": stats["avg_memory"],
        "anomaly_count": snapshot["anomaly_count"],
    }

def get_total_records(cursor):
    cursor.execute("""
        SELECT COUNT(*) AS total_records
        FROM metrics
    """)

    return cursor.fetchone()["total_records"]

# =========================
# ROOT
# =========================
# Service metadata for the app entry point.

@app.get("/")
def root():
    """Return basic API metadata."""

    return {
        "application": "AI Cloud Operations Assistant",
        "version": "1.0.0",
        "status": "running"
    }


# =========================
# METRICS
# =========================
# Metric read and historical query endpoints.

@app.get("/metrics/latest")
def latest_metrics():
    """Return the most recent metric row."""

    def operation(conn, cursor):
        row = get_latest_metric(cursor)

        if not row:
            return {
                "message": "No metrics available"
            }

        return dict(row)

    return with_db_cursor(operation)


@app.get("/metrics/history")
def metrics_history(limit: int = Query(default=1000,ge=1,le=10000)):
    """Return recent metrics in descending order."""

    def operation(conn, cursor):
        cursor.execute("""
            SELECT *
            FROM metrics
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))

        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    return with_db_cursor(operation)


@app.get("/metrics/history_by_hours")
def history_by_hours(
    hours: int = Query(default=24, ge=1),
    limit: int = Query(default=10000, ge=1, le=100000)
):
    """Return metric history for the last N hours."""

    def operation(conn, cursor):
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
        return [dict(row) for row in rows]

    return with_db_cursor(operation)


# =========================
# HEALTH
# =========================
# Operational health checks based on recent anomalies.

@app.get("/health")
def health():
    """Assess current system health from recent critical anomalies."""

    def operation(conn, cursor):
        metric = get_latest_metric(cursor)

        if not metric:
            return {
                "status": "UNKNOWN",
                "message": "No metrics available"
            }

        critical_count = get_critical_anomaly_count(
            cursor,
            hours=1
        )

        status = get_health_status(critical_count)

        return {
            "status": status,
            "recent_anomalies": critical_count,
            "cpu": metric["cpu"],
            "memory": metric["memory"],
            "disk": metric["disk"],
            "timestamp": metric["timestamp"]
        }

    return with_db_cursor(operation)


# =========================
# OVERVIEW
# =========================
# Current status and recent anomaly totals.

@app.get("/overview")
def overview(hours: int = Query(default=24, ge=1)):
    """Return the latest metrics and anomaly count for a window."""

    def operation(conn, cursor):
        latest = get_latest_metric(cursor)
        anomaly_count = get_anomaly_count(cursor, hours)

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

    return with_db_cursor(operation)


# =========================
# STATISTICS
# =========================
# Aggregate monitoring statistics.

@app.get("/stats")
def stats():

    def operation(conn, cursor):
        return {
            **dict(get_statistics(cursor)),
            "total_records": get_total_records(cursor)
        }

    return with_db_cursor(operation)


@app.get("/summary")
def summary(hours: int = Query(default=24, ge=1)):
    """Return resource stats and anomaly count for the last N hours."""

    def operation(conn, cursor):
        snapshot = get_summary_snapshot(cursor, hours)
        stats = snapshot["stats"]
        has_metrics = snapshot["has_metrics"]

        return {
            "status": "healthy" if has_metrics else "unknown",
            "avg_cpu": round(stats["avg_cpu"], 2) if has_metrics else None,
            "max_cpu": round(stats["max_cpu"], 2) if has_metrics else None,
            "avg_memory": round(stats["avg_memory"], 2) if has_metrics else None,
            "max_memory": round(stats["max_memory"], 2) if has_metrics else None,
            "avg_load": round(stats["avg_load"], 2) if has_metrics else None,
            "max_load": round(stats["max_load"], 2) if has_metrics else None,
            "anomalies_in_period": snapshot["anomaly_count"]
        }

    return with_db_cursor(operation)


# =========================
# ANOMALIES
# =========================
# Anomaly listing and ranking endpoints.

@app.get("/anomalies")
def anomalies(limit: int = Query(default=1000, ge=1, le=100000)):
    """Return severe anomalies sorted by score."""

    def operation(conn, cursor):
        cursor.execute("""
            SELECT *
            FROM anomalies
            ORDER BY score ASC
            LIMIT ?
        """, (limit,))

        rows = cursor.fetchall()
        return [dict(row) for row in rows]

    return with_db_cursor(operation)


@app.get("/anomalies/latest")
def latest_anomaly():
    """Return the most recent anomaly record."""

    def operation(conn, cursor):
        cursor.execute("""
            SELECT *
            FROM anomalies
            ORDER BY id DESC
            LIMIT 1
        """)

        row = cursor.fetchone()

        if not row:
            return {
                "message": "No anomalies found"
            }

        return dict(row)

    return with_db_cursor(operation)


@app.get("/anomaly/top")
def top_anomaly():
    """Return the strongest anomaly by score."""

    def operation(conn, cursor):
        cursor.execute("""
            SELECT *
            FROM anomalies
            ORDER BY score ASC
            LIMIT 1
        """)

        row = cursor.fetchone()

        if not row:
            return {
                "message": "No anomalies found"
            }

        return dict(row)

    return with_db_cursor(operation)


@app.get("/anomalies/count")
def anomalies_count():
    """Return the total anomaly count."""

    def operation(conn, cursor):
        count = get_anomaly_count(cursor)
        return {"anomalies": count}

    return with_db_cursor(operation)


# =========================
# AI DEMO ENDPOINT
# =========================
# Lightweight natural-language access to monitoring data.

@app.get("/ask")
def ask_ai(question: str):
    """Answer simple monitoring questions from the stored data."""

    question = question.lower()

    def operation(conn, cursor):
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

            summary_data = get_recent_metric_summary(cursor, hours=24)

            if summary_data is None:
                return {"answer": "No metrics available for the last 24 hours."}

            return {
                "answer":
                (
                    f"During the last 24 hours average CPU was "
                    f"{summary_data['avg_cpu']:.2f}%. "
                    f"Maximum CPU was "
                    f"{summary_data['max_cpu']:.2f}%. "
                    f"Average RAM was "
                    f"{summary_data['avg_memory']:.2f}%. "
                    f"I detected "
                    f"{summary_data['anomaly_count']} anomalies."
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

    return with_db_cursor(operation)
