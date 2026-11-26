from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship, synonym
from app.database.connection import Base

def utc_now():
    return datetime.now(timezone.utc)

class NonConformance(Base):
    __tablename__ = "non_conformances"

    id = Column(Integer, primary_key=True, index=True)
    nc_code = Column(String(50), unique=True, index=True, nullable=False)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    legacy_id = Column(String(100), index=True, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    deviation_type = Column(String(50), nullable=False) # review_skipped, checklist_incomplete, baseline_bypassed, gate_overridden, process_deviation
    severity = Column(String(20), default="high", nullable=False) # critical, high, medium, low
    status = Column(String(30), default="open", nullable=False) # open, in_progress, fixed, verified, closed
    
    identified_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    assigned_to_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    root_cause = Column(Text, nullable=True)
    correction = Column(Text, nullable=True)
    corrective_action = Column(Text, nullable=True)
    preventive_action = Column(Text, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    closed_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    project = relationship("Project")
    identified_by = relationship("User", foreign_keys=[identified_by_id])
    assigned_to = relationship("User", foreign_keys=[assigned_to_id])
    verified_by = relationship("User", foreign_keys=[verified_by_id])
    capas = relationship("CAPA", back_populates="non_conformance")
