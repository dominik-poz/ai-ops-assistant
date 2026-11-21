# ==========================================================
# MES AI Ops Assistant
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


def analyze(metrics_description: str):

    embedding = get_embedding(metrics_description)

    results = collection.query(
        query_embeddings=[embedding],
        n_results=5
    )

    sops = "\n\n---\n\n".join(
        results["documents"][0]
    )
    matched_incident = results["ids"][0][0]

    prompt = f"""
You are a Senior Site Reliability Engineer.

Analysis Context:

{metrics_description}

Knowledge Base Matches:

{sops}

Instructions:
- Detected Severity Labels:
- Severity labels provided in Analysis Context must be considered authoritative.
- Prioritize them over SOP titles when determining the root cause.
- Determine ONE most likely root cause.
- Use all retrieved SOPs as supporting evidence.
- Do not provide multiple independent diagnoses.
- Select the strongest explanation.
- Explain your reasoning briefly.

Return exactly this format:

Probable Cause:
<cause>

Confidence:
<0-100>

Recommended Actions:
- action 1
- action 2
- action 3
"""

    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "llama3.2",
            "prompt": prompt,
            "stream": False
        },
        timeout=120
    )

    response.raise_for_status()

    analysis = response.json()["response"]

    return {
        "matched_incidents": results["ids"][0],
        "analysis": analysis,
        "analysis_context": metrics_description
    }