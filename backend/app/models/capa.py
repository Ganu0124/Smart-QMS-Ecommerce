from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database.connection import Base

def utc_now():
    return datetime.now(timezone.utc)

class CAPA(Base):
    __tablename__ = "capas"

    id = Column(Integer, primary_key=True, index=True)
    capa_code = Column(String(50), unique=True, index=True, nullable=False) # e.g. CAPA-2026-001
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    legacy_id = Column(String(100), index=True, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    defect_id = Column(Integer, ForeignKey("defects.id", ondelete="SET NULL"), nullable=True, index=True)
    non_conformance_id = Column(Integer, ForeignKey("non_conformances.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    
    root_cause_analysis = Column(Text, nullable=False)
    rca_method = Column(String(50), default="five_whys", nullable=True) # five_whys, fishbone, is_is_not
    rca_details = Column(Text, nullable=True)
    immediate_correction = Column(Text, nullable=False)
    corrective_action = Column(Text, nullable=False)
    preventive_action = Column(Text, nullable=False)
    checklist_action = Column(Text, nullable=True)
    
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    due_date = Column(DateTime(timezone=True), nullable=False)
    status = Column(String(30), default="open", nullable=False) # open, in_progress, pending_verification, closed
    
    verification_evidence = Column(Text, nullable=True)
    effectiveness_review = Column(Text, nullable=True)
    is_effective = Column(Boolean, nullable=True)
    
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    closed_at = Column(DateTime(timezone=True), nullable=True)

    # Aliases
    @property
    def root_cause(self) -> str:
        return self.root_cause_analysis

    @root_cause.setter
    def root_cause(self, val: str):
        self.root_cause_analysis = val

    @property
    def capa_type(self) -> str:
        return "preventive" if self.preventive_action else "corrective"

    @property
    def effectiveness_criteria(self) -> str:
        return self.effectiveness_review or ""

    @property
    def correction(self) -> str:
        return self.immediate_correction

    @correction.setter
    def correction(self, val: str):
        self.immediate_correction = val

    @property
    def verification_details(self) -> str:
        return self.verification_evidence

    @verification_details.setter
    def verification_details(self, val: str):
        self.verification_evidence = val

    # Relationships
    project = relationship("Project", back_populates="capas")
    defect = relationship("Defect", back_populates="capas")
    non_conformance = relationship("NonConformance", back_populates="capas")
    owner = relationship("User", foreign_keys=[owner_id], back_populates="capas_owned")

# Backwards compatible alias
CorrectiveAndPreventiveAction = CAPA

