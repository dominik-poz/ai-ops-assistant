# DEPLOYMENT.md

# Industrial AI Ops Assistant - Deployment Guide

## Overview

This document describes the deployment and maintenance process for the Industrial AI Ops Assistant project.

Architecture:

```text
Internet
    ↓
Nginx
    ↓
React Dashboard
    ↓
FastAPI API
    ↓
┌─────────────────────────┐
│       SQLite            │
│ Metrics & Anomalies     │
└─────────────────────────┘
    ↓
┌─────────────────────────┐
│     AI Components       │
├─────────────────────────┤
│ Isolation Forest (ML)   │
│ Ollama + Llama 3.2      │
│ ChromaDB (RAG)          │
└─────────────────────────┘
```

---

# Production Environment

## Server

```text
Ubuntu VM
Oracle Cloud Infrastructure (OCI)
```

## Public Access

```text
HTTP  : Port 80
HTTPS : Port 443
SSH   : Port 22
```

## Internal Services

```text
FastAPI API                 : 127.0.0.1:8080
Ollama (Llama 3.2)         : 127.0.0.1:11434

Systemd Services:
- api.service
- metrics.service
- anomaly-detector.service
- anomaly-detector.timer
```

---

# Frontend Deployment

Frontend location:

```text
/home/ubuntu/ai-ops-assistant/dashboard
```

Build the application:

```bash
cd ~/ai-ops-assistant/dashboard

npm run build
```

Deploy build files:

```bash
sudo rm -rf /var/www/ai-ops-assistant/*
sudo cp -r dist/* /var/www/ai-ops-assistant/

or

sudo rsync -av --delete dist/ /var/www/ai-ops-assistant/
```

No Nginx restart is required.

---

# Backend Deployment

Backend location:

```text
/home/ubuntu/ai-ops-assistant
```

After modifying:

```text
api.py
root_cause.py
rag_utils.py
```

restart FastAPI:

```bash
sudo systemctl restart api.service
```

Verify:

```bash
sudo systemctl status api.service
```

---

# Knowledge Base Deployment

Knowledge base location:

```text
knowledge_base/
```

After:

- Adding SOPs
- Updating SOPs
- Removing SOPs

rebuild embeddings:

```bash
python build_embeddings.py
```

Recommended:

```bash
sudo systemctl restart api.service
```

---

# Nginx Configuration

Configuration file:

```text
/etc/nginx/sites-available/ai-ops-assistant
```

After modifying Nginx configuration:

Validate configuration:

```bash
sudo nginx -t
```

Reload Nginx:

```bash
sudo systemctl reload nginx
```

---

# Useful Commands

## Check Nginx

```bash
sudo systemctl status nginx
```

## Check FastAPI

```bash
sudo systemctl status api.service
```

## Check Listening Ports

```bash
sudo ss -tulpn
```

## Check Nginx Error Log

```bash
sudo tail -f /var/log/nginx/error.log
```

## Check API Logs

```bash
sudo journalctl -u api.service -f
```

---

# Firewall Rules

Required public ports:

```text
22   SSH
80   HTTP
443  HTTPS
```

Recommended closed ports:

```text
8080 FastAPI
11434 Ollama
5173 Vite Development Server
```

---

# Frontend API Configuration

Production configuration:

```javascript
const API = "/api";
```

Do NOT use:

```javascript
http://localhost:8080
```

or

```javascript
http://PUBLIC_IP:8080
```

in production.

---

# Release Checklist

Before publishing a new version:

- [ ] Frontend builds successfully
- [ ] API service is running
- [ ] Metrics collection works
- [ ] Anomaly detection works
- [ ] AI Chat works
- [ ] Root Cause Analysis works
- [ ] SOP retrieval works
- [ ] Nginx configuration validated
- [ ] No public access to Ollama
- [ ] No public access to FastAPI
- [ ] README updated
- [ ] Git commit created

---

# Recovery

In case of VM loss:

git clone https://github.com/...

cd ai-ops-assistant

chmod +x deployment/setup.sh

./deployment/setup.sh

sudo cp deployment/nginx/ai-ops-assistant.conf \
/etc/nginx/sites-available/

sudo ln -s \
/etc/nginx/sites-available/ai-ops-assistant.conf \
/etc/nginx/sites-enabled/

sudo nginx -t

sudo systemctl restart nginx

sudo certbot --nginx \
-d demlabs.pl \
-d www.demlabs.pl

---

# Systemd Services

api.service
metrics.service
anomaly-detector.service
anomaly-detector.timer

Location:

deployment/systemd/

---

# Database

Schema:

deployment/database/schema.sql

Database:

metrics.db

---

# Current Version

```text
Industrial AI Ops Assistant v1.0.0
Author: Dominik Dembicki
```