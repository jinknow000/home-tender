import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException, Query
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
    session_id: str = Query(...),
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
            yield f"event: thinking\ndata: {json.dumps({'message': '正在检索知识库...'})}\n\n"

            # Stream tokens (sync generator wrapped for async)
            gen = generate_answer_stream(body.message, context_docs, history[:-1])
            for token in await asyncio.get_event_loop().run_in_executor(None, lambda: list(gen)):
                full_answer += token
                yield f"event: token\ndata: {json.dumps({'text': token})}\n\n"

            # Save assistant message
            assistant_msg = ChatMessage(
                session_id=session_id,
                role="assistant",
                content=full_answer,
                sources=json.dumps(sources_data) if sources_data else None,
            )
            db.add(assistant_msg)
            await db.commit()

            # Send sources
            if sources_data:
                yield f"event: source\ndata: {json.dumps({'sources': sources_data})}\n\n"

            # Send done
            yield f"event: done\ndata: {json.dumps({'message': 'complete'})}\n\n"

        except Exception as e:
            yield f"event: error\ndata: {json.dumps({'message': f'服务暂时不可用: {str(e)}'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
