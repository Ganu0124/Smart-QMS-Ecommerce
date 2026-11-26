from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship, synonym
from app.database.connection import Base

def utc_now():
    return datetime.now(timezone.utc)

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True) # e.g. AMS-ECOM-AUD-0001
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    username = Column(String(100), nullable=False, default="SYSTEM")
    role = Column(String(100), nullable=True, default="Quality Manager")
    action = Column(String(50), nullable=False, index=True) # CREATE, UPDATE, APPROVE, REJECT, BASELINE, GATE_EVALUATION, RELEASE_APPROVAL, CAPA_CLOSE
    entity_type = Column(String(50), nullable=False, index=True) # Requirement, Review, TestCase, Defect, Release, CAPA, Project
    entity_id = Column(String(100), nullable=False, index=True) # e.g. AMS-ECOM-REQ-0001
    change_details = Column(Text, nullable=True)
    legacy_id = Column(String(100), nullable=True, index=True)
    prev_hash = Column(String(64), nullable=True, default="0000000000000000000000000000000000000000000000000000000000000000")
    entry_hash = Column(String(64), nullable=True, index=True)
    timestamp = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Synonyms and aliases for requirement alignment
    actor = synonym("username")
    entity = synonym("entity_type")
    before_after_summary = synonym("change_details")
    time = synonym("timestamp")

    @property
    def created_at(self):
        return self.timestamp

    @property
    def affected_record_id(self) -> str:
        return self.entity_id

    @affected_record_id.setter
    def affected_record_id(self, val: str):
        self.entity_id = val

    def __init__(self, **kwargs):
        if "actor" in kwargs and "username" not in kwargs:
            kwargs["username"] = kwargs.pop("actor")
        if "entity" in kwargs and "entity_type" not in kwargs:
            kwargs["entity_type"] = kwargs.pop("entity")
        if "before_after_summary" in kwargs and "change_details" not in kwargs:
            kwargs["change_details"] = kwargs.pop("before_after_summary")
        if "time" in kwargs and "timestamp" not in kwargs:
            kwargs["timestamp"] = kwargs.pop("time")
        super().__init__(**kwargs)

    user = relationship("User", back_populates="audit_logs")
