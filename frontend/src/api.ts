import type {
  MonteCarloSimulationResult,
  ReviewDebtBoard,
  ReviewIndependenceAssessment,
  DocumentRecord,
  DocumentVersion,
  CSVImportPreview,
  CSVImportCommitResult,
} from './types';

export function getApiBase(): string {
  if (typeof window !== 'undefined') {
    const override = localStorage.getItem('smartqms_api_url');
    if (override && override.trim().startsWith('http')) {
      const stripped = override.trim().replace(/\/+$/, '');
      return stripped.endsWith('/api') ? stripped : `${stripped}/api`;
    }
  }
  const envUrl = (import.meta.env.VITE_API_BASE_URL || '').trim();
  if (envUrl && envUrl.startsWith('http')) {
    const stripped = envUrl.replace(/\/+$/, '');
    return stripped.endsWith('/api') ? stripped : `${stripped}/api`;
  }
  return '/api';
}

export function setApiBase(url: string | null) {
  if (typeof window !== 'undefined') {
    if (url && url.trim()) {
      localStorage.setItem('smartqms_api_url', url.trim());
    } else {
      localStorage.removeItem('smartqms_api_url');
    }
  }
}

export function getAuthToken(): string | null {
  return localStorage.getItem('smartqms_token');
}

export function setAuthToken(token: string) {
  localStorage.setItem('smartqms_token', token);
}

export function removeAuthToken() {
  localStorage.removeItem('smartqms_token');
  localStorage.removeItem('smartqms_user');
}

export interface QMSPersona {
  name: string;
  role: string;
  title: string;
}

export const QMS_PERSONAS: QMSPersona[] = [
  { name: 'Diana Vance', role: 'Project Manager', title: 'Project Manager (PM)' },
  { name: 'Alice Chen', role: 'BA Team', title: 'Lead Business Analyst' },
  { name: 'Carlos Mendez', role: 'Technical Architect', title: 'Technical Architect' },
  { name: 'David Kim', role: 'Test Manager', title: 'Test Manager (QA)' },
  { name: 'Elena Rostova', role: 'CDO', title: 'Chief Delivery Officer' },
  { name: 'Franklin Moore', role: 'CEO', title: 'Chief Executive Officer' },
  { name: 'Grace Hopper', role: 'Delivery Head', title: 'Delivery Head' },
  { name: 'Harold Finch', role: 'Customer', title: 'Customer Sign-off Authority' },
  { name: 'Irene Adler', role: 'CCB member', title: 'Change Control Board Member' },
  { name: 'Liam Patel', role: 'Developer', title: 'Senior Backend Developer' },
  { name: 'Sarah Jenkins', role: 'QA Lead', title: 'Quality Assurance Director' },
];

export interface LintFindingItem {
  rule_id: string;
  rule_name: string;
  severity: string;
  penalty: number;
  field: string;
  exact_matches: string[];
  explanation: string;
  snippet?: string | null;
}

export interface HighlightedTerm {
  term: string;
  field: string;
  start: number;
  end: number;
  rule_id: string;
  severity: string;
}

export interface RequirementLintResponse {
  requirement_id?: number | null;
  requirement_code?: string | null;
  title?: string | null;
  clarity_score: number;
  threshold: number;
  is_acceptable: boolean;
  penalties_total: number;
  findings_count: number;
  findings: LintFindingItem[];
  highlighted_terms: HighlightedTerm[];
}

export interface ConflictCandidateResponse {
  id: number;
  qms_id?: string | null;
  rdm_workflow_id: number;
  req_a_code: string;
  req_b_code: string;
  req_a_title?: string | null;
  req_b_title?: string | null;
  conflict_type: string;
  severity: string;
  description: string;
  similarity_score?: number | null;
  shared_subject?: string | null;
  status: 'candidate' | 'confirmed' | 'dismissed';
  dismissed_reason?: string | null;
  confirmed_conflict_id?: number | null;
  detected_at?: string;
  reviewed_at?: string | null;
  reviewed_by_id?: number | null;
  reviewed_by_name?: string | null;
}

export interface RequirementsHealthProviderBreakdown {
  provider_id?: number | null;
  provider_name: string;
  requirement_count: number;
  average_clarity: number;
  below_threshold_count: number;
}

export interface RequirementsHealthTypeBreakdown {
  req_type: string;
  requirement_count: number;
  average_clarity: number;
  below_threshold_count: number;
}

export interface RequirementsHealthTopFinding {
  rule_id: string;
  rule_name: string;
  severity: string;
  count: number;
}

export interface RequirementsHealthResponse {
  total_requirements: number;
  average_clarity_score: number;
  share_below_threshold_percent: number;
  threshold: number;
  below_threshold_count: number;
  open_conflict_candidates_count: number;
  confirmed_conflicts_count: number;
  resolved_conflicts_count: number;
  breakdown_by_provider: RequirementsHealthProviderBreakdown[];
  breakdown_by_type: RequirementsHealthTypeBreakdown[];
  top_findings: RequirementsHealthTopFinding[];
}

export function getPersona(): QMSPersona {
  if (typeof window !== 'undefined') {
    const role = localStorage.getItem('smartqms_persona_role') || 'Project Manager';
    const found = QMS_PERSONAS.find((p) => p.role.toLowerCase() === role.toLowerCase());
    if (found) return found;
    const name = localStorage.getItem('smartqms_persona_name') || 'Diana Vance';
    return { name, role, title: role };
  }
  return QMS_PERSONAS[0];
}

export function setPersona(persona: QMSPersona | { role: string; name?: string }) {
  if (typeof window !== 'undefined') {
    const full = QMS_PERSONAS.find((p) => p.role.toLowerCase() === persona.role.toLowerCase()) || {
      name: persona.name || 'User',
      role: persona.role,
      title: persona.role,
    };
    localStorage.setItem('smartqms_persona_role', full.role);
    localStorage.setItem('smartqms_persona_name', full.name);
    window.dispatchEvent(new CustomEvent('persona:changed', { detail: full }));
  }
}

async function request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
  const token = getAuthToken();
  const headers = new Headers(options.headers || {});
  
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  // Inject demo-grade persona headers for RDM RBAC
  const persona = getPersona();
  if (persona.name && !headers.has('X-User')) {
    headers.set('X-User', persona.name);
  }
  if (persona.role && !headers.has('X-Role')) {
    headers.set('X-Role', persona.role);
  }
  
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const base = getApiBase();
  const url = `${base}${endpoint.startsWith('/') ? endpoint : `/${endpoint}`}`;

  const response = await fetch(url, {
    ...options,
    headers,
  });

  if (response.status === 401) {
    removeAuthToken();
    window.dispatchEvent(new CustomEvent('auth:unauthorized'));
  }

  const contentType = response.headers.get('content-type') || '';
  const isJson = contentType.includes('application/json');

  if (!response.ok) {
    let errorDetail = `Request failed (${response.status})`;
    if (isJson) {
      try {
        const errJson = await response.json();
        errorDetail = errJson.detail || (errJson.error && errJson.error.message) || errorDetail;
      } catch {
        errorDetail = response.statusText || errorDetail;
      }
    } else {
      const text = await response.text();
      if (text.includes('<!doctype') || text.includes('<html')) {
        errorDetail = `Backend endpoint returned HTML instead of JSON. Ensure your frontend points to the backend API URL (currently: ${base}).`;
      } else {
        errorDetail = response.statusText || errorDetail;
      }
    }
    throw new Error(errorDetail);
  }

  if (!isJson) {
    const text = await response.text();
    if (text.includes('<!doctype') || text.includes('<html')) {
      throw new Error(`Connected to static host instead of backend API (${base}). Please configure the backend API URL.`);
    }
  }

  return response.json();
}

export const api = {
  // Auth
  login: (credentials: { email?: string; username?: string; password: string }) =>
    request<{ access_token: string; token_type: string; user: any }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(credentials),
    }),
  logout: async () => {
    try {
      await request('/auth/logout', { method: 'POST' });
    } catch {
      // Ignored if offline or expired
    } finally {
      removeAuthToken();
    }
  },
  getMe: () => request<any>('/auth/me'),
  getUsers: () => request<any[]>('/users'),
  changePassword: (data: { old_password: string; new_password: string }) =>
    request<{ message: string }>('/auth/change-password', {
      method: 'POST',
      body: JSON.stringify(data),
    }),


  // Projects
  getProjects: () => request<any[]>('/projects'),
  getProject: (id: number) => request<any>(`/projects/${id}`),
  createProject: (data: any) =>
    request<any>('/projects', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Quality Planning
  getObjectives: (params?: { project_id?: number; quality_factor?: string; status?: string; priority?: string; search?: string } | number) => {
    if (typeof params === 'number') {
      return request<any[]>(`/quality-plans/objectives?project_id=${params}`);
    }
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.quality_factor) q.set('quality_factor', params.quality_factor);
    if (params?.status) q.set('status', params.status);
    if (params?.priority) q.set('priority', params.priority);
    if (params?.search) q.set('search', params.search);
    const queryStr = q.toString();
    return request<any[]>(`/quality-plans/objectives${queryStr ? `?${queryStr}` : ''}`);
  },
  createObjective: (data: any) =>
    request<any>('/quality-plans/objectives', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateObjective: (id: number, data: any) =>
    request<any>(`/quality-plans/objectives/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteObjective: (id: number) =>
    request<any>(`/quality-plans/objectives/${id}`, {
      method: 'DELETE',
    }),
  getRisks: (projectId?: number) =>
    request<any[]>(`/quality-plans/risks${projectId ? `?project_id=${projectId}` : ''}`),
  createRisk: (data: any) =>
    request<any>('/quality-plans/risks', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getQAPlans: (projectId?: number) =>
    request<any[]>(`/quality-plans${projectId ? `?project_id=${projectId}` : ''}`),
  getCurrentQAPlan: (projectId?: number) =>
    request<any>(`/quality-plans/current${projectId ? `?project_id=${projectId}` : ''}`),
  createQAPlan: (data: any) =>
    request<any>('/quality-plans', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  approveQAPlan: (id: number) =>
    request<any>(`/quality-plans/${id}/approve`, {
      method: 'POST',
    }),
  getQualityFactors: () =>
    request<any>('/quality-plans/factors'),
  recalculateQualityFactors: (data: { custom_scores?: Record<string, Record<string, number>>; criteria_weights?: Record<string, number> }) =>
    request<any>('/quality-plans/factors/recalculate', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getMilestones: (projectId?: number) =>
    request<any[]>(`/quality-plans/milestones${projectId ? `?project_id=${projectId}` : ''}`),

  // Requirements
  getRequirements: (params?: { project_id?: number; status_filter?: string; priority_filter?: string; risk_level?: string; owner_id?: number; category?: string; search?: string }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.status_filter) q.set('status_filter', params.status_filter);
    if (params?.priority_filter) q.set('priority_filter', params.priority_filter);
    if (params?.risk_level) q.set('risk_level', params.risk_level);
    if (params?.owner_id) q.set('owner_id', String(params.owner_id));
    if (params?.category) q.set('category', params.category);
    if (params?.search) q.set('search', params.search);
    return request<any[]>(`/requirements?${q.toString()}`);
  },
  getRequirement: (id: number) => request<any>(`/requirements/${id}`),
  getRequirementVersions: (id: number) => request<any[]>(`/requirements/${id}/versions`),
  createRequirement: (data: any) =>
    request<any>('/requirements', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateRequirement: (id: number, data: any) =>
    request<any>(`/requirements/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  submitRequirement: (id: number) =>
    request<any>(`/requirements/${id}/submit`, {
      method: 'POST',
    }),
  approveRequirement: (id: number, data: { decision: string; comments?: string }) =>
    request<any>(`/requirements/${id}/approval`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Reviews
  getReviews: (params?: { project_id?: number; review_type?: string; status?: string; requirement_id?: number; task_id?: number }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.review_type) q.set('review_type', params.review_type);
    if (params?.status) q.set('status', params.status);
    if (params?.requirement_id) q.set('requirement_id', String(params.requirement_id));
    if (params?.task_id) q.set('task_id', String(params.task_id));
    return request<any[]>(`/reviews?${q.toString()}`);
  },
  getReview: (id: number) => request<any>(`/reviews/${id}`),
  getReviewEffectiveness: (reviewId: number) => request<any>(`/reviews/${reviewId}/effectiveness`),
  createReview: (data: any) =>
    request<any>('/reviews', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateChecklistItem: (itemId: number, data: { result: string; comments?: string }) =>
    request<any>(`/reviews/checklist-items/${itemId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  updateReview: (id: number, data: any) =>
    request<any>(`/reviews/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  getReviewFindings: (reviewId: number) =>
    request<any[]>(`/reviews/${reviewId}/findings`),
  createReviewFinding: (reviewId: number, data: any) =>
    request<any>(`/reviews/${reviewId}/findings`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateReviewFinding: (findingId: number, data: any) =>
    request<any>(`/reviews/findings/${findingId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  verifyReviewFinding: (findingId: number, data?: { notes?: string }) =>
    request<any>(`/reviews/findings/${findingId}/verify`, {
      method: 'POST',
      body: JSON.stringify(data || {}),
    }),
  getReviewProcedureMetrics: () =>
    request<any>('/reviews/procedure-metrics'),

  // Development Tasks
  getTasks: (params?: { project_id?: number; status_filter?: string; requirement_id?: number; search?: string }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.status_filter) q.set('status_filter', params.status_filter);
    if (params?.requirement_id) q.set('requirement_id', String(params.requirement_id));
    if (params?.search) q.set('search', params.search);
    return request<any[]>(`/tasks?${q.toString()}`);
  },
  getTask: (id: number) => request<any>(`/tasks/${id}`),
  createTask: (data: any) =>
    request<any>('/tasks', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateTask: (id: number, data: any) =>
    request<any>(`/tasks/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  requestTaskReview: (id: number, reviewerId: number, notes?: string) =>
    request<any>(`/tasks/${id}/request-review?reviewer_id=${reviewerId}${notes ? `&notes=${encodeURIComponent(notes)}` : ''}`, {
      method: 'POST',
    }),

  // Traceability
  getTraceabilityMatrix: (projectId?: number, status?: string) => {
    const q = new URLSearchParams();
    if (projectId) q.set('project_id', String(projectId));
    if (status) q.set('status', status);
    return request<any>(`/traceability/matrix?${q.toString()}`);
  },

  // Tests
  getTestCases: (params?: { project_id?: number; status_filter?: string; scenario_category?: string }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.status_filter) q.set('status_filter', params.status_filter);
    if (params?.scenario_category) q.set('scenario_category', params.scenario_category);
    return request<any[]>(`/tests?${q.toString()}`);
  },
  executeTest: (id: number, data: { actual_result: string; status: string; evidence_notes?: string; evidence_url?: string }) =>
    request<any>(`/tests/${id}/execute`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  simulatePaymentGateway: (data: { order_id: string; amount: number; currency?: string; idempotency_key: string }) =>
    request<any>('/tests/simulate-payment-gateway', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Defects
  getDefects: (params?: { project_id?: number; severity?: string; status_filter?: string; category?: string; sub_type?: string }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.severity) q.set('severity', params.severity);
    if (params?.status_filter) q.set('status_filter', params.status_filter);
    if (params?.category) q.set('category', params.category);
    if (params?.sub_type) q.set('sub_type', params.sub_type);
    return request<any[]>(`/defects?${q.toString()}`);
  },
  getDefect: (id: number) => request<any>(`/defects/${id}`),
  getDefectTaxonomy: () => request<any>('/defects/taxonomy'),
  suggestDefectCategory: (text: string) => request<any>(`/defects/suggest?text=${encodeURIComponent(text)}`),
  getDefectCAPARanking: (projectId?: number) =>
    request<any[]>(`/defects/capa-ranking${projectId ? `?project_id=${projectId}` : ''}`),
  createDefect: (data: any) =>
    request<any>('/defects', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateDefectStatus: (id: number, data: any) =>
    request<any>(`/defects/${id}/status`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  updateDefect: (id: number, data: any) =>
    request<any>(`/defects/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  // Phase 7 Signature Add-on 7 Analytics
  getPhaseContainment: (projectId?: number) =>
    request<any>(`/defects/phase-containment${projectId ? `?project_id=${projectId}` : ''}`),
  getCostOfDelay: (projectId?: number) =>
    request<any>(`/defects/cost-of-delay${projectId ? `?project_id=${projectId}` : ''}`),
  getPatternMiner: (projectId?: number) =>
    request<any>(`/defects/pattern-miner${projectId ? `?project_id=${projectId}` : ''}`),
  getInjectedVsDetectedMatrix: (projectId?: number) =>
    request<any>(`/defects/matrix${projectId ? `?project_id=${projectId}` : ''}`),

  // Non-Conformance Records (NC)
  getNonConformances: (params?: { project_id?: number; status?: string; deviation_type?: string; severity?: string }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.status) q.set('status', params.status);
    if (params?.deviation_type) q.set('deviation_type', params.deviation_type);
    if (params?.severity) q.set('severity', params.severity);
    return request<any[]>(`/non-conformances?${q.toString()}`);
  },
  getNonConformance: (id: number) => request<any>(`/non-conformances/${id}`),
  createNonConformance: (data: any) =>
    request<any>('/non-conformances', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateNonConformanceStatus: (id: number, data: any) =>
    request<any>(`/non-conformances/${id}/status`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  updateNonConformance: (id: number, data: any) =>
    request<any>(`/non-conformances/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  // Smart Release Gate
  getReleases: (projectId?: number) =>
    request<any[]>(`/releases${projectId ? `?project_id=${projectId}` : ''}`),
  getRelease: (id: number) => request<any>(`/releases/${id}`),
  createRelease: (data: { project_id: number; version_name: string; target_environment: string }) =>
    request<any>('/releases', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  evaluateReleaseGate: (id: number) =>
    request<any>(`/releases/${id}/evaluate`, {
      method: 'POST',
    }),
  approveRelease: (id: number, data: { notes?: string }) =>
    request<any>(`/releases/${id}/approve`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getReleaseVerificationMatrix: (releaseId: number) =>
    request<any>(`/releases/${releaseId}/verification-matrix`),
  getReleaseVerifyPlan: (releaseId: number) =>
    request<any>(`/releases/${releaseId}/verify-plan`),

  // CAPA
  getCapas: (params?: { project_id?: number; status_filter?: string }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.status_filter) q.set('status_filter', params.status_filter);
    return request<any[]>(`/capas?${q.toString()}`);
  },
  createCapa: (data: any) =>
    request<any>('/capas', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateCapa: (id: number, data: any) =>
    request<any>(`/capas/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  getCAPAEffectivenessComparison: (capaId: number) =>
    request<any>(`/capas/${capaId}/effectiveness-comparison`),

  // Metrics
  getDashboardMetrics: (projectId?: number) =>
    request<any>(`/metrics/dashboard${projectId ? `?project_id=${projectId}` : ''}`),
  getQualityMetrics: (projectId?: number) =>
    request<any>(`/metrics/quality${projectId ? `?project_id=${projectId}` : ''}`),
  getSoftwareDevelopmentMetrics: (projectId?: number) =>
    request<any[]>(`/metrics/software-development${projectId ? `?project_id=${projectId}` : ''}`),
  calculateDevP: (data: { project_id: number; development_hours: number; software_size_kloc: number }) =>
    request<any>('/metrics/calculate/devp', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  calculateCRe: (data: { project_id: number; reused_kloc: number; total_kloc: number }) =>
    request<any>('/metrics/calculate/cre', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  calculateDocRe: (data: { project_id: number; reused_documents: number; total_documents: number }) =>
    request<any>('/metrics/calculate/docre', {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  // Users Management
  createUser: (data: any) =>
    request<any>('/users', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  updateUser: (id: number, data: any) =>
    request<any>(`/users/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  // Projects CRUD
  updateProject: (id: number, data: any) =>
    request<any>(`/projects/${id}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
  deleteProject: (id: number) =>
    request<any>(`/projects/${id}`, {
      method: 'DELETE',
    }),

  // Audit Logs
  getAuditLogs: (params?: { entity_type?: string; action?: string; role?: string; actor?: string; search?: string; limit?: number }) => {
    const q = new URLSearchParams();
    if (params?.entity_type) q.set('entity_type', params.entity_type);
    if (params?.action) q.set('action', params.action);
    if (params?.role) q.set('role', params.role);
    if (params?.actor) q.set('actor', params.actor);
    if (params?.search) q.set('search', params.search);
    if (params?.limit) q.set('limit', String(params.limit));
    return request<any[]>(`/audit/logs?${q.toString()}`);
  },

  // System Search by Canonical ID or Keyword
  searchById: (query: string) => {
    return request<any[]>(`/system/search?query=${encodeURIComponent(query)}`);
  },

  // Evidence Ledger APIs
  getLedgerHead: () =>
    request<{ head_hash: string; total_entries: number; last_entry_id: string | null; last_timestamp: string | null; genesis_hash: string }>('/ledger/head'),

  verifyLedger: () =>
    request<{ valid: boolean; entries_checked: number; first_broken_entry_id: string | null; head_hash: string; failure_reason: string | null }>('/ledger/verify'),

  getLedgerEntries: (limit: number = 50) =>
    request<any[]>(`/ledger/entries?limit=${limit}`),

  tamperDemonstration: (targetIndex?: number) => {
    const q = targetIndex !== undefined ? `?target_index=${targetIndex}` : '';
    return request<any>(`/ledger/tamper-demo${q}`, { method: 'POST' });
  },

  getReleasePassport: (releaseId: number) =>
    request<any>(`/releases/${releaseId}/passport`),

  // Next Best Action Inbox API
  getInboxActions: (role?: string) => {
    const q = role ? `?role=${encodeURIComponent(role)}` : '';
    return request<{ role: string; username: string; total_count: number; urgent_count: number; actions: any[] }>(`/inbox/actions${q}`);
  },

  // Reseed System
  reseedSystem: () =>
    request<{ message: string }>('/system/reseed', {
      method: 'POST',
    }),

  // Reports download URL generators
  getReportDownloadUrl: (format: 'pdf' | 'csv' | 'docx', type: string, projectId?: number) => {
    const token = getAuthToken();
    const persona = getPersona();
    const base = getApiBase();
    const params = new URLSearchParams();
    if (projectId) params.set('project_id', String(projectId));
    if (token) params.set('token', token);
    if (persona?.role) params.set('role', persona.role);
    if (persona?.name) params.set('user', persona.name);
    return `${base}/reports/export/${format}/${type}?${params.toString()}`;
  },

  // =========================================================================
  // Requirements Development & Management (RDM) Module
  // =========================================================================
  getRDMTaskMatrix: () =>
    request<any[]>('/rdm/task-matrix'),

  getRDMWorkflow: (projectId: number) =>
    request<any>(`/rdm/workflow/${projectId}`),

  assignRDMTeam: (projectId: number, data: { lead_ba_id?: number; lead_ba_name?: string; ba_team_members?: string[]; acceptance_criteria_policy?: string }) =>
    request<any>(`/rdm/workflow/${projectId}/assign-team`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  advanceRDMStage: (projectId: number) =>
    request<any>(`/rdm/workflow/${projectId}/advance`, {
      method: 'POST',
    }),

  getRDMProviders: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/providers`),

  createRDMProvider: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/providers`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateRDMProvider: (workflowId: number, providerId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/providers/${providerId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  getRDMElicitationPlans: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/elicitation-plans`),

  createRDMElicitationPlan: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/elicitation-plans`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateRDMElicitationPlan: (workflowId: number, planId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/elicitation-plans/${planId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  approveRDMElicitationPlan: (workflowId: number, planId: number) =>
    request<any>(`/rdm/${workflowId}/elicitation-plans/${planId}/approve`, {
      method: 'POST',
    }),

  getRDMConflicts: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/conflicts`),

  createRDMConflict: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/conflicts`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  resolveRDMConflict: (workflowId: number, conflictId: number, data: { resolution: string }) =>
    request<any>(`/rdm/${workflowId}/conflicts/${conflictId}/resolve`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  getRDMAssumptionsRisks: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/assumptions-risks`),

  createRDMAssumptionRisk: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/assumptions-risks`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateRDMAssumptionRisk: (workflowId: number, recordId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/assumptions-risks/${recordId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  getRDMPrototypes: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/prototypes`),

  createRDMPrototype: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/prototypes`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateRDMPrototype: (workflowId: number, protoId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/prototypes/${protoId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  getRDMChecklist: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/checklist`),

  signRDMChecklistItem: (workflowId: number, itemId: number, data?: { notes?: string }) =>
    request<any>(`/rdm/${workflowId}/checklist/${itemId}/sign`, {
      method: 'POST',
      body: JSON.stringify(data || {}),
    }),

  getRDMBaselines: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/srs-baselines`),

  createRDMBaseline: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/srs-baselines`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getRDMAnalysisFlags: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/analysis-flags`),

  createRDMAnalysisFlag: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/analysis-flags`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateRDMAnalysisFlag: (workflowId: number, flagId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/analysis-flags/${flagId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  getRDMStageCDocuments: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/stage-c-documents`),

  attachRDMStageCDocument: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/stage-c-documents`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getRDMEstimation: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/estimation`),

  createRDMEstimation: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/estimation`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateRDMEstimation: (workflowId: number, estId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/estimation/${estId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  approveRDMEstimation: (workflowId: number, estId: number) =>
    request<any>(`/rdm/${workflowId}/estimation/${estId}/approve`, {
      method: 'POST',
    }),

  ceoDecisionRDMEstimation: (workflowId: number, estId: number, data: { decision: string; comments?: string; revised_plan_data?: string }) =>
    request<any>(`/rdm/${workflowId}/estimation/${estId}/ceo-decision`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  reviseRDMEstimation: (workflowId: number, estId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/estimation/${estId}/revise`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getRDMEstimationComparison: (workflowId: number, estId: number) =>
    request<any>(`/rdm/${workflowId}/estimation/${estId}/comparison`),

  updateRDMEstimationVariance: (workflowId: number, estId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/estimation/${estId}/variance`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getRDMChangeRequests: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/change-requests`),

  createRDMChangeRequest: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/change-requests`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  transitionRDMCR: (workflowId: number, crId: number, data: { new_status: string }) =>
    request<any>(`/rdm/${workflowId}/change-requests/${crId}/transition`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  transitionRDMChangeRequest: (workflowId: number, crId: number, data: { new_status: string }) =>
    request<any>(`/rdm/${workflowId}/change-requests/${crId}/transition`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  rdmCCBDecision: (workflowId: number, crId: number, data: { decision: string; rationale: string; member_roles?: string[] }) =>
    request<any>(`/rdm/${workflowId}/change-requests/${crId}/ccb-decision`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  ccbDecisionRDMChangeRequest: (workflowId: number, crId: number, data: { decision: string; rationale: string; member_roles?: string[] }) =>
    request<any>(`/rdm/${workflowId}/change-requests/${crId}/ccb-decision`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  rdmCustomerApproveCR: (workflowId: number, crId: number, data: { approved_by: string; notes?: string }) =>
    request<any>(`/rdm/${workflowId}/change-requests/${crId}/customer-approve`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  customerApproveRDMChangeRequest: (workflowId: number, crId: number, data: { approved_by: string; notes?: string }) =>
    request<any>(`/rdm/${workflowId}/change-requests/${crId}/customer-approve`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  rdmClearSuspect: (workflowId: number, crId: number, data: { artifact: string }) =>
    request<any>(`/rdm/${workflowId}/change-requests/${crId}/clear-suspect`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  clearRDMSuspectArtifact: (workflowId: number, crId: number, data: { artifact: string }) =>
    request<any>(`/rdm/${workflowId}/change-requests/${crId}/clear-suspect`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  getRDMMilestoneReviews: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/milestone-reviews`),

  createRDMMilestoneReview: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/milestone-reviews`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  completeRDMMilestoneReview: (workflowId: number, mrId: number, data: { summary_notes?: string }) =>
    request<any>(`/rdm/${workflowId}/milestone-reviews/${mrId}/complete`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  getRDMRTM: (workflowId: number) =>
    request<any>(`/rdm/${workflowId}/rtm`),

  getRDMReqDefects: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/req-defects`),

  getRDMDeliverables: (workflowId: number) =>
    request<any>(`/rdm/${workflowId}/deliverables`),

  getRDMAudit: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/audit`),

  // Phase 3 RDM Additions
  getRDMElicitationGuidelines: () =>
    request<any>('/rdm/guidelines'),

  approveRDMAcceptanceCriteria: (workflowId: number, data?: { policy_text?: string }) =>
    request<any>(`/rdm/${workflowId}/acceptance-criteria/approve`, {
      method: 'POST',
      body: JSON.stringify(data || {}),
    }),

  getRDMArtifactReviews: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/artifact-reviews`),

  createRDMArtifactReview: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/artifact-reviews`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getRDMElicitationSessions: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/elicitation-sessions`),

  createRDMElicitationSession: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/elicitation-sessions`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateRDMElicitationSession: (workflowId: number, sessionId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/elicitation-sessions/${sessionId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  communicateRDMAssumptionRisk: (workflowId: number, recordId: number, data?: { provider_id?: number }) =>
    request<any>(`/rdm/${workflowId}/assumptions-risks/${recordId}/communicate`, {
      method: 'POST',
      body: JSON.stringify(data || {}),
    }),

  acknowledgeRDMAssumptionRisk: (workflowId: number, recordId: number) =>
    request<any>(`/rdm/${workflowId}/assumptions-risks/${recordId}/acknowledge`, {
      method: 'POST',
    }),

  getRDMCoverageWarnings: (workflowId: number) =>
    request<any>(`/rdm/${workflowId}/baseline-coverage-warnings`),

  getRDMDependencyMap: (workflowId: number) =>
    request<any>(`/rdm/${workflowId}/dependency-map`),

  getRDMRequirements: (workflowId: number) =>
    request<any[]>(`/rdm/${workflowId}/requirements`),

  createRDMRequirement: (workflowId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/requirements`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  updateRDMRequirement: (workflowId: number, reqId: number, data: any) =>
    request<any>(`/rdm/${workflowId}/requirements/${reqId}`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),

  resetRDMDemo: (workflowIdOrProjectId: number) =>
    request<any>(`/rdm/reset-demo/${workflowIdOrProjectId}`, {
      method: 'POST',
    }),

  getRDMExportUrl: (workflowId: number, type: 'srs' | 'rtm' | 'srs_html' | 'xlsx' | 'rtm_xlsx' | 'srs_xlsx' | 'cr_xlsx' | 'dossier_pdf' | 'dossier_html') => {
    const token = getAuthToken();
    const base = getApiBase();
    let subPath: string;
    switch (type) {
      case 'srs_html':
        subPath = 'export/srs/html';
        break;
      case 'xlsx':
        subPath = 'export/xlsx';
        break;
      case 'rtm_xlsx':
        subPath = 'export/rtm/xlsx';
        break;
      case 'srs_xlsx':
        subPath = 'export/srs/xlsx';
        break;
      case 'cr_xlsx':
        subPath = 'export/cr/xlsx';
        break;
      case 'dossier_pdf':
        subPath = 'export/dossier/pdf';
        break;
      case 'dossier_html':
        subPath = 'export/dossier/html';
        break;
      default:
        subPath = `export/${type}`;
    }
    return `${base}/rdm/${workflowId}/${subPath}${token ? `?token=${token}` : ''}`;
  },

  // Signature Add-on 3: Requirement Linter & Conflict Detector
  getRDMLinterRules: () =>
    request<any>('/rdm/linter/rules'),

  lintRDMRequirement: (workflowId: number, reqId: number) =>
    request<RequirementLintResponse>(`/rdm/${workflowId}/requirements/${reqId}/lint`, {
      method: 'POST',
    }),

  lintAllRDMRequirements: (workflowId: number) =>
    request<{ total_scanned: number; average_clarity: number; below_threshold_count: number; results: RequirementLintResponse[] }>(`/rdm/${workflowId}/lint-all`, {
      method: 'POST',
    }),

  getRDMConflictCandidates: (workflowId: number, status?: string) => {
    const q = status ? `?status=${encodeURIComponent(status)}` : '';
    return request<ConflictCandidateResponse[]>(`/rdm/${workflowId}/conflict-candidates${q}`);
  },

  detectRDMConflictCandidates: (workflowId: number) =>
    request<{ total_detected: number; newly_added: number; candidates: any[] }>(`/rdm/${workflowId}/detect-conflicts`, {
      method: 'POST',
    }),

  confirmRDMConflictCandidate: (workflowId: number, candidateId: number, data?: { resolution_decision?: string }) =>
    request<ConflictCandidateResponse>(`/rdm/${workflowId}/conflict-candidates/${candidateId}/confirm`, {
      method: 'POST',
      body: JSON.stringify(data || {}),
    }),

  dismissRDMConflictCandidate: (workflowId: number, candidateId: number, data: { justification: string }) =>
    request<ConflictCandidateResponse>(`/rdm/${workflowId}/conflict-candidates/${candidateId}/dismiss`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  getRDMRequirementsHealth: (workflowId: number) =>
    request<RequirementsHealthResponse>(`/rdm/${workflowId}/requirements-health`),

  preCheckRDMRequirementReview: (workflowId: number, reqId: number) =>
    request<any>(`/rdm/${workflowId}/requirements/${reqId}/pre-check-review`, {
      method: 'POST',
    }),

  // Signature Add-on 4: Estimation Confidence & Review Debt
  getEstimationSimulation: (workflowId: number, estId: number) =>
    request<MonteCarloSimulationResult>(`/rdm/${workflowId}/estimation/${estId}/simulation`),

  simulateEstimation: (workflowId: number, estId: number, params?: { seed?: number; method?: string; runs?: number }) => {
    const q = new URLSearchParams();
    if (params?.seed !== undefined) q.set('seed', String(params.seed));
    if (params?.method) q.set('method', params.method);
    if (params?.runs) q.set('runs', String(params.runs));
    return request<MonteCarloSimulationResult>(`/rdm/${workflowId}/estimation/${estId}/simulate?${q.toString()}`, {
      method: 'POST',
    });
  },

  getReleaseReviewDebt: (releaseId: number) =>
    request<ReviewDebtBoard>(`/releases/${releaseId}/review-debt`),

  getReviewDebt: (params?: { projectId?: number; releaseId?: number }) => {
    const q = new URLSearchParams();
    if (params?.projectId) q.set('project_id', String(params.projectId));
    if (params?.releaseId) q.set('release_id', String(params.releaseId));
    return request<ReviewDebtBoard>(`/reviews/review-debt?${q.toString()}`);
  },

  getReviewIndependence: (reviewId: number) =>
    request<ReviewIndependenceAssessment>(`/reviews/${reviewId}/independence`),

  // Document Center & File Management
  getDocuments: (params?: { project_id?: number; document_type?: string; module?: string; search?: string; status?: string }) => {
    const q = new URLSearchParams();
    if (params?.project_id) q.set('project_id', String(params.project_id));
    if (params?.document_type) q.set('document_type', params.document_type);
    if (params?.module) q.set('module', params.module);
    if (params?.search) q.set('search', params.search);
    if (params?.status) q.set('status', params.status);
    return request<DocumentRecord[]>(`/documents?${q.toString()}`);
  },
  getDocument: (id: number) => request<DocumentRecord>(`/documents/${id}`),
  uploadDocument: (formData: FormData) =>
    request<DocumentRecord>('/documents/upload', {
      method: 'POST',
      body: formData,
    }),
  exportCSV: (data: { module: string; project_id?: number; status?: string; category?: string; date_from?: string; date_to?: string; limit?: number; title?: string }) =>
    request<DocumentRecord>('/documents/export/csv', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  exportWord: (data: { report_type: string; project_id?: number; title?: string; notes?: string }) =>
    request<DocumentRecord>('/documents/export/word', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getDocumentPreview: (id: number) => request<any>(`/documents/${id}/preview`),
  getDocumentVersions: (id: number) => request<DocumentVersion[]>(`/documents/${id}/versions`),
  archiveDocument: (id: number) =>
    request<{ message: string; id: number }>(`/documents/${id}`, {
      method: 'DELETE',
    }),
  previewCSVImport: (formData: FormData) =>
    request<CSVImportPreview>('/documents/import/csv/preview', {
      method: 'POST',
      body: formData,
    }),
  commitCSVImport: (data: { module: string; project_id?: number; rows: Record<string, any>[]; dry_run?: boolean }) =>
    request<CSVImportCommitResult>('/documents/import/csv/commit', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  getDocumentDownloadUrl: (id: number) => {
    const token = getAuthToken();
    const persona = getPersona();
    const base = getApiBase();
    const params = new URLSearchParams();
    if (token) params.set('token', token);
    if (persona?.role) params.set('role', persona.role);
    if (persona?.name) params.set('user', persona.name);
    const qs = params.toString();
    return `${base}/documents/${id}/download${qs ? `?${qs}` : ''}`;
  },
  downloadBlobFile: async (url: string, defaultFilename: string) => {
    const token = getAuthToken();
    const persona = getPersona();
    const headers = new Headers();
    if (token) headers.set('Authorization', `Bearer ${token}`);
    if (persona?.name) headers.set('X-User', persona.name);
    if (persona?.role) headers.set('X-Role', persona.role);

    const res = await fetch(url, { headers });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `Download failed: HTTP ${res.status}`);
    }
    const blob = await res.blob();
    const disposition = res.headers.get('Content-Disposition');
    let filename = defaultFilename;
    if (disposition && disposition.includes('filename=')) {
      const match = disposition.match(/filename=["']?([^"';]+)["']?/);
      if (match && match[1]) filename = match[1].trim();
    }
    const blobUrl = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.style.display = 'none';
    a.href = blobUrl;
    a.setAttribute('download', filename);
    document.body.appendChild(a);
    a.click();
    setTimeout(() => {
      if (document.body.contains(a)) {
        document.body.removeChild(a);
      }
      window.URL.revokeObjectURL(blobUrl);
    }, 60000);
  },
  downloadReport: async (format: 'pdf' | 'csv' | 'docx', type: string, projectId: number = 1) => {
    const ext = format === 'docx' ? 'docx' : (format === 'csv' ? 'csv' : 'pdf');
    const defaultFilename = `SmartQMS_${type}_report.${ext}`;
    const url = api.getReportDownloadUrl(format, type, projectId);
    await api.downloadBlobFile(url, defaultFilename);
  },
};
