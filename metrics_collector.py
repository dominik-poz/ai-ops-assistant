# =========================
# Script name: metrics_collector.py
# =========================
# 
# Description: Metrics collection script for AI Cloud Operations Assistant
# 
# Inputs: System metrics and resource usage data.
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
import psutil
import time
from datetime import datetime


DB_FILE = "metrics.db"
COLLECTION_INTERVAL = 60  # sekundy


def collect_metrics():
    """
    Zbiera metryki systemowe VM
    """

    cpu = psutil.cpu_percent(interval=1)

    memory = psutil.virtual_memory().percent

    load = psutil.getloadavg()[0]

    disk = psutil.disk_usage("/").percent

    process_count = len(psutil.pids())

    net_io = psutil.net_io_counters()

    net_sent_mb = round(
        net_io.bytes_sent / 1024 / 1024,
        2
    )

    net_recv_mb = round(
        net_io.bytes_recv / 1024 / 1024,
        2
    )

    uptime_seconds = time.time() - psutil.boot_time()

    uptime_hours = round(
        uptime_seconds / 3600,
        2
    )

    timestamp = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    return {
        "timestamp": timestamp,
        "cpu": cpu,
        "memory": memory,
        "load": load,
        "disk": disk,
        "process_count": process_count,
        "net_sent_mb": net_sent_mb,
        "net_recv_mb": net_recv_mb,
        "uptime_hours": uptime_hours
    }


def save_metrics(metrics):

    conn = sqlite3.connect(DB_FILE)

    cursor = conn.cursor()

    cursor.execute(
        """
        INSERT INTO metrics (
            timestamp,
            cpu,
            memory,
            load,
            disk,
            process_count,
            net_sent_mb,
            net_recv_mb,
            uptime_hours
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            metrics["timestamp"],
            metrics["cpu"],
            metrics["memory"],
            metrics["load"],
            metrics["disk"],
            metrics["process_count"],
            metrics["net_sent_mb"],
            metrics["net_recv_mb"],
            metrics["uptime_hours"]
        )
    )

    conn.commit()
    conn.close()


def print_metrics(metrics):

    print(
        f"[{metrics['timestamp']}] "
        f"CPU={metrics['cpu']}% | "
        f"RAM={metrics['memory']}% | "
        f"LOAD={metrics['load']} | "
        f"DISK={metrics['disk']}% | "
        f"PROC={metrics['process_count']} | "
        f"TX={metrics['net_sent_mb']}MB | "
        f"RX={metrics['net_recv_mb']}MB | "
        f"UPTIME={metrics['uptime_hours']}h"
    )


def main():

    print("=" * 60)
    print("AI Cloud Operations Assistant")
    print("Metrics Collector Started")
    print("=" * 60)

    while True:

        try:

            metrics = collect_metrics()

            save_metrics(metrics)

            print_metrics(metrics)

            time.sleep(COLLECTION_INTERVAL)

        except KeyboardInterrupt:

            print("\nCollector stopped by user.")
            break

        except Exception as e:

            print(f"ERROR: {e}")

            time.sleep(COLLECTION_INTERVAL)


if __name__ == "__main__":
    main()
