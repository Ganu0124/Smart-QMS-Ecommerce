from typing import List, Optional, Dict, Any
import datetime
from pydantic import BaseModel, EmailStr, Field, ConfigDict, model_validator

# ----------------- User Schemas -----------------
class UserLogin(BaseModel):
    email: Optional[str] = None
    username: Optional[str] = None
    password: str

class UserCreate(BaseModel):
    full_name: str
    email: EmailStr
    password: str
    role: str = "Developer"
    username: Optional[str] = None
    is_active: bool = True

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None

class UserResponse(BaseModel):
    id: int
    full_name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime.datetime
    updated_at: Optional[datetime.datetime] = None
    username: Optional[str] = None
    must_change_password: Optional[bool] = False

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

class PasswordChangeRequest(BaseModel):
    old_password: str
    new_password: str

# ----------------- Project Schemas -----------------
class ProjectCreate(BaseModel):
    project_code: Optional[str] = None
    code: Optional[str] = None
    name: str
    description: Optional[str] = None
    status: str = "active"
    project_owner_id: Optional[int] = None
    target_release_date: Optional[datetime.datetime] = None

class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    project_owner_id: Optional[int] = None
    target_release_date: Optional[datetime.datetime] = None

class ProjectResponse(BaseModel):
    id: int
    project_code: str
    code: Optional[str] = None
    name: str
    description: Optional[str] = None
    status: str
    project_owner_id: Optional[int] = None
    created_at: datetime.datetime
    updated_at: Optional[datetime.datetime] = None
    target_release_date: Optional[datetime.datetime] = None

    model_config = ConfigDict(from_attributes=True)

# ----------------- Quality Planning Schemas -----------------
class QualityObjectiveCreate(BaseModel):
    project_id: int
    title: str
    description: Optional[str] = None
    quality_factor: str
    target_value: Optional[float] = None
    measurement_unit: Optional[str] = "%"
    unit: Optional[str] = None
    owner_id: Optional[int] = None
    due_date: Optional[datetime.datetime] = None
    priority: Optional[str] = "high"
    status: str = "in_progress"
    # Objective attributes tied to organization problems
    measure: Optional[str] = None
    data_source: Optional[str] = None
    problem_addressed: Optional[str] = None
    responsible_owner: Optional[str] = None
    # Compatibility
    measurable_target: Optional[str] = None
    metric_key: Optional[str] = None
    deadline: Optional[datetime.datetime] = None

class QualityObjectiveUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    quality_factor: Optional[str] = None
    target_value: Optional[float] = None
    measurement_unit: Optional[str] = None
    unit: Optional[str] = None
    owner_id: Optional[int] = None
    due_date: Optional[datetime.datetime] = None
    priority: Optional[str] = None
    status: Optional[str] = None
    measure: Optional[str] = None
    data_source: Optional[str] = None
    problem_addressed: Optional[str] = None
    responsible_owner: Optional[str] = None
    # Compatibility
    measurable_target: Optional[str] = None
    metric_key: Optional[str] = None
    deadline: Optional[datetime.datetime] = None

class QualityObjectiveResponse(BaseModel):
    id: int
    project_id: int
    title: str
    description: Optional[str] = None
    quality_factor: str
    target_value: Optional[float] = None
    measurement_unit: Optional[str] = "%"
    unit: Optional[str] = None
    owner_id: Optional[int] = None
    due_date: Optional[datetime.datetime] = None
    priority: Optional[str] = "high"
    status: str
    measure: Optional[str] = None
    data_source: Optional[str] = None
    problem_addressed: Optional[str] = None
    responsible_owner: Optional[str] = None
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    version: Optional[int] = 1
    # Compatibility
    measurable_target: Optional[str] = None
    metric_key: Optional[str] = None
    deadline: Optional[datetime.datetime] = None

    model_config = ConfigDict(from_attributes=True)


class RiskAssessmentCreate(BaseModel):
    project_id: int
    risk_item: str
    category: str
    probability: str
    impact: str
    risk_score: int
    mitigation_strategy: str
    status: str = "mitigated"

class RiskAssessmentResponse(BaseModel):
    id: int
    project_id: int
    risk_item: str
    category: str
    probability: str
    impact: str
    risk_score: int
    mitigation_strategy: str
    status: str

    model_config = ConfigDict(from_attributes=True)

class QAPlanCreate(BaseModel):
    project_id: int
    version: str = "1.0"
    title: str
    scope: str
    quality_standards: str
    review_cadence: str
    release_criteria_summary: str
    status: Optional[str] = "approved"
    approved_by_id: Optional[int] = None
    approved_by_name: Optional[str] = None
    approved_at: Optional[datetime.datetime] = None
    objectives_summary: Optional[str] = None
    selected_factors: Optional[str] = None
    planned_reviews_tests: Optional[str] = None
    metrics_and_targets: Optional[str] = None
    release_gate_criteria: Optional[str] = None
    owners: Optional[str] = None
    revision_notes: Optional[str] = None
    previous_version_id: Optional[int] = None

class QAPlanUpdate(BaseModel):
    title: Optional[str] = None
    scope: Optional[str] = None
    quality_standards: Optional[str] = None
    review_cadence: Optional[str] = None
    release_criteria_summary: Optional[str] = None
    status: Optional[str] = None
    approved_by_id: Optional[int] = None
    approved_by_name: Optional[str] = None
    approved_at: Optional[datetime.datetime] = None
    objectives_summary: Optional[str] = None
    selected_factors: Optional[str] = None
    planned_reviews_tests: Optional[str] = None
    metrics_and_targets: Optional[str] = None
    release_gate_criteria: Optional[str] = None
    owners: Optional[str] = None
    revision_notes: Optional[str] = None
    create_new_version: Optional[bool] = False

class QAPlanResponse(BaseModel):
    id: int
    project_id: int
    qms_id: Optional[str] = None
    version: str
    title: str
    scope: str
    quality_standards: str
    review_cadence: str
    release_criteria_summary: str
    status: str = "approved"
    approved_by_id: Optional[int] = None
    approved_by_name: Optional[str] = None
    approved_at: Optional[datetime.datetime] = None
    objectives_summary: Optional[str] = None
    selected_factors: Optional[str] = None
    planned_reviews_tests: Optional[str] = None
    metrics_and_targets: Optional[str] = None
    release_gate_criteria: Optional[str] = None
    owners: Optional[str] = None
    revision_notes: Optional[str] = None
    previous_version_id: Optional[int] = None
    created_at: datetime.datetime
    updated_at: Optional[datetime.datetime] = None

    model_config = ConfigDict(from_attributes=True)

class MilestoneCreate(BaseModel):
    project_id: int
    name: str
    target_date: Optional[datetime.datetime] = None
    status: str = "pending"
    criteria: Optional[str] = None

class MilestoneResponse(BaseModel):
    id: int
    project_id: int
    name: str
    target_date: Optional[datetime.datetime]
    status: str
    criteria: Optional[str]

    model_config = ConfigDict(from_attributes=True)

# ----------------- Requirement Schemas -----------------
class RequirementCreate(BaseModel):
    project_id: int
    title: str
    description: str
    acceptance_criteria: str
    category: Optional[str] = "functional"
    priority: str = "high"
    risk_level: str = "medium"
    quality_factor: str = "reliability"
    quality_objective_id: Optional[int] = None
    is_mandatory: bool = True

class RequirementUpdate(BaseModel):
    version: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[str] = None
    risk_level: Optional[str] = None
    quality_factor: Optional[str] = None
    quality_objective_id: Optional[int] = None
    is_mandatory: Optional[bool] = None
    review_status: Optional[str] = None

class RequirementApproval(BaseModel):
    decision: str # "approved" or "rejected"
    comments: Optional[str] = None

class RequirementHistoryResponse(BaseModel):
    id: int
    version: int
    title: str
    description: str
    acceptance_criteria: str
    changed_by: str
    change_summary: Optional[str]
    timestamp: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class RequirementResponse(BaseModel):
    id: int
    req_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    project_id: int
    title: str
    description: str
    acceptance_criteria: str
    category: Optional[str] = "functional"
    priority: str
    risk_level: str
    quality_factor: str
    quality_objective_id: Optional[int] = None
    version: int
    is_mandatory: bool
    author_id: int
    reviewer_id: Optional[int]
    review_status: Optional[str] = "unreviewed"
    status: str
    review_comments: Optional[str]
    clarity_score: Optional[int] = None
    lint_findings: Optional[str] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    versions: List[RequirementHistoryResponse] = []

    model_config = ConfigDict(from_attributes=True)

# ----------------- Review Schemas -----------------
class ChecklistItemCreate(BaseModel):
    category: str
    item_name: str
    description: Optional[str] = None
    is_mandatory: bool = True
    result: str = "pending"
    comments: Optional[str] = None

class ChecklistItemUpdate(BaseModel):
    result: str # pass, fail, not_applicable, pending
    comments: Optional[str] = None

class ChecklistItemResponse(BaseModel):
    id: int
    review_id: int
    category: str
    item_name: str
    description: Optional[str]
    is_mandatory: bool
    result: str
    comments: Optional[str]

    model_config = ConfigDict(from_attributes=True)

# ----------------- Review Finding Schemas (Phase 4) -----------------
class ReviewFindingCreate(BaseModel):
    location: str
    description: str
    severity: str  # Major, Minor, Observation
    category: str  # omission, ambiguity, conflict, not testable, not traceable, standard violation
    owner: Optional[str] = None
    status: Optional[str] = "Open"

class ReviewFindingUpdate(BaseModel):
    location: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[str] = None
    category: Optional[str] = None
    owner: Optional[str] = None
    status: Optional[str] = None  # Open, Fixed, Verified, Closed, Rejected
    version: Optional[int] = None

class ReviewFindingVerify(BaseModel):
    status: str  # Verified, Closed, Rejected
    verification_notes: Optional[str] = None

class ReviewFindingResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    review_id: int
    finding_code: Optional[str] = None
    location: str
    description: str
    severity: str
    category: str
    owner: Optional[str] = None
    status: str
    created_by_id: Optional[int] = None
    created_by_name: Optional[str] = None
    verified_by_id: Optional[int] = None
    verified_by_name: Optional[str] = None
    verified_at: Optional[datetime.datetime] = None
    verification_notes: Optional[str] = None
    closed_at: Optional[datetime.datetime] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    version: int

    model_config = ConfigDict(from_attributes=True)

class ReviewProcedureMetricsResponse(BaseModel):
    total_reviews: int
    findings_per_artifact: Dict[str, float]
    review_effectiveness: float
    completion_percent: float
    average_days_to_close_findings: float
    open_major_findings_count: int
    total_findings_count: int
    findings_by_severity: Dict[str, int]
    findings_by_category: Dict[str, int]

class ReviewCreate(BaseModel):
    project_id: int
    review_type: str # design, code, requirement, estimation, milestone
    title: str
    target_ref: str
    requirement_id: Optional[int] = None
    task_id: Optional[int] = None
    artifact_type: Optional[str] = None
    artifact_id: Optional[str] = None
    artifact_version: Optional[str] = None
    moderator_name: Optional[str] = None
    author_name: Optional[str] = None
    author_id: Optional[int] = None
    reviewers_list: Optional[str] = None
    planned_date: Optional[datetime.datetime] = None
    entry_criteria_checked: Optional[bool] = False
    entry_criteria_notes: Optional[str] = None
    exit_criteria: Optional[str] = None
    checklist_items: Optional[List[ChecklistItemCreate]] = None

class ReviewUpdate(BaseModel):
    status: Optional[str] = None # in_progress, passed, failed, rework_required, closed
    outcome: Optional[str] = None
    outcome_notes: Optional[str] = None
    comments: Optional[str] = None
    is_baselined: Optional[bool] = None
    decision: Optional[str] = None # Accepted, Accepted with actions, Re-review required, Rejected
    entry_criteria_checked: Optional[bool] = None
    entry_criteria_notes: Optional[str] = None
    checklist_results: Optional[str] = None
    exit_criteria: Optional[str] = None
    exit_criteria_met: Optional[bool] = None
    rework_owner: Optional[str] = None
    rework_due_date: Optional[datetime.datetime] = None
    is_closed: Optional[bool] = None

class ReviewResponse(BaseModel):
    id: int
    review_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    version: Optional[int] = 1
    project_id: int
    review_type: str
    title: str
    target_ref: str
    requirement_id: Optional[int] = None
    task_id: Optional[int] = None
    reviewer_id: Optional[int] = None
    review_date: Optional[datetime.datetime] = None
    status: str
    outcome: Optional[str] = None
    outcome_notes: Optional[str] = None
    comments: Optional[str] = None
    is_baselined: bool = False
    created_at: datetime.datetime
    # Phase 4 Review Procedure fields
    artifact_type: Optional[str] = None
    artifact_id: Optional[str] = None
    artifact_version: Optional[str] = None
    moderator_name: Optional[str] = None
    author_name: Optional[str] = None
    author_id: Optional[int] = None
    reviewers_list: Optional[str] = None
    planned_date: Optional[datetime.datetime] = None
    actual_date: Optional[datetime.datetime] = None
    entry_criteria_checked: bool = False
    entry_criteria_notes: Optional[str] = None
    checklist_results: Optional[str] = None
    decision: Optional[str] = None
    exit_criteria: Optional[str] = None
    exit_criteria_met: bool = False
    rework_owner: Optional[str] = None
    rework_due_date: Optional[datetime.datetime] = None
    parent_review_id: Optional[int] = None
    is_closed: bool = False
    checklist_items: List[ChecklistItemResponse] = []
    findings: List[ReviewFindingResponse] = []
    independence_assessment: Optional[Dict[str, Any]] = None

    model_config = ConfigDict(from_attributes=True)

# ----------------- Task Schemas -----------------
class TaskCreate(BaseModel):
    project_id: int
    requirement_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    developer_id: Optional[int] = None
    priority: Optional[str] = "high"
    due_date: Optional[datetime.datetime] = None
    pr_url: Optional[str] = None
    branch: Optional[str] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    developer_id: Optional[int] = None
    priority: Optional[str] = None
    due_date: Optional[datetime.datetime] = None
    pr_url: Optional[str] = None
    branch: Optional[str] = None
    status: Optional[str] = None
    rework_status: Optional[str] = None
    review_id: Optional[int] = None

class TaskResponse(BaseModel):
    id: int
    task_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    version: Optional[int] = 1
    project_id: int
    requirement_id: Optional[int]
    title: str
    description: Optional[str]
    developer_id: Optional[int]
    priority: Optional[str] = "high"
    due_date: Optional[datetime.datetime] = None
    pr_url: Optional[str]
    branch: Optional[str]
    status: str
    rework_status: str
    review_id: Optional[int]
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

# ----------------- Traceability Schemas -----------------
class TraceabilityItem(BaseModel):
    quality_objective: Optional[dict] = None
    requirement: dict
    design_review: Optional[dict] = None
    dev_task: Optional[dict] = None
    code_review: Optional[dict] = None
    test_cases: List[dict] = []
    defects: List[dict] = []
    coverage_status: str
    gaps: List[str] = []

class TraceabilityMatrixItem(BaseModel):
    requirement_id: int
    req_code: str
    title: str
    status: str
    quality_objective: Optional[dict] = None
    design_reviews: List[dict] = []
    dev_tasks: List[dict] = []
    code_reviews: List[dict] = []
    test_cases: List[dict] = []
    defects: List[dict] = []
    coverage_gaps: List[str] = []

class TraceabilitySummary(BaseModel):
    fully_traceable_count: int
    gap_count: int
    coverage_percentage: float

class TraceabilityMatrixResponse(BaseModel):
    project_id: int
    total_requirements: int
    fully_traceable_count: int
    coverage_percentage: float
    items: List[TraceabilityItem] = []
    matrix: List[TraceabilityMatrixItem] = []
    summary: Optional[TraceabilitySummary] = None

# ----------------- Test Case Schemas -----------------
class TestCaseCreate(BaseModel):
    project_id: int
    requirement_id: Optional[int] = None
    scenario_title: str
    scenario_category: str = "e-commerce"
    test_type: Optional[str] = "functional"  # unit, integration, payment_sandbox, regression, staging_checkout_run, uat
    affected_module: Optional[str] = "payment"  # cart, order, payment, catalog, auth
    p95_latency_ms: Optional[int] = None
    success_rate_pct: Optional[int] = None
    preconditions: Optional[str] = None
    test_steps: str
    expected_result: str
    is_mandatory: bool = True

class TestCaseExecute(BaseModel):
    actual_result: str
    status: str # pass, fail, blocked
    evidence_notes: Optional[str] = None
    evidence_url: Optional[str] = None

class TestCaseResponse(BaseModel):
    id: int
    tc_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    version: Optional[int] = 1
    project_id: int
    requirement_id: Optional[int]
    scenario_title: str
    scenario_category: str
    test_type: Optional[str] = "functional"
    affected_module: Optional[str] = "payment"
    p95_latency_ms: Optional[int] = None
    success_rate_pct: Optional[int] = None
    preconditions: Optional[str]
    test_steps: str
    expected_result: str
    actual_result: Optional[str]
    status: str
    is_mandatory: bool
    tester_id: Optional[int]
    execution_date: Optional[datetime.datetime]
    evidence_notes: Optional[str]
    evidence_url: Optional[str]
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class PaymentSimulateRequest(BaseModel):
    order_id: str
    amount: float
    currency: str = "USD"
    idempotency_key: str
    status: str = "success" # success, failed, duplicate_callback
    simulation_mode: Optional[str] = "idempotency" # idempotency, timeout, retry, duplicate_submit, webhook_replay

# ----------------- Defect Schemas -----------------
class DefectCreate(BaseModel):
    project_id: int
    requirement_id: Optional[int] = None
    test_case_id: Optional[int] = None
    review_missed_id: Optional[int] = None
    review_id: Optional[int] = None
    title: str
    description: str
    category: str
    sub_type: Optional[str] = None # Required if category == "transaction"
    severity: str # critical, high, medium, low
    priority: str # critical, high, medium, low
    affected_module: str
    steps_to_reproduce: str
    expected_result: str
    actual_result: str
    assigned_to_id: Optional[int] = None
    phase_injected: Optional[str] = "Code" # Requirements, Design, Code, Test, UAT, Production
    phase_detected: Optional[str] = "Test" # Requirements, Design, Code, Test, UAT, Production
    is_production_leakage: int = 0

    @model_validator(mode="after")
    def validate_transaction_subtype(self):
        # Normalize legacy payment_transaction to transaction
        if self.category == "payment_transaction":
            self.category = "transaction"
        if self.category == "transaction":
            if not self.sub_type or not self.sub_type.strip():
                raise ValueError("Transaction defects require a valid sub-type code (e.g. TXN-DUP, TXN-FAIL, TXN-AMT, TXN-STATE, TXN-INV).")
            from app.core.defect_taxonomy import TRANSACTION_SUBTYPES
            valid_codes = set(TRANSACTION_SUBTYPES.keys())
            code_upper = self.sub_type.strip().upper()
            if code_upper not in valid_codes:
                raise ValueError(f"Invalid transaction sub-type '{self.sub_type}'. Must be one of: {', '.join(sorted(valid_codes))}")
            self.sub_type = code_upper
        return self

class DefectUpdate(BaseModel):
    version: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    sub_type: Optional[str] = None
    severity: Optional[str] = None
    priority: Optional[str] = None
    affected_module: Optional[str] = None
    steps_to_reproduce: Optional[str] = None
    expected_result: Optional[str] = None
    actual_result: Optional[str] = None
    assigned_to_id: Optional[int] = None
    phase_injected: Optional[str] = None
    phase_detected: Optional[str] = None
    root_cause: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None
    resolution_notes: Optional[str] = None

class DefectStatusUpdate(BaseModel):
    version: Optional[int] = None
    new_status: str # open, assigned, in_progress, fixed, retest, verified, closed
    comments: Optional[str] = None
    retest_result: Optional[str] = None # passed, failed, pending
    root_cause: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None
    resolution_notes: Optional[str] = None

class DefectHistoryResponse(BaseModel):
    id: int
    defect_id: int
    changed_by: str
    old_status: str
    new_status: str
    comments: Optional[str]
    timestamp: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class DefectResponse(BaseModel):
    id: int
    defect_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    version: Optional[int] = 1
    project_id: int
    requirement_id: Optional[int]
    test_case_id: Optional[int]
    review_missed_id: Optional[int] = None
    title: str
    description: str
    category: str
    sub_type: Optional[str] = None
    severity: str
    priority: str
    affected_module: str
    steps_to_reproduce: str
    expected_result: str
    actual_result: str
    assigned_to_id: Optional[int]
    phase_injected: Optional[str] = "Code"
    phase_detected: Optional[str] = "Test"
    root_cause: Optional[str]
    corrective_action: Optional[str]
    preventive_action: Optional[str]
    resolution_notes: Optional[str]
    retest_result: str
    status: str
    is_production_leakage: int
    created_at: datetime.datetime
    closed_at: Optional[datetime.datetime]
    history: List[DefectHistoryResponse] = []

    model_config = ConfigDict(from_attributes=True)

# ----------------- Release Schemas -----------------
class ReleaseCreate(BaseModel):
    project_id: int
    version_name: str
    target_environment: str = "production"

class ReleaseGateResultResponse(BaseModel):
    id: int
    check_code: str
    check_name: str
    is_mandatory: bool
    status: str # PASS, FAIL
    explanation: str
    related_record: Optional[str]
    required_corrective_action: Optional[str]

    model_config = ConfigDict(from_attributes=True)

class ReleaseResponse(BaseModel):
    id: int
    release_code: str
    project_id: int
    version_name: str
    target_environment: str
    release_decision: str # BLOCKED, READY_FOR_APPROVAL, APPROVED
    evaluator_id: Optional[int]
    evaluated_at: Optional[datetime.datetime]
    approved_by_id: Optional[int]
    approved_at: Optional[datetime.datetime]
    approval_notes: Optional[str]
    approval_history: Optional[str]
    created_at: datetime.datetime
    gate_results: List[ReleaseGateResultResponse] = []

    model_config = ConfigDict(from_attributes=True)

class ReleaseApproveRequest(BaseModel):
    notes: Optional[str] = None

# ----------------- CAPA Schemas -----------------
class CAPACreate(BaseModel):
    project_id: int
    defect_id: Optional[int] = None
    non_conformance_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    root_cause_analysis: Optional[str] = None
    root_cause: Optional[str] = None
    rca_method: Optional[str] = "five_whys"
    rca_details: Optional[Any] = None
    immediate_correction: Optional[str] = "Immediate containment applied"
    corrective_action: Optional[str] = "Corrective remediation deployed"
    preventive_action: Optional[str] = "Preventive safeguards implemented"
    checklist_action: Optional[str] = None
    owner_id: Optional[int] = 1
    due_date: Optional[datetime.datetime] = None
    source_type: Optional[str] = None
    source: Optional[str] = None

class CAPAUpdate(BaseModel):
    version: Optional[int] = None
    title: Optional[str] = None
    root_cause_analysis: Optional[str] = None
    rca_method: Optional[str] = None
    rca_details: Optional[Any] = None
    immediate_correction: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None
    checklist_action: Optional[str] = None
    owner_id: Optional[int] = None
    due_date: Optional[datetime.datetime] = None
    status: Optional[str] = None
    effectiveness_criteria: Optional[str] = None
    verification_evidence: Optional[str] = None
    effectiveness_review: Optional[str] = None
    is_effective: Optional[bool] = None
    status: Optional[str] = None # open, in_progress, pending_verification, closed
    verification_evidence: Optional[str] = None
    effectiveness_review: Optional[str] = None
    is_effective: Optional[bool] = None

class CAPAResponse(BaseModel):
    id: int
    capa_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    version: Optional[int] = 1
    project_id: int
    defect_id: Optional[int] = None
    non_conformance_id: Optional[int] = None
    title: str
    root_cause_analysis: str
    rca_method: Optional[str] = "five_whys"
    rca_details: Optional[str] = None
    immediate_correction: str
    corrective_action: str
    preventive_action: str
    checklist_action: Optional[str] = None
    owner_id: int
    due_date: datetime.datetime
    status: str
    verification_evidence: Optional[str]
    effectiveness_review: Optional[str]
    is_effective: Optional[bool]
    created_at: datetime.datetime
    closed_at: Optional[datetime.datetime]
    is_overdue: bool = False

# ----------------- Non-Conformance Schemas -----------------
class NonConformanceCreate(BaseModel):
    project_id: int
    title: str
    description: str
    deviation_type: str # review_skipped, checklist_incomplete, baseline_bypassed, gate_overridden, process_deviation
    severity: str = "high" # critical, high, medium, low
    identified_by_id: Optional[int] = None
    assigned_to_id: Optional[int] = None
    root_cause: Optional[str] = None
    correction: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None

class NonConformanceUpdate(BaseModel):
    version: Optional[int] = None
    title: Optional[str] = None
    description: Optional[str] = None
    deviation_type: Optional[str] = None
    severity: Optional[str] = None
    assigned_to_id: Optional[int] = None
    root_cause: Optional[str] = None
    correction: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None

class NonConformanceStatusUpdate(BaseModel):
    version: Optional[int] = None
    new_status: str # open, in_progress, fixed, verified, closed
    comments: Optional[str] = None
    verification_notes: Optional[str] = None
    remediation_action: Optional[str] = None
    assigned_to_id: Optional[int] = None

class NonConformanceResponse(BaseModel):
    id: int
    nc_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    version: int = 1
    project_id: int
    title: str
    description: str
    deviation_type: str
    severity: str
    status: str
    identified_by_id: Optional[int] = None
    assigned_to_id: Optional[int] = None
    verified_by_id: Optional[int] = None
    root_cause: Optional[str] = None
    correction: Optional[str] = None
    corrective_action: Optional[str] = None
    preventive_action: Optional[str] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime
    closed_at: Optional[datetime.datetime] = None

    model_config = ConfigDict(from_attributes=True)

    model_config = ConfigDict(from_attributes=True)

# ----------------- Metrics & Dashboard Schemas -----------------
class DashboardSummary(BaseModel):
    total_projects: int
    total_requirements: int
    requirements_awaiting_approval: int
    code_review_completion_percentage: float
    test_pass_percentage: float
    open_defects_by_severity: dict
    failed_quality_gates: int
    release_readiness_status: str # BLOCKED, READY_FOR_APPROVAL, APPROVED, NO_RELEASE
    corrective_actions_awaiting_closure: int

class QualityMetricsDetails(BaseModel):
    project_id: Optional[int]
    requirements_approval_rate: float
    code_review_completion_rate: float
    test_pass_rate: float
    defect_density: float # defects / requirements
    defect_leakage: float # production defects / total defects * 100
    defect_removal_efficiency: float = 100.0 # DRE = (Defects pre-UAT / Total) * 100
    severity_weighted_points: float = 0.0 # Critical=10, High=5, Medium=2, Low=1
    mean_time_to_resolve_hours: float
    capa_closure_rate: float
    open_critical_high_defects: int
    release_gate_pass_rate: float
    severity_breakdown: dict
    category_breakdown: dict
    subtype_breakdown: dict = {}
    test_status_breakdown: dict

# ----------------- Software Quality Metrics (DevP, CRe, DocRe) -----------------
class DevPCalculateRequest(BaseModel):
    project_id: int
    development_hours: float
    software_size_kloc: float

class CReCalculateRequest(BaseModel):
    project_id: int
    reused_kloc: float
    total_kloc: float

class DocReCalculateRequest(BaseModel):
    project_id: int
    reused_documents: int
    total_documents: int

class SoftwareQualityMetricResponse(BaseModel):
    id: int
    project_id: int
    metric_key: Optional[str] = None
    metric_name: str
    formula: Optional[str] = None
    raw_inputs: Optional[str] = None
    value: float
    unit: str
    interpretation: Optional[str] = None
    calculation_details: Optional[str] = None
    measurement_date: datetime.datetime
    recorded_by_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)

# ----------------- Audit Log Schemas -----------------
class AuditLogResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    user_id: Optional[int] = None
    username: str
    actor: Optional[str] = None
    role: Optional[str] = None
    action: str
    entity_type: str
    entity: Optional[str] = None
    entity_id: str
    change_details: Optional[str] = None
    before_after_summary: Optional[str] = None
    legacy_id: Optional[str] = None
    prev_hash: Optional[str] = None
    entry_hash: Optional[str] = None
    timestamp: datetime.datetime
    time: Optional[datetime.datetime] = None

    model_config = ConfigDict(from_attributes=True)
