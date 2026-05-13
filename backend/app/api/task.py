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
