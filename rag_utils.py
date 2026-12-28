# ==========================================================
# Industrial AI Ops Assistant
# File: rag_utils.py
#
# Description:
# Provides utility functions for handling RAG (Retrieval-Augmented Generation) tasks,
# including embedding generation for text data.
#
# Author: Dominik Dembicki
# Version: 1.0.0
# ==========================================================

import requests

OLLAMA_URL = "http://localhost:11434/api/embeddings"

def get_embedding(text: str):
    response = requests.post(
        OLLAMA_URL,
        json={
            "model": "nomic-embed-text",
            "prompt": text
        },
        timeout=30
    )

    response.raise_for_status()

    return response.json()["embedding"]
