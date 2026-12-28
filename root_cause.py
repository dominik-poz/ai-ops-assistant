# ==========================================================
# Industrial AI Ops Assistant
# File: root_cause.py
#
# Description:
# Analyzes system metrics to determine probable root causes.
#
# Author: Dominik Dembicki
# Version: 1.0.0
# ==========================================================

from pickle import load

from json import load

from joblib import disk
import chromadb
from pyparsing import results
from pyparsing import results
import requests

from rag_utils import get_embedding

OLLAMA_URL = "http://localhost:11434/api/generate"

client = chromadb.PersistentClient(
    path="./chroma_db"
)

collection = client.get_collection(
    "knowledge_base"
)

# Analyze the metrics description to determine the primary issue.
def determine_primary_issue(metrics_description: str):

    scores = {
        "CPU": 0,
        "MEMORY": 0,
        "DISK": 0,
        "LOAD": 0,
    }

    if "HIGH_CPU" in metrics_description:
        scores["CPU"] = 3
    elif "MEDIUM_CPU" in metrics_description:
        scores["CPU"] = 2
    elif "LOW_CPU" in metrics_description:
        scores["CPU"] = 1

    if "HIGH_MEMORY" in metrics_description:
        scores["MEMORY"] = 3
    elif "MEDIUM_MEMORY" in metrics_description:
        scores["MEMORY"] = 2
    elif "LOW_MEMORY" in metrics_description:
        scores["MEMORY"] = 1

    if "HIGH_DISK" in metrics_description:
        scores["DISK"] = 3
    elif "MEDIUM_DISK" in metrics_description:
        scores["DISK"] = 2
    elif "LOW_DISK" in metrics_description:
        scores["DISK"] = 1

    if "HIGH_LOAD" in metrics_description:
        scores["LOAD"] = 3
    elif "MEDIUM_LOAD" in metrics_description:
        scores["LOAD"] = 2
    elif "LOW_LOAD" in metrics_description:
        scores["LOAD"] = 1

    primary_issue = max(scores, key=scores.get)

    return primary_issue, scores

# Determine the primary severity based on the metrics description.
def determine_primary_severity(metrics_description: str):

    if "HIGH_" in metrics_description:
        return "HIGH"

    if "MEDIUM_" in metrics_description:
        return "MEDIUM"

    return "LOW"


# Analyze the metrics description to determine the probable root cause.
def analyze(metrics_description: str):

    primary_issue, scores = determine_primary_issue(
        metrics_description
    )

    primary_severity = determine_primary_severity(
    metrics_description
    )

    max_severity = max(scores.values())

    # =========================
    # LOW
    # =========================

    if max_severity == 1:

        return {
            "matched_incidents": [],
            "analysis": """
Probable Cause:
System operating normally.

Confidence:
100

Recommended Actions:
- Continue monitoring
- No immediate action required
- Review system trends periodically
""",
            "analysis_context": metrics_description,
        }

    # =========================
    # MEDIUM
    # =========================

    if max_severity == 2:

        embedding = get_embedding(metrics_description)

        results = collection.query(
            query_embeddings=[embedding],
            n_results=1,
            where={
                "$and": [
                    {"category": primary_issue},
                    {"severity": primary_severity}
                ]
            }
        )

        # If no results are found for the primary issue and severity, query for the primary issue only.
        if not results["ids"][0]:

            results = collection.query(
                query_embeddings=[embedding],
                n_results=1,
                where={
                    "category": primary_issue
                }
            )

        matched_incident = results["ids"][0][0]

        return {
            "matched_incidents": [matched_incident],
            "analysis": f"""
Probable Cause:
Moderate {primary_issue.lower()} resource utilization detected.

Confidence:
75

Recommended Actions:
- Review matched SOP
- Monitor metric trends
- Investigate workload growth
""",
            "analysis_context": metrics_description,
        }

    # =========================
    # HIGH
    # =========================

    embedding = get_embedding(metrics_description)

    results = collection.query(
        query_embeddings=[embedding],
        n_results=1,
        where={
            "$and": [
                {"category": primary_issue},
                {"severity": primary_severity}
            ]
        }
    )

    # If no results are found for the primary issue and severity, query for the primary issue only.
    if not results["ids"][0]:

        results = collection.query(
            query_embeddings=[embedding],
            n_results=1,
            where={
                "category": primary_issue
            }
        )

    best_sop = results["documents"][0][0]
    matched_incident = results["ids"][0][0]

    prompt = f"""
You are a Senior Site Reliability Engineer.

Primary Issue:
{primary_issue}

Severity Scores:
{scores}

System Metrics:
{metrics_description}

Relevant SOP:
{best_sop}

Instructions:

- System metrics are the primary source of truth.
- Primary Issue is the most important metric.
- Focus your analysis on the Primary Issue.
- Use the SOP only as supporting evidence.
- If the SOP contradicts the metrics, trust the metrics.
- HIGH severity overrides MEDIUM and LOW severity metrics.

Return exactly:

Probable Cause:
<cause>

Confidence:
<0-100>

Recommended Actions:
- action 1
- action 2
- action 3

Keep the response concise.
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "llama3.2",
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "num_predict": 120,
            },
        },
        timeout=45,
    )

    response.raise_for_status()

    analysis = response.json()["response"]

    return {
        "matched_incidents": [matched_incident],
        "analysis": analysis,
        "analysis_context": metrics_description,
    }