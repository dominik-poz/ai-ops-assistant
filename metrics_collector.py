# ==========================================================
# Industrial AI Ops Assistant
# File: metrics_collector.py
#
# Description:
# Collects infrastructure and system resource metrics,
# including CPU utilization, memory usage, disk usage,
# and system load. Collected metrics are stored in the
# database for monitoring, visualization, and anomaly
# detection purposes.
#
# Author: Dominik Dembicki
# Version: 1.0.0
# ==========================================================

import sqlite3
import psutil
import time
from datetime import datetime

previous_sent = None
previous_recv = None


DB_FILE = "metrics.db"
COLLECTION_INTERVAL = 60  # sekundy


def collect_metrics():
    """
    Collect system metrics including CPU, memory, load, disk usage,
    process count, network I/O, and uptime. Returns a dictionary
    containing the collected metrics.
    """

    global previous_sent
    global previous_recv

    net_io = psutil.net_io_counters()

    current_sent = net_io.bytes_sent
    current_recv = net_io.bytes_recv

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

    if previous_sent is None:
        tx_mb_per_min = 0
        rx_mb_per_min = 0
    else:
        tx_mb_per_min = round(
            (current_sent - previous_sent) / 1024 / 1024,
            3
        )

        rx_mb_per_min = round(
            (current_recv - previous_recv) / 1024 / 1024,
            3
        )

    previous_sent = current_sent
    previous_recv = current_recv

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
        "tx_mb_per_min": tx_mb_per_min,
        "rx_mb_per_min": rx_mb_per_min,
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
            tx_mb_per_min,
            rx_mb_per_min,
            uptime_hours
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            metrics["tx_mb_per_min"],
            metrics["rx_mb_per_min"],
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
        f"TX_PER_MIN={metrics['tx_mb_per_min']}MB | "
        f"RX_PER_MIN={metrics['rx_mb_per_min']}MB | "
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
