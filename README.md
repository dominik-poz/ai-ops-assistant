# MES AI Ops Assistant

Personal AIOps platform for infrastructure monitoring, anomaly detection, and AI-assisted Root Cause Analysis powered by local LLMs.

**Author:** Dominik Dembicki

---

## Overview

MES AI Ops Assistant is a personal AIOps project designed to monitor infrastructure, detect anomalies, and assist operators with AI-powered analysis.

The platform combines traditional monitoring techniques with Machine Learning anomaly detection and Retrieval-Augmented Generation (RAG) to provide operational insights and support Root Cause Analysis workflows.

### Main Objectives

- Infrastructure Monitoring
- Anomaly Detection
- AI-Assisted Root Cause Analysis
- Local LLM Integration via Ollama
- Operational Insights Generation
- RAG-Based Knowledge Retrieval

---

## Architecture

```text
                        ┌─────────────────┐
                        │     React UI    │
                        │   Dashboard     │
                        └────────┬────────┘
                                 │
                                 ▼
                   ┌─────────────────────────┐
                   │      FastAPI API        │
                   │        api.py           │
                   └──────────┬──────────────┘
                              │
              ┌───────────────┼───────────────┐
              │               │               │
              ▼               ▼               ▼

      ┌────────────┐  ┌────────────┐  ┌──────────────┐
      │  SQLite DB │  │ Isolation  │  │    Ollama    │
      │ metrics.db │  │   Forest   │  │  Llama 3.2   │
      └─────┬──────┘  └─────┬──────┘  └──────┬───────┘
            │               │                │
            │               ▼                │
            │      Anomaly Detection         │
            │               │                │
            └───────────────┼────────────────┘
                            ▼

                  ┌──────────────────┐
                  │ Root Cause       │
                  │ Analysis (RAG)   │
                  └────────┬─────────┘
                           │
                           ▼

                   ┌──────────────┐
                   │ SOP Library  │
                   │ Knowledge DB │
                   └──────────────┘
```

---

## Monitoring Workflow

```text
Metrics Collection
        │
        ▼
SQLite Storage
        │
        ▼
Isolation Forest
        │
        ▼
Anomaly Detection
        │
        ▼
Root Cause Analysis (RAG)
        │
        ▼
AI Operational Insights
```

---

## Key Features

### Infrastructure Monitoring

- Real-time CPU monitoring
- Memory utilization tracking
- Disk space monitoring
- System load visualization
- Historical metrics collection

### Anomaly Detection

- Machine Learning anomaly detection using Isolation Forest
- Real-time anomaly monitoring
- Historical anomaly visualization
- Anomaly statistics and trends

### AI Operations Assistant

- AI-powered infrastructure insights
- Natural language interaction
- Time-range aware analysis
- Local LLM deployment through Ollama
- Llama 3.2 integration

### Root Cause Analysis (RAG)

- AI-assisted Root Cause Analysis
- SOP matching
- Context-aware operational recommendations
- Knowledge retrieval workflows

---

## Technology Stack

### Backend

- FastAPI
- SQLite
- Scikit-learn
- Requests

### Frontend

- React
- Axios
- Chart.js

### AI & Machine Learning

- Ollama
- Llama 3.2
- Isolation Forest
- Retrieval-Augmented Generation (RAG)

### Infrastructure

- Ubuntu Server
- Nginx
- systemd

---

## Project Goals

- Collect and visualize infrastructure metrics
- Detect anomalies in system behavior
- Provide AI-assisted operational insights
- Support Root Cause Analysis workflows
- Integrate local Large Language Models (LLMs)
- Build a foundation for RAG-based knowledge retrieval

---

## REST API

### Monitoring

```http
GET /health
GET /overview
GET /summary
GET /metrics/latest
GET /metrics/history_by_hours
```

### Anomalies

```http
GET /anomalies
GET /anomalies/latest
GET /anomaly/top
GET /anomalies/count
```

### Artificial Intelligence

```http
GET /ask
POST /root-cause
```

---

## Example AI Query

Query:

```text
How many anomalies were detected?
```

Response:

```text
326 anomalies were detected during the last 72 hours.
```

---

## Root Cause Analysis Workflow

```text
High CPU Usage
      │
      ▼
Anomaly Detected
      │
      ▼
RAG Analysis
      │
      ▼
Matched SOPs
      │
      ▼
Probable Root Cause + Recommendation
```

---

## AI-Assisted Development

This project was designed, implemented, and integrated by the author.

AI tools were used as development assistants for:

- Code suggestions
- Refactoring
- Troubleshooting
- Debugging
- Prototyping

### Tools Used

- GitHub Copilot
- Microsoft Copilot

AI tools supported the development process, while all design decisions, implementation choices, integrations, and project ownership remain the responsibility of the author.

---

## Future Improvements

- Docker Compose deployment
- HTTPS custom domain
- Incident summary generation
- Trend analysis
- Alert notifications
- Authentication and authorization
- Extended RAG knowledge base

---

## License

MIT License

---