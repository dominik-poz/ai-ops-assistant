import chromadb

from rag_utils import get_embedding

client = chromadb.PersistentClient(
    path="./chroma_db"
)

collection = client.get_collection(
    "knowledge_base"
)

query = """
CPU usage is 98 percent.
Load average is 5.5.
Server responds slowly.
"""

embedding = get_embedding(query)

results = collection.query(
    query_embeddings=[embedding],
    n_results=3
)

print("\nTop matches:\n")

for i, doc in enumerate(results["documents"][0], start=1):
    print(f"\n--- Match {i} ---\n")
    print(doc[:300])