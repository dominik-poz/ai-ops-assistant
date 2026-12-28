# ==========================================================
# Industrial AI Ops Assistant
# File: build_embeddings.py
#
# Description:
# Builds embeddings for the knowledge base using the RAG utility functions.
#
# Author: Dominik Dembicki
# Version: 1.0.0
# ==========================================================

import os
import chromadb

from rag_utils import get_embedding

client = chromadb.PersistentClient(
    path="./chroma_db"
)

collection = client.get_or_create_collection(
    name="knowledge_base"
)

knowledge_dir = "./knowledge_base"

# Iterate through the knowledge base files and build embeddings for each.
for filename in os.listdir(knowledge_dir):

    filepath = os.path.join(
        knowledge_dir,
        filename
    )

    with open(filepath, "r") as f:
        content = f.read().strip()

    if not content:
        continue

    embedding = get_embedding(content)

    if not embedding:
        continue

    filename_lower = filename.lower()

    # Determine the category and severity based on the filename.
    category = "GENERAL"
    severity = "UNKNOWN"

    if "cpu" in filename_lower:
        category = "CPU"
    elif "memory" in filename_lower:
        category = "MEMORY"
    elif "disk" in filename_lower:
        category = "DISK"
    elif "load" in filename_lower:
        category = "LOAD"

    if "high" in filename_lower:
        severity = "HIGH"
    elif "medium" in filename_lower:
        severity = "MEDIUM"
    elif "low" in filename_lower:
        severity = "LOW"

    collection.upsert(
        ids=[filename],
        documents=[content],
        embeddings=[embedding],
        metadatas=[
            {
                "category": category,
                "severity": severity
            }
        ]
    )

    # Print the indexed file information for debugging purposes.
    print(
        f"Indexed: {filename} "
        f"[{category}] "
        f"[{severity}]"
    )