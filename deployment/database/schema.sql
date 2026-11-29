CREATE TABLE metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME,
    cpu REAL,
    memory REAL,
    load REAL,
    disk REAL
, process_count INTEGER, net_sent_mb REAL, net_recv_mb REAL, uptime_hours REAL, tx_mb_per_min REAL, rx_mb_per_min REAL);

CREATE TABLE anomalies (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp DATETIME,
    cpu REAL,
    memory REAL,
    load REAL,
    disk REAL,
    score REAL
, process_count INTEGER, metric_id INTEGER, tx_mb_per_min REAL, rx_mb_per_min REAL);

CREATE UNIQUE INDEX idx_anomalies_metric_id
ON anomalies (metric_id);

CREATE INDEX idx_metrics_timestamp
ON metrics(timestamp);

CREATE INDEX idx_anomalies_timestamp
ON anomalies(timestamp);

CREATE INDEX idx_anomalies_score
ON anomalies(score);