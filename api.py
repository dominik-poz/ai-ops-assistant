# ==========================================================
# MES AI Ops Assistant
# File: api.py
#
# Description:
# FastAPI application providing REST API endpoints for
# metrics retrieval, anomaly detection, and AI-assisted
# operational insights.
#
# Author: Dominik Dembicki
# Version: 1.0.0
# ==========================================================


import sqlite3
import requests
import logging

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi import HTTPException

from pydantic import BaseModel, Field
from root_cause import analyze

class RCARequest(BaseModel):
    description: str = Field(
        min_length=1,
        max_length=2000
    )

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Header
app = FastAPI(
    title="MES AI Ops Assistant",
    description="Infrastructure Monitoring and AI Operations API",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

# Middleware for CORS// limit access to specific origins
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

# =========================
# AI HELPERS
# =========================

# Model: llama3.2 // 200 character prediction limit // 60s timeout
def ask_ollama(prompt):
    response = requests.post(
        "http://localhost:11434/api/generate",
        json={
            "model": "llama3.2",
            "prompt": prompt,
            "stream": False,
             "options": {
                "temperature": 0.1,
                "num_predict": 80
            }
        },
        timeout=60
    )

    response.raise_for_status()

    return response.json()["response"]

# =========================
# DATABASE HELPERS
# =========================
# Shared SQLite helpers for metric and anomaly access.

DB_FILE = "metrics.db"
def get_connection():
    """Open a SQLite connection with row dictionaries enabled."""
    conn = sqlite3.connect(
    DB_FILE,
    timeout=10
    )   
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

    CRITICAL_THRESHOLD = 5
    WARNING_THRESHOLD = 3

    if critical_count > CRITICAL_THRESHOLD:
        return "CRITICAL"
    if critical_count > WARNING_THRESHOLD:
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

    except sqlite3.Error as e:
        raise HTTPException(
            status_code=500,
            detail=f"Database error: {str(e)}"
        )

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
        "application": "MES AI Ops Assistant",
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
def metrics_history(limit: int = Query(default=1000,ge=1,le=5000)):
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
    limit: int = Query(default=10000, ge=1, le=5000)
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
def anomalies(limit: int = Query(default=1000, ge=1, le=5000)):
    """Return severe anomalies sorted by timestamp."""

    def operation(conn, cursor):
        cursor.execute("""
            SELECT *
            FROM anomalies
            ORDER BY timestamp DESC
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
# AI ENDPOINTS
# =========================
# Lightweight natural-language access to monitoring data.

@app.get("/ask")
# Limit the question length to 1000 characters to prevent abuse and ensure prompt processing.
def ask_ai(question: str = Query(...,min_length=1, max_length=1000)):

    def operation(conn, cursor):

        # Fetch the latest metrics, 24-hour summary, and total anomaly count for context.
        latest = get_latest_metric(cursor)
        summary = get_recent_metric_summary(cursor, hours=24)
        total_anomalies = get_anomaly_count(cursor)

        # If no specific metric is mentioned, provide a summary of the current state.
        if not latest:
            return {
                "answer": "No metrics available."
            }
        if summary is None:
            return {
                "answer": "Not enough historical data available."
            }

        # Build a prompt for the AI model with the current metrics and the user's question.
        prompt = f"""
You are an AI Operations Assistant.

Current metrics:
CPU={latest['cpu']}%
Memory={latest['memory']}%
Disk={latest['disk']}%
Load={latest['load']}

24h summary:
Avg CPU={summary['avg_cpu']:.1f}%
Max CPU={summary['max_cpu']:.1f}%
Anomalies={summary['anomaly_count']}

Question:
{question}

Answer briefly.
"""

        try:
            answer = ask_ollama(prompt)

            return {
                "answer": answer
            }

        except Exception as e:
            logger.error(
                f"Ollama error: {e}"
            )

            return {
                "answer": "AI service is temporarily unavailable."
            }

    return with_db_cursor(operation)

#RAG Root Cause Analysis endpoint
@app.post("/root-cause")
def root_cause(request: RCARequest):

    try:
        return analyze(
            request.description
        )

    except Exception as e:

        logger.error(
            f"RCA error: {e}"
        )

        raise HTTPException(
            status_code=500,
            detail="Root Cause Analysis unavailable"
        )