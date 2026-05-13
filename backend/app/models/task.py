import uuid
from datetime import datetime, timezone, date
from sqlalchemy import Column, String, Text, DateTime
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
