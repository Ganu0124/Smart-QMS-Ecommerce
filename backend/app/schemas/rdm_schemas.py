"""RDM Pydantic v2 schemas."""

from typing import List, Optional, Any, Dict
import datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator


# ─── RDMWorkflow ────────────────────────────────────────────────────────────

class RDMWorkflowResponse(BaseModel):
    id: int
    project_id: int
    current_stage: str
    stage_a_completed_at: Optional[datetime.datetime] = None
    stage_b_completed_at: Optional[datetime.datetime] = None
    stage_c_completed_at: Optional[datetime.datetime] = None
    stage_d_completed_at: Optional[datetime.datetime] = None
    stage_e_active: bool
    lead_ba_id: Optional[int] = None
    ba_team_ids: Optional[str] = None
    acceptance_criteria_policy: Optional[str] = None
    acceptance_criteria_status: Optional[str] = "draft"
    acceptance_criteria_approved_by_id: Optional[int] = None
    acceptance_criteria_approved_at: Optional[datetime.datetime] = None
    can_advance: Optional[bool] = None
    advance_blocking_reason: Optional[str] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class LeadBAAssignRequest(BaseModel):
    lead_ba_id: int
    ba_team_ids: Optional[List[int]] = None
    acceptance_criteria_policy: Optional[str] = None


# ─── RequirementProvider ─────────────────────────────────────────────────────

class RequirementProviderCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=255)
    organization: str = Field(..., min_length=2, max_length=255)
    role: Optional[str] = Field(None, max_length=255)
    area_of_knowledge: str = Field(..., min_length=2, max_length=255)
    location: Optional[str] = Field("customer site", max_length=100)
    availability: Optional[str] = Field(None, max_length=255)
    is_mandatory: Optional[bool] = True
    contact_email: Optional[str] = None


class RequirementProviderUpdate(BaseModel):
    name: Optional[str] = None
    organization: Optional[str] = None
    role: Optional[str] = None
    area_of_knowledge: Optional[str] = None
    location: Optional[str] = None
    availability: Optional[str] = None
    is_mandatory: Optional[bool] = None
    contact_email: Optional[str] = None
    version: Optional[int] = None


class RequirementProviderResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    rdm_workflow_id: int
    name: str
    organization: str
    role: Optional[str] = None
    area_of_knowledge: str
    location: Optional[str] = "customer site"
    availability: Optional[str] = None
    is_mandatory: bool = True
    contact_email: Optional[str] = None
    created_by: Optional[int] = None
    version: int = 1
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── Customer Artifact Review Log ───────────────────────────────────────────

class CustomerArtifactReviewCreate(BaseModel):
    artifact_received: str = Field(..., min_length=2, max_length=255)
    reviewer_name: Optional[str] = None
    reviewer_role: Optional[str] = None
    findings: str = Field(..., min_length=5)
    providers_or_requirements_revealed: Optional[str] = None


class CustomerArtifactReviewResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    artifact_received: str
    reviewer_id: Optional[int] = None
    reviewer_name: Optional[str] = None
    reviewer_role: Optional[str] = None
    review_date: datetime.datetime
    findings: str
    providers_or_requirements_revealed: Optional[str] = None
    version: int = 1
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── ElicitationPlan ─────────────────────────────────────────────────────────

class ElicitationPlanCreate(BaseModel):
    provider_id: Optional[int] = None
    technique: str = Field(..., description="interview, workshop, document_analysis, prototype, observation, questionnaire")
    scheduled_date: Optional[datetime.datetime] = None
    location: Optional[str] = "remote"
    participants: Optional[str] = None
    objective: Optional[str] = None
    status: Optional[str] = "planned"
    owner_id: Optional[int] = None
    acceptance_criteria_defined: bool = False
    notes: Optional[str] = None


class ElicitationPlanUpdate(BaseModel):
    provider_id: Optional[int] = None
    technique: Optional[str] = None
    scheduled_date: Optional[datetime.datetime] = None
    location: Optional[str] = None
    participants: Optional[str] = None
    objective: Optional[str] = None
    status: Optional[str] = None
    owner_id: Optional[int] = None
    acceptance_criteria_defined: Optional[bool] = None
    notes: Optional[str] = None
    version: Optional[int] = None


class ElicitationPlanResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    provider_id: Optional[int] = None
    technique: str
    scheduled_date: Optional[datetime.datetime] = None
    location: Optional[str] = "remote"
    participants: Optional[str] = None
    objective: Optional[str] = None
    status: str = "planned"
    owner_id: Optional[int] = None
    acceptance_criteria_defined: bool
    plan_approved_by: Optional[int] = None
    plan_approved_at: Optional[datetime.datetime] = None
    notes: Optional[str] = None
    version: int
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── ElicitationSession ──────────────────────────────────────────────────────

class ElicitationSessionCreate(BaseModel):
    provider_id: Optional[int] = None
    plan_id: Optional[int] = None
    session_code: Optional[str] = None
    title: str = Field(..., min_length=3, max_length=255)
    date: Optional[datetime.datetime] = None
    participants: Optional[str] = None
    needs: Optional[str] = None
    expectations: Optional[str] = None
    constraints: Optional[str] = None
    external_interfaces: Optional[str] = None
    open_questions: Optional[str] = None
    follow_ups: Optional[str] = None
    resulting_requirements: Optional[str] = None
    notes: Optional[str] = None


class ElicitationSessionUpdate(BaseModel):
    provider_id: Optional[int] = None
    plan_id: Optional[int] = None
    title: Optional[str] = None
    date: Optional[datetime.datetime] = None
    participants: Optional[str] = None
    needs: Optional[str] = None
    expectations: Optional[str] = None
    constraints: Optional[str] = None
    external_interfaces: Optional[str] = None
    open_questions: Optional[str] = None
    follow_ups: Optional[str] = None
    resulting_requirements: Optional[str] = None
    notes: Optional[str] = None
    version: Optional[int] = None


class ElicitationSessionResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    provider_id: Optional[int] = None
    plan_id: Optional[int] = None
    session_code: str
    title: str
    date: datetime.datetime
    participants: Optional[str] = None
    needs: Optional[str] = None
    expectations: Optional[str] = None
    constraints: Optional[str] = None
    external_interfaces: Optional[str] = None
    open_questions: Optional[str] = None
    follow_ups: Optional[str] = None
    resulting_requirements: Optional[str] = None
    notes: Optional[str] = None
    conducted_by_id: Optional[int] = None
    conducted_by_name: Optional[str] = None
    version: int = 1
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── ConflictLog ─────────────────────────────────────────────────────────────

class ConflictLogCreate(BaseModel):
    req_a_code: str = Field(..., min_length=1)
    req_b_code: str = Field(..., min_length=1)
    conflict_description: str = Field(..., min_length=5)
    resolution: Optional[str] = None


class ConflictLogResolve(BaseModel):
    resolution: str = Field(..., min_length=5)


class ConflictLogResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    req_a_code: str
    req_b_code: str
    conflict_description: str
    resolution: Optional[str] = None
    decided_by_id: Optional[int] = None
    decided_by_name: Optional[str] = None
    status: str
    created_at: datetime.datetime
    resolved_at: Optional[datetime.datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ─── AssumptionRisk ───────────────────────────────────────────────────────────

class AssumptionRiskCreate(BaseModel):
    record_type: str = Field(..., description="assumption or risk")
    description: str = Field(..., min_length=5)
    impact: Optional[str] = None
    mitigation: Optional[str] = None
    owner_id: Optional[int] = None
    communicated_by_id: Optional[int] = None
    communicated_by_name: Optional[str] = None
    communicated_to_provider_id: Optional[int] = None
    communicated_to_provider_name: Optional[str] = None
    communicated_on: Optional[datetime.datetime] = None
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime.datetime] = None


class AssumptionRiskUpdate(BaseModel):
    record_type: Optional[str] = None
    description: Optional[str] = None
    impact: Optional[str] = None
    mitigation: Optional[str] = None
    owner_id: Optional[int] = None
    communicated_by_id: Optional[int] = None
    communicated_by_name: Optional[str] = None
    communicated_to_provider_id: Optional[int] = None
    communicated_to_provider_name: Optional[str] = None
    communicated_on: Optional[datetime.datetime] = None
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime.datetime] = None
    version: Optional[int] = None


class AssumptionRiskResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    record_type: str
    description: str
    impact: Optional[str] = None
    mitigation: Optional[str] = None
    owner_id: Optional[int] = None
    communicated_by_id: Optional[int] = None
    communicated_by_name: Optional[str] = None
    communicated_to_provider_id: Optional[int] = None
    communicated_to_provider_name: Optional[str] = None
    communicated_on: Optional[datetime.datetime] = None
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime.datetime] = None
    version: int = 1
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── PrototypeRecord ──────────────────────────────────────────────────────────

class PrototypeCreate(BaseModel):
    title: str = Field(..., min_length=3)
    description_or_link: Optional[str] = None
    prototype_url: Optional[str] = None
    feedback: Optional[str] = None
    status: str = "draft"  # draft, accepted, rejected
    linked_requirements: Optional[str] = None
    rejection_open_item: Optional[str] = None
    reviewed_by_customer: Optional[str] = None

    @model_validator(mode="after")
    def validate_link(self):
        if not self.description_or_link and not self.prototype_url:
            raise ValueError("Either description_or_link or prototype_url must be provided.")
        if not self.description_or_link:
            self.description_or_link = self.prototype_url
        return self


class PrototypeUpdate(BaseModel):
    title: Optional[str] = None
    description_or_link: Optional[str] = None
    feedback: Optional[str] = None
    status: Optional[str] = None
    linked_requirements: Optional[str] = None
    rejection_open_item: Optional[str] = None
    reviewed_by_customer: Optional[str] = None


class PrototypeResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    title: str
    description_or_link: str
    feedback: Optional[str] = None
    status: str
    linked_requirements: Optional[str] = None
    rejection_open_item: Optional[str] = None
    reviewed_by_customer: Optional[str] = None
    version: int = 1
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── Review Checklist ─────────────────────────────────────────────────────────

class ChecklistItemCreate(BaseModel):
    group: str = Field(..., description="Content, Consistency, Non-functional, Completeness, Sign-off")
    item_code: str
    item_text: str
    requirement_id: Optional[int] = None
    comments: Optional[str] = None


class ChecklistSignRequest(BaseModel):
    signed_by_name: Optional[str] = None
    signed_by_role: Optional[str] = None
    requirement_id: Optional[int] = None
    comments: Optional[str] = None
    notes: Optional[str] = None
    version: Optional[int] = None


class ChecklistItemResponse(BaseModel):
    id: int
    rdm_workflow_id: int
    group: str
    item_code: str
    item_text: str
    requirement_id: Optional[int] = None
    comments: Optional[str] = None
    signed_by_name: Optional[str] = None
    signed_by_role: Optional[str] = None
    signed_by_user_id: Optional[int] = None
    signed_at: Optional[datetime.datetime] = None
    version: int
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


class ChecklistGroupResponse(BaseModel):
    group: str
    total_items: int
    signed_items: int
    items: List[ChecklistItemResponse]


# ─── SRSBaseline ─────────────────────────────────────────────────────────────

class SRSBaselineCreate(BaseModel):
    version_label: str = Field(..., min_length=2)
    signed_by_customer: str = Field(..., min_length=2)
    signed_at: Optional[datetime.datetime] = None


class SRSBaselineResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    version_label: str
    signed_by_customer: str
    signed_at: datetime.datetime
    content_hash: str
    snapshot_json: str
    created_by: Optional[int] = None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── Baseline Coverage Warnings ─────────────────────────────────────────────

class CoverageWarningResponse(BaseModel):
    unconsulted_mandatory_providers: List[Dict[str, Any]]
    needs_without_requirements: List[Dict[str, Any]]
    has_warnings: bool
    warnings: List[str]


# ─── SRS Template Record ─────────────────────────────────────────────────────

class SRSTemplateCreate(BaseModel):
    project_id: Optional[int] = None
    title: str = Field(..., min_length=3, max_length=255)
    statement: str = Field(..., min_length=5, description="One clear unambiguous statement")
    description: Optional[str] = None
    req_type: str = Field("functional", description="functional, non-functional, constraint, interface")
    priority: str = Field("Must", description="Must, Should, Could")
    source_provider_id: Optional[int] = None
    source_session_id: Optional[int] = None
    source_reference: Optional[str] = None
    rationale: Optional[str] = None
    acceptance_criteria: str = Field(..., min_length=5, description="Required, objectively testable Given-When-Then criteria")
    use_case_actors: Optional[str] = None
    use_case_preconditions: Optional[str] = None
    use_case_main_flow: Optional[str] = None
    use_case_alternate_flows: Optional[str] = None
    use_case_postconditions: Optional[str] = None
    quantified_target: Optional[str] = None
    dependencies: Optional[str] = None
    status: Optional[str] = "approved"


class SRSTemplateUpdate(BaseModel):
    title: Optional[str] = None
    statement: Optional[str] = None
    description: Optional[str] = None
    req_type: Optional[str] = None
    priority: Optional[str] = None
    source_provider_id: Optional[int] = None
    source_session_id: Optional[int] = None
    source_reference: Optional[str] = None
    rationale: Optional[str] = None
    acceptance_criteria: Optional[str] = None
    use_case_actors: Optional[str] = None
    use_case_preconditions: Optional[str] = None
    use_case_main_flow: Optional[str] = None
    use_case_alternate_flows: Optional[str] = None
    use_case_postconditions: Optional[str] = None
    quantified_target: Optional[str] = None
    dependencies: Optional[str] = None
    status: Optional[str] = None
    version: Optional[int] = None


class SRSTemplateResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    requirement_code: str
    project_id: int
    title: str
    statement: Optional[str] = None
    description: str
    req_type: str = "functional"
    priority: str = "Must"
    source_provider_id: Optional[int] = None
    source_session_id: Optional[int] = None
    source_reference: Optional[str] = None
    rationale: Optional[str] = None
    acceptance_criteria: str
    use_case_actors: Optional[str] = None
    use_case_preconditions: Optional[str] = None
    use_case_main_flow: Optional[str] = None
    use_case_alternate_flows: Optional[str] = None
    use_case_postconditions: Optional[str] = None
    quantified_target: Optional[str] = None
    dependencies: Optional[str] = None
    is_baselined: bool = False
    baseline_id: Optional[int] = None
    clarity_score: Optional[int] = None
    lint_findings: Optional[str] = None
    status: str = "approved"
    version: int = 1
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── AnalysisFlag ─────────────────────────────────────────────────────────────

class AnalysisFlagCreate(BaseModel):
    requirement_id: int
    is_complete: Optional[bool] = None
    is_feasible: Optional[bool] = None
    is_realizable: Optional[bool] = None
    is_testable: Optional[bool] = None
    unmet_reason: Optional[str] = None
    tech_arch_doc_ref: Optional[str] = None
    design_doc_ref: Optional[str] = None
    test_plan_ref: Optional[str] = None


class AnalysisFlagUpdate(BaseModel):
    is_complete: Optional[bool] = None
    is_feasible: Optional[bool] = None
    is_realizable: Optional[bool] = None
    is_testable: Optional[bool] = None
    unmet_reason: Optional[str] = None
    tech_arch_doc_ref: Optional[str] = None
    design_doc_ref: Optional[str] = None
    test_plan_ref: Optional[str] = None
    version: Optional[int] = None


class AnalysisFlagResponse(BaseModel):
    id: int
    requirement_id: int
    rdm_workflow_id: int
    is_complete: Optional[bool] = None
    is_feasible: Optional[bool] = None
    is_realizable: Optional[bool] = None
    is_testable: Optional[bool] = None
    unmet_reason: Optional[str] = None
    is_passed: bool = False
    tech_arch_doc_ref: Optional[str] = None
    design_doc_ref: Optional[str] = None
    test_plan_ref: Optional[str] = None
    analysed_by_id: Optional[int] = None
    analysed_by_name: Optional[str] = None
    analysed_at: Optional[datetime.datetime] = None
    version: int = 1

    model_config = ConfigDict(from_attributes=True)


class StageCDocumentCreate(BaseModel):
    doc_type: str  # tech_arch_doc, design_doc, test_plan
    title: str = Field(..., min_length=2)
    version_label: str = Field(..., min_length=1)
    owner_name: Optional[str] = None
    owner_role: Optional[str] = None
    link_or_ref: str = Field(..., min_length=2)


class StageCDocumentResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    doc_type: str
    title: str
    version_label: str
    owner_name: str
    owner_role: str
    link_or_ref: str
    attached_by_id: Optional[int] = None
    attached_by_name: Optional[str] = None
    attached_at: datetime.datetime
    version: int = 1

    model_config = ConfigDict(from_attributes=True)


# ─── ImpactEstimation ────────────────────────────────────────────────────────

class ImpactEstimationCreate(BaseModel):
    requirement_set_id: Optional[str] = None
    change_request_id: Optional[int] = None
    method: Optional[str] = "three-point"
    assumptions: Optional[str] = None
    requirements_effort: Optional[float] = 0.0
    design_effort: Optional[float] = 0.0
    development_effort: Optional[float] = 0.0
    testing_effort: Optional[float] = 0.0
    review_effort: Optional[float] = 0.0
    management_effort: Optional[float] = 0.0
    total_effort: Optional[float] = None
    optimistic_effort: Optional[float] = None
    most_likely_effort: Optional[float] = None
    pessimistic_effort: Optional[float] = None
    expected_effort: Optional[float] = None
    contingency_percent: Optional[float] = 15.0
    contingency_days: Optional[float] = None
    schedule_weeks: Optional[float] = None
    schedule_impact_days: Optional[float] = None
    schedule_start_date: Optional[datetime.datetime] = None
    schedule_end_date: Optional[datetime.datetime] = None
    cost_impact: Optional[float] = None
    resources_allocated: Optional[str] = None
    conflict_flag: Optional[bool] = False
    conflicts_with_projects: Optional[str] = None
    mitigation: Optional[str] = None
    revised_plan_data: Optional[str] = None
    revised_plan_ref: Optional[str] = None
    effort_days: Optional[float] = None
    simulation_seed: Optional[int] = 42
    simulation_method: Optional[str] = "beta-pert"
    simulation_runs: Optional[int] = 10000
    simulation_p50_effort: Optional[float] = None
    simulation_p80_effort: Optional[float] = None
    simulation_p90_effort: Optional[float] = None
    simulation_p50_schedule: Optional[float] = None
    simulation_p80_schedule: Optional[float] = None
    simulation_p90_schedule: Optional[float] = None
    simulation_results: Optional[str] = None
    simulation: Optional[Dict[str, Any]] = None


class ImpactEstimationUpdate(BaseModel):
    method: Optional[str] = None
    assumptions: Optional[str] = None
    requirements_effort: Optional[float] = None
    design_effort: Optional[float] = None
    development_effort: Optional[float] = None
    testing_effort: Optional[float] = None
    review_effort: Optional[float] = None
    management_effort: Optional[float] = None
    total_effort: Optional[float] = None
    optimistic_effort: Optional[float] = None
    most_likely_effort: Optional[float] = None
    pessimistic_effort: Optional[float] = None
    expected_effort: Optional[float] = None
    contingency_percent: Optional[float] = None
    schedule_weeks: Optional[float] = None
    schedule_impact_days: Optional[float] = None
    cost_impact: Optional[float] = None
    resources_allocated: Optional[str] = None
    conflict_flag: Optional[bool] = None
    conflicts_with_projects: Optional[str] = None
    mitigation: Optional[str] = None
    revised_plan_data: Optional[str] = None
    revised_plan_ref: Optional[str] = None
    effort_days: Optional[float] = None
    simulation_seed: Optional[int] = 42
    simulation_method: Optional[str] = "beta-pert"
    simulation_runs: Optional[int] = 10000
    simulation_p50_effort: Optional[float] = None
    simulation_p80_effort: Optional[float] = None
    simulation_p90_effort: Optional[float] = None
    simulation_p50_schedule: Optional[float] = None
    simulation_p80_schedule: Optional[float] = None
    simulation_p90_schedule: Optional[float] = None
    simulation_results: Optional[str] = None
    simulation: Optional[Dict[str, Any]] = None
    version: Optional[int] = None


class ImpactEstimationCEOReview(BaseModel):
    ceo_decision: Optional[str] = None
    decision: Optional[str] = None
    ceo_comments: Optional[str] = None
    comments: Optional[str] = None
    revised_plan_data: Optional[Dict[str, Any]] = None


class ImpactEstimationVarianceUpdate(BaseModel):
    actual_effort: Optional[float] = None
    actual_cost: Optional[float] = None
    actual_schedule_weeks: Optional[float] = None
    variance_explanation: Optional[str] = None


class EstimationComparisonResponse(BaseModel):
    current_version: int
    previous_version: Optional[int] = None
    effort_variance_days: float
    schedule_variance_weeks: float
    cost_variance: float
    comparison_summary: str


class ImpactEstimationResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    estimation_code: Optional[str] = None
    rdm_workflow_id: int
    requirement_set_id: Optional[str] = None
    change_request_id: Optional[int] = None
    method: str = "three-point"
    assumptions: Optional[str] = None
    requirements_effort: float = 0.0
    design_effort: float = 0.0
    development_effort: float = 0.0
    testing_effort: float = 0.0
    review_effort: float = 0.0
    management_effort: float = 0.0
    total_effort: float = 0.0
    optimistic_effort: Optional[float] = None
    most_likely_effort: Optional[float] = None
    pessimistic_effort: Optional[float] = None
    expected_effort: Optional[float] = None
    contingency_percent: float = 15.0
    contingency_days: float = 0.0
    schedule_weeks: Optional[float] = None
    schedule_impact_days: Optional[float] = None
    schedule_start_date: Optional[datetime.datetime] = None
    schedule_end_date: Optional[datetime.datetime] = None
    cost_impact: Optional[float] = None
    resources_allocated: Optional[str] = None
    conflict_flag: bool = False
    conflicts_with_projects: Optional[str] = None
    mitigation: Optional[str] = None
    review_id: Optional[int] = None
    assessed_by_id: Optional[int] = None
    assessed_at: Optional[datetime.datetime] = None
    approved_by_id: Optional[int] = None
    approved_at: Optional[datetime.datetime] = None
    ceo_decision: str = "Pending"
    ceo_comments: Optional[str] = None
    actual_effort: Optional[float] = None
    actual_cost: Optional[float] = None
    actual_schedule_weeks: Optional[float] = None
    variance_percent: Optional[float] = None
    variance_explanation: Optional[str] = None
    variance_updated_at: Optional[datetime.datetime] = None
    revised_plan_data: Optional[str] = None
    revised_plan_ref: Optional[str] = None
    effort_days: Optional[float] = None
    simulation_seed: Optional[int] = 42
    simulation_method: Optional[str] = "beta-pert"
    simulation_runs: Optional[int] = 10000
    simulation_p50_effort: Optional[float] = None
    simulation_p80_effort: Optional[float] = None
    simulation_p90_effort: Optional[float] = None
    simulation_p50_schedule: Optional[float] = None
    simulation_p80_schedule: Optional[float] = None
    simulation_p90_schedule: Optional[float] = None
    simulation_results: Optional[str] = None
    simulation: Optional[Dict[str, Any]] = None
    status: str
    version: int
    parent_estimation_id: Optional[int] = None
    is_current: bool = True
    is_baselined: bool = False

    model_config = ConfigDict(from_attributes=True)


# ─── ChangeRequest ───────────────────────────────────────────────────────────

class ChangeRequestCreate(BaseModel):
    title: str = Field(..., min_length=3)
    description: str = Field(..., min_length=5)
    reason: str = Field(..., min_length=5)
    affected_req_codes: Optional[str] = None
    priority: str = "medium"
    target_release_id: Optional[int] = None
    impact_srs: bool = False
    impact_design: bool = False
    impact_code: bool = False
    impact_test_plan: bool = False
    impact_test_cases: bool = False
    impact_estimate: bool = False
    impact_schedule: bool = False


class CRTransitionRequest(BaseModel):
    new_status: str
    version: Optional[int] = None


class CCBDecisionRequest(BaseModel):
    decision: str  # approved/rejected/deferred
    rationale: str = Field(..., min_length=5)
    ccb_member_ids: List[int]
    ccb_member_roles: List[str]
    version: Optional[int] = None


class CustomerApproveRequest(BaseModel):
    customer_name: str = Field(..., min_length=2)
    version: Optional[int] = None


class ClearSuspectRequest(BaseModel):
    artifact: str  # srs/design/code/test_plan/test_cases
    revision_note: str = Field(default="Artifact reviewed, updated and verified for CR implementation", min_length=3, description="Revision note documenting artifact update")
    version: Optional[int] = None


class RDMAuditEntry(BaseModel):
    id: int
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    change_details: Optional[str] = None
    timestamp: datetime.datetime

    @property
    def created_at(self) -> datetime.datetime:
        return self.timestamp

    model_config = ConfigDict(from_attributes=True)


class ChangeRequestResponse(BaseModel):
    id: int
    cr_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    rdm_workflow_id: int
    target_release_id: Optional[int] = None
    title: str
    description: str
    reason: str
    requested_by_id: Optional[int] = None
    affected_req_codes: Optional[str] = None
    priority: str
    impact_srs: bool
    impact_design: bool
    impact_code: bool
    impact_test_plan: bool
    impact_test_cases: bool
    impact_estimate: bool
    impact_schedule: bool
    status: str
    ccb_decision: Optional[str] = None
    ccb_rationale: Optional[str] = None
    ccb_decided_by_ids: Optional[str] = None
    ccb_decided_at: Optional[datetime.datetime] = None
    customer_approved_by: Optional[str] = None
    customer_approved_at: Optional[datetime.datetime] = None
    suspect_srs: bool
    suspect_design: bool
    suspect_code: bool
    suspect_test_plan: bool
    suspect_test_cases: bool
    srs_updated_at: Optional[datetime.datetime] = None
    design_updated_at: Optional[datetime.datetime] = None
    code_updated_at: Optional[datetime.datetime] = None
    test_plan_updated_at: Optional[datetime.datetime] = None
    test_cases_updated_at: Optional[datetime.datetime] = None
    version: int
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── MilestoneReview ─────────────────────────────────────────────────────────

class MilestoneReviewCreate(BaseModel):
    milestone_name: str = Field(..., min_length=2)
    rtm_completeness_pct: Optional[float] = None
    gaps_found: Optional[str] = None  # JSON string
    entry_criteria_checked: Optional[bool] = True
    pm_signature: Optional[str] = None
    gaps_with_owners: Optional[str] = None

class MilestoneReviewComplete(BaseModel):
    pm_signature: Optional[str] = None
    review_comments: Optional[str] = None
    status: Optional[str] = "completed"


class MilestoneReviewResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    milestone_name: str
    rtm_completeness_pct: Optional[float] = None
    gaps_found: Optional[str] = None
    entry_criteria_checked: Optional[bool] = True
    pm_signature: Optional[str] = None
    gaps_with_owners: Optional[str] = None
    reviewed_by_id: Optional[int] = None
    reviewed_at: Optional[datetime.datetime] = None
    status: str
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# ─── Task Matrix ─────────────────────────────────────────────────────────────

class TaskMatrixItem(BaseModel):
    task: str
    responsibility: str
    templates_checklists: str
    verification_validation: str
    approval_authority: str


# ─── RTM & Defect Statistics ─────────────────────────────────────────────────

class RTMChainItem(BaseModel):
    req_id: int
    req_code: str
    title: str
    priority: str
    approval_status: str
    objective_id: Optional[int] = None
    objective_title: Optional[str] = None
    objective_factor: Optional[str] = None
    design_reviews: List[Dict[str, Any]] = []
    dev_tasks: List[Dict[str, Any]] = []
    test_cases: List[Dict[str, Any]] = []
    defects: List[Dict[str, Any]] = []
    has_design: bool
    has_code: bool
    has_test: bool
    has_passing_test: bool
    is_orphan_test: bool = False


class RTMGapSummary(BaseModel):
    requirements_with_no_design: int
    requirements_with_no_code: int
    requirements_with_no_test: int
    requirements_with_failing_test: int
    orphan_tests_count: int
    baselined_percentage: float
    test_coverage_percentage: float
    traceability_completeness_percentage: float


class RTMResponse(BaseModel):
    items: List[RTMChainItem]
    gaps: RTMGapSummary


class ReqDefectStatistic(BaseModel):
    requirement_id: int
    requirement_code: str
    title: str
    total_defects: int
    req_defects_count: int  # category == 'requirement_defect' or 'REQ'
    critical_defects_count: int


# ─── Deliverables summary ────────────────────────────────────────────────────

class DeliverablesResponse(BaseModel):
    srs_baseline_count: int
    srs_latest_version: Optional[str] = None
    srs_signed_by: Optional[str] = None
    srs_status: str = "Not started"
    revised_plan_status: str = "Not started"
    revised_plan_effort_days: Optional[float] = None
    rtm_status: str = "In progress"
    rtm_coverage_pct: float
    test_plan_status: str = "In progress"
    open_conflicts: int
    resolved_conflicts: int
    total_requirements: int
    requirements_fully_analysed: int
    open_change_requests: int
    approved_crs_pending_implementation: int
    ledger_head_hash: Optional[str] = None


# ─── Linter & Conflict Detector Schemas (Signature Add-on 3) ─────────────────

class LintFindingItem(BaseModel):
    rule_id: str
    rule_name: str
    severity: str
    penalty: int
    field: str
    exact_matches: List[str]
    explanation: str
    snippet: Optional[str] = None


class HighlightedTerm(BaseModel):
    term: str
    field: str
    start: Optional[int] = None
    end: Optional[int] = None
    rule_id: str
    severity: str


class RequirementLintResponse(BaseModel):
    requirement_id: Optional[int] = None
    requirement_code: Optional[str] = None
    title: Optional[str] = None
    clarity_score: int
    is_acceptable: bool
    threshold: int
    findings_count: int
    total_penalty: int
    findings: List[LintFindingItem]
    highlighted_terms: List[HighlightedTerm]


class ConflictCandidateResponse(BaseModel):
    id: int
    qms_id: Optional[str] = None
    rdm_workflow_id: int
    req_a_code: str
    req_b_code: str
    req_a_title: Optional[str] = None
    req_b_title: Optional[str] = None
    conflict_type: str
    severity: str
    description: str
    similarity_score: Optional[float] = None
    shared_subject: Optional[str] = None
    status: str
    dismissed_reason: Optional[str] = None
    confirmed_conflict_id: Optional[int] = None
    detected_at: datetime.datetime
    reviewed_at: Optional[datetime.datetime] = None
    reviewed_by_name: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class ConfirmConflictCandidateRequest(BaseModel):
    resolution_decision: Optional[str] = None
    notes: Optional[str] = None


class DismissConflictCandidateRequest(BaseModel):
    reason: Optional[str] = None
    justification: Optional[str] = None


class RequirementsHealthProviderBreakdown(BaseModel):
    provider_id: Optional[int] = None
    provider_name: str
    provider_role: Optional[str] = None
    requirements_count: int
    average_clarity: float
    below_threshold_count: int


class RequirementsHealthTypeBreakdown(BaseModel):
    req_type: str
    requirements_count: int
    average_clarity: float
    below_threshold_count: int


class RequirementsHealthTopFinding(BaseModel):
    rule_id: str
    rule_name: str
    count: int


class RequirementsHealthResponse(BaseModel):
    total_requirements: int
    average_clarity_score: float
    share_below_threshold_percent: float
    threshold: int
    below_threshold_count: int
    open_conflict_candidates_count: int
    confirmed_conflicts_count: int
    resolved_conflicts_count: int
    breakdown_by_provider: List[RequirementsHealthProviderBreakdown]
    breakdown_by_type: List[RequirementsHealthTypeBreakdown]
    top_findings: List[RequirementsHealthTopFinding]
