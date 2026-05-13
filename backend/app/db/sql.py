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
    import app.models.task  # ensure all models registered on Base.metadata
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session
