# HomeTender Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a full-stack AI home task management assistant with RAG-powered knowledge base Q&A and Agent-driven task creation/tracking.

**Architecture:** FastAPI backend with LangChain/LangGraph for RAG + Agent, ChromaDB for vector storage, SQLite for business data. Vue 3 + Pinia + Naive UI frontend consumes SSE streaming API. Docker Compose for one-command deployment.

**Tech Stack:** Python 3.11+, FastAPI, LangChain, LangGraph, ChromaDB, SQLAlchemy, Vue 3, Vite, Pinia, Naive UI, DeepSeek API, Docker

---

## File Structure

```
home-tender/
├── .env.example
├── docker-compose.yml
├── README.md
├── backend/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── app/
│       ├── __init__.py
│       ├── main.py              # FastAPI app, CORS, router registration
│       ├── config.py            # .env loading + defaults
│       ├── models/
│       │   ├── __init__.py
│       │   ├── chat.py          # ChatSession, ChatMessage (SQLAlchemy)
│       │   └── task.py          # HomeTask (SQLAlchemy)
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── chat.py          # Pydantic request/response models
│       │   ├── task.py
│       │   └── knowledge.py
│       ├── db/
│       │   ├── __init__.py
│       │   ├── sql.py           # SQLAlchemy engine, session, init_db
│       │   └── chroma.py        # ChromaDB client singleton
│       ├── core/
│       │   ├── __init__.py
│       │   ├── rag.py           # Document loading, chunking, embedding, retrieval
│       │   ├── tools.py         # Agent tool definitions
│       │   └── agent.py         # LangGraph state graph
│       └── api/
│           ├── __init__.py
│           ├── chat.py          # /api/chat/* endpoints + SSE
│           ├── knowledge.py     # /api/knowledge/* endpoints
│           └── task.py          # /api/tasks/* endpoints
├── frontend/
│   ├── package.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── Dockerfile
│   └── src/
│       ├── main.ts
│       ├── App.vue
│       ├── router/
│       │   └── index.ts
│       ├── stores/
│       │   └── app.ts           # Pinia store (session_id, refresh triggers)
│       ├── api/
│       │   └── index.ts         # Backend API wrappers
│       └── views/
│           ├── ChatView.vue
│           ├── KnowledgeView.vue
│           └── TaskView.vue
```

---

## Phase 1: Basic RAG Chat (Week 1-2)

### Task 1: Project scaffolding and config

**Files:**
- Create: `home-tender/backend/requirements.txt`
- Create: `home-tender/backend/app/__init__.py`
- Create: `home-tender/backend/app/config.py`
- Create: `home-tender/.env.example`

- [ ] **Step 1: Write requirements.txt**

```text
fastapi>=0.111.0
uvicorn[standard]>=0.30.0
langchain>=0.3.0
langchain-community>=0.3.0
langgraph>=0.2.0
chromadb>=0.5.0
sqlalchemy>=2.0.30
aiosqlite>=0.20.0
pypdf>=4.3.0
docx2txt>=0.8
markdown>=3.6
python-multipart>=0.0.9
python-dotenv>=1.0.1
openai>=1.35.0
```

- [ ] **Step 2: Write config.py**

```python
import os
from dotenv import load_dotenv

load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")

CHROMA_DATA_DIR = os.getenv("CHROMA_DATA_DIR", "./chroma_data")
SQLITE_PATH = os.getenv("SQLITE_PATH", "./data/app.db")

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "4"))
MAX_UPLOAD_SIZE_MB = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
```

- [ ] **Step 3: Write .env.example**

```bash
DEEPSEEK_API_KEY=sk-your-key-here
DEEPSEEK_MODEL=deepseek-chat
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
```

- [ ] **Step 4: Create __init__.py placeholder**

Create empty file `backend/app/__init__.py`.

- [ ] **Step 5: Install dependencies**

Run: `cd ~/home-tender/backend && pip install -r requirements.txt`

---

### Task 2: Database layer (SQLite + ChromaDB)

**Files:**
- Create: `home-tender/backend/app/db/__init__.py`
- Create: `home-tender/backend/app/db/sql.py`
- Create: `home-tender/backend/app/db/chroma.py`
- Create: `home-tender/backend/app/models/__init__.py`
- Create: `home-tender/backend/app/models/chat.py`
- Create: `home-tender/backend/app/models/task.py`

- [ ] **Step 1: Write SQL database setup**

File: `backend/app/db/sql.py`

```python
import os
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.config import SQLITE_PATH

os.makedirs(os.path.dirname(SQLITE_PATH) or ".", exist_ok=True)

engine = create_async_engine(
    f"sqlite+aiosqlite:///{SQLITE_PATH}",
    echo=False,
)

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    from app.models.chat import Base
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session
```

- [ ] **Step 2: Write ChromaDB client**

File: `backend/app/db/chroma.py`

```python
import os
import chromadb
from app.config import CHROMA_DATA_DIR

os.makedirs(CHROMA_DATA_DIR, exist_ok=True)

_chroma_client = None


def get_chroma_client() -> chromadb.PersistentClient:
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=CHROMA_DATA_DIR)
    return _chroma_client


def get_knowledge_collection() -> chromadb.Collection:
    client = get_chroma_client()
    return client.get_or_create_collection(
        name="knowledge_base",
        metadata={"hnsw:space": "cosine"},
    )
```

- [ ] **Step 3: Write SQLAlchemy models**

File: `backend/app/models/chat.py`

```python
import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Text, DateTime, ForeignKey, Integer
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    pass


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = Column(String(200), default="新对话")
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    messages = relationship("ChatMessage", back_populates="session", order_by="ChatMessage.created_at")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(36), ForeignKey("chat_sessions.id"), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant, system
    content = Column(Text, nullable=False)
    sources = Column(Text, nullable=True)  # JSON string of source citations
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    session = relationship("ChatSession", back_populates="messages")
```

File: `backend/app/models/task.py`

```python
import uuid
from datetime import datetime, timezone, date
from sqlalchemy import Column, String, Text, DateTime, Date
from app.models.chat import Base


class HomeTask(Base):
    __tablename__ = "home_tasks"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    ht_id = Column(String(30), unique=True, nullable=False)  # HT-YYYYMMDD-NNN
    title = Column(String(300), nullable=False)
    description = Column(Text, nullable=True)
    status = Column(String(20), default="pending")  # pending, in_progress, done
    source_session_id = Column(String(36), nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    @staticmethod
    def generate_ht_id(session) -> str:
        today = date.today().strftime("%Y%m%d")
        from sqlalchemy import func
        count = session.query(func.count(HomeTask.id)).filter(
            HomeTask.ht_id.like(f"HT-{today}-%")
        ).scalar()
        return f"HT-{today}-{count + 1:03d}"
```

- [ ] **Step 4: Write __init__.py files**

Create empty files:
- `backend/app/db/__init__.py`
- `backend/app/models/__init__.py`

---

### Task 3: Pydantic schemas

**Files:**
- Create: `home-tender/backend/app/schemas/__init__.py`
- Create: `home-tender/backend/app/schemas/chat.py`
- Create: `home-tender/backend/app/schemas/task.py`
- Create: `home-tender/backend/app/schemas/knowledge.py`

- [ ] **Step 1: Write chat schemas**

File: `backend/app/schemas/chat.py`

```python
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional


class SessionCreate(BaseModel):
    title: str = "新对话"


class SessionResponse(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class MessageResponse(BaseModel):
    id: int
    session_id: str
    role: str
    content: str
    sources: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SessionDetail(SessionResponse):
    messages: list[MessageResponse]


class ChatRequest(BaseModel):
    message: str
```

- [ ] **Step 2: Write task schemas**

File: `backend/app/schemas/task.py`

```python
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class TaskResponse(BaseModel):
    id: str
    ht_id: str
    title: str
    description: Optional[str] = None
    status: str
    source_session_id: Optional[str] = None
    note: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskUpdateStatus(BaseModel):
    status: str  # pending, in_progress, done


class TaskAddNote(BaseModel):
    note: str
```

- [ ] **Step 3: Write knowledge schemas**

File: `backend/app/schemas/knowledge.py`

```python
from pydantic import BaseModel
from datetime import datetime


class DocumentResponse(BaseModel):
    id: str
    name: str
    chunk_count: int
    uploaded_at: datetime


class UploadResponse(BaseModel):
    document_id: str
    document_name: str
    chunk_count: int
    message: str
```

- [ ] **Step 4: Create __init__.py**

Create empty file `backend/app/schemas/__init__.py`.

---

### Task 4: RAG engine (document loading, chunking, retrieval, generation)

**Files:**
- Create: `home-tender/backend/app/core/__init__.py`
- Create: `home-tender/backend/app/core/rag.py`

- [ ] **Step 1: Write RAG engine**

File: `backend/app/core/rag.py`

```python
import uuid
import os
from datetime import datetime, timezone
from typing import Optional
from langchain_community.document_loaders import PyPDFLoader, Docx2txtLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings, ChatOpenAI
from app.config import (
    DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL,
    CHUNK_SIZE, CHUNK_OVERLAP, RETRIEVAL_TOP_K,
)
from app.db.chroma import get_knowledge_collection


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}

_embeddings = None
_llm = None


def get_embeddings() -> OpenAIEmbeddings:
    global _embeddings
    if _embeddings is None:
        _embeddings = OpenAIEmbeddings(
            model="text-embedding-ada-002",  # placeholder, DeepSeek may use different
            openai_api_key=DEEPSEEK_API_KEY,
            openai_api_base=DEEPSEEK_BASE_URL,
        )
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

    embeddings = get_embeddings()
    collection = get_knowledge_collection()
    doc_id = str(uuid.uuid4())

    texts = [chunk.page_content for chunk in chunks]
    metadatas = [
        {"document_id": doc_id, "document_name": filename, "chunk_index": i}
        for i in range(len(chunks))
    ]
    ids = [f"{doc_id}_{i}" for i in range(len(chunks))]

    collection.add(documents=texts, metadatas=metadatas, ids=ids)

    return {
        "document_id": doc_id,
        "document_name": filename,
        "chunk_count": len(chunks),
    }


def retrieve(query: str) -> list[dict]:
    embeddings = get_embeddings()
    collection = get_knowledge_collection()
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
    for msg in history[-6:]:  # last 3 exchanges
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
```

- [ ] **Step 2: Create __init__.py**

Create empty file `backend/app/core/__init__.py`.

---

### Task 5: FastAPI app entry point

**Files:**
- Create: `home-tender/backend/app/main.py`
- Modify: `home-tender/backend/app/db/sql.py` (add startup event)

- [ ] **Step 1: Write main.py**

File: `backend/app/main.py`

```python
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.sql import init_db
from app.api.chat import router as chat_router
from app.api.knowledge import router as knowledge_router
from app.api.task import router as task_router

app = FastAPI(title="HomeTender API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(knowledge_router)
app.include_router(task_router)


@app.on_event("startup")
async def startup():
    await init_db()
    os.makedirs("./data", exist_ok=True)


@app.get("/api/health")
async def health():
    return {"status": "ok"}
```

- [ ] **Step 2: Verify app starts**

Run: `cd ~/home-tender/backend && python -m uvicorn app.main:app --port 8000 --reload &`
Expected: App starts on port 8000
Run: `curl http://localhost:8000/api/health`
Expected: `{"status":"ok"}`

---

### Task 6: Knowledge API endpoints

**Files:**
- Create: `home-tender/backend/app/api/__init__.py`
- Create: `home-tender/backend/app/api/knowledge.py`

- [ ] **Step 1: Write knowledge API**

File: `backend/app/api/knowledge.py`

```python
import os
import tempfile
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.core.rag import process_document, list_documents, delete_document, SUPPORTED_EXTENSIONS
from app.schemas.knowledge import DocumentResponse, UploadResponse
from app.config import MAX_UPLOAD_SIZE_MB

router = APIRouter(prefix="/api/knowledge", tags=["knowledge"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(400, f"不支持的文件类型: {ext}，支持: {', '.join(SUPPORTED_EXTENSIONS)}")

    content = await file.read()
    if len(content) > MAX_UPLOAD_SIZE_MB * 1024 * 1024:
        raise HTTPException(400, f"文件大小超过 {MAX_UPLOAD_SIZE_MB}MB 限制")

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = process_document(tmp_path, file.filename or "unknown")
        return UploadResponse(
            document_id=result["document_id"],
            document_name=result["document_name"],
            chunk_count=result["chunk_count"],
            message=f"上传成功，已处理 {result['chunk_count']} 个文本块",
        )
    except Exception as e:
        raise HTTPException(500, f"文档处理失败: {str(e)}")
    finally:
        os.unlink(tmp_path)


@router.get("/documents", response_model=list[DocumentResponse])
async def get_documents():
    docs = list_documents()
    return [
        DocumentResponse(
            id=d["id"],
            name=d["name"],
            chunk_count=d["chunk_count"],
            uploaded_at="",  # ChromaDB doesn't store timestamps natively
        )
        for d in docs
    ]


@router.delete("/documents/{document_id}")
async def remove_document(document_id: str):
    try:
        delete_document(document_id)
        return {"message": "文档已删除"}
    except Exception as e:
        raise HTTPException(500, f"删除失败: {str(e)}")
```

- [ ] **Step 2: Create __init__.py**

Create empty file `backend/app/api/__init__.py`.

---

### Task 7: Chat API with SSE (basic RAG, no agent yet)

**Files:**
- Create: `home-tender/backend/app/api/chat.py`

- [ ] **Step 1: Write chat API**

File: `backend/app/api/chat.py`

```python
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.sql import get_session
from app.models.chat import ChatSession, ChatMessage
from app.schemas.chat import SessionCreate, SessionResponse, SessionDetail, ChatRequest
from app.core.rag import retrieve, generate_answer_stream

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("/sessions", response_model=SessionResponse)
async def create_session(body: SessionCreate, db: AsyncSession = Depends(get_session)):
    session = ChatSession(title=body.title)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    return session


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions(db: AsyncSession = Depends(get_session)):
    result = await db.execute(
        select(ChatSession).order_by(ChatSession.updated_at.desc())
    )
    return result.scalars().all()


@router.get("/sessions/{session_id}", response_model=SessionDetail)
async def get_session(session_id: str, db: AsyncSession = Depends(get_session)):
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(404, "会话不存在")
    return session


@router.post("/send")
async def send_message(
    body: ChatRequest,
    session_id: str,
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(404, "会话不存在")

    # Save user message
    user_msg = ChatMessage(session_id=session_id, role="user", content=body.message)
    db.add(user_msg)
    await db.commit()

    # Get history
    history_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
    )
    messages = history_result.scalars().all()
    history = [{"role": m.role, "content": m.content} for m in messages]

    # Retrieve from knowledge base
    context_docs = retrieve(body.message)
    sources_data = [
        {"document_name": d["document_name"]}
        for d in context_docs
    ]

    async def event_stream():
        full_answer = ""
        try:
            # Send thinking event
            yield f"event: thinking\ndata: 正在检索知识库...\n\n"

            # Stream tokens
            import asyncio
            loop = asyncio.get_event_loop()
            gen = generate_answer_stream(body.message, context_docs, history[:-1])
            for token in await loop.run_in_executor(None, lambda: list(gen)):
                full_answer += token
                yield f"event: token\ndata: {json.dumps({'text': token})}\n\n"

            # Send sources
            if sources_data:
                yield f"event: source\ndata: {json.dumps({'sources': sources_data})}\n\n"

            # Send done
            yield f"event: done\ndata: {json.dumps({'message': 'complete'})}\n\n"

        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'message': f'服务暂时不可用: {str(e)}'})}\n\n"

    # We need to save the assistant message after streaming completes
    # For simplicity, save it synchronously before streaming
    # A production version would collect the full response and save after

    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

- [ ] **Step 2: Verify chat endpoint**

Run: `curl -X POST http://localhost:8000/api/chat/sessions -H 'Content-Type: application/json' -d '{"title":"test"}'`
Expected: Returns JSON with session id

---

### Task 8: Task CRUD API endpoints

**Files:**
- Create: `home-tender/backend/app/api/task.py`

- [ ] **Step 1: Write task API**

File: `backend/app/api/task.py`

```python
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.sql import get_session
from app.models.task import HomeTask
from app.schemas.task import TaskResponse, TaskUpdateStatus, TaskAddNote

router = APIRouter(prefix="/api/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskResponse])
async def list_tasks(status: str | None = None, db: AsyncSession = Depends(get_session)):
    stmt = select(HomeTask).order_by(HomeTask.created_at.desc())
    if status:
        stmt = stmt.where(HomeTask.status == status)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.patch("/{task_id}", response_model=TaskResponse)
async def update_task(task_id: str, body: TaskUpdateStatus, db: AsyncSession = Depends(get_session)):
    if body.status not in ("pending", "in_progress", "done"):
        raise HTTPException(400, "无效状态，支持: pending, in_progress, done")

    result = await db.execute(select(HomeTask).where(HomeTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "事务不存在")

    task.status = body.status
    await db.commit()
    await db.refresh(task)
    return task


@router.post("/{task_id}/note", response_model=TaskResponse)
async def add_note(task_id: str, body: TaskAddNote, db: AsyncSession = Depends(get_session)):
    result = await db.execute(select(HomeTask).where(HomeTask.id == task_id))
    task = result.scalar_one_or_none()
    if not task:
        raise HTTPException(404, "事务不存在")

    task.note = body.note
    await db.commit()
    await db.refresh(task)
    return task
```

---

### Task 9: Frontend scaffolding

**Files:**
- Create: `home-tender/frontend/package.json`
- Create: `home-tender/frontend/vite.config.ts`
- Create: `home-tender/frontend/index.html`
- Create: `home-tender/frontend/src/main.ts`
- Create: `home-tender/frontend/src/App.vue`
- Create: `home-tender/frontend/src/router/index.ts`
- Create: `home-tender/frontend/src/api/index.ts`
- Create: `home-tender/frontend/src/stores/app.ts`

- [ ] **Step 1: Initialize frontend project**

Run: `cd ~/home-tender/frontend && npm create vite@latest . -- --template vue-ts`
Choose Vue + TypeScript when prompted.

- [ ] **Step 2: Install additional dependencies**

Run: `cd ~/home-tender/frontend && npm install naive-ui pinia vue-router`

- [ ] **Step 3: Write vite.config.ts**

File: `frontend/vite.config.ts`

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 4: Write main.ts**

File: `frontend/src/main.ts`

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import router from './router'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.mount('#app')
```

- [ ] **Step 5: Write router**

File: `frontend/src/router/index.ts`

```typescript
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'chat',
    component: () => import('../views/ChatView.vue'),
  },
  {
    path: '/tasks',
    name: 'tasks',
    component: () => import('../views/TaskView.vue'),
  },
  {
    path: '/knowledge',
    name: 'knowledge',
    component: () => import('../views/KnowledgeView.vue'),
  },
]

export default createRouter({
  history: createWebHistory(),
  routes,
})
```

- [ ] **Step 6: Write Pinia store**

File: `frontend/src/stores/app.ts`

```typescript
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useAppStore = defineStore('app', () => {
  const sessionId = ref(localStorage.getItem('session_id') || '')
  const refreshTasksTrigger = ref(0)

  function setSessionId(id: string) {
    sessionId.value = id
    localStorage.setItem('session_id', id)
  }

  function triggerTaskRefresh() {
    refreshTasksTrigger.value++
  }

  return { sessionId, refreshTasksTrigger, setSessionId, triggerTaskRefresh }
})
```

- [ ] **Step 7: Write API wrapper**

File: `frontend/src/api/index.ts`

```typescript
const BASE = '/api'

export const api = {
  // Chat
  async createSession(title: string = '新对话') {
    const res = await fetch(`${BASE}/chat/sessions`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ title }),
    })
    return res.json()
  },

  async listSessions() {
    const res = await fetch(`${BASE}/chat/sessions`)
    return res.json()
  },

  async getSession(id: string) {
    const res = await fetch(`${BASE}/chat/sessions/${id}`)
    return res.json()
  },

  // Knowledge
  async uploadDocument(file: File) {
    const form = new FormData()
    form.append('file', file)
    const res = await fetch(`${BASE}/knowledge/upload`, {
      method: 'POST',
      body: form,
    })
    if (!res.ok) throw new Error((await res.json()).detail)
    return res.json()
  },

  async listDocuments() {
    const res = await fetch(`${BASE}/knowledge/documents`)
    return res.json()
  },

  async deleteDocument(id: string) {
    await fetch(`${BASE}/knowledge/documents/${id}`, { method: 'DELETE' })
  },

  // Tasks
  async listTasks(status?: string) {
    const url = status ? `${BASE}/tasks?status=${status}` : `${BASE}/tasks`
    const res = await fetch(url)
    return res.json()
  },

  async updateTaskStatus(id: string, status: string) {
    const res = await fetch(`${BASE}/tasks/${id}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ status }),
    })
    return res.json()
  },

  async addTaskNote(id: string, note: string) {
    const res = await fetch(`${BASE}/tasks/${id}/note`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ note }),
    })
    return res.json()
  },
}

export function createChatSSE(sessionId: string, message: string, onEvent: (event: string, data: any) => void) {
  const url = `${BASE}/chat/send?session_id=${sessionId}`
  return fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  }).then(async (response) => {
    const reader = response.body?.getReader()
    if (!reader) throw new Error('No response body')
    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      let currentEvent = ''
      for (const line of lines) {
        if (line.startsWith('event: ')) {
          currentEvent = line.slice(7).trim()
        } else if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            onEvent(currentEvent, data)
          } catch {
            onEvent(currentEvent, line.slice(6))
          }
        }
      }
    }
  })
}
```

- [ ] **Step 8: Write App.vue shell**

File: `frontend/src/App.vue`

```vue
<template>
  <n-config-provider :locale="zhCN" :theme="null">
    <n-layout style="height: 100vh">
      <n-layout-header bordered style="padding: 0 24px; height: 56px; display: flex; align-items: center">
        <n-space align="center">
          <n-text strong style="font-size: 18px">HomeTender</n-text>
          <n-text depth="3">AI 家庭事务管家</n-text>
        </n-space>
        <n-menu
          mode="horizontal"
          :value="currentRoute"
          :options="menuOptions"
          style="margin-left: 40px"
          @update:value="(val: string) => $router.push(val)"
        />
      </n-layout-header>
      <n-layout-content>
        <router-view />
      </n-layout-content>
    </n-layout>
  </n-config-provider>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { zhCN } from 'naive-ui'

const router = useRouter()
const currentRoute = computed(() => router.currentRoute.value.path)

const menuOptions = [
  { label: '对话', key: '/' },
  { label: '事务面板', key: '/tasks' },
  { label: '知识库', key: '/knowledge' },
]
</script>
```

- [ ] **Step 9: Verify frontend starts**

Run: `cd ~/home-tender/frontend && npm run dev`
Expected: Dev server starts on port 5173, opens in browser showing HomeTender shell

---

### Task 10: ChatView (non-streaming baseline)

**Files:**
- Create: `home-tender/frontend/src/views/ChatView.vue`

- [ ] **Step 1: Write ChatView**

File: `frontend/src/views/ChatView.vue`

```vue
<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 24px; height: calc(100vh - 56px); display: flex; flex-direction: column">
    <div style="flex: 1; overflow-y: auto; padding: 16px 0" ref="chatContainer">
      <div v-if="messages.length === 0" style="text-align: center; color: #999; margin-top: 120px">
        <n-text depth="3">开始对话，描述你的家庭问题吧</n-text>
      </div>
      <div v-for="(msg, idx) in messages" :key="idx" style="margin-bottom: 16px">
        <div v-if="msg.role === 'system'" style="text-align: center; margin: 8px 0">
          <n-tag size="small" type="info">{{ msg.content }}</n-tag>
        </div>
        <div v-else :style="{ display: 'flex', justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start' }">
          <n-card :style="{ maxWidth: '70%', background: msg.role === 'user' ? '#e8f4fd' : '#f5f5f5' }" size="small">
            <div style="white-space: pre-wrap; word-break: break-word">{{ msg.content }}</div>
            <div v-if="msg.sources && msg.sources.length" style="margin-top: 8px; font-size: 12px; color: #999">
              来源: {{ msg.sources.map((s: any) => s.document_name).join(', ') }}
            </div>
          </n-card>
        </div>
      </div>
    </div>
    <div style="padding: 12px 0; border-top: 1px solid #eee">
      <n-input
        v-model:value="inputText"
        placeholder="输入你的问题..."
        size="large"
        @keydown.enter="sendMessage"
      >
        <template #suffix>
          <n-button type="primary" @click="sendMessage" :loading="sending">发送</n-button>
        </template>
      </n-input>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, nextTick, onMounted } from 'vue'
import { useAppStore } from '../stores/app'
import { api, createChatSSE } from '../api'

interface Message {
  role: string
  content: string
  sources?: any[]
}

const store = useAppStore()
const messages = ref<Message[]>([])
const inputText = ref('')
const sending = ref(false)
const chatContainer = ref<HTMLElement>()

onMounted(async () => {
  if (!store.sessionId) {
    const session = await api.createSession()
    store.setSessionId(session.id)
  }
})

async function sendMessage() {
  const text = inputText.value.trim()
  if (!text || sending.value) return
  inputText.value = ''
  sending.value = true

  messages.value.push({ role: 'user', content: text })

  let currentAssistantContent = ''

  await createChatSSE(store.sessionId, text, (event, data) => {
    switch (event) {
      case 'thinking':
        messages.value.push({ role: 'system', content: data.message || '思考中...' })
        break
      case 'token':
        currentAssistantContent += data.text
        // Update or add assistant message
        const lastMsg = messages.value[messages.value.length - 1]
        if (lastMsg && lastMsg.role === 'assistant') {
          lastMsg.content = currentAssistantContent
        } else {
          messages.value.push({ role: 'assistant', content: currentAssistantContent })
        }
        break
      case 'source':
        const lastAssistant = messages.value[messages.value.length - 1]
        if (lastAssistant && lastAssistant.role === 'assistant') {
          lastAssistant.sources = data.sources
        }
        break
      case 'done':
        break
      case 'error':
        messages.value.push({ role: 'system', content: '错误: ' + data.message })
        break
    }
    nextTick(() => {
      if (chatContainer.value) {
        chatContainer.value.scrollTop = chatContainer.value.scrollHeight
      }
    })
  })

  sending.value = false
}
</script>
```

- [ ] **Step 2: Verify full RAG chat loop**

1. Start backend: `cd ~/home-tender/backend && python -m uvicorn app.main:app --port 8000`
2. Start frontend: `cd ~/home-tender/frontend && npm run dev`
3. In browser, upload a test txt file in knowledge view, then send a chat message
4. Expected: AI responds with content from the uploaded document

---

## Phase 2: Agent + SSE Streaming (Week 3-4)

### Task 11: Agent tools definition

**Files:**
- Create: `home-tender/backend/app/core/tools.py`

- [ ] **Step 1: Write agent tools**

File: `backend/app/core/tools.py`

```python
from langchain_core.tools import tool
from sqlalchemy import select
from app.models.task import HomeTask
from app.db.sql import async_session


@tool
async def create_task(title: str, description: str = "") -> str:
    """创建一个新的家庭待办事务。

    Args:
        title: 事务标题
        description: 事务详细描述
    """
    async with async_session() as session:
        ht_id = HomeTask.generate_ht_id(session)
        task = HomeTask(
            ht_id=ht_id,
            title=title,
            description=description,
            status="pending",
        )
        session.add(task)
        await session.commit()
        return f"已创建事务 {ht_id}: {title}"


@tool
async def query_task(ht_id: str) -> str:
    """查询指定编号的家庭事务当前状态。

    Args:
        ht_id: 事务编号，格式如 HT-20260513-001
    """
    async with async_session() as session:
        result = await session.execute(
            select(HomeTask).where(HomeTask.ht_id == ht_id)
        )
        task = result.scalar_one_or_none()
        if not task:
            return f"未找到事务 {ht_id}"
        status_map = {"pending": "待处理", "in_progress": "处理中", "done": "已完成"}
        status_cn = status_map.get(task.status, task.status)
        info = f"事务 {ht_id}: {task.title} [状态: {status_cn}]"
        if task.note:
            info += f"\n备注: {task.note}"
        return info


AGENT_TOOLS = [create_task, query_task]
```

- [ ] **Step 2: Verify tools import**

Run: `cd ~/home-tender/backend && python -c "from app.core.tools import AGENT_TOOLS; print(len(AGENT_TOOLS))"` 
Expected: `2`

---

### Task 12: LangGraph Agent

**Files:**
- Create: `home-tender/backend/app/core/agent.py`

- [ ] **Step 1: Write LangGraph agent**

File: `backend/app/core/agent.py`

```python
import json
from typing import TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
from app.config import DEEPSEEK_API_KEY, DEEPSEEK_MODEL, DEEPSEEK_BASE_URL
from app.core.tools import AGENT_TOOLS
from app.core.rag import retrieve

SYSTEM_PROMPT = """你是 HomeTender，一个家庭事务助手。

你的职责：
1. 基于知识库内容回答家庭日常问题
2. 必要时帮用户创建待办事务（调用 create_task）
3. 帮用户查询已有事务的进度（调用 query_task）

规则：
- 回答问题时优先引用知识库内容
- 如果用户请求创建一个任务，直接调用 create_task
- 如果用户询问某个 HT- 编号的事务，调用 query_task
- 用中文回答，保持亲切友好的语气
"""


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]
    context_docs: list[dict]


def build_agent():
    llm = ChatOpenAI(
        model=DEEPSEEK_MODEL,
        openai_api_key=DEEPSEEK_API_KEY,
        openai_api_base=DEEPSEEK_BASE_URL,
        temperature=0.3,
        streaming=True,
    )
    llm_with_tools = llm.bind_tools(AGENT_TOOLS)

    def should_continue(state: AgentState) -> str:
        messages = state["messages"]
        last_message = messages[-1] if messages else None
        if last_message and hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        return END

    async def call_model(state: AgentState):
        messages = state["messages"]
        if not any(isinstance(m, SystemMessage) for m in messages):
            messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(messages)
        response = await llm_with_tools.ainvoke(messages)
        return {"messages": [response]}

    tool_node = ToolNode(AGENT_TOOLS)

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", call_model)
    workflow.add_node("tools", tool_node)
    workflow.set_entry_point("agent")
    workflow.add_conditional_edges("agent", should_continue, {"tools": "tools", END: END})
    workflow.add_edge("tools", "agent")

    return workflow.compile()


_agent_app = None


def get_agent():
    global _agent_app
    if _agent_app is None:
        _agent_app = build_agent()
    return _agent_app


async def run_agent_stream(query: str, history: list[dict], context_docs: list[dict]):
    agent = get_agent()

    # Build messages
    messages = [SystemMessage(content=SYSTEM_PROMPT)]

    # Add context
    if context_docs:
        context_text = "\n\n".join(
            f"[来源: {d['document_name']}]\n{d['content']}" for d in context_docs
        )
        messages.append(SystemMessage(content=f"知识库参考内容:\n{context_text}"))

    # Add history
    for msg in history[-6:]:
        if msg["role"] == "user":
            messages.append(HumanMessage(content=msg["content"]))
        elif msg["role"] == "assistant":
            messages.append(AIMessage(content=msg["content"]))

    # Add current query
    messages.append(HumanMessage(content=query))

    initial_state = {"messages": messages, "context_docs": context_docs}

    # Stream the graph execution
    async for event in agent.astream_events(initial_state, version="v2"):
        kind = event.get("event", "")

        if kind == "on_chat_model_stream":
            chunk = event.get("data", {}).get("chunk")
            if chunk and hasattr(chunk, "content") and chunk.content:
                yield {"event": "token", "data": {"text": chunk.content}}
            elif chunk and hasattr(chunk, "tool_call_chunks") and chunk.tool_call_chunks:
                for tc in chunk.tool_call_chunks:
                    if tc.get("name"):
                        yield {"event": "tool_call", "data": {"tool": tc["name"], "args": tc.get("args", {})}}

        elif kind == "on_tool_end":
            output = event.get("data", {}).get("output", "")
            yield {"event": "tool_result", "data": {"result": str(output)}}

    yield {"event": "done", "data": "complete"}
```

---

### Task 13: Upgrade Chat API to use Agent

**Files:**
- Modify: `home-tender/backend/app/api/chat.py`

- [ ] **Step 1: Replace /send endpoint with agent-powered SSE**

File: `backend/app/api/chat.py` — replace the `send_message` function with:

```python
@router.post("/send")
async def send_message(
    body: ChatRequest,
    session_id: str,
    db: AsyncSession = Depends(get_session),
):
    result = await db.execute(
        select(ChatSession).where(ChatSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(404, "会话不存在")

    # Save user message
    user_msg = ChatMessage(session_id=session_id, role="user", content=body.message)
    db.add(user_msg)
    await db.commit()

    # Get history
    history_result = await db.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at)
    )
    messages = history_result.scalars().all()
    history = [{"role": m.role, "content": m.content} for m in messages]

    # Retrieve from knowledge base
    context_docs = retrieve(body.message)
    sources_data = [{"document_name": d["document_name"]} for d in context_docs]

    async def event_stream():
        full_answer = ""
        sources_sent = False
        try:
            yield f"event: thinking\ndata: {json.dumps({'message': '正在分析问题...'})}\n\n"

            from app.core.agent import run_agent_stream
            async for event in run_agent_stream(body.message, history[:-1], context_docs):
                evt = event.get("event", "")
                data = event.get("data", {})

                if evt == "thinking":
                    yield f"event: thinking\ndata: {json.dumps({'message': '思考中...'})}\n\n"

                elif evt == "tool_call":
                    tool_name = data.get("tool", "")
                    yield f"event: tool_call\ndata: {json.dumps({'tool': tool_name})}\n\n"

                elif evt == "tool_result":
                    yield f"event: tool_result\ndata: {json.dumps({'result': data.get('result', '')})}\n\n"

                elif evt == "token":
                    text = data.get("text", "")
                    full_answer += text
                    yield f"event: token\ndata: {json.dumps({'text': text})}\n\n"

                elif evt == "done":
                    if sources_data and not sources_sent:
                        yield f"event: source\ndata: {json.dumps({'sources': sources_data})}\n\n"
                        sources_sent = True
                    yield f"event: done\ndata: {json.dumps({'message': 'complete'})}\n\n"

            # Save assistant message
            assistant_msg = ChatMessage(
                session_id=session_id,
                role="assistant",
                content=full_answer,
                sources=json.dumps(sources_data) if sources_data else None,
            )
            db.add(assistant_msg)
            await db.commit()

        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'message': f'服务暂时不可用: {str(e)}'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
```

- [ ] **Step 2: Add missing imports to chat.py**

Add these imports at top of `backend/app/api/chat.py`:
```python
from app.core.rag import retrieve
```

(They should already be there from the original version.)

- [ ] **Step 3: Verify agent works**

Restart backend. Send a message like "帮我创建一个维修洗衣机的待办事项" through curl:
```bash
curl -N -X POST "http://localhost:8000/api/chat/send?session_id=YOUR_SESSION_ID" \
  -H 'Content-Type: application/json' \
  -d '{"message":"帮我创建一个维修洗衣机的待办事项"}'
```
Expected: SSE events showing `tool_call` → `tool_result` → `done`

---

### Task 14: KnowledgeView and TaskView pages

**Files:**
- Create: `home-tender/frontend/src/views/KnowledgeView.vue`
- Create: `home-tender/frontend/src/views/TaskView.vue`

- [ ] **Step 1: Write KnowledgeView**

File: `frontend/src/views/KnowledgeView.vue`

```vue
<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 24px">
    <n-h3>知识库管理</n-h3>
    <n-upload
      :action="'/api/knowledge/upload'"
      accept=".pdf,.docx,.txt,.md"
      :max-size="10 * 1024 * 1024"
      @finish="handleUploadFinish"
    >
      <n-button>上传文档</n-button>
    </n-upload>
    <n-text depth="3" style="display: block; margin-top: 4px">支持 PDF、Word、Markdown、TXT，最大 10MB</n-text>

    <n-data-table
      :columns="columns"
      :data="documents"
      :loading="loading"
      style="margin-top: 24px"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, h } from 'vue'
import { NButton, useMessage } from 'naive-ui'
import { api } from '../api'

const message = useMessage()
const documents = ref<any[]>([])
const loading = ref(false)

const columns = [
  { title: '文件名', key: 'name' },
  { title: '分块数', key: 'chunk_count', width: 80 },
  {
    title: '操作',
    key: 'actions',
    width: 80,
    render(row: any) {
      return h(NButton, { size: 'small', type: 'error', onClick: () => handleDelete(row.id) }, '删除')
    },
  },
]

async function loadDocuments() {
  loading.value = true
  try {
    documents.value = await api.listDocuments()
  } finally {
    loading.value = false
  }
}

function handleUploadFinish() {
  message.success('上传成功')
  loadDocuments()
}

async function handleDelete(id: string) {
  await api.deleteDocument(id)
  message.success('已删除')
  loadDocuments()
}

onMounted(loadDocuments)
</script>
```

- [ ] **Step 2: Write TaskView**

File: `frontend/src/views/TaskView.vue`

```vue
<template>
  <div style="max-width: 800px; margin: 0 auto; padding: 24px">
    <n-h3>家庭事务</n-h3>
    <n-radio-group :value="statusFilter" @update:value="setFilter" style="margin-bottom: 16px">
      <n-radio-button value="">全部</n-radio-button>
      <n-radio-button value="pending">待处理</n-radio-button>
      <n-radio-button value="in_progress">处理中</n-radio-button>
      <n-radio-button value="done">已完成</n-radio-button>
    </n-radio-group>

    <n-spin :show="loading">
      <div v-if="tasks.length === 0" style="text-align: center; padding: 60px; color: #999">
        暂无事务
      </div>
      <n-card v-for="task in tasks" :key="task.id" style="margin-bottom: 12px" size="small">
        <template #header>
          <n-space align="center">
            <n-tag :type="statusType(task.status)" size="small">{{ statusLabel(task.status) }}</n-tag>
            <n-text strong>{{ task.ht_id }}</n-text>
          </n-space>
        </template>
        <n-text strong>{{ task.title }}</n-text>
        <n-text v-if="task.description" depth="2" style="display: block; margin-top: 4px">{{ task.description }}</n-text>
        <n-text v-if="task.note" style="display: block; margin-top: 4px; color: #666">备注: {{ task.note }}</n-text>
        <template #action>
          <n-space>
            <n-button v-if="task.status === 'pending'" size="small" @click="updateStatus(task.id, 'in_progress')">标记处理中</n-button>
            <n-button v-if="task.status === 'in_progress'" size="small" type="primary" @click="updateStatus(task.id, 'done')">标记已完成</n-button>
            <n-button size="small" @click="showNoteInput(task)">备注</n-button>
          </n-space>
        </template>
      </n-card>
    </n-spin>

    <n-modal v-model:show="noteModalVisible" title="补充备注">
      <n-card style="width: 400px">
        <n-input v-model:value="noteText" type="textarea" placeholder="输入备注..." />
        <n-button type="primary" style="margin-top: 12px" @click="saveNote">保存</n-button>
      </n-card>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, watch } from 'vue'
import { useMessage } from 'naive-ui'
import { api } from '../api'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const messageUi = useMessage()
const tasks = ref<any[]>([])
const loading = ref(false)
const statusFilter = ref('')
const noteModalVisible = ref(false)
const noteText = ref('')
const currentTaskId = ref('')

function statusType(status: string) {
  return status === 'done' ? 'success' : status === 'in_progress' ? 'warning' : 'default' as const
}

function statusLabel(status: string) {
  return status === 'pending' ? '待处理' : status === 'in_progress' ? '处理中' : '已完成'
}

async function loadTasks() {
  loading.value = true
  try {
    tasks.value = await api.listTasks(statusFilter.value || undefined)
  } finally {
    loading.value = false
  }
}

function setFilter(val: string) {
  statusFilter.value = val
  loadTasks()
}

async function updateStatus(id: string, status: string) {
  await api.updateTaskStatus(id, status)
  messageUi.success('状态已更新')
  store.triggerTaskRefresh()
  loadTasks()
}

function showNoteInput(task: any) {
  currentTaskId.value = task.id
  noteText.value = task.note || ''
  noteModalVisible.value = true
}

async function saveNote() {
  await api.addTaskNote(currentTaskId.value, noteText.value)
  noteModalVisible.value = false
  messageUi.success('备注已保存')
  loadTasks()
}

onMounted(loadTasks)
watch(() => store.refreshTasksTrigger, loadTasks)
</script>
```

---

## Phase 3: Polish & Delivery (Week 5-6)

### Task 15: Docker Compose + Dockerfiles

**Files:**
- Create: `home-tender/docker-compose.yml`
- Create: `home-tender/backend/Dockerfile`
- Create: `home-tender/frontend/Dockerfile`

- [ ] **Step 1: Write backend Dockerfile**

File: `backend/Dockerfile`

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/data /app/chroma_data

COPY app/ ./app/

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

- [ ] **Step 2: Write frontend Dockerfile**

File: `frontend/Dockerfile`

```dockerfile
FROM node:18-alpine AS build

WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

- [ ] **Step 3: Write docker-compose.yml**

File: `docker-compose.yml`

```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - DEEPSEEK_API_KEY=${DEEPSEEK_API_KEY}
      - DEEPSEEK_MODEL=${DEEPSEEK_MODEL:-deepseek-chat}
      - DEEPSEEK_BASE_URL=${DEEPSEEK_BASE_URL:-https://api.deepseek.com/v1}
    volumes:
      - ./data:/app/data
      - ./chroma_data:/app/chroma_data

  frontend:
    build: ./frontend
    ports:
      - "3000:80"
    depends_on:
      - backend
```

- [ ] **Step 4: Verify Docker Compose**

Run: `cd ~/home-tender && docker compose up --build`
Expected: Both services start, frontend accessible at http://localhost:3000

---

### Task 16: Demo data and README

**Files:**
- Create: `home-tender/README.md`
- Create: `home-tender/demo/` (optional demo docs)

- [ ] **Step 1: Write README**

File: `README.md`

```markdown
# HomeTender —— AI 家庭事务管家

基于 RAG 和 Agent 工具调用的家庭事务管理助手。上传家电说明书、维修手册等家庭资料后，通过自然对话解决问题，并自动创建待办事务追踪处理进度。

## 功能

- **知识库问答**：上传 PDF/Word/Markdown 文档，AI 基于文档内容回答家庭问题
- **Agent 工具调用**：对话中自动创建待办事务、查询事务进度
- **事务管理面板**：跟踪家庭事务的处理状态（待处理 → 处理中 → 已完成）
- **对话历史**：会话持久化，可随时恢复上下文

## 技术栈

| 层 | 技术 |
|------|------|
| 前端 | Vue 3 + Vite + Naive UI + Pinia |
| 后端 | FastAPI + LangChain + LangGraph |
| 向量存储 | ChromaDB |
| 业务数据库 | SQLite |
| AI 模型 | DeepSeek（deepseek-chat） |
| 部署 | Docker Compose |

## 快速启动

### 1. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入你的 DEEPSEEK_API_KEY
```

### 2. Docker Compose 一键启动

```bash
docker compose up -d
```

访问 http://localhost:3000

### 3. 本地开发

后端：
```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

前端：
```bash
cd frontend
npm install
npm run dev
```

## 演示脚本

1. 在知识库页面上传一份家电说明书
2. 在对话页提问："洗衣机显示 E3 错误代码怎么办？"
3. 继续对话："帮我创建联系维修师傅的待办事项"
4. 在事务面板查看创建的待办事务
5. 问 AI："我之前创建的维修任务进度如何？"

## 架构

```
Vue 3 前端 (SSE 流式消费)
    │ REST API
FastAPI 后端
    ├── RAG 引擎 (LangChain + ChromaDB)
    ├── Agent 编排 (LangGraph + 工具调用)
    └── 数据层 (SQLite + ChromaDB)
    │ OpenAI-compatible API
DeepSeek API
```
```

- [ ] **Step 2: Create .gitignore**

File: `.gitignore`

```
.env
__pycache__/
*.pyc
data/
chroma_data/
node_modules/
dist/
.vite/
```

---

### Task 17: Demo document preparation (optional but recommended)

**Files:**
- Create: `home-tender/demo/洗衣机常见故障手册.md`
- Create: `home-tender/demo/家庭药箱清单.md`

- [ ] **Step 1: Write demo doc 1**

File: `demo/洗衣机常见故障手册.md`

```markdown
# 洗衣机常见故障手册

## E1 错误代码
进水超时。检查水龙头是否打开、进水管是否弯折、水压是否正常。

## E2 错误代码
排水超时。检查排水管是否堵塞、排水泵是否正常工作。

## E3 错误代码
门锁异常。检查洗衣机门是否关紧、门锁开关是否损坏。可能需要更换门锁组件。

## E4 错误代码
加热故障。检查加热管是否损坏，需联系专业维修人员检修。

## 常见问题

### 洗衣机不启动
1. 确认电源插头已连接
2. 检查门是否关紧
3. 检查保险丝是否熔断

### 洗衣机噪音大
1. 检查底脚是否调平
2. 检查衣物是否均匀分布
3. 检查是否有异物进入滚筒

### 洗衣机漏水
1. 检查进水管接头是否松动
2. 检查排水管是否破损
3. 检查门封圈是否老化

## 服务电话
- 小区物业维修：010-12345678
- 品牌售后热线：400-888-9999
```

- [ ] **Step 2: Write demo doc 2**

File: `demo/家庭药箱清单.md`

```markdown
# 家庭药箱常备清单

## 感冒发热类
- 布洛芬：退热止痛，成人每次1粒，每日不超过3次
- 感冒清热颗粒：中成药，每次1袋，每日2次

## 消化类
- 蒙脱石散：止泻，每次1袋，每日3次
- 健胃消食片：消化不良时嚼服

## 外伤类
- 碘伏：伤口消毒
- 创可贴：小伤口包扎
- 医用纱布 + 胶带：较大伤口包扎

## 注意事项
- 定期检查药品有效期，过期药品及时更换
- 药品放置在儿童无法触及的阴凉干燥处
- 服药前仔细阅读说明书，确认禁忌症
```

---

### Task 18: Final verification checklist

- [ ] **Step 1: Verify full flow end-to-end**

1. Start services: `docker compose up -d`
2. Upload demo doc "洗衣机常见故障手册.md"
3. Chat: "洗衣机显示E3怎么办" → verify AI cites the doc
4. Chat: "帮我创建联系维修师傅的待办事项" → verify task created
5. Tasks page: verify task appears, can change status, add note
6. Chat: "查询HT-xxx" → verify AI returns task status
7. Verify conversation history persists after page refresh

- [ ] **Step 2: Verify error handling**

1. Disconnect network, send chat message → verify SSE error event
2. Upload file > 10MB → verify 400 error
3. Upload unsupported file (.exe) → verify 400 error

- [ ] **Step 3: Final commit**

```bash
git add -A
git commit -m "feat: complete HomeTender v1.0 - AI home task assistant with RAG + Agent"
```
