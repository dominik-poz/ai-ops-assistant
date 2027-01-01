# ==========================================================
# Industrial AI Ops Assistant
# File: api.py
#
# Description:
# FastAPI application providing REST API endpoints for
# metrics retrieval, anomaly detection, and AI-assisted
# operational insights.
#
# Version: 1.0.0
# ==========================================================

import os
import sqlite3
import requests
import logging

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi import HTTPException

from pydantic import BaseModel, Field
from root_cause import analyze

# Import the retail router for ERP Retail Analytics endpoints
from retail.routes import router as retail_router

# Root Cause Analysis request model
class RCARequest(BaseModel):
    description: str = Field(
        min_length=1,
        max_length=2000
    )

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Header
app = FastAPI(
    title="Industrial AI Ops Assistant",
    description="Infrastructure Monitoring and AI Operations API",
    version="1.0.0",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

# Include the retail router for ERP Retail Analytics endpoints
app.include_router(retail_router)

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
                "num_predict": 256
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

# Database file path can be set via the DB_FILE environment variable.
DB_FILE = os.getenv(
    "DB_FILE",
    "metrics.db"
)

# Database connection helper with row factory for dictionary-like access.
def get_connection():
    """Open a SQLite connection with row dictionaries enabled."""
    conn = sqlite3.connect(
    DB_FILE,
    timeout=10
    )   
    conn.row_factory = sqlite3.Row
    return conn

# Retrieve the latest metric row from the database.
def get_latest_metric(cursor):
    """Return the latest metric row."""
    cursor.execute("""
        SELECT *
        FROM metrics
        ORDER BY id DESC
        LIMIT 1
    """)

    return cursor.fetchone()

# Count anomalies for all time or the recent time window.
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

# Count severe anomalies in the recent window.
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

# Retrieve aggregate CPU, memory, and load statistics for all time or a recent window.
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
                MAX(load) AS max_load,

                AVG(tx_mb_per_min) AS avg_tx,
                MAX(tx_mb_per_min) AS max_tx,

                AVG(rx_mb_per_min) AS avg_rx,
                MAX(rx_mb_per_min) AS max_rx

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
                MAX(load) AS max_load,

                AVG(tx_mb_per_min) AS avg_tx,
                MAX(tx_mb_per_min) AS max_tx,

                AVG(rx_mb_per_min) AS avg_rx,
                MAX(rx_mb_per_min) AS max_rx

            FROM metrics
            WHERE timestamp >= datetime(
                'now',
                ?
            )
        """, (f"-{hours} hours",))

    return cursor.fetchone()

# Get the health status based on the recent critical anomaly count.
def get_health_status(critical_count):
    """Map the recent critical anomaly count to a health state."""

    CRITICAL_THRESHOLD = 5
    WARNING_THRESHOLD = 3

    if critical_count > CRITICAL_THRESHOLD:
        return "CRITICAL"
    if critical_count > WARNING_THRESHOLD:
        return "WARNING"
    return "HEALTHY"

# Get a summary snapshot of metrics and anomalies for a given time window.
def get_summary_snapshot(cursor, hours=None):
    stats = get_statistics(cursor, hours)

    anomaly_count = get_anomaly_count(cursor, hours)

    has_metrics = stats["avg_cpu"] is not None

    return {
        "stats": stats,
        "anomaly_count": anomaly_count,
        "has_metrics": has_metrics,
    }

# Run a database operation with a cursor and ensure the connection is closed afterward.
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

# Get the total number of metric records in the database.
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

# Return basic API metadata.
@app.get("/")
def root():
    """Return basic API metadata."""

    return {
        "application": "Industrial AI Ops Assistant",
        "version": "1.0.0",
        "status": "running"
    }


# =========================
# METRICS
# =========================
# Metric read and historical query endpoints.

# Return the most recent metric row.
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

# Return historical metrics for the last N hours, limited to a maximum number of records.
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

# Return the current health status based on recent critical anomalies.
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
            "timestamp": metric["timestamp"],
            "tx_mb_per_min": metric["tx_mb_per_min"],
            "rx_mb_per_min": metric["rx_mb_per_min"],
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
            "anomalies_in_period": anomaly_count,
            "tx_mb_per_min": latest["tx_mb_per_min"],
            "rx_mb_per_min": latest["rx_mb_per_min"],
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

# Get a summary of resource stats and anomaly count for the last N hours.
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

# Get the most recent anomaly record from the database.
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

# Get the strongest anomaly by score from the database.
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

# Get the total number of anomalies in the database.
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
def ask_ai(
    question: str = Query(..., min_length=1, max_length=1000),
    hours: int = Query(default=24, ge=1)
):
    """Ask the AI assistant about the monitored infrastructure."""

    def operation(conn, cursor):

        latest = get_latest_metric(cursor)

        if not latest:
            return {
                "answer": "No metrics available."
            }

        snapshot = get_summary_snapshot(cursor, hours)

        if not snapshot["has_metrics"]:
            return {
                "answer": "Not enough historical data available."
            }

        stats = snapshot["stats"]
        anomaly_count = snapshot["anomaly_count"]

        prompt = f"""
You are an AI Operations Assistant.

DATA:
{{
  "period_hours": {hours},
  "current_metrics": {{
    "cpu": {latest['cpu']},
    "memory": {latest['memory']},
    "disk": {latest['disk']},
    "load": {latest['load']},
    "tx_mb_per_min": {latest['tx_mb_per_min']},
    "rx_mb_per_min": {latest['rx_mb_per_min']}
  }},
  "summary": {{
    "avg_cpu": {stats['avg_cpu']:.2f},
    "max_cpu": {stats['max_cpu']:.2f},
    "avg_memory": {stats['avg_memory']:.2f},
    "max_memory": {stats['max_memory']:.2f},
    "avg_load": {stats['avg_load']:.2f},
    "max_load": {stats['max_load']:.2f},
    "anomalies": {anomaly_count},
    "avg_tx": {stats['avg_tx']:.3f},
    "max_tx": {stats['max_tx']:.3f},
    "avg_rx": {stats['avg_rx']:.3f},
    "max_rx": {stats['max_rx']:.3f},
  }}
}}

QUESTION:
{question}

RULES:
- Use only the values from DATA.
- Never change numeric values.
- Never invent anomaly counts.
- Never mention a different period than period_hours.
- If DATA says anomalies=306, answer with 306.
- Keep the answer short.
- Do not explain your reasoning.
- You can answer questions about CPU, memory, disk, load, TX traffic and RX traffic.
- TX means outgoing network traffic in MB/min.
- RX means incoming network traffic in MB/min.
"""

        try:
            answer = ask_ollama(prompt)

            return {
                "answer": answer.strip(),
                "hours_used": hours

            }

        except Exception as e:
            logger.error(f"Ollama error: {e}")

            return {
                "answer": "AI service is temporarily unavailable."
            }

    return with_db_cursor(operation)

# Root Cause Analysis endpoint using the provided description to analyze potential causes of issues.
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