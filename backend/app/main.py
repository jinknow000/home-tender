import os
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.db.sql import engine, init_db
from app.db.chroma import init_chroma
from app.api.chat import router as chat_router
from app.api.knowledge import router as knowledge_router
from app.api.task import router as task_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await asyncio.to_thread(init_chroma)
    os.makedirs("./data", exist_ok=True)
    yield
    await engine.dispose()


app = FastAPI(title="HomeTender API", version="0.1.0", lifespan=lifespan)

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


@app.get("/api/health")
async def health():
    return {"status": "ok"}
