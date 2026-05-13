import os
import threading
import chromadb
from app.config import CHROMA_DATA_DIR

os.makedirs(CHROMA_DATA_DIR, exist_ok=True)

_chroma_client = None
_lock = threading.Lock()


def get_chroma_client() -> chromadb.PersistentClient:
    global _chroma_client
    if _chroma_client is None:
        with _lock:
            if _chroma_client is None:
                _chroma_client = chromadb.PersistentClient(path=CHROMA_DATA_DIR)
    return _chroma_client


def get_knowledge_collection() -> chromadb.Collection:
    client = get_chroma_client()
    return client.get_or_create_collection(
        name="knowledge_base",
        metadata={"hnsw:space": "cosine"},
    )
