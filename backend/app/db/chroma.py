import os
import chromadb
from app.config import CHROMA_DATA_DIR

_client = None
_collection = None


def init_chroma():
    """Eagerly initialize ChromaDB client and collection at startup."""
    global _client, _collection
    os.makedirs(CHROMA_DATA_DIR, exist_ok=True)
    _client = chromadb.PersistentClient(path=CHROMA_DATA_DIR)
    _collection = _client.get_or_create_collection(
        name="knowledge_base",
        metadata={"hnsw:space": "cosine"},
    )
    print(f"[ChromaDB] Initialized — {_collection.count()} chunks in knowledge_base")


def get_knowledge_collection():
    assert _collection is not None, "ChromaDB not initialized — call init_chroma() at startup"
    return _collection
