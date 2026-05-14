import uuid
import os
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.embeddings import Embeddings
from langchain_openai import ChatOpenAI
from app.config import (
    DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL,
    CHUNK_SIZE, CHUNK_OVERLAP, RETRIEVAL_TOP_K,
)
from app.db.chroma import get_knowledge_collection


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

_embeddings = None
_llm = None


class TfidfEmbeddings(Embeddings):
    """TF-IDF based embeddings — local, offline, no model download."""

    def __init__(self):
        self._vectorizer = TfidfVectorizer(max_features=384)

    def fit(self, texts: list[str]):
        self._vectorizer.fit(texts)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = self._vectorizer.transform(texts).toarray()
        return vectors.tolist()

    def embed_query(self, text: str) -> list[float]:
        vec = self._vectorizer.transform([text]).toarray()
        return vec[0].tolist()


def get_embeddings() -> TfidfEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = TfidfEmbeddings()
    return _embeddings


def get_llm() -> ChatOpenAI:
    global _llm
    if _llm is None:
        _llm = ChatOpenAI(
            model=DEEPSEEK_MODEL,
            openai_api_key=DEEPSEEK_API_KEY,
            openai_api_base=DEEPSEEK_BASE_URL,
            temperature=0.3,
            streaming=True,
        )
    return _llm


def get_loader(file_path: str, ext: str):
    match ext:
        case ".pdf":
            return PyPDFLoader(file_path)
        case ".docx":
            return Docx2txtLoader(file_path)
        case ".txt" | ".md":
            return TextLoader(file_path, encoding="utf-8")
        case _:
            raise ValueError(f"Unsupported file type: {ext}")


def process_document(file_path: str, filename: str) -> dict:
    ext = os.path.splitext(filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Unsupported file type: {ext}")

    loader = get_loader(file_path, ext)
    documents = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", "。", ".", " ", ""],
    )
    chunks = splitter.split_documents(documents)

    collection = get_knowledge_collection()
    doc_id = str(uuid.uuid4())

    texts = [chunk.page_content for chunk in chunks]

    # Fit TF-IDF on all known texts (existing + new)
    # For simplicity, fit on current batch — rebuild from all docs on retrieve
    embeddings = get_embeddings()
    embeddings.fit(texts)
    vectors = embeddings.embed_documents(texts)

    metadatas = [
        {"document_id": doc_id, "document_name": filename, "chunk_index": i}
        for i in range(len(chunks))
    ]
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]

    collection.add(documents=texts, metadatas=metadatas, ids=ids, embeddings=vectors)

    return {
        "document_id": doc_id,
        "document_name": filename,
        "chunk_count": len(chunks),
    }


def retrieve(query: str) -> list[dict]:
    collection = get_knowledge_collection()
    if collection.count() == 0:
        return []

    # Get all documents and fit TF-IDF on them for query-time search
    all_data = collection.get()
    all_texts = all_data.get("documents", [])

    embeddings = get_embeddings()
    embeddings.fit(all_texts)
    query_embedding = embeddings.embed_query(query)

    results = collection.query(query_embeddings=[query_embedding], n_results=RETRIEVAL_TOP_K)
    docs = []
    if results["ids"] and results["ids"][0]:
        for i in range(len(results["ids"][0])):
            docs.append({
                "content": results["documents"][0][i],
                "document_name": results["metadatas"][0][i].get("document_name", ""),
            })
    return docs


def build_prompt(query: str, context_docs: list[dict], history: list[dict]) -> str:
    context_text = "\n\n---\n\n".join(
        f"[来源: {d['document_name']}]\n{d['content']}" for d in context_docs
    ) if context_docs else "（知识库中暂无相关内容）"

    history_text = ""
    for msg in history[-6:]:
        role_label = "用户" if msg["role"] == "user" else "助手"
        history_text += f"{role_label}: {msg['content']}\n"

    return f"""你是一个家庭事务助手 HomeTender，帮助用户解决家庭日常问题。

## 知识库参考内容
{context_text}

## 对话历史
{history_text}

## 当前问题
用户: {query}

请基于知识库内容回答问题。回答时注明信息来源（如 [来源: xxx.pdf]）。如果知识库没有相关内容，如实告知，并建议用户补充相关资料。用中文回答。"""


def generate_answer_stream(query: str, context_docs: list[dict], history: list[dict]):
    llm = get_llm()
    prompt = build_prompt(query, context_docs, history)
    for chunk in llm.stream(prompt):
        yield chunk.content


def list_documents() -> list[dict]:
    collection = get_knowledge_collection()
    if collection.count() == 0:
        return []

    results = collection.get()
    docs_map = {}
    for metadata in results["metadatas"]:
        doc_id = metadata["document_id"]
        if doc_id not in docs_map:
            docs_map[doc_id] = {
                "id": doc_id,
                "name": metadata["document_name"],
                "chunk_count": 0,
            }
        docs_map[doc_id]["chunk_count"] += 1
    return list(docs_map.values())


def delete_document(document_id: str):
    collection = get_knowledge_collection()
    results = collection.get(where={"document_id": document_id})
    if results["ids"]:
        collection.delete(ids=results["ids"])
