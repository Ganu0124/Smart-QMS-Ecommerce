export interface User {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: 'admin' | 'quality_manager' | 'developer' | 'tester' | 'reviewer';
  is_active: boolean;
  must_change_password: boolean;
  created_at: string;
}

export interface Project {
  id: number;
  code: string;
  name: string;
  description?: string;
  status: string;
  target_release_date?: string;
  created_at: string;
}

export interface QualityObjective {
  id: number;
  qms_id?: string;
  project_id: number;
  title: string;
  description?: string;
  measurable_target?: string;
  metric_key?: string;
  target_value?: number;
  unit?: string;
  measurement_unit?: string;
  quality_factor: string;
  responsible_owner?: string;
  measure?: string;
  data_source?: string;
  problem_addressed?: string;
  owner_id?: number;
  deadline?: string;
  due_date?: string;
  priority?: 'critical' | 'high' | 'medium' | 'low';
  status: 'not_started' | 'in_progress' | 'achieved' | 'at_risk' | 'overdue';
  version?: number;
  requirements?: Requirement[];
}

export interface QualityFactor {
  id: string;
  mccall_factor: string;
  iso_25010_equivalent: string;
  iso_category: string;
  criteria_scores: {
    business_impact: number;
    problem_history: number;
    regulatory_need: number;
  };
  raw_score: number;
  raw_arithmetic: string;
  weight: number;
  weight_percentage: number;
  rank: number;
  normalized_arithmetic: string;
  justification: string;
  evidence: string;
  assurance_level: 'Critical' | 'Important' | 'Supporting';
  assurance_protocol: string;
}

export interface QualityFactorsResult {
  criteria_weights: {
    business_impact: number;
    problem_history: number;
    regulatory_need: number;
  };
  criteria_weights_explanation: string;
  total_raw_score: number;
  total_weight: number;
  total_weight_percentage: number;
  factors_count: number;
  factors: QualityFactor[];
}

export interface RiskAssessment {
  id: number;
  project_id: number;
  risk_item: string;
  category: string;
  probability: 'high' | 'medium' | 'low';
  impact: 'high' | 'medium' | 'low';
  risk_score: number;
  mitigation_strategy: string;
  status: string;
}

export interface QAPlan {
  id: number;
  qms_id?: string;
  project_id: number;
  version: string;
  title: string;
  scope: string;
  quality_standards: string;
  review_cadence: string;
  release_criteria_summary: string;
  status: 'draft' | 'submitted' | 'approved' | 'superseded';
  approved_by_id?: number;
  approved_by_name?: string;
  approved_at?: string;
  objectives_summary?: string;
  selected_factors?: string;
  planned_reviews_tests?: string;
  metrics_and_targets?: string;
  release_gate_criteria?: string;
  owners?: string;
  revision_notes?: string;
  previous_version_id?: number;
  created_at: string;
  updated_at?: string;
}

export interface ProjectMilestone {
  id: number;
  project_id: number;
  name: string;
  target_date?: string;
  status: string;
  criteria?: string;
}

export interface RequirementHistory {
  id: number;
  version: number;
  title: string;
  description: string;
  acceptance_criteria: string;
  changed_by: string;
  change_summary?: string;
  timestamp: string;
}

export interface Requirement {
  id: number;
  req_code: string;
  project_id: number;
  title: string;
  description: string;
  acceptance_criteria: string;
  category?: string;
  priority: 'critical' | 'high' | 'medium' | 'low';
  risk_level: 'high' | 'medium' | 'low';
  quality_factor: string;
  quality_objective_id?: number;
  version: number;
  is_mandatory: boolean;
  author_id: number;
  reviewer_id?: number;
  assigned_owner?: string;
  status: 'draft' | 'submitted' | 'approved' | 'rejected';
  review_status?: string;
  review_comments?: string;
  created_at: string;
  updated_at: string;
  versions?: RequirementHistory[];
  quality_objective?: QualityObjective;
  reviews?: Review[];
  test_cases?: TestCase[];
  defects?: Defect[];
}

export interface ReviewChecklistItem {
  id: number;
  review_id: number;
  category: string;
  item_name: string;
  description?: string;
  is_mandatory: boolean;
  result: 'pass' | 'fail' | 'not_applicable' | 'pending';
  comments?: string;
}

export interface Review {
  id: number;
  qms_id?: string;
  review_code: string;
  project_id: number;
  review_type: string;
  artifact_type?: string;
  artifact_id?: string;
  artifact_version?: string;
  title: string;
  target_ref: string;
  requirement_id?: number;
  task_id?: number;
  author_id?: number;
  author_name?: string;
  moderator_id?: number;
  moderator_name?: string;
  reviewer_id?: number;
  review_date?: string;
  planned_date?: string;
  actual_date?: string;
  decision?: string;
  status: string;
  outcome?: 'approved' | 'rejected' | 'rework_required';
  outcome_notes?: string;
  comments?: string;
  is_baselined: boolean;
  is_closed?: boolean;
  exit_criteria?: string;
  exit_criteria_met?: boolean;
  rework_owner?: string;
  rework_due_date?: string;
  created_at: string;
  checklist_items: ReviewChecklistItem[];
  requirement?: Requirement;
  task?: DevTask;
  independence_assessment?: ReviewIndependenceAssessment;
}

export interface DevTask {
  id: number;
  task_code: string;
  project_id: number;
  requirement_id?: number;
  title: string;
  description?: string;
  developer_id?: number;
  priority?: 'critical' | 'high' | 'medium' | 'low';
  due_date?: string;
  pr_url?: string;
  branch?: string;
  status: 'todo' | 'in_progress' | 'code_review' | 'completed';
  rework_status: 'none' | 'needed' | 'in_rework';
  review_id?: number;
  created_at: string;
  reviews?: Review[];
  requirement?: Requirement;
}

export interface TraceabilityItem {
  requirement_id: number;
  req_code: string;
  title: string;
  status: string;
  quality_objective?: { id: number; title: string; quality_factor: string } | null;
  design_reviews: Array<{ id: number; review_code: string; status: string; is_baselined: boolean }>;
  dev_tasks: Array<{ id: number; task_code: string; title: string; status: string }>;
  code_reviews: Array<{ id: number; review_code: string; status: string; outcome?: string }>;
  test_cases: Array<{ id: number; tc_code: string; scenario_title: string; status: string }>;
  defects: Array<{ id: number; defect_code: string; title: string; severity: string; status: string }>;
  coverage_gaps: string[];
}

export interface TraceabilityMatrixResponse {
  project_id: number;
  total_requirements: number;
  matrix: TraceabilityItem[];
  summary: {
    fully_traceable_count: number;
    gap_count: number;
    coverage_percentage: number;
  };
}

export interface TestCase {
  id: number;
  tc_code: string;
  project_id: number;
  requirement_id?: number;
  scenario_title: string;
  scenario_category: string;
  preconditions?: string;
  test_steps: string;
  expected_result: string;
  actual_result?: string;
  status: 'pass' | 'fail' | 'blocked' | 'not_run';
  is_mandatory: boolean;
  tester_id?: number;
  execution_date?: string;
  evidence_notes?: string;
  evidence_url?: string;
  created_at: string;
}

export interface DefectHistory {
  id: number;
  defect_id: number;
  changed_by: string;
  old_status: string;
  new_status: string;
  comments?: string;
  timestamp: string;
}

export interface Defect {
  id: number;
  defect_code: string;
  project_id: number;
  requirement_id?: number;
  test_case_id?: number;
  title: string;
  description: string;
  category: string;
  sub_type?: string;
  severity: 'critical' | 'high' | 'medium' | 'low';
  priority: 'critical' | 'high' | 'medium' | 'low';
  affected_module: string;
  steps_to_reproduce: string;
  expected_result: string;
  actual_result: string;
  assigned_to_id?: number;
  phase_injected?: string;
  phase_detected?: string;
  root_cause?: string;
  corrective_action?: string;
  preventive_action?: string;
  resolution_notes?: string;
  retest_result: 'passed' | 'failed' | 'pending';
  status: 'open' | 'assigned' | 'in_progress' | 'fixed' | 'retest' | 'verified' | 'closed';
  is_production_leakage: number;
  created_at: string;
  closed_at?: string;
  history?: DefectHistory[];
}

export interface DefectCAPARankItem {
  sub_type: string;
  name: string;
  category: string;
  count: number;
  weighted_points: number;
  typical_root_cause: string;
  corrective_action: string;
  preventive_action: string;
}

export interface ReleaseGateResult {
  id: number;
  check_code: string;
  check_name: string;
  is_mandatory: boolean;
  status: 'PASS' | 'FAIL';
  explanation: string;
  related_record?: string;
  required_corrective_action?: string;
}

export interface Release {
  id: number;
  release_code: string;
  project_id: number;
  version_name: string;
  target_environment: string;
  release_decision: 'BLOCKED' | 'READY_FOR_APPROVAL' | 'APPROVED';
  evaluator_id?: number;
  evaluated_at?: string;
  approved_by_id?: number;
  approved_at?: string;
  approval_notes?: string;
  approval_history?: string;
  created_at: string;
  gate_results: ReleaseGateResult[];
}

export interface CAPA {
  id: number;
  capa_code: string;
  project_id: number;
  defect_id?: number;
  non_conformance_id?: number;
  title: string;
  root_cause_analysis: string;
  rca_method?: string;
  rca_details?: string;
  immediate_correction: string;
  corrective_action: string;
  preventive_action: string;
  checklist_action?: string;
  owner_id: number;
  due_date: string;
  status: 'open' | 'in_progress' | 'pending_verification' | 'closed';
  verification_evidence?: string;
  effectiveness_review?: string;
  is_effective?: boolean;
  created_at: string;
  closed_at?: string;
  is_overdue: boolean;
}

export interface DashboardSummary {
  total_projects: number;
  total_requirements: number;
  requirements_awaiting_approval: number;
  code_review_completion_percentage: number;
  test_pass_percentage: number;
  open_defects_by_severity: {
    critical: number;
    high: number;
    medium: number;
    low: number;
  };
  failed_quality_gates: number;
  release_readiness_status: string;
  corrective_actions_awaiting_closure: number;
}

export interface QualityMetricsDetails {
  project_id?: number;
  requirements_approval_rate: number;
  code_review_completion_rate: number;
  test_pass_rate: number;
  defect_density: number;
  defect_leakage: number;
  defect_removal_efficiency?: number;
  severity_weighted_points?: number;
  mean_time_to_resolve_hours: number;
  capa_closure_rate: number;
  open_critical_high_defects: number;
  release_gate_pass_rate: number;
  severity_breakdown: Record<string, number>;
  category_breakdown: Record<string, number>;
  subtype_breakdown?: Record<string, number>;
  test_status_breakdown: Record<string, number>;
}

export interface AuditLog {
  id: number;
  user_id?: number;
  username: string;
  action: string;
  entity_type: string;
  entity_id: string;
  change_details?: string;
  timestamp: string;
}

// ─── SIGNATURE ADD-ON 4 INTERFACES ──────────────────────────────────────────

export interface MonteCarloHistogramBin {
  bin_index: number;
  bin_start: number;
  bin_end: number;
  count: number;
  percentage: number;
  label?: string;
}

export interface MonteCarloDistribution {
  p50: number;
  p80: number;
  p90: number;
  mean: number;
  min: number;
  max: number;
  std_dev: number;
  histogram: MonteCarloHistogramBin[];
}

export interface MonteCarloSimulationResult {
  seed: number;
  method: string;
  runs: number;
  effort: MonteCarloDistribution;
  schedule: MonteCarloDistribution;
}

export interface ReviewIndependenceAssessment {
  is_independent: boolean;
  independence_status: 'INDEPENDENT' | 'PARTIALLY_INDEPENDENT' | 'NON_INDEPENDENT';
  independence_score: number;
  is_single_role: boolean;
  roles_involved: string[];
  author_role?: string;
  conflicts: string[];
  warnings: string[];
  summary: string;
}

// ═══════════════════════════════════════════════════════════════════════════
// Phase 7 & Signature Add-on 7 Types
// ═══════════════════════════════════════════════════════════════════════════

export interface NonConformance {
  id: number;
  nc_code: string;
  qms_id?: string;
  legacy_id?: string;
  version: number;
  project_id: number;
  title: string;
  description: string;
  deviation_type: string;
  severity: 'Critical' | 'Major' | 'Minor';
  status: 'open' | 'under_investigation' | 'remediation_assigned' | 'verified' | 'closed';
  identified_by_id?: number;
  assigned_to_id?: number;
  verified_by_id?: number;
  root_cause?: string;
  correction?: string;
  corrective_action?: string;
  preventive_action?: string;
  created_at: string;
  updated_at: string;
  closed_at?: string;
}

export interface PhaseContainmentMetric {
  phase: string;
  injected_count: number;
  detected_count: number;
  contained_count: number;
  escaped_count: number;
  containment_percentage: number;
}

export interface PhaseContainmentResult {
  phases: string[];
  by_phase: PhaseContainmentMetric[];
  phase_metrics?: PhaseContainmentMetric[];
  escape_distance_distribution: Record<string, number>;
  total_defects: number;
  overall_containment_pct: number;
  heat_map: Array<{
    defect_code: string;
    injected: string;
    detected: string;
    distance: number;
  }>;
}

export interface InjectedVsDetectedMatrixResult {
  phases: string[];
  matrix: Record<string, Record<string, number>>;
  total_defects: number;
  contained_defects: number;
  escaped_defects: number;
  containment_rate_percentage: number;
}

export interface CostOfDelayBreakdown {
  defect_code: string;
  title: string;
  phase_injected: string;
  phase_detected: string;
  detection_multiplier: number;
  injection_multiplier: number;
  avoidable_delay_effort: number;
}

export interface CostOfDelayResult {
  multipliers: Record<string, number>;
  illustrative_assumptions_label: string;
  phase_breakdown: CostOfDelayBreakdown[];
  total_relative_effort_units: number;
  actual_relative_effort_units: number;
  optimal_relative_effort_units: number;
  avoidable_delay_effort_units: number;
  extra_effort_from_escapes: number;
  delay_multiplier_ratio: number;
  compliance_note: string;
  breakdown: CostOfDelayBreakdown[];
}

export interface PatternMinerCluster {
  cluster_key: string;
  sub_type: string;
  systemic_root_cause: string;
  phase_injected: string;
  defect_count: number;
  weighted_score: number;
  defects: string[];
  proposed_preventive_action: string;
  proposed_checklist_item: string;
  preventable_defects_count: number;
}

export interface PatternMinerResult {
  systemic_causes_ranked: PatternMinerCluster[];
  clusters: PatternMinerCluster[];
  proposed_preventive_actions: Array<{
    sub_type: string;
    root_cause: string;
    action: string;
    recommended_checklist_item: string;
  }>;
}

export interface CAPAEffectivenessComparison {
  capa_id: number;
  capa_code: string;
  sub_type?: string;
  status: string;
  has_sufficient_data: boolean;
  message?: string;
  closed_at?: string;
  days_since_closure?: number;
  pre_closure_defect_count?: number;
  post_closure_defect_count?: number;
  defect_reduction_percentage?: number;
  is_statistically_effective?: boolean;
}

export interface VerificationMatrixRow {
  stage: string;
  activity: string;
  type: 'review' | 'test';
  record_id: string;
  reference?: string;
  qms_id?: string;
  owner: string;
  checklist: string;
  status: 'done' | 'pending' | 'failed';
  exit_criterion: string;
}

export interface ReleaseVerificationMatrix {
  release_id: number;
  release_name: string;
  release_identifier: string;
  version: string;
  version_tag: string;
  total_required: number;
  completed_count: number;
  pending_count: number;
  failed_count: number;
  compliance_percentage: number;
  matrix: VerificationMatrixRow[];
  required_reviews: VerificationMatrixRow[];
  required_tests: VerificationMatrixRow[];
  summary: {
    total: number;
    done: number;
    pending: number;
    failed: number;
    compliance_pct: number;
  };
}

export interface ReviewEffectivenessResult {
  review_id: number;
  review_code: string;
  review_title: string;
  review_type: string;
  findings_caught_in_review: number;
  escaped_defects_missed: number;
  total_relevant_issues: number;
  review_effectiveness_percentage: number;
  status: 'effective' | 'needs_improvement';
}

export interface ReviewDebtItem {
  artifact_type?: string;
  artifact_code?: string;
  review_id?: number;
  review_code?: string;
  finding_id?: number;
  qms_id: string;
  title?: string;
  location?: string;
  description?: string;
  severity?: string;
  category?: string;
  owner?: string;
  author_name?: string;
  moderator_name?: string;
  status?: string;
  decision?: string;
  age_days: number;
  overdue_by_days?: number;
  ageing_bucket: '< 7 days' | '7-14 days' | '15-30 days' | '> 30 days';
  reason?: string;
  is_major?: boolean;
}

export interface TopDebtor {
  name: string;
  role: string;
  open_findings_count: number;
  unclosed_reviews_count: number;
  total_debt: number;
  oldest_age_days: number;
}

export interface ReviewDebtBoard {
  release_id: number;
  release_code: string;
  version_name: string;
  review_debt_count: number;
  unreviewed_artifacts_count: number;
  unclosed_reviews_count: number;
  overdue_findings_count: number;
  open_major_findings_count: number;
  unreviewed_artifacts: ReviewDebtItem[];
  unclosed_reviews: ReviewDebtItem[];
  overdue_findings: ReviewDebtItem[];
  top_debtors: TopDebtor[];
  ageing_summary: {
    '< 7 days': number;
    '7-14 days': number;
    '15-30 days': number;
    '> 30 days': number;
  };
  summary: string;
}

// ═══════════════════════════════════════════════════════════════════════════
// Phase 7 & Signature Add-on 7 Types
// ═══════════════════════════════════════════════════════════════════════════

export interface NonConformance {
  id: number;
  nc_code: string;
  qms_id?: string;
  legacy_id?: string;
  version: number;
  project_id: number;
  title: string;
  description: string;
  deviation_type: string;
  severity: 'Critical' | 'Major' | 'Minor';
  status: 'open' | 'under_investigation' | 'remediation_assigned' | 'verified' | 'closed';
  identified_by_id?: number;
  assigned_to_id?: number;
  verified_by_id?: number;
  root_cause?: string;
  correction?: string;
  corrective_action?: string;
  preventive_action?: string;
  created_at: string;
  updated_at: string;
  closed_at?: string;
}

export interface PhaseContainmentMetric {
  phase: string;
  injected_count: number;
  detected_count: number;
  contained_count: number;
  escaped_count: number;
  containment_percentage: number;
}

export interface PhaseContainmentResult {
  phases: string[];
  by_phase: PhaseContainmentMetric[];
  phase_metrics?: PhaseContainmentMetric[];
  escape_distance_distribution: Record<string, number>;
  total_defects: number;
  overall_containment_pct: number;
  heat_map: Array<{
    defect_code: string;
    injected: string;
    detected: string;
    distance: number;
  }>;
}

export interface InjectedVsDetectedMatrixResult {
  phases: string[];
  matrix: Record<string, Record<string, number>>;
  total_defects: number;
  contained_defects: number;
  escaped_defects: number;
  containment_rate_percentage: number;
}

export interface CostOfDelayBreakdown {
  defect_code: string;
  title: string;
  phase_injected: string;
  phase_detected: string;
  detection_multiplier: number;
  injection_multiplier: number;
  avoidable_delay_effort: number;
}

export interface CostOfDelayResult {
  multipliers: Record<string, number>;
  illustrative_assumptions_label: string;
  phase_breakdown: CostOfDelayBreakdown[];
  total_relative_effort_units: number;
  actual_relative_effort_units: number;
  optimal_relative_effort_units: number;
  avoidable_delay_effort_units: number;
  extra_effort_from_escapes: number;
  delay_multiplier_ratio: number;
  compliance_note: string;
  breakdown: CostOfDelayBreakdown[];
}

export interface PatternMinerCluster {
  cluster_key: string;
  sub_type: string;
  systemic_root_cause: string;
  phase_injected: string;
  defect_count: number;
  weighted_score: number;
  defects: string[];
  proposed_preventive_action: string;
  proposed_checklist_item: string;
  preventable_defects_count: number;
}

export interface PatternMinerResult {
  systemic_causes_ranked: PatternMinerCluster[];
  clusters: PatternMinerCluster[];
  proposed_preventive_actions: Array<{
    sub_type: string;
    root_cause: string;
    action: string;
    recommended_checklist_item: string;
  }>;
}

export interface CAPAEffectivenessComparison {
  capa_id: number;
  capa_code: string;
  sub_type?: string;
  status: string;
  has_sufficient_data: boolean;
  message?: string;
  closed_at?: string;
  days_since_closure?: number;
  pre_closure_defect_count?: number;
  post_closure_defect_count?: number;
  defect_reduction_percentage?: number;
  is_statistically_effective?: boolean;
}

export interface VerificationMatrixRow {
  stage: string;
  activity: string;
  type: 'review' | 'test';
  record_id: string;
  reference?: string;
  qms_id?: string;
  owner: string;
  checklist: string;
  status: 'done' | 'pending' | 'failed';
  exit_criterion: string;
}

export interface ReleaseVerificationMatrix {
  release_id: number;
  release_name: string;
  release_identifier: string;
  version: string;
  version_tag: string;
  total_required: number;
  completed_count: number;
  pending_count: number;
  failed_count: number;
  compliance_percentage: number;
  matrix: VerificationMatrixRow[];
  required_reviews: VerificationMatrixRow[];
  required_tests: VerificationMatrixRow[];
  summary: {
    total: number;
    done: number;
    pending: number;
    failed: number;
    compliance_pct: number;
  };
}

export interface ReviewEffectivenessResult {
  review_id: number;
  review_code: string;
  review_title: string;
  review_type: string;
  findings_caught_in_review: number;
  escaped_defects_missed: number;
  total_relevant_issues: number;
  review_effectiveness_percentage: number;
  status: 'effective' | 'needs_improvement';
}

// ═══════════════════════════════════════════════════════════════════════════
// Document Management & Export Hub Types
// ═══════════════════════════════════════════════════════════════════════════

export interface DocumentRecord {
  id: number;
  doc_code: string;
  qms_id?: string;
  legacy_id?: string;
  project_id: number;
  title: string;
  document_type: 'word_report' | 'csv_export' | 'csv_import_report' | 'uploaded_document';
  module: string;
  file_name: string;
  file_path: string;
  file_size_bytes: number;
  mime_type: string;
  version: string;
  author_id?: number;
  author_name?: string;
  status: 'available' | 'archived';
  metadata_json?: string;
  created_at: string;
  updated_at: string;
}

export interface DocumentVersion {
  id: number;
  document_id: number;
  version_number: string;
  file_path: string;
  file_size_bytes: number;
  created_by_id?: number;
  created_by_name?: string;
  change_summary?: string;
  created_at: string;
}

export interface CSVImportPreview {
  module: string;
  total_rows: number;
  valid_rows_count: number;
  invalid_rows_count: number;
  headers: string[];
  missing_headers: string[];
  preview_rows: Record<string, any>[];
  validation_errors: { row: number; field: string; error: string }[];
  duplicate_keys: string[];
  can_commit: boolean;
  session_id?: string;
}

export interface CSVImportCommitResult {
  module: string;
  imported_count: number;
  skipped_count: number;
  errors: { row: number; error: string }[];
  imported_ids: string[];
  message: string;
}


