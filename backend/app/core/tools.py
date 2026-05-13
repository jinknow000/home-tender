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
        ht_id = await HomeTask.generate_ht_id(session)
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
