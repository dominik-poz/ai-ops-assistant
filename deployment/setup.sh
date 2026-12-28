#!/bin/bash

set -e

echo "========================================="
echo "Industrial AI Ops Assistant Setup"
echo "========================================="

PROJECT_DIR="/home/ubuntu/ai-ops-assistant"
VENV_DIR="$PROJECT_DIR/venv"

echo "[1/7] Updating system..."

sudo apt update

echo "[2/7] Installing dependencies..."

sudo apt install -y \
    python3 \
    python3-venv \
    python3-pip \
    sqlite3 \
    nginx \
    git \
    curl

echo "[3/7] Creating virtual environment..."

cd "$PROJECT_DIR"

if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

echo "[4/7] Installing Python packages..."

pip install --upgrade pip
pip install -r requirements.txt

echo "[5/7] Creating database..."

if [ ! -f metrics.db ]; then
    if [ -f deployment/database/schema.sql ]; then
        sqlite3 metrics.db < deployment/database/schema.sql
        echo "Database created."
    else
        echo "ERROR: deployment/database/schema.sql not found."
        exit 1
    fi
fi

echo "[6/7] Installing systemd services..."

sudo cp deployment/systemd/api.service \
    /etc/systemd/system/

sudo cp deployment/systemd/metrics.service \
    /etc/systemd/system/

sudo cp deployment/systemd/anomaly-detector.service \
    /etc/systemd/system/

sudo cp deployment/systemd/anomaly-detector.timer \
    /etc/systemd/system/

echo "[7/7] Reloading and enabling services..."

sudo systemctl daemon-reload

sudo systemctl enable api.service
sudo systemctl enable metrics.service
sudo systemctl enable anomaly-detector.timer

sudo systemctl restart api.service
sudo systemctl restart metrics.service
sudo systemctl restart anomaly-detector.timer

echo
echo "========================================="
echo "Deployment completed successfully"
echo "========================================="

echo
echo "Service status:"
sudo systemctl status api.service --no-pager
sudo systemctl status metrics.service --no-pager
