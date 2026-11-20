# ==========================================================
# MES AI Ops Assistant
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

for filename in os.listdir(knowledge_dir):

    filepath = os.path.join(
        knowledge_dir,
        filename
    )

    with open(filepath, "r") as f:
        content = f.read().strip()

    if not content:
        print(f"Skipping empty file: {filename}")
        continue

    embedding = get_embedding(content)

    if not embedding:
        print(f"Failed to generate embedding for: {filename}")
        continue

    collection.upsert(
        ids=[filename],
        documents=[content],
        embeddings=[embedding]
    )

    print(f"Indexed: {filename}")

print("Knowledge base indexed.")