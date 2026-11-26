from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from app.database.connection import Base


def utc_now():
    return datetime.now(timezone.utc)


class GeneratedReport(Base):
    __tablename__ = "generated_reports"

    id = Column(Integer, primary_key=True, index=True)
    report_id = Column(String(80), unique=True, nullable=False, index=True)
    report_type = Column(String(30), nullable=False, default="analysis")
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    generated_by = Column(String(100), nullable=True)
    generated_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    content_hash = Column(String(128), nullable=False)
    filters = Column(Text, nullable=True)
    media_type = Column(String(30), nullable=True)

    project = relationship("Project", foreign_keys=[project_id])
