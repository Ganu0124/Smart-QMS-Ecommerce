from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from app.database.connection import Base

def utc_now():
    return datetime.now(timezone.utc)

class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    review_code = Column(String(50), unique=True, index=True, nullable=False)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    legacy_id = Column(String(100), index=True, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    review_type = Column(String(30), nullable=False) # design, code
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    requirement_id = Column(Integer, ForeignKey("requirements.id", ondelete="SET NULL"), nullable=True, index=True)
    task_id = Column(Integer, ForeignKey("dev_tasks.id", ondelete="SET NULL", use_alter=True), nullable=True, index=True)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    outcome = Column(String(50), nullable=True) # passed, failed, rework_required
    comments = Column(Text, nullable=True)
    completion_time = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(30), default="in_progress", nullable=False) # draft, in_progress, passed, failed, rework_required
    
    # Additional review attributes
    title = Column(String(255), nullable=True)
    target_ref = Column(String(255), nullable=True)
    lint_score = Column(Integer, nullable=True)
    lint_findings = Column(Text, nullable=True)
    is_baselined = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    # Review Procedure Engine Enhancements (Phase 4)
    artifact_type = Column(String(50), nullable=True)  # requirement, design, code, estimation, milestone
    artifact_id = Column(String(100), nullable=True)
    artifact_version = Column(String(50), nullable=True)
    moderator_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    moderator_name = Column(String(255), nullable=True)
    author_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    author_name = Column(String(255), nullable=True)
    reviewers_list = Column(Text, nullable=True)  # JSON encoded list of reviewers and their roles
    planned_date = Column(DateTime(timezone=True), nullable=True)
    actual_date = Column(DateTime(timezone=True), nullable=True)
    entry_criteria_checked = Column(Boolean, default=False, nullable=False)
    entry_criteria_notes = Column(Text, nullable=True)
    checklist_results = Column(Text, nullable=True)  # JSON encoded checklist answers
    decision = Column(String(50), nullable=True)  # Accepted, Accepted with actions, Re-review required, Rejected
    exit_criteria = Column(Text, nullable=True)
    exit_criteria_met = Column(Boolean, default=False, nullable=False)
    rework_owner = Column(String(255), nullable=True)
    rework_due_date = Column(DateTime(timezone=True), nullable=True)
    parent_review_id = Column(Integer, ForeignKey("reviews.id", ondelete="SET NULL"), nullable=True)
    is_closed = Column(Boolean, default=False, nullable=False)
    independence_data = Column(Text, nullable=True)  # JSON-encoded reviewer independence indicator (Add-on 4)

    @property
    def independence_assessment(self):
        if self.independence_data:
            try:
                import json
                return json.loads(self.independence_data)
            except Exception:
                pass
        # Dynamically evaluate on the fly
        try:
            from app.core.reviewer_independence import evaluate_reviewer_independence
            reviewers = []
            if self.reviewers_list:
                import json
                parsed = json.loads(self.reviewers_list)
                if isinstance(parsed, list):
                    for item in parsed:
                        if isinstance(item, dict):
                            reviewers.append(item)
                        elif isinstance(item, str):
                            reviewers.append({"name": item, "role": item})
            if not reviewers and self.reviewer:
                reviewers.append({
                    "name": self.reviewer.full_name or self.reviewer.username,
                    "role": self.reviewer.role,
                    "id": self.reviewer.id
                })
            return evaluate_reviewer_independence(
                author_name=self.author_name or (self.author.full_name if self.author else None),
                author_role=self.author.role if self.author else "Lead BA",
                reviewers=reviewers,
                moderator_name=self.moderator_name,
            )
        except Exception:
            return None

    # Aliases
    @property
    def review_date(self):
        return self.completion_time or self.created_at

    @property
    def outcome_notes(self):
        return self.comments

    @outcome_notes.setter
    def outcome_notes(self, val):
        self.comments = val

    # Relationships
    project = relationship("Project", back_populates="reviews")
    requirement = relationship("Requirement", back_populates="reviews", foreign_keys=[requirement_id])
    task = relationship("DevTask", back_populates="reviews", foreign_keys=[task_id])
    reviewer = relationship("User", foreign_keys=[reviewer_id], back_populates="reviews_conducted")
    moderator = relationship("User", foreign_keys=[moderator_id])
    author = relationship("User", foreign_keys=[author_id])
    parent_review = relationship("Review", remote_side=[id])
    checklist_items = relationship("ReviewChecklistItem", back_populates="review", cascade="all, delete-orphan")
    findings = relationship("ReviewFinding", back_populates="review", cascade="all, delete-orphan")

class ReviewChecklistItem(Base):
    __tablename__ = "review_checklist_items"

    id = Column(Integer, primary_key=True, index=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(50), nullable=False)
    checklist_description = Column(Text, nullable=False)
    is_mandatory = Column(Boolean, default=True, nullable=False)
    review_result = Column(String(20), default="pending", nullable=False) # pass, fail, not_applicable, pending
    comments = Column(Text, nullable=True)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Aliases
    @property
    def item_name(self) -> str:
        if self.checklist_description and ": " in self.checklist_description:
            return self.checklist_description.split(": ", 1)[0]
        return self.checklist_description or ""

    @item_name.setter
    def item_name(self, value: str):
        if not self.checklist_description:
            self.checklist_description = value
        elif ": " in self.checklist_description:
            desc = self.checklist_description.split(": ", 1)[1]
            self.checklist_description = f"{value}: {desc}"
        else:
            self.checklist_description = value

    @property
    def description(self) -> str:
        if self.checklist_description and ": " in self.checklist_description:
            return self.checklist_description.split(": ", 1)[1]
        return self.checklist_description or ""

    @description.setter
    def description(self, value: str):
        if not self.checklist_description:
            self.checklist_description = value
        elif ": " in self.checklist_description:
            name = self.checklist_description.split(": ", 1)[0]
            self.checklist_description = f"{name}: {value}"
        else:
            self.checklist_description = value

    @property
    def result(self) -> str:
        return self.review_result

    @result.setter
    def result(self, value: str):
        self.review_result = value

    def __init__(self, **kwargs):
        if "description" in kwargs and "checklist_description" not in kwargs:
            kwargs["checklist_description"] = kwargs.pop("description")
        elif "item_name" in kwargs and "checklist_description" not in kwargs:
            kwargs["checklist_description"] = kwargs.pop("item_name")
        if "result" in kwargs and "review_result" not in kwargs:
            kwargs["review_result"] = kwargs.pop("result")
        super().__init__(**kwargs)

    review = relationship("Review", back_populates="checklist_items")
    reviewer = relationship("User", foreign_keys=[reviewer_id])


class ReviewFinding(Base):
    __tablename__ = "review_findings"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="CASCADE"), nullable=False, index=True)
    finding_code = Column(String(50), index=True, nullable=True)
    location = Column(String(255), nullable=False)  # line, section, field
    description = Column(Text, nullable=False)
    severity = Column(String(20), nullable=False)  # Major, Minor, Observation
    category = Column(String(50), nullable=False)  # omission, ambiguity, conflict, not testable, not traceable, standard violation
    owner = Column(String(255), nullable=True)  # rework owner
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(30), default="Open", nullable=False)  # Open, Fixed, Verified, Closed, Rejected
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_by_name = Column(String(255), nullable=True)
    verified_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_by_name = Column(String(255), nullable=True)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    verification_notes = Column(Text, nullable=True)
    closed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)
    version = Column(Integer, default=1, nullable=False)

    review = relationship("Review", back_populates="findings")
    created_by = relationship("User", foreign_keys=[created_by_id])
    verified_by = relationship("User", foreign_keys=[verified_by_id])
    owner_user = relationship("User", foreign_keys=[owner_id])


class GovernanceChecklist(Base):
    __tablename__ = "governance_checklists"

    id = Column(Integer, primary_key=True, index=True)
    checklist_type = Column(String(50), index=True, nullable=False)  # design, code, requirement, estimation, milestone
    version = Column(Integer, default=1, nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    items_json = Column(Text, nullable=False)  # JSON list: [{"id": "...", "name": "...", "description": "...", "is_mandatory": True}]
    is_active = Column(Boolean, default=True, nullable=False)
    created_from_capa_id = Column(Integer, ForeignKey("capas.id", ondelete="SET NULL"), nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    created_by = relationship("User", foreign_keys=[created_by_id])


