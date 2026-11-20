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

import chromadb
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
        n_results=3
    )

    sops = "\n\n---\n\n".join(
        results["documents"][0]
    )
    matched_incident = results["ids"][0][0]

    prompt = f"""
You are an experienced MES Reliability Engineer.

Current metrics:

{metrics_description}

Relevant SOPs:

{sops}

Instructions:

- Base your answer ONLY on the retrieved SOP and metrics.
- Do not invent causes not mentioned in the SOP.
- If confidence is low, explicitly say so.
- Prefer causes listed in the SOP.
- Keep the answer concise.

Format:

Probable Cause:
<one sentence>

Confidence:
<number 0-100>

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
    "analysis": analysis
    }