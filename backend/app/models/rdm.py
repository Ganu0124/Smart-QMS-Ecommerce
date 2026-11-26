"""RDM (Requirements Development & Management) SQLAlchemy models."""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean, Float
from sqlalchemy.orm import relationship
from app.database.connection import Base


def utc_now():
    return datetime.now(timezone.utc)


class RDMWorkflow(Base):
    __tablename__ = "rdm_workflows"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True, unique=True)
    current_stage = Column(String(10), default="A", nullable=False)
    stage_a_completed_at = Column(DateTime(timezone=True), nullable=True)
    stage_b_completed_at = Column(DateTime(timezone=True), nullable=True)
    stage_c_completed_at = Column(DateTime(timezone=True), nullable=True)
    stage_d_completed_at = Column(DateTime(timezone=True), nullable=True)
    stage_e_active = Column(Boolean, default=False, nullable=False)

    # Lead BA & team assignment (Stage A requirement)
    lead_ba_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    ba_team_ids = Column(Text, nullable=True)  # JSON list of user IDs
    acceptance_criteria_policy = Column(Text, nullable=True)
    acceptance_criteria_status = Column(String(50), default="draft", nullable=False)  # draft / approved
    acceptance_criteria_approved_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    acceptance_criteria_approved_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    # Relationships
    project = relationship("Project", foreign_keys=[project_id])
    lead_ba = relationship("User", foreign_keys=[lead_ba_id])
    acceptance_criteria_approver = relationship("User", foreign_keys=[acceptance_criteria_approved_by_id])
    providers = relationship("RequirementProvider", back_populates="rdm_workflow", cascade="all, delete-orphan")
    artifact_reviews = relationship("CustomerArtifactReviewLog", back_populates="rdm_workflow", cascade="all, delete-orphan")
    elicitation_plans = relationship("ElicitationPlan", back_populates="rdm_workflow", cascade="all, delete-orphan")
    elicitation_sessions = relationship("ElicitationSession", back_populates="rdm_workflow", cascade="all, delete-orphan")
    conflict_logs = relationship("ConflictLog", back_populates="rdm_workflow", cascade="all, delete-orphan")
    assumption_risks = relationship("AssumptionRisk", back_populates="rdm_workflow", cascade="all, delete-orphan")
    prototypes = relationship("PrototypeRecord", back_populates="rdm_workflow", cascade="all, delete-orphan")
    checklist_items = relationship("RDMChecklistItem", back_populates="rdm_workflow", cascade="all, delete-orphan")
    srs_baselines = relationship("SRSBaseline", back_populates="rdm_workflow", cascade="all, delete-orphan")
    analysis_flags = relationship("AnalysisFlag", back_populates="rdm_workflow", cascade="all, delete-orphan")
    stage_c_documents = relationship("StageCDocument", back_populates="rdm_workflow", cascade="all, delete-orphan")
    impact_estimations = relationship("ImpactEstimation", back_populates="rdm_workflow", cascade="all, delete-orphan")
    change_requests = relationship("ChangeRequest", back_populates="rdm_workflow", cascade="all, delete-orphan")
    milestone_reviews = relationship("MilestoneReview", back_populates="rdm_workflow", cascade="all, delete-orphan")


class RequirementProvider(Base):
    __tablename__ = "requirement_providers"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    legacy_id = Column(String(100), index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    organization = Column(String(255), nullable=False)
    role = Column(String(255), nullable=True)
    area_of_knowledge = Column(String(255), nullable=False)
    location = Column(String(100), default="customer site", nullable=False)  # customer site / remote
    availability = Column(String(255), nullable=True)
    is_mandatory = Column(Boolean, default=True, nullable=False)
    contact_email = Column(String(255), nullable=True)
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="providers")
    creator = relationship("User", foreign_keys=[created_by])
    elicitation_plans = relationship("ElicitationPlan", back_populates="provider")
    elicitation_sessions = relationship("ElicitationSession", back_populates="provider")


class CustomerArtifactReviewLog(Base):
    __tablename__ = "customer_artifact_reviews"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    artifact_received = Column(String(255), nullable=False)
    reviewer_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewer_name = Column(String(255), nullable=True)
    reviewer_role = Column(String(100), nullable=True)
    review_date = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    findings = Column(Text, nullable=False)
    providers_or_requirements_revealed = Column(Text, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="artifact_reviews")
    reviewer = relationship("User", foreign_keys=[reviewer_id])


class ElicitationPlan(Base):
    __tablename__ = "elicitation_plans"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id = Column(Integer, ForeignKey("requirement_providers.id", ondelete="SET NULL"), nullable=True)
    technique = Column(String(50), nullable=False)  # interview/workshop/document_analysis/prototype/observation/questionnaire
    scheduled_date = Column(DateTime(timezone=True), nullable=True)
    location = Column(String(100), default="remote", nullable=True)  # customer site / remote / hybrid
    participants = Column(Text, nullable=True)  # JSON or comma-separated names/roles
    objective = Column(Text, nullable=True)
    status = Column(String(50), default="planned", nullable=False)  # planned/in_progress/completed/cancelled
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    acceptance_criteria_defined = Column(Boolean, default=False, nullable=False)
    plan_approved_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    plan_approved_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="elicitation_plans")
    provider = relationship("RequirementProvider", back_populates="elicitation_plans")
    owner = relationship("User", foreign_keys=[owner_id])
    approver = relationship("User", foreign_keys=[plan_approved_by])


class ElicitationSession(Base):
    __tablename__ = "elicitation_sessions"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    provider_id = Column(Integer, ForeignKey("requirement_providers.id", ondelete="SET NULL"), nullable=True, index=True)
    plan_id = Column(Integer, ForeignKey("elicitation_plans.id", ondelete="SET NULL"), nullable=True)
    session_code = Column(String(50), nullable=False)
    title = Column(String(255), nullable=False)
    date = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    participants = Column(Text, nullable=True)  # JSON or text list of attendees
    needs = Column(Text, nullable=True)          # Structured needs (including unstated needs flagged)
    expectations = Column(Text, nullable=True)   # Structured expectations
    constraints = Column(Text, nullable=True)    # Structured operational/technical constraints
    external_interfaces = Column(Text, nullable=True)  # Structured external systems/APIs
    open_questions = Column(Text, nullable=True) # Unresolved questions
    follow_ups = Column(Text, nullable=True)     # Action items and follow-up owners
    resulting_requirements = Column(Text, nullable=True)  # JSON list of generated requirement codes
    notes = Column(Text, nullable=True)
    conducted_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    conducted_by_name = Column(String(255), nullable=True)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="elicitation_sessions")
    provider = relationship("RequirementProvider", back_populates="elicitation_sessions")
    plan = relationship("ElicitationPlan", foreign_keys=[plan_id])
    conducted_by = relationship("User", foreign_keys=[conducted_by_id])


class ConflictLog(Base):
    __tablename__ = "conflict_logs"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    req_a_code = Column(String(50), nullable=False)
    req_b_code = Column(String(50), nullable=False)
    conflict_description = Column(Text, nullable=False)
    resolution = Column(Text, nullable=True)
    decided_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decided_by_name = Column(String(255), nullable=True)
    status = Column(String(20), default="open", nullable=False)  # open/resolved
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    rdm_workflow = relationship("RDMWorkflow", back_populates="conflict_logs")
    decided_by = relationship("User", foreign_keys=[decided_by_id])


class ConflictCandidate(Base):
    __tablename__ = "conflict_candidates"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    req_a_code = Column(String(50), nullable=False)
    req_b_code = Column(String(50), nullable=False)
    conflict_type = Column(String(50), nullable=False)  # opposing_modal, numeric_discrepancy, near_duplicate, criteria_conflict
    severity = Column(String(20), default="Medium", nullable=False)
    description = Column(Text, nullable=False)
    similarity_score = Column(Float, nullable=True)
    shared_subject = Column(String(100), nullable=True)
    status = Column(String(20), default="candidate", nullable=False)  # candidate, confirmed, dismissed
    dismissed_reason = Column(Text, nullable=True)
    confirmed_conflict_id = Column(Integer, ForeignKey("conflict_logs.id", ondelete="SET NULL"), nullable=True)
    detected_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_by_name = Column(String(255), nullable=True)

    rdm_workflow = relationship("RDMWorkflow")
    confirmed_conflict = relationship("ConflictLog")
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])


class AssumptionRisk(Base):
    __tablename__ = "assumption_risks"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    record_type = Column(String(20), nullable=False)  # assumption/risk
    description = Column(Text, nullable=False)
    impact = Column(Text, nullable=True)
    mitigation = Column(Text, nullable=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    communicated_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    communicated_by_name = Column(String(255), nullable=True)
    communicated_to_provider_id = Column(Integer, ForeignKey("requirement_providers.id", ondelete="SET NULL"), nullable=True)
    communicated_to_provider_name = Column(String(255), nullable=True)
    communicated_on = Column(DateTime(timezone=True), nullable=True)
    acknowledged_by = Column(String(255), nullable=True)  # customer/provider name
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="assumption_risks")
    owner = relationship("User", foreign_keys=[owner_id])
    communicated_by = relationship("User", foreign_keys=[communicated_by_id])


class PrototypeRecord(Base):
    __tablename__ = "prototype_records"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description_or_link = Column(Text, nullable=False)
    feedback = Column(Text, nullable=True)
    status = Column(String(20), default="draft", nullable=False)  # draft/accepted/rejected
    linked_requirements = Column(Text, nullable=True)  # JSON list of req codes e.g. ["REQ-ECOM-001"]
    rejection_open_item = Column(Text, nullable=True)  # Open action or required change if rejected
    reviewed_by_customer = Column(String(255), nullable=True)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="prototypes")


class RDMChecklistItem(Base):
    __tablename__ = "rdm_checklist_items"

    id = Column(Integer, primary_key=True, index=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    group = Column(String(50), nullable=False)  # Content, Consistency, Non-functional, Completeness, Sign-off
    item_code = Column(String(50), nullable=False)
    item_text = Column(Text, nullable=False)
    requirement_id = Column(Integer, ForeignKey("requirements.id", ondelete="SET NULL"), nullable=True)
    comments = Column(Text, nullable=True)

    signed_by_name = Column(String(255), nullable=True)
    signed_by_role = Column(String(100), nullable=True)
    signed_by_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    signed_at = Column(DateTime(timezone=True), nullable=True)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="checklist_items")
    requirement = relationship("Requirement", foreign_keys=[requirement_id])
    signed_by_user = relationship("User", foreign_keys=[signed_by_user_id])


class SRSBaseline(Base):
    __tablename__ = "srs_baselines"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    version_label = Column(String(50), nullable=False)  # e.g. "v1.0"
    signed_by_customer = Column(String(255), nullable=False)  # customer name text
    signed_at = Column(DateTime(timezone=True), nullable=False)
    content_hash = Column(String(64), nullable=False)  # sha256 of snapshot
    snapshot_json = Column(Text, nullable=False)        # immutable JSON blob of requirements at sign-off
    created_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    # NEVER editable after creation — no updated_at

    rdm_workflow = relationship("RDMWorkflow", back_populates="srs_baselines")
    creator = relationship("User", foreign_keys=[created_by])


class AnalysisFlag(Base):
    __tablename__ = "analysis_flags"

    id = Column(Integer, primary_key=True, index=True)
    requirement_id = Column(Integer, ForeignKey("requirements.id", ondelete="CASCADE"), nullable=False, index=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    is_complete = Column(Boolean, nullable=True)
    is_feasible = Column(Boolean, nullable=True)
    is_realizable = Column(Boolean, nullable=True)
    is_testable = Column(Boolean, nullable=True)
    unmet_reason = Column(Text, nullable=True)  # Mandatory reason if any flag is False
    is_passed = Column(Boolean, default=False, nullable=False)
    tech_arch_doc_ref = Column(String(500), nullable=True)  # Technical Architecture Document reference
    design_doc_ref = Column(String(500), nullable=True)
    test_plan_ref = Column(String(500), nullable=True)
    analysed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    analysed_by_name = Column(String(255), nullable=True)
    analysed_at = Column(DateTime(timezone=True), nullable=True)
    version = Column(Integer, default=1, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="analysis_flags")
    requirement = relationship("Requirement", foreign_keys=[requirement_id])
    analysed_by = relationship("User", foreign_keys=[analysed_by_id])


class StageCDocument(Base):
    __tablename__ = "stage_c_documents"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    doc_type = Column(String(50), nullable=False)  # tech_arch_doc, design_doc, test_plan
    title = Column(String(255), nullable=False)
    version_label = Column(String(50), nullable=False)  # e.g. "v1.0"
    owner_name = Column(String(255), nullable=False)
    owner_role = Column(String(100), nullable=False)  # Technical Architect, Test Manager
    link_or_ref = Column(String(500), nullable=False)
    attached_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    attached_by_name = Column(String(255), nullable=True)
    attached_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    version = Column(Integer, default=1, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="stage_c_documents")
    attached_by = relationship("User", foreign_keys=[attached_by_id])


class ImpactEstimation(Base):
    __tablename__ = "impact_estimations"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    estimation_code = Column(String(50), index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    requirement_set_id = Column(String(100), nullable=True)
    change_request_id = Column(Integer, ForeignKey("change_requests.id", ondelete="SET NULL"), nullable=True)

    method = Column(String(50), default="three-point", nullable=False)  # analogy, expert judgment, three-point, work breakdown
    assumptions = Column(Text, nullable=True)

    # Effort per activity
    requirements_effort = Column(Float, default=0.0, nullable=False)
    design_effort = Column(Float, default=0.0, nullable=False)
    development_effort = Column(Float, default=0.0, nullable=False)
    testing_effort = Column(Float, default=0.0, nullable=False)
    review_effort = Column(Float, default=0.0, nullable=False)
    management_effort = Column(Float, default=0.0, nullable=False)
    total_effort = Column(Float, default=0.0, nullable=False)

    # Three-point values & calculations: E = (O + 4M + P) / 6
    optimistic_effort = Column(Float, nullable=True)
    most_likely_effort = Column(Float, nullable=True)
    pessimistic_effort = Column(Float, nullable=True)
    expected_effort = Column(Float, nullable=True)
    contingency_percent = Column(Float, default=15.0, nullable=False)
    contingency_days = Column(Float, default=0.0, nullable=False)

    # Schedule & Cost
    schedule_weeks = Column(Float, nullable=True)
    schedule_impact_days = Column(Float, nullable=True)
    schedule_start_date = Column(DateTime(timezone=True), nullable=True)
    schedule_end_date = Column(DateTime(timezone=True), nullable=True)
    cost_impact = Column(Float, nullable=True)

    # Resources & Commitments
    resources_allocated = Column(Text, nullable=True)  # JSON string of allocated roles & headcounts
    conflict_flag = Column(Boolean, default=False, nullable=False)
    conflicts_with_projects = Column(Text, nullable=True)
    mitigation = Column(Text, nullable=True)

    # Estimation Review via Review Procedure Engine
    review_id = Column(Integer, ForeignKey("reviews.id", ondelete="SET NULL"), nullable=True)

    # Assessment & CEO Decision
    assessed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)   # CDO
    assessed_at = Column(DateTime(timezone=True), nullable=True)
    approved_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)   # CEO
    approved_at = Column(DateTime(timezone=True), nullable=True)
    ceo_decision = Column(String(50), default="Pending", nullable=False)  # Pending, Approved, Approved with conditions, Rejected
    ceo_comments = Column(Text, nullable=True)

    # Project Manager Actual vs Estimate Variance
    actual_effort = Column(Float, nullable=True)
    actual_cost = Column(Float, nullable=True)
    actual_schedule_weeks = Column(Float, nullable=True)
    variance_percent = Column(Float, nullable=True)
    variance_explanation = Column(Text, nullable=True)
    variance_updated_at = Column(DateTime(timezone=True), nullable=True)

    # Revised Plan Deliverable
    revised_plan_data = Column(Text, nullable=True)  # JSON string of milestones, dates, owners
    revised_plan_ref = Column(String(500), nullable=True)

    # Monte Carlo Simulation (Signature Add-on 4)
    simulation_seed = Column(Integer, default=42, nullable=True)
    simulation_method = Column(String(50), default="beta-pert", nullable=True)
    simulation_runs = Column(Integer, default=10000, nullable=True)
    simulation_p50_effort = Column(Float, nullable=True)
    simulation_p80_effort = Column(Float, nullable=True)
    simulation_p90_effort = Column(Float, nullable=True)
    simulation_p50_schedule = Column(Float, nullable=True)
    simulation_p80_schedule = Column(Float, nullable=True)
    simulation_p90_schedule = Column(Float, nullable=True)
    simulation_results = Column(Text, nullable=True)

    @property
    def simulation(self):
        if self.simulation_results:
            try:
                import json
                return json.loads(self.simulation_results)
            except Exception:
                pass
        return None

    # Legacy & Lifecycle
    effort_days = Column(Float, nullable=True)  # alias / backward compatibility
    status = Column(String(20), default="pending", nullable=False)  # pending/submitted/approved/rejected
    version = Column(Integer, default=1, nullable=False)
    parent_estimation_id = Column(Integer, ForeignKey("impact_estimations.id", ondelete="SET NULL"), nullable=True)
    is_current = Column(Boolean, default=True, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="impact_estimations")
    assessed_by = relationship("User", foreign_keys=[assessed_by_id])
    approved_by = relationship("User", foreign_keys=[approved_by_id])
    review = relationship("Review", foreign_keys=[review_id])


class ChangeRequest(Base):
    __tablename__ = "change_requests"

    id = Column(Integer, primary_key=True, index=True)
    cr_code = Column(String(50), unique=True, index=True, nullable=False)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    legacy_id = Column(String(100), index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    target_release_id = Column(Integer, ForeignKey("releases.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    reason = Column(Text, nullable=False)
    requested_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    affected_req_codes = Column(Text, nullable=True)   # comma-separated req codes
    priority = Column(String(20), nullable=False, default="medium")  # critical/high/medium/low

    # Impact flags
    impact_srs = Column(Boolean, default=False, nullable=False)
    impact_design = Column(Boolean, default=False, nullable=False)
    impact_code = Column(Boolean, default=False, nullable=False)
    impact_test_plan = Column(Boolean, default=False, nullable=False)
    impact_test_cases = Column(Boolean, default=False, nullable=False)
    impact_estimate = Column(Boolean, default=False, nullable=False)
    impact_schedule = Column(Boolean, default=False, nullable=False)

    # Workflow status
    status = Column(String(30), default="submitted", nullable=False)
    # submitted -> impact_analysed -> ccb_review -> approved/rejected/deferred -> implemented -> verified -> closed

    # CCB decision
    ccb_decision = Column(String(20), nullable=True)   # approved/rejected/deferred
    ccb_rationale = Column(Text, nullable=True)
    ccb_decided_by_ids = Column(Text, nullable=True)   # JSON list of user IDs (quorum)
    ccb_decided_at = Column(DateTime(timezone=True), nullable=True)

    # Customer sign-off
    customer_approved_by = Column(String(255), nullable=True)  # customer name text
    customer_approved_at = Column(DateTime(timezone=True), nullable=True)

    # Suspect artifact tracking
    suspect_srs = Column(Boolean, default=False, nullable=False)
    suspect_design = Column(Boolean, default=False, nullable=False)
    suspect_code = Column(Boolean, default=False, nullable=False)
    suspect_test_plan = Column(Boolean, default=False, nullable=False)
    suspect_test_cases = Column(Boolean, default=False, nullable=False)

    # Update tracking (which suspects have been cleared)
    srs_updated_at = Column(DateTime(timezone=True), nullable=True)
    design_updated_at = Column(DateTime(timezone=True), nullable=True)
    code_updated_at = Column(DateTime(timezone=True), nullable=True)
    test_plan_updated_at = Column(DateTime(timezone=True), nullable=True)
    test_cases_updated_at = Column(DateTime(timezone=True), nullable=True)

    version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="change_requests")
    target_release = relationship("Release", foreign_keys=[target_release_id])
    requested_by = relationship("User", foreign_keys=[requested_by_id])


class MilestoneReview(Base):
    __tablename__ = "milestone_reviews"

    id = Column(Integer, primary_key=True, index=True)
    qms_id = Column(String(100), unique=True, index=True, nullable=True)
    rdm_workflow_id = Column(Integer, ForeignKey("rdm_workflows.id", ondelete="CASCADE"), nullable=False, index=True)
    milestone_name = Column(String(255), nullable=False)
    rtm_completeness_pct = Column(Float, nullable=True)
    gaps_found = Column(Text, nullable=True)   # JSON
    entry_criteria_checked = Column(Boolean, default=True, nullable=False)
    pm_signature = Column(String(255), nullable=True)
    gaps_with_owners = Column(Text, nullable=True)  # JSON
    reviewed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String(20), default="pending", nullable=False)  # pending/completed
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    rdm_workflow = relationship("RDMWorkflow", back_populates="milestone_reviews")
    reviewed_by = relationship("User", foreign_keys=[reviewed_by_id])
