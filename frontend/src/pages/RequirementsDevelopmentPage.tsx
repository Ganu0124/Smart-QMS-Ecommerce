import React, { useEffect, useState, useCallback } from 'react';
import {
  api,
  getPersona,
  QMS_PERSONAS,
  setPersona,
  QMSPersona,
  RequirementsHealthResponse,
  ConflictCandidateResponse,
  RequirementLintResponse,
  LintFindingItem,
} from '../api';
import { useAuth } from '../context/AuthContext';
import { Badge } from '../components/Badge';
import { Modal } from '../components/Modal';
import {
  ClipboardList,
  CheckCircle,
  Circle,
  Lock,
  Plus,
  ChevronRight,
  AlertTriangle,
  FileText,
  Users,
  CheckSquare,
  BarChart3,
  GitMerge,
  Download,
  Printer,
  FileSpreadsheet,
  Shield,
  Clock,
  XCircle,
  Search,
  Filter,
  RotateCcw,
  BookOpen,
  Send,
  Check,
  ExternalLink,
  HelpCircle,
  Info,
  ListOrdered,
  Sparkles,
  Eye,
  Zap,
} from 'lucide-react';

// ─── Types ───────────────────────────────────────────────────────────────────

type TabId =
  | 'overview'
  | 'providers'
  | 'srs'
  | 'checklist'
  | 'assumptions_risks'
  | 'baseline'
  | 'analysis'
  | 'rtm'
  | 'changes'
  | 'deliverables'
  | 'audit';

interface RDMWorkflow {
  id: number;
  project_id: number;
  current_stage: string;
  stage_a_completed_at?: string;
  stage_b_completed_at?: string;
  stage_c_completed_at?: string;
  stage_d_completed_at?: string;
  stage_e_active?: boolean;
  lead_ba_id?: number;
  ba_team_ids?: string;
  acceptance_criteria_policy?: string;
  acceptance_criteria_status?: string;
  acceptance_criteria_approved_by_id?: number;
  acceptance_criteria_approved_at?: string;
  can_advance?: boolean;
  advance_blocking_reason?: string;
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function fmt(dt?: string | null) {
  if (!dt) return '—';
  return new Date(dt).toLocaleDateString('en-GB', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function statusBadge(status: string) {
  const map: Record<string, string> = {
    open: 'bg-amber-100 dark:bg-amber-950/40 text-amber-800 dark:text-amber-200 border-amber-200 dark:border-amber-800',
    resolved: 'bg-green-100 dark:bg-green-950/40 text-green-800 dark:text-green-200 border-green-200 dark:border-green-800',
    submitted: 'bg-blue-100 dark:bg-blue-950/40 text-blue-800 dark:text-blue-200 border-blue-200 dark:border-blue-800',
    approved: 'bg-green-100 dark:bg-green-950/40 text-green-800 dark:text-green-200 border-green-200 dark:border-green-800',
    rejected: 'bg-red-100 dark:bg-red-950/40 text-red-800 dark:text-red-200 border-red-200 dark:border-red-800',
    deferred: 'bg-purple-100 dark:bg-purple-950/40 text-purple-800 dark:text-purple-200 border-purple-200 dark:border-purple-800',
    pending: 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700',
    implemented: 'bg-teal-100 dark:bg-teal-950/40 text-teal-800 dark:text-teal-200 border-teal-200 dark:border-teal-800',
    verified: 'bg-cyan-100 dark:bg-cyan-950/40 text-cyan-800 dark:text-cyan-200 border-cyan-200 dark:border-cyan-800',
    closed: 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border-slate-200 dark:border-slate-700',
    impact_analysed: 'bg-indigo-100 dark:bg-indigo-950/40 text-indigo-800 dark:text-indigo-200 border-indigo-200 dark:border-indigo-800',
    ccb_review: 'bg-orange-100 dark:bg-orange-950/40 text-orange-800 dark:text-orange-200 border-orange-200 dark:border-orange-800',
    assumption: 'bg-sky-100 dark:bg-sky-950/40 text-sky-800 dark:text-sky-200 border-sky-200 dark:border-sky-800',
    risk: 'bg-rose-100 dark:bg-rose-950/40 text-rose-800 dark:text-rose-200 border-rose-200 dark:border-rose-800',
  };
  return (
    <span
      className={`text-[10px] px-2 py-0.5 rounded border font-medium ${
        map[status] || 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border-slate-200 dark:border-slate-700'
      }`}
    >
      {status.replace(/_/g, ' ')}
    </span>
  );
}

function SectionCard({
  title,
  children,
  action,
}: {
  title: React.ReactNode;
  children: React.ReactNode;
  action?: React.ReactNode;
}) {
  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg shadow-sm">
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-200 dark:border-slate-800">
        <div className="text-xs font-semibold text-slate-700 dark:text-slate-200">{title}</div>
        {action}
      </div>
      <div className="p-4">{children}</div>
    </div>
  );
}

function EmptyState({ message }: { message: string }) {
  return (
    <div className="py-8 text-center text-slate-400 text-xs">
      <Circle className="w-8 h-8 mx-auto mb-2 text-slate-300 dark:text-slate-600" />
      {message}
    </div>
  );
}

function FormInput({
  label,
  value,
  onChange,
  type = 'text',
  placeholder,
  required,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  type?: string;
  placeholder?: string;
  required?: boolean;
}) {
  return (
    <div>
      <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
        {label}
        {required && <span className="text-red-500 ml-0.5">*</span>}
      </label>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        required={required}
        className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
      />
    </div>
  );
}

function FormSelect({
  label,
  value,
  onChange,
  options,
  required,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
  required?: boolean;
}) {
  return (
    <div>
      <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
        {label}
        {required && <span className="text-red-500 ml-0.5">*</span>}
      </label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        required={required}
        className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
      >
        <option value="">Select…</option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </select>
    </div>
  );
}

function SubmitButton({
  loading,
  label = 'Save',
}: {
  loading?: boolean;
  label?: string;
}) {
  return (
    <button
      type="submit"
      disabled={loading}
      className="px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
    >
      {loading ? 'Saving…' : label}
    </button>
  );
}

// ─── Stage Tracker ────────────────────────────────────────────────────────────

const STAGES = [
  { id: 'A', label: 'Identify Providers', short: 'Stage A', exitRule: 'Lead BA assigned, provider registry complete, elicitation plan approved, and objective acceptance criteria approved by PM.' },
  { id: 'B', label: 'Develop Requirements', short: 'Stage B', exitRule: 'Review checklist 100% signed, zero open conflicts, all assumptions/risks communicated, and immutable customer-signed SRS baseline.' },
  { id: 'C', label: 'Analyse & Validate', short: 'Stage C', exitRule: 'Feasibility analysis flags complete and impact estimation approved by CEO.' },
  { id: 'D', label: 'Manage Requirements', short: 'Stage D', exitRule: 'Milestone review complete and RTM completeness baselined.' },
  { id: 'E', label: 'Change Requests', short: 'Stage E', exitRule: 'Active Change Control Board governance.' },
];

function StageTracker({
  workflow,
  onAdvance,
  canAdvance,
}: {
  workflow: RDMWorkflow;
  onAdvance: () => void;
  canAdvance: boolean;
}) {
  const reduced = prefersReducedMotion();
  const currentIdx = STAGES.findIndex((s) => s.id === workflow.current_stage);

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
      <div className="flex items-center justify-between mb-4">
        <h3 className="text-xs font-semibold text-slate-700 dark:text-slate-200 flex items-center space-x-1.5">
          <ClipboardList className="w-4 h-4 text-blue-600 dark:text-blue-400" />
          <span>RDM Workflow Stages</span>
        </h3>
        <button
          onClick={onAdvance}
          disabled={!canAdvance || currentIdx >= STAGES.length - 1 || workflow.can_advance === false}
          title={
            !canAdvance
              ? 'Only Project Manager, Delivery Head, or Administrator can advance stages'
              : workflow.can_advance === false
              ? workflow.advance_blocking_reason || 'Stage exit prerequisites incomplete'
              : currentIdx >= STAGES.length - 1
              ? 'All stages complete'
              : 'Advance to next stage'
          }
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
        >
          <ChevronRight className="w-3.5 h-3.5" />
          <span>Advance Stage</span>
        </button>
      </div>

      <div className="flex items-center gap-1 overflow-x-auto pb-1">
        {STAGES.map((stage, idx) => {
          const completed = idx < currentIdx;
          const active = idx === currentIdx;
          const locked = idx > currentIdx;
          return (
            <React.Fragment key={stage.id}>
              <div
                className="flex flex-col items-center min-w-[90px]"
                title={locked ? `Locked: Requires ${stage.exitRule}` : completed ? `${stage.short}: Completed` : `${stage.short}: Active Stage`}
              >
                <div className="relative flex items-center justify-center">
                  {active && !reduced && (
                    <span className="absolute w-9 h-9 rounded-full bg-blue-400/30 dark:bg-blue-600/20 animate-ping" />
                  )}
                  <div
                    className={`w-8 h-8 rounded-full flex items-center justify-center border-2 relative z-10 ${
                      completed
                        ? 'bg-green-500 border-green-500 text-white'
                        : active
                        ? 'bg-blue-600 border-blue-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-800 border-slate-300 dark:border-slate-700 text-slate-400'
                    }`}
                  >
                    {completed ? (
                      <CheckCircle className="w-4 h-4" />
                    ) : locked ? (
                      <Lock className="w-3.5 h-3.5" />
                    ) : (
                      <span className="text-xs font-bold">{stage.id}</span>
                    )}
                  </div>
                </div>
                <div
                  className={`mt-1.5 text-center ${
                    active ? 'text-blue-600 dark:text-blue-400' : completed ? 'text-green-600 dark:text-green-400' : 'text-slate-400'
                  }`}
                >
                  <div className="text-[10px] font-bold">{stage.short}</div>
                  <div className="text-[9px] leading-tight max-w-[80px]">{stage.label}</div>
                  {locked && (
                    <div className="text-[8px] text-amber-500 font-medium">Locked</div>
                  )}
                </div>
              </div>
              {idx < STAGES.length - 1 && (
                <div
                  className={`flex-1 h-0.5 min-w-[16px] mt-[-12px] ${
                    idx < currentIdx ? 'bg-green-400' : 'bg-slate-200 dark:bg-slate-700'
                  }`}
                />
              )}
            </React.Fragment>
          );
        })}
      </div>

      {workflow.advance_blocking_reason && currentIdx < STAGES.length - 1 && (
        <div className="mt-4 p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg flex items-start space-x-2 text-xs text-amber-800 dark:text-amber-200">
          <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
          <div>
            <span className="font-semibold">Next Stage ({STAGES[currentIdx + 1]?.short}) Gating Prerequisite Pending:</span>
            <div className="mt-0.5 text-slate-700 dark:text-slate-300 font-medium">{workflow.advance_blocking_reason}</div>
          </div>
        </div>
      )}
    </div>
  );
}

// ─── KPI Tiles ────────────────────────────────────────────────────────────────

function KpiTile({
  label,
  value,
  color,
}: {
  label: string;
  value: string | number;
  color?: string;
}) {
  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-3 shadow-sm">
      <div className={`text-lg font-bold ${color || 'text-slate-800 dark:text-slate-100'}`}>
        {value}
      </div>
      <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">{label}</div>
    </div>
  );
}

// ─── Task Matrix ──────────────────────────────────────────────────────────────

const TASK_MATRIX = [
  {
    row: 'Responsibility',
    A: 'BA Team / PM',
    B: 'BA Team',
    C: 'Tech Arch + Test Mgr',
    D: 'BA Team + PM',
    E: 'CCB (QM + Rev + Test)',
  },
  {
    row: 'Templates',
    A: 'Provider Register',
    B: 'SRS Template',
    C: 'Analysis Flag Sheet',
    D: 'CR Form',
    E: 'CCB Decision Record',
  },
  {
    row: 'Verification',
    A: 'QM Review',
    B: 'Peer Review + Checklist',
    C: 'Estimation Sign-off',
    D: 'Baseline Hash Check',
    E: 'Suspect Artifact Clearance',
  },
  {
    row: 'Approval',
    A: 'QM',
    B: 'QM + Customer',
    C: 'CEO (Admin)',
    D: 'QM',
    E: 'CCB Majority + Customer',
  },
];

function TaskMatrix() {
  const [matrixData, setMatrixData] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getRDMTaskMatrix()
      .then((data) => setMatrixData(data || []))
      .catch(() => setMatrixData([]))
      .finally(() => setLoading(false));
  }, []);

  return (
    <SectionCard title="Procedure Task Matrix & Responsibility">
      <div className="overflow-x-auto">
        <table className="w-full text-xs text-left">
          <thead>
            <tr className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 text-[10px] uppercase tracking-wider">
              <th className="px-3 py-2 font-semibold border-b border-slate-200 dark:border-slate-800">Task</th>
              <th className="px-3 py-2 font-semibold border-b border-slate-200 dark:border-slate-800">Responsibility</th>
              <th className="px-3 py-2 font-semibold border-b border-slate-200 dark:border-slate-800">Templates / Checklists</th>
              <th className="px-3 py-2 font-semibold border-b border-slate-200 dark:border-slate-800">Verification / Validation</th>
              <th className="px-3 py-2 font-semibold border-b border-slate-200 dark:border-slate-800">Approval Authority</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
            {matrixData.length === 0 && loading ? (
              <tr>
                <td colSpan={5} className="py-4 text-center text-slate-400">Loading task matrix…</td>
              </tr>
            ) : matrixData.length === 0 ? (
              TASK_MATRIX.map((row) => (
                <tr key={row.row} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30">
                  <td className="px-3 py-2 font-semibold text-slate-700 dark:text-slate-300">{row.row}</td>
                  <td className="px-3 py-2 text-slate-600 dark:text-slate-400">{row.A}</td>
                  <td className="px-3 py-2 text-slate-600 dark:text-slate-400">{row.B}</td>
                  <td className="px-3 py-2 text-slate-600 dark:text-slate-400">{row.C}</td>
                  <td className="px-3 py-2 text-slate-600 dark:text-slate-400">{row.D}</td>
                </tr>
              ))
            ) : (
              matrixData.map((item, idx) => (
                <tr key={idx} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30">
                  <td className="px-3 py-2.5 font-medium text-slate-800 dark:text-slate-200">{item.task}</td>
                  <td className="px-3 py-2.5 font-semibold text-blue-600 dark:text-blue-400">{item.responsibility}</td>
                  <td className="px-3 py-2.5 text-slate-600 dark:text-slate-400">{item.templates_checklists}</td>
                  <td className="px-3 py-2.5 text-slate-600 dark:text-slate-400">{item.verification_validation}</td>
                  <td className="px-3 py-2.5 font-semibold text-emerald-600 dark:text-emerald-400">{item.approval_authority}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </SectionCard>
  );
}

// ─── Overview Tab ─────────────────────────────────────────────────────────────

function OverviewTab({
  workflow,
  requirements,
  changeRequests,
  conflicts,
  baselines,
  estimation,
  onAdvance,
  canAdvance,
}: {
  workflow: RDMWorkflow | null;
  requirements: any[];
  changeRequests: any[];
  conflicts: any[];
  baselines: any[];
  estimation: any;
  onAdvance: () => void;
  canAdvance: boolean;
}) {
  if (!workflow) return <EmptyState message="No RDM workflow found for this project. Advance to create one." />;

  const reqsWithTests = requirements.filter((r: any) => r.test_cases && r.test_cases.length > 0).length;
  const coveragePct = requirements.length > 0 ? Math.round((reqsWithTests / requirements.length) * 100) : 0;
  const baselinedPct = baselines.length > 0 ? 100 : 0;
  const openCRs = changeRequests.filter((cr: any) => !['closed', 'rejected'].includes(cr.status)).length;
  const openConflicts = conflicts.filter((c: any) => c.status === 'open').length;

  return (
    <div className="space-y-5">
      <StageTracker workflow={workflow} onAdvance={onAdvance} canAdvance={canAdvance} />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <KpiTile
          label="Requirements Baselined"
          value={`${baselinedPct}%`}
          color={baselinedPct === 100 ? 'text-green-600 dark:text-green-400' : 'text-amber-600 dark:text-amber-400'}
        />
        <KpiTile
          label="With Test Coverage"
          value={`${coveragePct}%`}
          color={coveragePct > 80 ? 'text-green-600 dark:text-green-400' : 'text-amber-600 dark:text-amber-400'}
        />
        <KpiTile
          label="Open Change Requests"
          value={openCRs}
          color={openCRs > 0 ? 'text-orange-600 dark:text-orange-400' : 'text-slate-700 dark:text-slate-200'}
        />
        <KpiTile
          label="Open Conflicts"
          value={openConflicts}
          color={openConflicts > 0 ? 'text-red-600 dark:text-red-400' : 'text-slate-700 dark:text-slate-200'}
        />
      </div>

      <TaskMatrix />
    </div>
  );
}

// ─── Stage A: Providers & Elicitation Setup Tab ──────────────────────────────

function ProvidersTab({
  workflowId,
  workflow,
  providers,
  elicitationPlans,
  artifactReviews,
  guidelines,
  onRefresh,
  userRole,
  canApprove,
}: {
  workflowId: number;
  workflow: RDMWorkflow;
  providers: any[];
  elicitationPlans: any[];
  artifactReviews: any[];
  guidelines: Record<string, any>;
  onRefresh: () => void;
  userRole: string;
  canApprove: boolean;
}) {
  // Appointment Form
  const [showAssignForm, setShowAssignForm] = useState(false);
  const [assignForm, setAssignForm] = useState({
    lead_ba_id: workflow?.lead_ba_id || 3,
    ba_team_ids: '3, 4',
    acceptance_criteria_policy:
      workflow?.acceptance_criteria_policy ||
      'All specifications require unambiguous Given-When-Then criteria, zero ambiguous terms, and quantitative verification metrics.',
  });
  const [assigning, setAssigning] = useState(false);

  // Criteria Policy Form
  const [showPolicyModal, setShowPolicyModal] = useState(false);
  const [policyText, setPolicyText] = useState(
    workflow?.acceptance_criteria_policy ||
      'All specifications require unambiguous Given-When-Then criteria, zero ambiguous terms, and quantitative verification metrics.'
  );
  const [approvingPolicy, setApprovingPolicy] = useState(false);

  // Provider Form
  const [showProviderForm, setShowProviderForm] = useState(false);
  const [providerForm, setProviderForm] = useState({
    name: '',
    organization: '',
    role: '',
    area_of_knowledge: '',
    location: 'customer site',
    availability: '',
    is_mandatory: true,
    contact_email: '',
  });
  const [savingProvider, setSavingProvider] = useState(false);

  // Artifact Review Form
  const [showArtifactForm, setShowArtifactForm] = useState(false);
  const [artifactForm, setArtifactForm] = useState({
    artifact_received: '',
    findings: '',
    providers_or_requirements_revealed: '',
  });
  const [savingArtifact, setSavingArtifact] = useState(false);

  // Elicitation Plan Form
  const [showPlanForm, setShowPlanForm] = useState(false);
  const [planForm, setPlanForm] = useState({
    provider_id: '',
    technique: 'interview',
    location: 'remote',
    participants: '',
    objective: '',
    scheduled_date: '',
    notes: '',
  });
  const [savingPlan, setSavingPlan] = useState(false);

  // Guidelines accordion active item
  const [activeGuideline, setActiveGuideline] = useState<string | null>('interview');

  // Error/Alert banner
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionSuccess, setActionSuccess] = useState<string | null>(null);

  const handleAssignTeam = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionError(null);
    setAssigning(true);
    try {
      const teamArr = assignForm.ba_team_ids
        .split(',')
        .map((s) => Number(s.trim()))
        .filter((n) => !isNaN(n) && n > 0);
      await api.assignRDMTeam(workflow.project_id, {
        lead_ba_id: Number(assignForm.lead_ba_id),
        ba_team_members: teamArr.map(String),
        acceptance_criteria_policy: assignForm.acceptance_criteria_policy,
      });
      setActionSuccess('Lead Business Analyst and BA team successfully appointed.');
      setShowAssignForm(false);
      onRefresh();
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: any) {
      setActionError(err.message || 'Failed to appoint lead BA & team.');
    } finally {
      setAssigning(false);
    }
  };

  const handleApprovePolicy = async () => {
    setActionError(null);
    setApprovingPolicy(true);
    try {
      await api.approveRDMAcceptanceCriteria(workflowId, { policy_text: policyText });
      setActionSuccess('Objective Acceptance Criteria Policy approved by Project Manager.');
      setShowPolicyModal(false);
      onRefresh();
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: any) {
      setActionError(err.message || 'Failed to approve acceptance criteria policy.');
    } finally {
      setApprovingPolicy(false);
    }
  };

  const handleAddProvider = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionError(null);
    setSavingProvider(true);
    try {
      await api.createRDMProvider(workflowId, providerForm);
      setProviderForm({
        name: '',
        organization: '',
        role: '',
        area_of_knowledge: '',
        location: 'customer site',
        availability: '',
        is_mandatory: true,
        contact_email: '',
      });
      setShowProviderForm(false);
      setActionSuccess('Requirement provider registered with canonical QMS ID.');
      onRefresh();
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: any) {
      setActionError(err.message || 'Failed to register provider.');
    } finally {
      setSavingProvider(false);
    }
  };

  const handleAddArtifactReview = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionError(null);
    setSavingArtifact(true);
    try {
      await api.createRDMArtifactReview(workflowId, artifactForm);
      setArtifactForm({
        artifact_received: '',
        findings: '',
        providers_or_requirements_revealed: '',
      });
      setShowArtifactForm(false);
      setActionSuccess('Customer artifact review recorded in formal QMS log.');
      onRefresh();
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: any) {
      setActionError(err.message || 'Failed to record artifact review.');
    } finally {
      setSavingArtifact(false);
    }
  };

  const handleAddPlan = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionError(null);
    setSavingPlan(true);
    try {
      await api.createRDMElicitationPlan(workflowId, {
        ...planForm,
        provider_id: planForm.provider_id ? Number(planForm.provider_id) : undefined,
      });
      setPlanForm({
        provider_id: '',
        technique: 'interview',
        location: 'remote',
        participants: '',
        objective: '',
        scheduled_date: '',
        notes: '',
      });
      setShowPlanForm(false);
      setActionSuccess('Elicitation plan scheduled under canonical QMS ID.');
      onRefresh();
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: any) {
      setActionError(err.message || 'Failed to create elicitation plan.');
    } finally {
      setSavingPlan(false);
    }
  };

  const handleApprovePlan = async (planId: number) => {
    setActionError(null);
    try {
      await api.approveRDMElicitationPlan(workflowId, planId);
      setActionSuccess('Elicitation plan formally approved by Project Manager.');
      onRefresh();
      setTimeout(() => setActionSuccess(null), 4000);
    } catch (err: any) {
      setActionError(err.message || 'Failed to approve elicitation plan.');
    }
  };

  const guidelineKeys = Object.keys(guidelines || {});

  return (
    <div className="space-y-5">
      {actionError && (
        <div className="p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-800 dark:text-red-200 flex items-start justify-between">
          <div className="flex items-start space-x-2">
            <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
            <span>{actionError}</span>
          </div>
          <button onClick={() => setActionError(null)} className="font-bold ml-2 text-red-600 cursor-pointer">
            ✕
          </button>
        </div>
      )}

      {actionSuccess && (
        <div className="p-3 bg-green-50 dark:bg-green-950/40 border border-green-200 dark:border-green-800 rounded-lg text-xs text-green-800 dark:text-green-200 flex items-start justify-between">
          <div className="flex items-start space-x-2">
            <CheckCircle className="w-4 h-4 text-green-600 shrink-0 mt-0.5" />
            <span>{actionSuccess}</span>
          </div>
          <button onClick={() => setActionSuccess(null)} className="font-bold ml-2 text-green-600 cursor-pointer">
            ✕
          </button>
        </div>
      )}

      {/* 1. Lead BA & Team Appointment */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <Users className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span>Lead Business Analyst & BA Team Appointment (Stage A Gate)</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowAssignForm(!showAssignForm)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Appoint / Reassign Lead BA</span>
          </button>
        }
      >
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mb-3">
          <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
            <div className="text-[11px] text-slate-500 font-medium">Appointed Lead BA</div>
            <div className="text-sm font-bold text-slate-900 dark:text-slate-100 mt-1 flex items-center space-x-1.5">
              {workflow.lead_ba_id ? (
                <>
                  <CheckCircle className="w-4 h-4 text-green-600" />
                  <span>User #{workflow.lead_ba_id} (Lead Business Analyst)</span>
                </>
              ) : (
                <>
                  <AlertTriangle className="w-4 h-4 text-amber-500" />
                  <span className="text-amber-600">Unassigned (Blocks Stage A Exit)</span>
                </>
              )}
            </div>
            <div className="text-[10px] text-slate-400 mt-1">PM or Delivery Head authorization required</div>
          </div>

          <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
            <div className="text-[11px] text-slate-500 font-medium">BA Team Members</div>
            <div className="text-xs font-semibold text-slate-800 dark:text-slate-200 mt-1">
              {workflow.ba_team_ids || 'Default: [User #3 Developer/BA, User #4 Reviewer]'}
            </div>
            <div className="text-[10px] text-slate-400 mt-1">Assigned analysts for elicitation sessions</div>
          </div>

          <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
            <div className="text-[11px] text-slate-500 font-medium">Objective Acceptance Policy Status</div>
            <div className="mt-1 flex items-center space-x-1.5">
              {workflow.acceptance_criteria_status === 'approved' ? (
                <span className="text-xs px-2 py-0.5 rounded border bg-green-100 dark:bg-green-950/40 text-green-800 dark:text-green-200 border-green-200 font-semibold flex items-center space-x-1">
                  <CheckCircle className="w-3.5 h-3.5" />
                  <span>Approved by PM</span>
                </span>
              ) : (
                <span className="text-xs px-2 py-0.5 rounded border bg-amber-100 dark:bg-amber-950/40 text-amber-800 dark:text-amber-200 border-amber-200 font-semibold flex items-center space-x-1">
                  <AlertTriangle className="w-3.5 h-3.5" />
                  <span>Pending PM Approval</span>
                </span>
              )}
            </div>
            <div className="text-[10px] text-slate-400 mt-1">
              {workflow.acceptance_criteria_approved_at
                ? `Approved ${fmt(workflow.acceptance_criteria_approved_at)}`
                : 'Required before Stage A exit'}
            </div>
          </div>
        </div>

        {showAssignForm && (
          <form
            onSubmit={handleAssignTeam}
            className="p-3.5 bg-blue-50/50 dark:bg-blue-950/20 rounded-lg border border-blue-200 dark:border-blue-800 space-y-3"
          >
            <div className="text-xs font-semibold text-blue-900 dark:text-blue-200 flex items-center space-x-1.5">
              <Shield className="w-3.5 h-3.5" />
              <span>Appoint Lead BA & Assign Team (Server Role Enforced: Project Manager / Delivery Head)</span>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Lead BA User ID <span className="text-red-500">*</span>
                </label>
                <input
                  type="number"
                  value={assignForm.lead_ba_id}
                  onChange={(e) => setAssignForm({ ...assignForm, lead_ba_id: Number(e.target.value) })}
                  required
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  placeholder="e.g. 3"
                />
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  BA Team Member IDs (comma-separated)
                </label>
                <input
                  type="text"
                  value={assignForm.ba_team_ids}
                  onChange={(e) => setAssignForm({ ...assignForm, ba_team_ids: e.target.value })}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  placeholder="e.g. 3, 4"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Acceptance Criteria Policy Definition
                </label>
                <textarea
                  value={assignForm.acceptance_criteria_policy}
                  onChange={(e) => setAssignForm({ ...assignForm, acceptance_criteria_policy: e.target.value })}
                  rows={2}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={assigning} label="Appoint Lead BA & Save" />
              <button
                type="button"
                onClick={() => setShowAssignForm(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}
      </SectionCard>

      {/* 2. Objective Acceptance Criteria Policy */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <CheckSquare className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
            <span>Objective Acceptance Criteria Policy for Requirements (Stage A Gate)</span>
          </span>
        }
        action={
          <div className="flex items-center space-x-2">
            <button
              onClick={() => setShowPolicyModal(!showPolicyModal)}
              className="text-xs px-2.5 py-1 rounded border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors cursor-pointer"
            >
              Edit Policy
            </button>
            <button
              onClick={handleApprovePolicy}
              disabled={approvingPolicy}
              className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer disabled:opacity-60"
            >
              <Check className="w-3.5 h-3.5" />
              <span>{approvingPolicy ? 'Approving…' : 'Approve Policy (PM)'}</span>
            </button>
          </div>
        }
      >
        <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 text-xs text-slate-800 dark:text-slate-200">
          <p className="leading-relaxed">
            {workflow.acceptance_criteria_policy ||
              'All specifications require unambiguous Given-When-Then criteria, zero ambiguous terms, and quantitative verification metrics.'}
          </p>
          <div className="mt-2 text-[10px] text-slate-500 flex items-center space-x-3">
            <span>Mandatory format: Given [precondition], When [action/trigger], Then [verifiable outcome]</span>
            <span>•</span>
            <span>Disallowed words: "fast", "user-friendly", "robust", "flexible"</span>
          </div>
        </div>

        {showPolicyModal && (
          <div className="mt-3 p-3 bg-slate-100 dark:bg-slate-900 rounded-lg border border-slate-300 dark:border-slate-700 space-y-2">
            <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-300">
              Update Acceptance Criteria Policy Text
            </label>
            <textarea
              value={policyText}
              onChange={(e) => setPolicyText(e.target.value)}
              rows={3}
              className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
            <div className="flex items-center space-x-2">
              <button
                onClick={handleApprovePolicy}
                className="px-3 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium cursor-pointer"
              >
                Save & Approve Policy
              </button>
              <button
                type="button"
                onClick={() => setShowPolicyModal(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </div>
        )}
      </SectionCard>

      {/* 3. Requirement Providers Registry */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <Users className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span>Requirement Provider Registry ({providers.length})</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowProviderForm(!showProviderForm)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Register Provider</span>
          </button>
        }
      >
        {showProviderForm && (
          <form
            onSubmit={handleAddProvider}
            className="mb-4 p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
              <FormInput
                label="Name"
                value={providerForm.name}
                onChange={(v) => setProviderForm({ ...providerForm, name: v })}
                required
                placeholder="e.g. Dr. Marcus Vance"
              />
              <FormInput
                label="Organization"
                value={providerForm.organization}
                onChange={(v) => setProviderForm({ ...providerForm, organization: v })}
                required
                placeholder="e.g. Global Payments Group"
              />
              <FormInput
                label="Role / Title"
                value={providerForm.role}
                onChange={(v) => setProviderForm({ ...providerForm, role: v })}
                placeholder="e.g. Principal Payment Architect"
              />
              <FormInput
                label="Area of Knowledge"
                value={providerForm.area_of_knowledge}
                onChange={(v) => setProviderForm({ ...providerForm, area_of_knowledge: v })}
                required
                placeholder="e.g. Payments, PCI-DSS, Webhooks"
              />
              <FormSelect
                label="Location"
                value={providerForm.location}
                onChange={(v) => setProviderForm({ ...providerForm, location: v })}
                options={[
                  { value: 'customer site', label: 'Customer Site' },
                  { value: 'remote', label: 'Remote' },
                  { value: 'hybrid', label: 'Hybrid' },
                ]}
              />
              <FormInput
                label="Availability"
                value={providerForm.availability}
                onChange={(v) => setProviderForm({ ...providerForm, availability: v })}
                placeholder="e.g. Tue-Thu 13:00-18:00 UTC"
              />
              <FormInput
                label="Contact Email"
                value={providerForm.contact_email}
                onChange={(v) => setProviderForm({ ...providerForm, contact_email: v })}
                type="email"
                placeholder="expert@domain.com"
              />
              <div className="flex items-center space-x-2 pt-5">
                <input
                  type="checkbox"
                  id="is_mand"
                  checked={providerForm.is_mandatory}
                  onChange={(e) => setProviderForm({ ...providerForm, is_mandatory: e.target.checked })}
                  className="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
                />
                <label htmlFor="is_mand" className="text-xs font-semibold text-slate-700 dark:text-slate-300 cursor-pointer">
                  Mandatory Provider (Blocks Baseline if unconsulted)
                </label>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={savingProvider} label="Register Provider" />
              <button
                type="button"
                onClick={() => setShowProviderForm(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {providers.length === 0 ? (
          <EmptyState message="No requirement providers registered yet. Register at least one provider to satisfy Stage A." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 text-[10px] uppercase tracking-wider">
                <tr>
                  <th className="px-3 py-2">QMS ID</th>
                  <th className="px-3 py-2">Name / Role</th>
                  <th className="px-3 py-2">Organization</th>
                  <th className="px-3 py-2">Area of Knowledge</th>
                  <th className="px-3 py-2">Location</th>
                  <th className="px-3 py-2">Availability</th>
                  <th className="px-3 py-2 text-center">Mandatory</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {providers.map((p: any) => (
                  <tr key={p.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30">
                    <td className="px-3 py-2.5 font-mono text-[11px] font-semibold text-blue-600 dark:text-blue-400">
                      {p.qms_id || `AMS-ECOM-PRV-${String(p.id).padStart(4, '0')}`}
                    </td>
                    <td className="px-3 py-2.5">
                      <div className="font-semibold text-slate-900 dark:text-slate-100">{p.name}</div>
                      <div className="text-[10px] text-slate-500 dark:text-slate-400">{p.role || 'Stakeholder Provider'}</div>
                    </td>
                    <td className="px-3 py-2.5 text-slate-700 dark:text-slate-300">{p.organization}</td>
                    <td className="px-3 py-2.5 text-slate-600 dark:text-slate-400 max-w-xs">{p.area_of_knowledge}</td>
                    <td className="px-3 py-2.5">
                      <span className="text-[10px] px-2 py-0.5 rounded border capitalize bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700">
                        {p.location || 'customer site'}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-[11px] text-slate-500">{p.availability || 'Available on request'}</td>
                    <td className="px-3 py-2.5 text-center">
                      {p.is_mandatory !== false ? (
                        <span className="text-[10px] px-2 py-0.5 rounded font-bold bg-amber-100 dark:bg-amber-950/40 text-amber-800 dark:text-amber-200 border border-amber-200">
                          Mandatory
                        </span>
                      ) : (
                        <span className="text-[10px] text-slate-400">Optional</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>

      {/* 4. Customer Artifact Review Logs */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <BookOpen className="w-3.5 h-3.5 text-indigo-600 dark:text-indigo-400" />
            <span>Customer Artifact Review Logs ({artifactReviews.length})</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowArtifactForm(!showArtifactForm)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Log Customer Artifact Review</span>
          </button>
        }
      >
        {showArtifactForm && (
          <form
            onSubmit={handleAddArtifactReview}
            className="mb-4 p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <FormInput
                label="Artifact Received / Inspected"
                value={artifactForm.artifact_received}
                onChange={(v) => setArtifactForm({ ...artifactForm, artifact_received: v })}
                required
                placeholder="e.g. Legacy POS & Payment Gateway Spec v2.1"
              />
              <FormInput
                label="Providers or Requirements Revealed"
                value={artifactForm.providers_or_requirements_revealed}
                onChange={(v) => setArtifactForm({ ...artifactForm, providers_or_requirements_revealed: v })}
                placeholder="e.g. Dr. Marcus Vance, REQ-ECOM-001"
              />
              <div className="sm:col-span-2">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Findings & Derived Insights <span className="text-red-500">*</span>
                </label>
                <textarea
                  value={artifactForm.findings}
                  onChange={(e) => setArtifactForm({ ...artifactForm, findings: e.target.value })}
                  required
                  rows={2}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  placeholder="Detail any technical interfaces, timing constraints, or latent requirements discovered."
                />
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={savingArtifact} label="Save Artifact Review Log" />
              <button
                type="button"
                onClick={() => setShowArtifactForm(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {artifactReviews.length === 0 ? (
          <EmptyState message="No customer artifacts reviewed yet. Log legacy specs, API contracts, or architecture blueprints." />
        ) : (
          <div className="space-y-2">
            {artifactReviews.map((art: any) => (
              <div
                key={art.id}
                className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="font-mono text-[11px] font-semibold text-indigo-600 dark:text-indigo-400">
                        {art.qms_id || `AMS-ECOM-ELI-${String(art.id).padStart(4, '0')}`}
                      </span>
                      <span className="text-xs font-bold text-slate-900 dark:text-slate-100">{art.artifact_received}</span>
                    </div>
                    <div className="text-[11px] text-slate-600 dark:text-slate-400 mt-1">{art.findings}</div>
                    {art.providers_or_requirements_revealed && (
                      <div className="text-[10px] text-indigo-700 dark:text-indigo-300 mt-1 font-medium">
                        Revealed: {art.providers_or_requirements_revealed}
                      </div>
                    )}
                  </div>
                  <div className="text-[10px] text-slate-400">{fmt(art.review_date || art.created_at)}</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </SectionCard>

      {/* 5. Requirements Elicitation Technique Guidelines Library */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <BookOpen className="w-3.5 h-3.5 text-purple-600 dark:text-purple-400" />
            <span>Requirements Elicitation Technique Library (6 Techniques & E-Commerce Examples)</span>
          </span>
        }
      >
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-6 gap-2 mb-4">
          {guidelineKeys.map((key) => {
            const item = guidelines[key];
            const isSel = activeGuideline === key;
            return (
              <button
                key={key}
                type="button"
                onClick={() => setActiveGuideline(key)}
                className={`p-2.5 rounded-lg border text-left transition-all cursor-pointer ${
                  isSel
                    ? 'bg-purple-50 dark:bg-purple-950/40 border-purple-400 text-purple-900 dark:text-purple-100 shadow-sm'
                    : 'bg-white dark:bg-slate-950 border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400 hover:border-purple-300'
                }`}
              >
                <div className="text-xs font-bold capitalize">{item.name || key.replace(/_/g, ' ')}</div>
                <div className="text-[10px] text-slate-500 dark:text-slate-400 line-clamp-1 mt-0.5">
                  {item.short_description || 'Guideline technique'}
                </div>
              </button>
            );
          })}
        </div>

        {activeGuideline && guidelines[activeGuideline] && (
          <div className="p-4 bg-purple-50/40 dark:bg-purple-950/20 border border-purple-200 dark:border-purple-900 rounded-lg space-y-3">
            <div className="flex items-center justify-between border-b border-purple-200 dark:border-purple-900/60 pb-2">
              <h4 className="text-xs font-bold text-purple-950 dark:text-purple-200 uppercase tracking-wider">
                {guidelines[activeGuideline].name} — Technique Reference
              </h4>
              <span className="text-[10px] px-2 py-0.5 rounded bg-purple-100 dark:bg-purple-900 text-purple-800 dark:text-purple-200 font-semibold">
                Guideline Module
              </span>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
              <div>
                <div className="font-semibold text-slate-800 dark:text-slate-200 mb-1">When to Use:</div>
                <p className="text-slate-600 dark:text-slate-400 leading-relaxed">
                  {guidelines[activeGuideline].when_to_use}
                </p>

                <div className="font-semibold text-slate-800 dark:text-slate-200 mt-3 mb-1">
                  Preparation Checklist:
                </div>
                <ul className="list-disc list-inside space-y-0.5 text-slate-600 dark:text-slate-400">
                  {(guidelines[activeGuideline].preparation_checklist || []).map((step: string, idx: number) => (
                    <li key={idx}>{step}</li>
                  ))}
                </ul>
              </div>

              <div>
                <div className="font-semibold text-slate-800 dark:text-slate-200 mb-1">Recording Method:</div>
                <p className="text-slate-600 dark:text-slate-400 leading-relaxed">
                  {guidelines[activeGuideline].recording_method}
                </p>

                <div className="font-semibold text-amber-800 dark:text-amber-300 mt-3 mb-1">
                  Failure Risks & Pitfalls:
                </div>
                <p className="text-slate-600 dark:text-slate-400 leading-relaxed">
                  {guidelines[activeGuideline].risks}
                </p>
              </div>
            </div>

            {guidelines[activeGuideline].ecommerce_examples && (
              <div className="mt-3 pt-3 border-t border-purple-200 dark:border-purple-900/60">
                <div className="text-[11px] font-bold text-purple-900 dark:text-purple-200 mb-1.5">
                  E-Commerce Domain Application Scenarios:
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-2">
                  {Object.entries(guidelines[activeGuideline].ecommerce_examples).map(
                    ([roleKey, scenario]: [string, any]) => (
                      <div
                        key={roleKey}
                        className="p-2 bg-white dark:bg-slate-900 rounded border border-purple-100 dark:border-purple-900 text-[10px]"
                      >
                        <div className="font-bold text-slate-800 dark:text-slate-200 capitalize">
                          {roleKey.replace(/_/g, ' ')}
                        </div>
                        <div className="text-slate-600 dark:text-slate-400 mt-0.5 line-clamp-3">{scenario}</div>
                      </div>
                    )
                  )}
                </div>
              </div>
            )}
          </div>
        )}
      </SectionCard>

      {/* 6. Elicitation Plans */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <FileText className="w-3.5 h-3.5 text-purple-600 dark:text-purple-400" />
            <span>Elicitation Plans per Provider ({elicitationPlans.length})</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowPlanForm(!showPlanForm)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-purple-600 hover:bg-purple-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Schedule Elicitation Plan</span>
          </button>
        }
      >
        {showPlanForm && (
          <form
            onSubmit={handleAddPlan}
            className="mb-4 p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              <FormSelect
                label="Target Provider"
                value={planForm.provider_id}
                onChange={(v) => setPlanForm({ ...planForm, provider_id: v })}
                options={providers.map((p: any) => ({
                  value: String(p.id),
                  label: `${p.name} (${p.organization})`,
                }))}
                required
              />
              <FormSelect
                label="Technique"
                value={planForm.technique}
                onChange={(v) => setPlanForm({ ...planForm, technique: v })}
                required
                options={[
                  { value: 'interview', label: 'Interview' },
                  { value: 'workshop', label: 'Workshop' },
                  { value: 'document_analysis', label: 'Document Analysis' },
                  { value: 'prototype_walkthrough', label: 'Prototype Walkthrough' },
                  { value: 'observation', label: 'Observation' },
                  { value: 'questionnaire', label: 'Questionnaire' },
                ]}
              />
              <FormSelect
                label="Location"
                value={planForm.location}
                onChange={(v) => setPlanForm({ ...planForm, location: v })}
                options={[
                  { value: 'remote', label: 'Remote / Virtual' },
                  { value: 'customer site', label: 'Customer Site' },
                  { value: 'hybrid', label: 'Hybrid' },
                ]}
              />
              <FormInput
                label="Participants (Attendees)"
                value={planForm.participants}
                onChange={(v) => setPlanForm({ ...planForm, participants: v })}
                placeholder="e.g. Sarah Jenkins (VP Product), Lead BA, UX Designer"
              />
              <FormInput
                label="Scheduled Date"
                value={planForm.scheduled_date}
                onChange={(v) => setPlanForm({ ...planForm, scheduled_date: v })}
                type="date"
              />
              <FormInput
                label="Objective"
                value={planForm.objective}
                onChange={(v) => setPlanForm({ ...planForm, objective: v })}
                placeholder="e.g. Specify checkout UX, payment idempotency guard"
              />
              <div className="sm:col-span-3">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Preparation Notes & Expected Artifacts
                </label>
                <textarea
                  value={planForm.notes}
                  onChange={(e) => setPlanForm({ ...planForm, notes: e.target.value })}
                  rows={2}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  placeholder="Technique checklists, recording tools, and acceptance criteria targets."
                />
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={savingPlan} label="Create Plan" />
              <button
                type="button"
                onClick={() => setShowPlanForm(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {elicitationPlans.length === 0 ? (
          <EmptyState message="No elicitation plans defined yet. At least one approved plan is required for Stage A exit." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 text-[10px] uppercase tracking-wider">
                <tr>
                  <th className="px-3 py-2">QMS ID</th>
                  <th className="px-3 py-2">Provider</th>
                  <th className="px-3 py-2">Technique</th>
                  <th className="px-3 py-2">Location</th>
                  <th className="px-3 py-2">Objective</th>
                  <th className="px-3 py-2">Status</th>
                  <th className="px-3 py-2 text-right">Approval</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {elicitationPlans.map((plan: any) => {
                  const prov = providers.find((p) => p.id === plan.provider_id);
                  const isApproved = Boolean(plan.plan_approved_at);
                  return (
                    <tr key={plan.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30">
                      <td className="px-3 py-2.5 font-mono text-[11px] font-semibold text-purple-600 dark:text-purple-400">
                        {plan.qms_id || `AMS-ECOM-ELI-${String(plan.id).padStart(4, '0')}`}
                      </td>
                      <td className="px-3 py-2.5">
                        <div className="font-semibold text-slate-900 dark:text-slate-100">
                          {prov ? prov.name : `Provider #${plan.provider_id}`}
                        </div>
                        <div className="text-[10px] text-slate-500">{prov?.organization}</div>
                      </td>
                      <td className="px-3 py-2.5">
                        <span className="text-[10px] px-2 py-0.5 rounded border capitalize bg-purple-50 dark:bg-purple-950/40 text-purple-800 dark:text-purple-200 border-purple-200">
                          {plan.technique?.replace(/_/g, ' ')}
                        </span>
                      </td>
                      <td className="px-3 py-2.5 text-slate-600 dark:text-slate-400 capitalize">{plan.location || 'remote'}</td>
                      <td className="px-3 py-2.5 max-w-xs text-slate-700 dark:text-slate-300">
                        <div>{plan.objective || plan.notes || '—'}</div>
                        {plan.participants && (
                          <div className="text-[10px] text-slate-400 mt-0.5">Attendees: {plan.participants}</div>
                        )}
                      </td>
                      <td className="px-3 py-2.5">
                        {isApproved ? (
                          <span className="text-[10px] px-2 py-0.5 rounded border bg-green-100 dark:bg-green-950/40 text-green-800 dark:text-green-200 border-green-200 font-semibold flex items-center space-x-1 w-fit">
                            <CheckCircle className="w-3 h-3" />
                            <span>Approved</span>
                          </span>
                        ) : (
                          <span className="text-[10px] px-2 py-0.5 rounded border bg-amber-100 dark:bg-amber-950/40 text-amber-800 dark:text-amber-200 border-amber-200 font-semibold flex items-center space-x-1 w-fit">
                            <Clock className="w-3 h-3" />
                            <span>Pending</span>
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-2.5 text-right">
                        {!isApproved && (
                          <button
                            onClick={() => handleApprovePlan(plan.id)}
                            disabled={!canApprove}
                            title={!canApprove ? 'Requires Project Manager role' : 'Approve elicitation plan'}
                            className="px-2.5 py-1 rounded bg-green-600 hover:bg-green-700 text-white text-xs font-medium cursor-pointer shadow-sm transition-colors disabled:opacity-50"
                          >
                            Approve (PM)
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </SectionCard>

    </div>
  );
}

// ─── Stage B: SRS Editor & Elicitation Sessions Tab ──────────────────────────

function SRSTab({
  workflowId,
  workflow,
  requirements,
  sessions,
  providers,
  conflicts,
  dependencyMap,
  prototypes,
  onRefresh,
}: {
  workflowId: number;
  workflow: RDMWorkflow;
  requirements: any[];
  sessions: any[];
  providers: any[];
  conflicts: any[];
  dependencyMap: any;
  prototypes: any[];
  onRefresh: () => void;
}) {
  const [filterType, setFilterType] = useState('');
  const [filterPriority, setFilterPriority] = useState('');
  const [searchQuery, setSearchQuery] = useState('');

  // Modals
  const [showReqModal, setShowReqModal] = useState(false);
  const [editingReq, setEditingReq] = useState<any | null>(null);
  const [reqForm, setReqForm] = useState({
    title: '',
    statement: '',
    req_type: 'functional',
    priority: 'Must',
    source_reference: '',
    source_provider_id: '',
    source_session_id: '',
    rationale: '',
    acceptance_criteria: '',
    use_case_actors: 'Customer / Webhook',
    use_case_preconditions: '',
    use_case_main_flow: '',
    use_case_alternate_flows: '',
    use_case_postconditions: '',
    quantified_target: '',
    dependencies: '',
  });
  const [savingReq, setSavingReq] = useState(false);

  // Session Modal
  const [showSessionModal, setShowSessionModal] = useState(false);
  const [sessionForm, setSessionForm] = useState({
    session_code: 'SES-RDM-07',
    title: '',
    provider_id: '',
    participants: '',
    needs: '[{"need": "Customer can download annual purchase tax summary", "unstated": true}]',
    expectations: 'Export completes in under 2 seconds',
    constraints: 'Must retain historical order records for 7 years',
    external_interfaces: 'PDF Renderer, Cloud Storage Bucket',
    open_questions: '',
    follow_ups: '',
    resulting_requirements: 'REQ-ECOM-017',
  });
  const [savingSession, setSavingSession] = useState(false);

  // Conflict Modals
  const [showConflictModal, setShowConflictModal] = useState(false);
  const [conflictForm, setConflictForm] = useState({
    req_a_code: '',
    req_b_code: '',
    conflict_description: '',
  });
  const [savingConflict, setSavingConflict] = useState(false);

  // Prototype Modal
  const [showProtoModal, setShowProtoModal] = useState(false);
  const [protoForm, setProtoForm] = useState({
    title: '',
    description_or_link: '',
    status: 'draft',
    feedback: '',
    linked_requirements: '',
    rejection_open_item: '',
    reviewed_by_customer: '',
  });
  const [savingProto, setSavingProto] = useState(false);

  // Alerts
  const [bannerError, setBannerError] = useState<string | null>(null);
  const [bannerSuccess, setBannerSuccess] = useState<string | null>(null);

  // Requirements Health & Linter (Signature Add-on 3)
  const [healthData, setHealthData] = useState<RequirementsHealthResponse | null>(null);
  const [candidates, setCandidates] = useState<ConflictCandidateResponse[]>([]);
  const [candidateFilter, setCandidateFilter] = useState<'all' | 'candidate' | 'confirmed' | 'dismissed'>('all');
  const [inspectingLint, setInspectingLint] = useState<{ req: any; result: RequirementLintResponse | null; loading: boolean } | null>(null);
  const [runningLintAll, setRunningLintAll] = useState(false);
  const [runningDetectConflicts, setRunningDetectConflicts] = useState(false);
  const [resolvingCandidateId, setResolvingCandidateId] = useState<number | null>(null);
  const [candidateResolutionNote, setCandidateResolutionNote] = useState('');
  const [dismissingCandidateId, setDismissingCandidateId] = useState<number | null>(null);
  const [candidateDismissReason, setCandidateDismissReason] = useState('');

  const fetchHealthAndCandidates = useCallback(async () => {
    try {
      const [h, c] = await Promise.all([
        api.getRDMRequirementsHealth(workflowId),
        api.getRDMConflictCandidates(workflowId),
      ]);
      setHealthData(h);
      setCandidates(c || []);
    } catch (e) {
      console.warn('Failed to fetch health and candidates', e);
    }
  }, [workflowId]);

  useEffect(() => {
    fetchHealthAndCandidates();
  }, [fetchHealthAndCandidates]);

  const handleRunLintAll = async () => {
    setRunningLintAll(true);
    setBannerError(null);
    try {
      const res = await api.lintAllRDMRequirements(workflowId);
      setBannerSuccess(`Completed Linter scan across ${res.total_scanned} requirements. Average Clarity: ${res.average_clarity}/100.`);
      await fetchHealthAndCandidates();
      onRefresh();
    } catch (err: any) {
      setBannerError(err.message || 'Linter scan failed.');
    } finally {
      setRunningLintAll(false);
    }
  };

  const handleDetectConflicts = async () => {
    setRunningDetectConflicts(true);
    setBannerError(null);
    try {
      const res = await api.detectRDMConflictCandidates(workflowId);
      setBannerSuccess(`Conflict scan complete: ${res.total_detected} potential conflict pair(s) found (${res.newly_added} new).`);
      await fetchHealthAndCandidates();
      onRefresh();
    } catch (err: any) {
      setBannerError(err.message || 'Conflict detection failed.');
    } finally {
      setRunningDetectConflicts(false);
    }
  };

  const handleInspectLint = async (r: any) => {
    let parsedFindings: any[] = [];
    if (r.lint_findings) {
      try {
        parsedFindings = typeof r.lint_findings === 'string' ? JSON.parse(r.lint_findings) : r.lint_findings;
      } catch {
        parsedFindings = [];
      }
    }
    const initialResult: RequirementLintResponse | null = (r.clarity_score !== null && r.clarity_score !== undefined) ? {
      requirement_id: r.id,
      requirement_code: r.requirement_code,
      title: r.title,
      clarity_score: r.clarity_score,
      threshold: 70,
      is_acceptable: r.clarity_score >= 70,
      penalties_total: Math.max(0, 100 - r.clarity_score),
      findings_count: parsedFindings.length,
      findings: parsedFindings,
      highlighted_terms: [],
    } : null;

    setInspectingLint({ req: r, result: initialResult, loading: false });

    try {
      setInspectingLint((prev) => prev ? { ...prev, loading: true } : null);
      const detailed = await api.lintRDMRequirement(workflowId, r.id);
      setInspectingLint({ req: r, result: detailed, loading: false });
    } catch (err) {
      console.warn('Detailed lint fetch error', err);
      setInspectingLint((prev) => prev ? { ...prev, loading: false } : null);
    }
  };

  const handleConfirmCandidate = async (candidateId: number) => {
    if (!candidateResolutionNote.trim()) {
      alert('Please specify the BA resolution decision note.');
      return;
    }
    try {
      await api.confirmRDMConflictCandidate(workflowId, candidateId, {
        resolution_decision: candidateResolutionNote.trim(),
      });
      setBannerSuccess('Candidate conflict confirmed and recorded into official ConflictLog.');
      setResolvingCandidateId(null);
      setCandidateResolutionNote('');
      await fetchHealthAndCandidates();
      onRefresh();
    } catch (err: any) {
      setBannerError(err.message || 'Failed to confirm conflict candidate.');
    }
  };

  const handleDismissCandidate = async (candidateId: number) => {
    if (!candidateDismissReason.trim()) {
      alert('Please enter justification for dismissing this candidate.');
      return;
    }
    try {
      await api.dismissRDMConflictCandidate(workflowId, candidateId, {
        justification: candidateDismissReason.trim(),
      });
      setBannerSuccess('Candidate conflict dismissed with justification.');
      setDismissingCandidateId(null);
      setCandidateDismissReason('');
      await fetchHealthAndCandidates();
      onRefresh();
    } catch (err: any) {
      setBannerError(err.message || 'Failed to dismiss conflict candidate.');
    }
  };

  const handleOpenAddReq = () => {
    setEditingReq(null);
    setReqForm({
      title: '',
      statement: '',
      req_type: 'functional',
      priority: 'Must',
      source_reference: providers.length > 0 ? `SES-RDM-01 (${providers[0].name})` : 'SES-RDM-01',
      source_provider_id: providers.length > 0 ? String(providers[0].id) : '',
      source_session_id: sessions.length > 0 ? String(sessions[0].id) : '',
      rationale: '',
      acceptance_criteria: 'Given a customer checkout session, When the transaction executes, Then the system guarantees...',
      use_case_actors: 'Customer, Payment Gateway',
      use_case_preconditions: 'Cart has valid inventory reservation',
      use_case_main_flow: '1. User submits checkout. 2. System validates payment token. 3. System creates order.',
      use_case_alternate_flows: '2a. Payment fails: System raises transaction error and prompts user to retry.',
      use_case_postconditions: 'Order state confirmed; inventory deducted.',
      quantified_target: 'Response time < 2.0s',
      dependencies: 'None',
    });
    setShowReqModal(true);
  };

  const handleOpenEditReq = (req: any) => {
    setEditingReq(req);
    setReqForm({
      title: req.title || '',
      statement: req.statement || req.description || '',
      req_type: req.req_type || 'functional',
      priority: req.priority || 'Must',
      source_reference: req.source_reference || '',
      source_provider_id: req.source_provider_id ? String(req.source_provider_id) : '',
      source_session_id: req.source_session_id ? String(req.source_session_id) : '',
      rationale: req.rationale || '',
      acceptance_criteria: req.acceptance_criteria || '',
      use_case_actors: req.use_case_actors || '',
      use_case_preconditions: req.use_case_preconditions || '',
      use_case_main_flow: req.use_case_main_flow || '',
      use_case_alternate_flows: req.use_case_alternate_flows || '',
      use_case_postconditions: req.use_case_postconditions || '',
      quantified_target: req.quantified_target || '',
      dependencies: req.dependencies || '',
    });
    setShowReqModal(true);
  };

  const handleSaveReq = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerError(null);
    setSavingReq(true);
    try {
      const payload: any = {
        title: reqForm.title,
        statement: reqForm.statement,
        req_type: reqForm.req_type,
        priority: reqForm.priority,
        source_reference: reqForm.source_reference || (reqForm.source_provider_id ? `Provider #${reqForm.source_provider_id}` : undefined),
        source_provider_id: reqForm.source_provider_id ? Number(reqForm.source_provider_id) : undefined,
        source_session_id: reqForm.source_session_id ? Number(reqForm.source_session_id) : undefined,
        rationale: reqForm.rationale,
        acceptance_criteria: reqForm.acceptance_criteria,
        use_case_actors: reqForm.use_case_actors,
        use_case_preconditions: reqForm.use_case_preconditions,
        use_case_main_flow: reqForm.use_case_main_flow,
        use_case_alternate_flows: reqForm.use_case_alternate_flows,
        use_case_postconditions: reqForm.use_case_postconditions,
        quantified_target: reqForm.quantified_target,
        dependencies: reqForm.dependencies,
      };

      if (editingReq) {
        await api.updateRDMRequirement(workflowId, editingReq.id, payload);
        setBannerSuccess(`Requirement ${editingReq.requirement_code || editingReq.qms_id} updated.`);
      } else {
        const created = await api.createRDMRequirement(workflowId, payload);
        setBannerSuccess(`Requirement created with canonical QMS ID ${created.qms_id}.`);
      }
      setShowReqModal(false);
      onRefresh();
      setTimeout(() => setBannerSuccess(null), 4000);
    } catch (err: any) {
      setBannerError(err.message || 'Failed to save requirement.');
    } finally {
      setSavingReq(false);
    }
  };

  const handleAddSession = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerError(null);
    setSavingSession(true);
    try {
      await api.createRDMElicitationSession(workflowId, {
        ...sessionForm,
        provider_id: sessionForm.provider_id ? Number(sessionForm.provider_id) : undefined,
      });
      setShowSessionModal(false);
      setBannerSuccess(`Elicitation session ${sessionForm.session_code} recorded.`);
      onRefresh();
      setTimeout(() => setBannerSuccess(null), 4000);
    } catch (err: any) {
      setBannerError(err.message || 'Failed to record elicitation session.');
    } finally {
      setSavingSession(false);
    }
  };

  const handleAddConflict = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerError(null);
    setSavingConflict(true);
    try {
      await api.createRDMConflict(workflowId, conflictForm);
      setShowConflictModal(false);
      setBannerSuccess('Requirement conflict logged.');
      onRefresh();
      setTimeout(() => setBannerSuccess(null), 4000);
    } catch (err: any) {
      setBannerError(err.message || 'Failed to log conflict.');
    } finally {
      setSavingConflict(false);
    }
  };

  const handleResolveConflict = async (conflictId: number) => {
    const res = window.prompt('Enter formal resolution decision rationale:');
    if (!res) return;
    try {
      await api.resolveRDMConflict(workflowId, conflictId, { resolution: res });
      setBannerSuccess('Conflict marked as resolved.');
      onRefresh();
      setTimeout(() => setBannerSuccess(null), 4000);
    } catch (err: any) {
      setBannerError(err.message || 'Failed to resolve conflict.');
    }
  };

  const handleAddProto = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerError(null);
    setSavingProto(true);
    try {
      await api.createRDMPrototype(workflowId, protoForm);
      setShowProtoModal(false);
      setBannerSuccess('Prototype record registered.');
      onRefresh();
      setTimeout(() => setBannerSuccess(null), 4000);
    } catch (err: any) {
      setBannerError(err.message || 'Failed to register prototype record.');
    } finally {
      setSavingProto(false);
    }
  };

  // Filtered requirements
  const filtered = requirements.filter((r) => {
    if (filterType && r.req_type !== filterType) return false;
    if (filterPriority && r.priority?.toLowerCase() !== filterPriority.toLowerCase()) return false;
    if (searchQuery) {
      const q = searchQuery.toLowerCase();
      const match =
        r.requirement_code?.toLowerCase().includes(q) ||
        r.qms_id?.toLowerCase().includes(q) ||
        r.title?.toLowerCase().includes(q) ||
        r.statement?.toLowerCase().includes(q);
      if (!match) return false;
    }
    return true;
  });

  return (
    <div className="space-y-5">
      {bannerError && (
        <div className="p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-800 dark:text-red-200 flex items-start justify-between">
          <div className="flex items-start space-x-2">
            <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
            <span>{bannerError}</span>
          </div>
          <button onClick={() => setBannerError(null)} className="font-bold ml-2 text-red-600 cursor-pointer">
            ✕
          </button>
        </div>
      )}

      {bannerSuccess && (
        <div className="p-3 bg-green-50 dark:bg-green-950/40 border border-green-200 dark:border-green-800 rounded-lg text-xs text-green-800 dark:text-green-200 flex items-start justify-between">
          <div className="flex items-start space-x-2">
            <CheckCircle className="w-4 h-4 text-green-600 shrink-0 mt-0.5" />
            <span>{bannerSuccess}</span>
          </div>
          <button onClick={() => setBannerSuccess(null)} className="font-bold ml-2 text-green-600 cursor-pointer">
            ✕
          </button>
        </div>
      )}

      {/* Requirements Health & Linter Banner (Signature Add-on 3) */}
      <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 text-white rounded-xl p-4 shadow-md border border-indigo-900/40">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-indigo-800/40 pb-3 mb-3">
          <div className="flex items-center space-x-2">
            <div className="p-2 rounded-lg bg-indigo-500/20 text-indigo-400">
              <Sparkles className="w-5 h-5 text-indigo-400 animate-pulse" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <h3 className="text-sm font-bold tracking-tight">Requirements Health & Deterministic Quality Linter</h3>
                <span className="text-[10px] px-2 py-0.5 rounded-full font-bold bg-indigo-500/30 text-indigo-200 border border-indigo-400/30">
                  Signature Add-on 3
                </span>
              </div>
              <p className="text-[11px] text-slate-300">
                Deterministic rule engine (no AI service) with 9 criteria checks & automated pairwise conflict detection
              </p>
            </div>
          </div>
          <div className="flex items-center space-x-2">
            <button
              onClick={handleRunLintAll}
              disabled={runningLintAll}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold shadow-sm transition-colors cursor-pointer disabled:opacity-60"
            >
              <RotateCcw className={`w-3.5 h-3.5 ${runningLintAll ? 'animate-spin' : ''}`} />
              <span>{runningLintAll ? 'Linting All…' : 'Run Full Linter Scan'}</span>
            </button>
            <button
              onClick={handleDetectConflicts}
              disabled={runningDetectConflicts}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-amber-600 hover:bg-amber-500 text-white text-xs font-semibold shadow-sm transition-colors cursor-pointer disabled:opacity-60"
            >
              <Zap className={`w-3.5 h-3.5 ${runningDetectConflicts ? 'animate-bounce' : ''}`} />
              <span>{runningDetectConflicts ? 'Scanning…' : 'Scan Conflicts'}</span>
            </button>
          </div>
        </div>

        {healthData && (
          <div className="space-y-3">
            {/* KPI Row */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
              <div className="p-2.5 rounded-lg bg-white/5 border border-white/10">
                <div className="text-[10px] uppercase tracking-wider text-slate-400 font-medium">Avg Clarity Score</div>
                <div className="flex items-baseline space-x-1.5 mt-0.5">
                  <span className={`text-xl font-black ${healthData.average_clarity_score >= 70 ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {healthData.average_clarity_score}
                  </span>
                  <span className="text-xs text-slate-400">/ 100</span>
                </div>
                <div className="text-[10px] text-slate-400 mt-0.5">
                  Threshold: ≥{healthData.threshold} pts
                </div>
              </div>

              <div className="p-2.5 rounded-lg bg-white/5 border border-white/10">
                <div className="text-[10px] uppercase tracking-wider text-slate-400 font-medium">Below Threshold</div>
                <div className="flex items-baseline space-x-1.5 mt-0.5">
                  <span className={`text-xl font-black ${healthData.below_threshold_count === 0 ? 'text-emerald-400' : 'text-amber-400'}`}>
                    {healthData.share_below_threshold_percent}%
                  </span>
                  <span className="text-xs text-slate-400">({healthData.below_threshold_count} reqs)</span>
                </div>
                <div className="text-[10px] text-slate-400 mt-0.5">
                  {healthData.total_requirements} total requirements
                </div>
              </div>

              <div className="p-2.5 rounded-lg bg-white/5 border border-white/10">
                <div className="text-[10px] uppercase tracking-wider text-slate-400 font-medium">Open Conflict Candidates</div>
                <div className="flex items-baseline space-x-1.5 mt-0.5">
                  <span className={`text-xl font-black ${healthData.open_conflict_candidates_count > 0 ? 'text-amber-400' : 'text-slate-300'}`}>
                    {healthData.open_conflict_candidates_count}
                  </span>
                  <span className="text-xs text-slate-400">candidates</span>
                </div>
                <div className="text-[10px] text-slate-400 mt-0.5">
                  Awaiting BA decision
                </div>
              </div>

              <div className="p-2.5 rounded-lg bg-white/5 border border-white/10">
                <div className="text-[10px] uppercase tracking-wider text-slate-400 font-medium">Conflict Log State</div>
                <div className="flex items-baseline space-x-1.5 mt-0.5">
                  <span className="text-xl font-black text-rose-400">{healthData.confirmed_conflicts_count}</span>
                  <span className="text-xs text-slate-400">open /</span>
                  <span className="text-xl font-black text-emerald-400">{healthData.resolved_conflicts_count}</span>
                  <span className="text-xs text-slate-400">resolved</span>
                </div>
                <div className="text-[10px] text-slate-400 mt-0.5">
                  Official ConflictLog
                </div>
              </div>
            </div>

            {/* Provider and Type Breakdowns */}
            <div className="flex flex-wrap items-center gap-2 pt-1 text-[11px]">
              <span className="text-slate-400 font-medium">By Provider:</span>
              {healthData.breakdown_by_provider.map((pb, idx) => (
                <span
                  key={idx}
                  className="px-2 py-0.5 rounded bg-white/10 border border-white/10 text-slate-200"
                >
                  <strong className="text-white">{pb.provider_name.split(' ')[0]}:</strong> avg {pb.average_clarity}/100 {pb.below_threshold_count > 0 && <span className="text-amber-300 font-bold ml-1">({pb.below_threshold_count} below)</span>}
                </span>
              ))}

              <span className="text-slate-400 font-medium ml-2">By Type:</span>
              {healthData.breakdown_by_type.map((tb, idx) => (
                <span
                  key={idx}
                  className="px-2 py-0.5 rounded bg-white/10 border border-white/10 text-slate-200 capitalize"
                >
                  <strong className="text-white">{tb.req_type}:</strong> avg {tb.average_clarity}
                </span>
              ))}
            </div>

            {/* Top Findings */}
            {healthData.top_findings && healthData.top_findings.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5 pt-1 text-[10px]">
                <span className="text-slate-400 font-semibold uppercase tracking-wider">Top Rule Findings:</span>
                {healthData.top_findings.map((tf) => (
                  <span
                    key={tf.rule_id}
                    className="px-2 py-0.5 rounded-full bg-indigo-900/60 border border-indigo-700/60 text-indigo-200"
                  >
                    {tf.rule_name}: <strong className="text-white">{tf.count}</strong>
                  </span>
                ))}
              </div>
            )}
          </div>
        )}
      </div>

      {/* 1. Elicitation Sessions & Structured Needs */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <ClipboardList className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span>Elicitation Session Records & Unstated Needs Discovery ({sessions.length})</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowSessionModal(!showSessionModal)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Record Elicitation Session</span>
          </button>
        }
      >
        {showSessionModal && (
          <form
            onSubmit={handleAddSession}
            className="mb-4 p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              <FormInput
                label="Session Code"
                value={sessionForm.session_code}
                onChange={(v) => setSessionForm({ ...sessionForm, session_code: v })}
                required
                placeholder="e.g. SES-RDM-07"
              />
              <FormInput
                label="Session Title"
                value={sessionForm.title}
                onChange={(v) => setSessionForm({ ...sessionForm, title: v })}
                required
                placeholder="e.g. Tax Calculation & Multi-Currency Discovery"
              />
              <FormSelect
                label="Consulted Provider"
                value={sessionForm.provider_id}
                onChange={(v) => setSessionForm({ ...sessionForm, provider_id: v })}
                options={providers.map((p) => ({ value: String(p.id), label: `${p.name} (${p.organization})` }))}
                required
              />
              <FormInput
                label="Participants"
                value={sessionForm.participants}
                onChange={(v) => setSessionForm({ ...sessionForm, participants: v })}
                placeholder="e.g. David Kim, Lead BA, Tax Architect"
              />
              <FormInput
                label="Expectations"
                value={sessionForm.expectations}
                onChange={(v) => setSessionForm({ ...sessionForm, expectations: v })}
                placeholder="e.g. Tax computation latency under 100ms"
              />
              <FormInput
                label="Constraints"
                value={sessionForm.constraints}
                onChange={(v) => setSessionForm({ ...sessionForm, constraints: v })}
                placeholder="e.g. Support multi-state economic nexus"
              />
              <FormInput
                label="External Interfaces"
                value={sessionForm.external_interfaces}
                onChange={(v) => setSessionForm({ ...sessionForm, external_interfaces: v })}
                placeholder="e.g. Avalara / Vertex Tax Gateway"
              />
              <FormInput
                label="Resulting Requirement Codes"
                value={sessionForm.resulting_requirements}
                onChange={(v) => setSessionForm({ ...sessionForm, resulting_requirements: v })}
                placeholder="e.g. REQ-ECOM-015"
              />
              <div className="sm:col-span-3">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Structured Needs (JSON array, flag "unstated": true for derived needs) <span className="text-red-500">*</span>
                </label>
                <textarea
                  value={sessionForm.needs}
                  onChange={(e) => setSessionForm({ ...sessionForm, needs: e.target.value })}
                  required
                  rows={2}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs font-mono text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={savingSession} label="Save Session" />
              <button
                type="button"
                onClick={() => setShowSessionModal(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {sessions.length === 0 ? (
          <EmptyState message="No elicitation sessions recorded yet. Record sessions to derive structured customer needs." />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {sessions.map((sess: any) => {
              const prov = providers.find((p) => p.id === sess.provider_id);
              let parsedNeeds: any[] = [];
              try {
                parsedNeeds = sess.needs ? JSON.parse(sess.needs) : [];
              } catch {
                parsedNeeds = sess.needs ? [{ need: sess.needs, unstated: false }] : [];
              }

              return (
                <div
                  key={sess.id}
                  className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between mb-1.5">
                      <div className="flex items-center space-x-2">
                        <span className="font-mono text-xs font-bold text-blue-600 dark:text-blue-400">
                          {sess.session_code}
                        </span>
                        <span className="font-mono text-[10px] text-slate-400">
                          {sess.qms_id || `AMS-ECOM-ELI-${String(sess.id).padStart(4, '0')}`}
                        </span>
                      </div>
                      <span className="text-[10px] text-slate-400">{fmt(sess.date)}</span>
                    </div>

                    <div className="text-xs font-bold text-slate-900 dark:text-slate-100">{sess.title}</div>
                    <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                      Consulted Provider: <strong className="text-slate-700 dark:text-slate-300">{prov?.name || `Provider #${sess.provider_id}`}</strong> ({prov?.organization})
                    </div>

                    <div className="mt-2.5">
                      <div className="text-[10px] font-semibold uppercase text-slate-500 tracking-wider mb-1">
                        Captured Needs & Unstated Needs:
                      </div>
                      <div className="space-y-1">
                        {parsedNeeds.map((nd: any, nIdx: number) => (
                          <div
                            key={nIdx}
                            className="p-1.5 bg-white dark:bg-slate-900 rounded border border-slate-200 dark:border-slate-800 flex items-start justify-between text-[11px]"
                          >
                            <span className="text-slate-700 dark:text-slate-300 pr-2">{nd.need || nd}</span>
                            {nd.unstated && (
                              <span className="text-[9px] px-1.5 py-0.5 rounded font-bold bg-amber-100 dark:bg-amber-950/40 text-amber-800 dark:text-amber-300 border border-amber-300 shrink-0">
                                Unstated Need (Derived)
                              </span>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>

                    {(sess.constraints || sess.external_interfaces) && (
                      <div className="mt-2 text-[10px] text-slate-500 dark:text-slate-400 space-y-0.5">
                        {sess.constraints && <div><span className="font-semibold">Constraints:</span> {sess.constraints}</div>}
                        {sess.external_interfaces && <div><span className="font-semibold">Interfaces:</span> {sess.external_interfaces}</div>}
                      </div>
                    )}
                  </div>

                  <div className="mt-3 pt-2 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-[10px]">
                    <span className="text-slate-400">Resulting Reqs: <strong className="text-blue-600">{sess.resulting_requirements || '—'}</strong></span>
                    {sess.open_questions && <span className="text-amber-600 truncate max-w-[200px]" title={sess.open_questions}>Open: {sess.open_questions}</span>}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </SectionCard>

      {/* 2. SRS Requirements Specification Editor */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <FileText className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span>SRS Requirements Specification Editor ({filtered.length} of {requirements.length})</span>
          </span>
        }
        action={
          <button
            onClick={handleOpenAddReq}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Author SRS Requirement</span>
          </button>
        }
      >
        {/* Filters */}
        <div className="flex flex-wrap items-center gap-2 mb-3">
          <div className="relative flex-1 min-w-[200px]">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search by code, title, statement, or QMS ID…"
              className="w-full pl-8 pr-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-blue-500 text-slate-800 dark:text-slate-200"
            />
          </div>
          <select
            value={filterType}
            onChange={(e) => setFilterType(e.target.value)}
            className="px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200"
          >
            <option value="">All Types</option>
            <option value="functional">Functional</option>
            <option value="non_functional">Non-Functional</option>
            <option value="constraint">Constraint</option>
            <option value="interface">Interface</option>
          </select>
          <select
            value={filterPriority}
            onChange={(e) => setFilterPriority(e.target.value)}
            className="px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200"
          >
            <option value="">All Priorities</option>
            <option value="Must">Must</option>
            <option value="Should">Should</option>
            <option value="Could">Could</option>
          </select>
        </div>

        {/* Requirements Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 text-[10px] uppercase tracking-wider">
              <tr>
                <th className="px-3 py-2">QMS ID / Code</th>
                <th className="px-3 py-2">Title & Statement</th>
                <th className="px-3 py-2">Type</th>
                <th className="px-3 py-2">Priority</th>
                <th className="px-3 py-2">Source Reference</th>
                <th className="px-3 py-2">Acceptance Criteria</th>
                <th className="px-3 py-2 text-center">Clarity Score</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filtered.map((r: any) => {
                const isLocked = Boolean(r.is_baselined);
                return (
                  <tr key={r.id} className="hover:bg-slate-50/60 dark:hover:bg-slate-800/30">
                    <td className="px-3 py-2.5 font-mono">
                      <div className="text-[11px] font-bold text-blue-600 dark:text-blue-400">
                        {r.qms_id || `AMS-ECOM-REQ-${String(r.id).padStart(4, '0')}`}
                      </div>
                      <div className="text-[10px] text-slate-400">{r.requirement_code || r.req_code}</div>
                    </td>
                    <td className="px-3 py-2.5 max-w-sm">
                      <div className="font-semibold text-slate-900 dark:text-slate-100">{r.title}</div>
                      <div className="text-[11px] text-slate-600 dark:text-slate-400 line-clamp-2 mt-0.5">
                        {r.statement || r.description}
                      </div>
                      {r.quantified_target && (
                        <div className="text-[10px] font-mono text-purple-600 dark:text-purple-400 mt-1">
                          Target: {r.quantified_target}
                        </div>
                      )}
                    </td>
                    <td className="px-3 py-2.5">
                      <span className="text-[10px] px-2 py-0.5 rounded border capitalize bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-300 dark:border-slate-700">
                        {r.req_type || 'functional'}
                      </span>
                    </td>
                    <td className="px-3 py-2.5">
                      <span
                        className={`text-[10px] px-2 py-0.5 rounded font-bold border ${
                          r.priority?.toLowerCase() === 'must'
                            ? 'bg-rose-100 text-rose-800 border-rose-300 dark:bg-rose-950/40 dark:text-rose-300'
                            : r.priority?.toLowerCase() === 'should'
                            ? 'bg-blue-100 text-blue-800 border-blue-300 dark:bg-blue-950/40 dark:text-blue-300'
                            : 'bg-slate-100 text-slate-700 border-slate-300 dark:bg-slate-800 dark:text-slate-300'
                        }`}
                      >
                        {r.priority || 'Must'}
                      </span>
                    </td>
                    <td className="px-3 py-2.5 text-[11px] text-slate-600 dark:text-slate-400 max-w-[140px] truncate" title={r.source_reference}>
                      {r.source_reference || (r.source_provider_id ? `Provider #${r.source_provider_id}` : 'Unspecified')}
                    </td>
                    <td className="px-3 py-2.5 text-[10px] text-slate-500 max-w-xs line-clamp-2" title={r.acceptance_criteria}>
                      {r.acceptance_criteria || '—'}
                    </td>
                    <td className="px-3 py-2.5 text-center">
                      {r.clarity_score !== null && r.clarity_score !== undefined ? (
                        <button
                          onClick={() => handleInspectLint(r)}
                          title="Click to inspect detailed linter findings & exact highlighted terms"
                          className={`inline-flex items-center space-x-1 px-2.5 py-1 rounded-full text-[10px] font-bold border transition-colors cursor-pointer ${
                            r.clarity_score >= 70
                              ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800 hover:bg-emerald-100'
                              : 'bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 border-rose-300 dark:border-rose-800 hover:bg-rose-100 animate-pulse'
                          }`}
                        >
                          <span>{r.clarity_score}/100</span>
                          {r.clarity_score < 70 && <AlertTriangle className="w-3 h-3 text-rose-600 shrink-0" />}
                        </button>
                      ) : (
                        <button
                          onClick={() => handleInspectLint(r)}
                          className="px-2 py-0.5 rounded text-[10px] text-slate-500 border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                        >
                          Scan
                        </button>
                      )}
                    </td>
                    <td className="px-3 py-2.5">
                      {isLocked ? (
                        <span className="text-[10px] px-2 py-0.5 rounded font-bold bg-green-100 dark:bg-green-950/40 text-green-800 dark:text-green-200 border border-green-300 flex items-center space-x-1 w-fit">
                          <Lock className="w-2.5 h-2.5" />
                          <span>Sealed</span>
                        </span>
                      ) : (
                        <span className="text-[10px] px-2 py-0.5 rounded font-medium bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border border-slate-300 w-fit">
                          Draft
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-2.5 text-right">
                      <button
                        onClick={() => handleOpenEditReq(r)}
                        className="text-xs px-2.5 py-1 rounded border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 cursor-pointer"
                      >
                        {isLocked ? 'View' : 'Edit'}
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Author / Edit Modal */}
        {showReqModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
                <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
                  <FileText className="w-4 h-4 text-blue-600" />
                  <span>{editingReq ? (editingReq.is_baselined ? 'View Sealed Requirement' : 'Edit SRS Requirement') : 'Author SRS Requirement'}</span>
                </h3>
                <button
                  onClick={() => setShowReqModal(false)}
                  className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-sm cursor-pointer"
                >
                  ✕
                </button>
              </div>

              {editingReq?.is_baselined && (
                <div className="p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded-lg text-xs text-amber-800 dark:text-amber-200 flex items-start space-x-2">
                  <Lock className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
                  <div>
                    <strong>Requirement Sealed under Immutable SRS Baseline:</strong> Direct modifications are blocked by server governance rules. Changes must go through Stage E via a formal Change Request (CR).
                  </div>
                </div>
              )}

              {editingReq && editingReq.clarity_score !== undefined && editingReq.clarity_score !== null && (
                <div className="flex items-center justify-between p-2.5 rounded-lg border bg-slate-50 dark:bg-slate-950 border-slate-200 dark:border-slate-800">
                  <div className="flex items-center space-x-2">
                    <Sparkles className="w-4 h-4 text-purple-600" />
                    <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">Quality Linter Clarity Score:</span>
                    <span className={`px-2 py-0.5 rounded-full text-xs font-bold border ${editingReq.clarity_score >= 70 ? 'bg-emerald-100 text-emerald-800 border-emerald-300' : 'bg-rose-100 text-rose-800 border-rose-300'}`}>
                      {editingReq.clarity_score}/100 {editingReq.clarity_score >= 70 ? '(Compliant)' : '(Below 70 Threshold)'}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleInspectLint(editingReq)}
                    className="text-xs text-blue-600 dark:text-blue-400 hover:underline font-medium cursor-pointer"
                  >
                    View Findings & Highlighted Terms →
                  </button>
                </div>
              )}

              <form onSubmit={handleSaveReq} className="space-y-3">
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <FormInput
                    label="Title"
                    value={reqForm.title}
                    onChange={(v) => setReqForm({ ...reqForm, title: v })}
                    required
                    placeholder="e.g. Idempotent Payment Webhook Ingestion Guard"
                  />
                  <FormSelect
                    label="Requirement Type"
                    value={reqForm.req_type}
                    onChange={(v) => setReqForm({ ...reqForm, req_type: v })}
                    required
                    options={[
                      { value: 'functional', label: 'Functional Requirement' },
                      { value: 'non_functional', label: 'Non-Functional (Performance, Latency, SLA)' },
                      { value: 'constraint', label: 'Constraint (Security, PCI-DSS, Legal)' },
                      { value: 'interface', label: 'External Interface (API, ERP, Carrier)' },
                    ]}
                  />
                  <FormSelect
                    label="Priority (MoSCoW)"
                    value={reqForm.priority}
                    onChange={(v) => setReqForm({ ...reqForm, priority: v })}
                    required
                    options={[
                      { value: 'Must', label: 'Must Have (Critical Release Gate)' },
                      { value: 'Should', label: 'Should Have (Important)' },
                      { value: 'Could', label: 'Could Have (Nice-to-Have)' },
                    ]}
                  />
                  <FormInput
                    label="Source Reference (Required by QMS Gate)"
                    value={reqForm.source_reference}
                    onChange={(v) => setReqForm({ ...reqForm, source_reference: v })}
                    required
                    placeholder="e.g. SES-RDM-02 (Dr. Marcus Vance)"
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                    Requirement Statement (One clear, unambiguous statement) <span className="text-red-500">*</span>
                  </label>
                  <textarea
                    value={reqForm.statement}
                    onChange={(e) => setReqForm({ ...reqForm, statement: e.target.value })}
                    required
                    rows={2}
                    disabled={editingReq?.is_baselined}
                    className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:opacity-60"
                    placeholder="The system shall..."
                  />
                </div>

                <div>
                  <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                    Acceptance Criteria (Required Given-When-Then testable form) <span className="text-red-500">*</span>
                  </label>
                  <textarea
                    value={reqForm.acceptance_criteria}
                    onChange={(e) => setReqForm({ ...reqForm, acceptance_criteria: e.target.value })}
                    required
                    rows={2}
                    disabled={editingReq?.is_baselined}
                    className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500 disabled:opacity-60"
                    placeholder="Given [precondition], When [action], Then [guaranteed outcome]"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <FormInput
                    label="Quantified Verification Target (NFR)"
                    value={reqForm.quantified_target}
                    onChange={(v) => setReqForm({ ...reqForm, quantified_target: v })}
                    placeholder="e.g. p95 < 3.0s under 500 RPS"
                  />
                  <FormInput
                    label="Dependencies"
                    value={reqForm.dependencies}
                    onChange={(v) => setReqForm({ ...reqForm, dependencies: v })}
                    placeholder="e.g. REQ-ECOM-001, REQ-ECOM-008"
                  />
                </div>

                <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-2">
                  <div className="text-[11px] font-semibold text-slate-700 dark:text-slate-300">
                    Use Case Template Attributes
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                    <FormInput
                      label="Actors"
                      value={reqForm.use_case_actors}
                      onChange={(v) => setReqForm({ ...reqForm, use_case_actors: v })}
                    />
                    <FormInput
                      label="Preconditions"
                      value={reqForm.use_case_preconditions}
                      onChange={(v) => setReqForm({ ...reqForm, use_case_preconditions: v })}
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] font-medium text-slate-500 mb-0.5">Main Flow</label>
                    <textarea
                      value={reqForm.use_case_main_flow}
                      onChange={(e) => setReqForm({ ...reqForm, use_case_main_flow: e.target.value })}
                      rows={2}
                      disabled={editingReq?.is_baselined}
                      className="w-full px-2 py-1 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded text-xs"
                      placeholder="1. Step one. 2. Step two. 3. Step three."
                    />
                  </div>
                  <div>
                    <label className="block text-[10px] font-medium text-slate-500 mb-0.5">Alternate Flows</label>
                    <textarea
                      value={reqForm.use_case_alternate_flows}
                      onChange={(e) => setReqForm({ ...reqForm, use_case_alternate_flows: e.target.value })}
                      rows={1}
                      disabled={editingReq?.is_baselined}
                      className="w-full px-2 py-1 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded text-xs"
                      placeholder="2a. Failure or alternate route."
                    />
                  </div>
                </div>

                <div className="flex items-center justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                  <button
                    type="button"
                    onClick={() => setShowReqModal(false)}
                    className="px-3 py-1.5 rounded text-xs text-slate-600 dark:text-slate-400 hover:text-slate-800 cursor-pointer"
                  >
                    Close
                  </button>
                  {!editingReq?.is_baselined && (
                    <SubmitButton loading={savingReq} label={editingReq ? 'Update Requirement' : 'Create Requirement'} />
                  )}
                </div>
              </form>
            </div>
          </div>
        )}
      </SectionCard>

      {/* 3. Automated Conflict Candidates Detector (Signature Add-on 3) */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <Zap className="w-3.5 h-3.5 text-amber-500" />
            <span>Automated Conflict Candidates Detector ({candidates.filter((c) => candidateFilter === 'all' || c.status === candidateFilter).length})</span>
          </span>
        }
        action={
          <div className="flex items-center space-x-2">
            <div className="flex items-center border border-slate-200 dark:border-slate-700 rounded-md overflow-hidden text-[10px]">
              {(['all', 'candidate', 'confirmed', 'dismissed'] as const).map((st) => (
                <button
                  key={st}
                  onClick={() => setCandidateFilter(st)}
                  className={`px-2 py-1 capitalize font-medium transition-colors cursor-pointer ${
                    candidateFilter === st
                      ? 'bg-blue-600 text-white'
                      : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-400 hover:bg-slate-50'
                  }`}
                >
                  {st === 'all'
                    ? `All (${candidates.length})`
                    : st === 'candidate'
                    ? `Pending (${candidates.filter((c) => c.status === 'candidate').length})`
                    : st === 'confirmed'
                    ? `Confirmed (${candidates.filter((c) => c.status === 'confirmed').length})`
                    : `Dismissed (${candidates.filter((c) => c.status === 'dismissed').length})`}
                </button>
              ))}
            </div>
            <button
              onClick={handleDetectConflicts}
              disabled={runningDetectConflicts}
              className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer disabled:opacity-60"
            >
              <Search className={`w-3 h-3 ${runningDetectConflicts ? 'animate-spin' : ''}`} />
              <span>{runningDetectConflicts ? 'Scanning…' : 'Scan for Conflicts'}</span>
            </button>
          </div>
        }
      >
        <p className="text-[11px] text-slate-500 dark:text-slate-400 mb-3">
          Deterministic pairwise conflict detector scans for opposing modal wording (e.g. must allow vs must not allow), numeric target discrepancies, token similarity, and mutually exclusive criteria. Surfaced as candidates for BA review; never auto-resolved.
        </p>

        {candidates.filter((c) => candidateFilter === 'all' || c.status === candidateFilter).length === 0 ? (
          <EmptyState
            message={
              candidateFilter === 'all'
                ? 'No conflict candidates detected.'
                : `No candidates with status "${candidateFilter}".`
            }
          />
        ) : (
          <div className="space-y-3">
            {candidates
              .filter((c) => candidateFilter === 'all' || c.status === candidateFilter)
              .map((cand) => (
                <div
                  key={cand.id}
                  className={`p-3.5 rounded-lg border transition-all ${
                    cand.status === 'candidate'
                      ? 'bg-amber-50/50 dark:bg-amber-950/20 border-amber-300 dark:border-amber-800'
                      : cand.status === 'confirmed'
                      ? 'bg-red-50/40 dark:bg-red-950/10 border-red-200 dark:border-red-900/60'
                      : 'bg-slate-50 dark:bg-slate-900 border-slate-200 dark:border-slate-800 opacity-75'
                  }`}
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-200/60 dark:border-slate-800 pb-2 mb-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-blue-600 dark:text-blue-400">
                        {cand.req_a_code}
                      </span>
                      <span className="text-slate-400 font-bold">⚡</span>
                      <span className="font-mono text-xs font-bold text-blue-600 dark:text-blue-400">
                        {cand.req_b_code}
                      </span>
                      <span className="text-[10px] px-2 py-0.5 rounded font-bold uppercase tracking-wider bg-purple-100 text-purple-800 dark:bg-purple-950/50 dark:text-purple-300 border border-purple-200">
                        {cand.conflict_type.replace(/_/g, ' ')}
                      </span>
                      {cand.shared_subject && (
                        <span className="text-[10px] px-2 py-0.5 rounded font-medium bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                          Subject: {cand.shared_subject}
                        </span>
                      )}
                      <span
                        className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase ${
                          cand.severity === 'High' ? 'bg-red-100 text-red-800' : 'bg-amber-100 text-amber-800'
                        }`}
                      >
                        {cand.severity}
                      </span>
                      {cand.similarity_score !== null && cand.similarity_score !== undefined && (
                        <span className="text-[10px] font-mono text-slate-500">
                          Jaccard: {cand.similarity_score}
                        </span>
                      )}
                    </div>
                    <div className="flex items-center space-x-2">
                      <span
                        className={`text-[10px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${
                          cand.status === 'candidate'
                            ? 'bg-amber-200 dark:bg-amber-900 text-amber-900 dark:text-amber-100'
                            : cand.status === 'confirmed'
                            ? 'bg-rose-200 dark:bg-rose-900 text-rose-900 dark:text-rose-100'
                            : 'bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
                        }`}
                      >
                        {cand.status}
                      </span>
                    </div>
                  </div>

                  <p className="text-xs text-slate-800 dark:text-slate-200 leading-relaxed mb-3">
                    {cand.description}
                  </p>

                  {/* Actions for Pending Candidate */}
                  {cand.status === 'candidate' && (
                    <div className="pt-2 border-t border-slate-200/60 dark:border-slate-800">
                      {resolvingCandidateId === cand.id ? (
                        <div className="space-y-2 p-2.5 bg-white dark:bg-slate-950 rounded border border-blue-200 dark:border-blue-900">
                          <label className="block text-[11px] font-semibold text-blue-900 dark:text-blue-200">
                            Confirm into ConflictLog: Enter BA Resolution Decision Strategy:
                          </label>
                          <textarea
                            value={candidateResolutionNote}
                            onChange={(e) => setCandidateResolutionNote(e.target.value)}
                            placeholder="e.g. Single coupon policy overrides coupon stacking rule; manufacturer coupons only allowed when configured on line item."
                            rows={2}
                            className="w-full px-2.5 py-1.5 text-xs bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded focus:ring-1 focus:ring-blue-500"
                          />
                          <div className="flex items-center space-x-2">
                            <button
                              onClick={() => handleConfirmCandidate(cand.id)}
                              className="px-3 py-1 bg-red-600 hover:bg-red-700 text-white text-xs font-semibold rounded cursor-pointer"
                            >
                              Confirm & Record in ConflictLog
                            </button>
                            <button
                              onClick={() => {
                                setResolvingCandidateId(null);
                                setCandidateResolutionNote('');
                              }}
                              className="text-xs text-slate-500 hover:text-slate-700 cursor-pointer"
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      ) : dismissingCandidateId === cand.id ? (
                        <div className="space-y-2 p-2.5 bg-white dark:bg-slate-950 rounded border border-slate-200 dark:border-slate-800">
                          <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-300">
                            Dismiss Candidate: Enter Justification Note:
                          </label>
                          <textarea
                            value={candidateDismissReason}
                            onChange={(e) => setCandidateDismissReason(e.target.value)}
                            placeholder="e.g. Distinct scopes; requirement REQ-004 applies to cart line items while REQ-022 applies to order-level promotion rules."
                            rows={2}
                            className="w-full px-2.5 py-1.5 text-xs bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded focus:ring-1 focus:ring-blue-500"
                          />
                          <div className="flex items-center space-x-2">
                            <button
                              onClick={() => handleDismissCandidate(cand.id)}
                              className="px-3 py-1 bg-slate-700 hover:bg-slate-800 text-white text-xs font-semibold rounded cursor-pointer"
                            >
                              Dismiss Candidate
                            </button>
                            <button
                              onClick={() => {
                                setDismissingCandidateId(null);
                                setCandidateDismissReason('');
                              }}
                              className="text-xs text-slate-500 hover:text-slate-700 cursor-pointer"
                            >
                              Cancel
                            </button>
                          </div>
                        </div>
                      ) : (
                        <div className="flex items-center space-x-2">
                          <button
                            onClick={() => {
                              setResolvingCandidateId(cand.id);
                              setCandidateResolutionNote('');
                              setDismissingCandidateId(null);
                            }}
                            className="flex items-center space-x-1 px-2.5 py-1 rounded bg-red-600 hover:bg-red-700 text-white text-xs font-medium cursor-pointer"
                          >
                            <Check className="w-3.5 h-3.5" />
                            <span>Confirm as Conflict</span>
                          </button>
                          <button
                            onClick={() => {
                              setDismissingCandidateId(cand.id);
                              setCandidateDismissReason('');
                              setResolvingCandidateId(null);
                            }}
                            className="flex items-center space-x-1 px-2.5 py-1 rounded border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-medium cursor-pointer"
                          >
                            <XCircle className="w-3.5 h-3.5 text-slate-400" />
                            <span>Dismiss Candidate</span>
                          </button>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Confirmed info */}
                  {cand.status === 'confirmed' && (
                    <div className="text-[11px] text-red-800 dark:text-red-200 mt-2 p-2 bg-red-100/50 dark:bg-red-950/30 rounded border border-red-200 dark:border-red-900">
                      <strong>Confirmed into ConflictLog:</strong> Reviewed by{' '}
                      {cand.reviewed_by_name || 'Business Analyst'} at {fmt(cand.reviewed_at)}
                    </div>
                  )}

                  {/* Dismissed info */}
                  {cand.status === 'dismissed' && (
                    <div className="text-[11px] text-slate-600 dark:text-slate-400 mt-2 p-2 bg-slate-100 dark:bg-slate-800 rounded border border-slate-200 dark:border-slate-700">
                      <strong>Dismissal Justification:</strong>{' '}
                      {cand.dismissed_reason || 'Dismissed as false positive by BA'} —{' '}
                      <span className="italic">
                        Reviewed by {cand.reviewed_by_name || 'BA'} at {fmt(cand.reviewed_at)}
                      </span>
                    </div>
                  )}
                </div>
              ))}
          </div>
        )}
      </SectionCard>

      {/* 4. Conflict Resolution Log */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <XCircle className="w-3.5 h-3.5 text-red-500" />
            <span>Unstated Needs & Requirement Conflict Log ({conflicts.length})</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowConflictModal(!showConflictModal)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-red-600 hover:bg-red-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Log Requirement Conflict</span>
          </button>
        }
      >
        {showConflictModal && (
          <form
            onSubmit={handleAddConflict}
            className="mb-4 p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <FormInput
                label="Requirement A Code"
                value={conflictForm.req_a_code}
                onChange={(v) => setConflictForm({ ...conflictForm, req_a_code: v })}
                required
                placeholder="e.g. REQ-ECOM-004"
              />
              <FormInput
                label="Requirement B Code"
                value={conflictForm.req_b_code}
                onChange={(v) => setConflictForm({ ...conflictForm, req_b_code: v })}
                required
                placeholder="e.g. REQ-ECOM-005"
              />
              <div className="sm:col-span-2">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Conflict Description (e.g. coupon stacking precedence violation) <span className="text-red-500">*</span>
                </label>
                <textarea
                  value={conflictForm.conflict_description}
                  onChange={(e) => setConflictForm({ ...conflictForm, conflict_description: e.target.value })}
                  required
                  rows={2}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={savingConflict} label="Log Conflict" />
              <button
                type="button"
                onClick={() => setShowConflictModal(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {conflicts.length === 0 ? (
          <EmptyState message="No requirement conflicts found. Zero open conflicts required for Stage B exit." />
        ) : (
          <div className="space-y-2">
            {conflicts.map((c: any) => (
              <div
                key={c.id}
                className="flex items-start justify-between p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800"
              >
                <div className="flex-1">
                  <div className="flex items-center space-x-2">
                    <span className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                      {c.req_a_code}
                    </span>
                    <span className="text-slate-400">↔</span>
                    <span className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                      {c.req_b_code}
                    </span>
                    {statusBadge(c.status)}
                    <span className="font-mono text-[10px] text-slate-400">{c.qms_id}</span>
                  </div>
                  <div className="text-xs text-slate-700 dark:text-slate-300 mt-1">{c.conflict_description}</div>
                  {c.resolution && (
                    <div className="text-[11px] text-emerald-700 dark:text-emerald-300 mt-1.5 p-2 bg-emerald-50 dark:bg-emerald-950/30 rounded border border-emerald-200 dark:border-emerald-900">
                      <strong>Resolution:</strong> {c.resolution}
                      {c.decided_by_name && <span className="ml-2 italic">— Decided by {c.decided_by_name}</span>}
                    </div>
                  )}
                </div>
                {c.status === 'open' && (
                  <button
                    onClick={() => handleResolveConflict(c.id)}
                    className="px-2.5 py-1 rounded-md bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium cursor-pointer ml-3 shrink-0"
                  >
                    Resolve Decision
                  </button>
                )}
              </div>
            ))}
          </div>
        )}
      </SectionCard>

      {/* 4. Interactive Requirement Dependency Map */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <GitMerge className="w-3.5 h-3.5 text-cyan-600 dark:text-cyan-400" />
            <span>Interactive Requirement Dependency Map</span>
          </span>
        }
      >
        <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
          <div className="text-xs text-slate-500 mb-3">
            Bi-directional graph depicting upstream dependencies and downstream dependents across functional modules.
          </div>
          {dependencyMap?.nodes?.length ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-2.5">
              {dependencyMap.nodes.map((node: any) => (
                <div
                  key={node.code}
                  className="p-2.5 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 text-xs flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="font-mono font-bold text-blue-600 dark:text-blue-400">{node.code}</span>
                      <span className="text-[9px] uppercase font-semibold px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800">
                        {node.type}
                      </span>
                    </div>
                    <div className="font-medium text-slate-800 dark:text-slate-200 mt-1 line-clamp-1">{node.title}</div>
                  </div>

                  <div className="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-[10px] space-y-0.5">
                    <div>
                      <span className="text-slate-400">Depends On: </span>
                      <span className="font-semibold text-slate-700 dark:text-slate-300">
                        {node.depends_on?.length ? node.depends_on.join(', ') : 'None (Root)'}
                      </span>
                    </div>
                    <div>
                      <span className="text-slate-400">Required By: </span>
                      <span className="font-semibold text-indigo-600 dark:text-indigo-400">
                        {node.depended_by?.length ? node.depended_by.join(', ') : 'None (Terminal)'}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="text-center py-4 text-slate-400 text-xs">
              Dependency map nodes loading or no explicit inter-requirement dependencies configured.
            </div>
          )}
        </div>
      </SectionCard>

      {/* 5. Prototype Records */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <Sparkles className="w-3.5 h-3.5 text-amber-500" />
            <span>Interactive Prototypes & Feedback Log ({prototypes.length})</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowProtoModal(!showProtoModal)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add Prototype Record</span>
          </button>
        }
      >
        {showProtoModal && (
          <form
            onSubmit={handleAddProto}
            className="mb-4 p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <FormInput
                label="Prototype Title"
                value={protoForm.title}
                onChange={(v) => setProtoForm({ ...protoForm, title: v })}
                required
                placeholder="e.g. Checkout Simulator v1.0"
              />
              <FormInput
                label="Interactive URL / Link"
                value={protoForm.description_or_link}
                onChange={(v) => setProtoForm({ ...protoForm, description_or_link: v })}
                required
                placeholder="https://prototype.smartqms.local/checkout"
              />
              <FormSelect
                label="Stakeholder Review Outcome"
                value={protoForm.status}
                onChange={(v) => setProtoForm({ ...protoForm, status: v })}
                required
                options={[
                  { value: 'draft', label: 'Draft' },
                  { value: 'accepted', label: 'Accepted by Customer' },
                  { value: 'rejected', label: 'Rejected by Customer (Creates Action Item)' },
                ]}
              />
              <FormInput
                label="Linked Requirements"
                value={protoForm.linked_requirements}
                onChange={(v) => setProtoForm({ ...protoForm, linked_requirements: v })}
                placeholder="e.g. REQ-ECOM-001, REQ-ECOM-006"
              />
              <div className="sm:col-span-2">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Customer Feedback
                </label>
                <textarea
                  value={protoForm.feedback}
                  onChange={(e) => setProtoForm({ ...protoForm, feedback: e.target.value })}
                  rows={2}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                />
              </div>
              {protoForm.status === 'rejected' && (
                <div className="sm:col-span-2">
                  <label className="block text-[11px] font-medium text-amber-700 dark:text-amber-300 mb-1">
                    Rejection Open Item / Required Design Change <span className="text-red-500">*</span>
                  </label>
                  <textarea
                    value={protoForm.rejection_open_item}
                    onChange={(e) => setProtoForm({ ...protoForm, rejection_open_item: e.target.value })}
                    required
                    rows={2}
                    className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-amber-300 dark:border-amber-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-amber-500"
                    placeholder="Specify open item or requirement modification triggered by prototype rejection."
                  />
                </div>
              )}
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={savingProto} label="Save Prototype" />
              <button
                type="button"
                onClick={() => setShowProtoModal(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {prototypes.length === 0 ? (
          <EmptyState message="No prototype records created yet." />
        ) : (
          <div className="space-y-2.5">
            {prototypes.map((proto: any) => (
              <div
                key={proto.id}
                className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="font-mono text-[11px] font-semibold text-amber-600 dark:text-amber-400">
                        {proto.qms_id || `AMS-ECOM-ELI-${String(proto.id).padStart(4, '0')}`}
                      </span>
                      <span className="text-xs font-bold text-slate-900 dark:text-slate-100">{proto.title}</span>
                      {statusBadge(proto.status)}
                    </div>
                    <div className="text-[11px] text-blue-600 dark:text-blue-400 mt-0.5 font-mono">
                      {proto.description_or_link}
                    </div>
                    <div className="text-xs text-slate-600 dark:text-slate-400 mt-1">{proto.feedback}</div>
                    {proto.rejection_open_item && (
                      <div className="mt-2 p-2 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 rounded text-xs text-amber-900 dark:text-amber-200">
                        <strong>Open Item from Rejection:</strong> {proto.rejection_open_item}
                      </div>
                    )}
                  </div>
                  <div className="text-[10px] text-slate-400">{fmt(proto.created_at)}</div>
                </div>
              </div>
            ))}
          </div>
        )}
      </SectionCard>

      {/* Lint Findings Inspector Modal (Signature Add-on 3) */}
      {inspectingLint && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
              <div className="flex items-center space-x-2">
                <Sparkles className="w-5 h-5 text-purple-600" />
                <div>
                  <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                    Requirement Clarity & Quality Linter
                  </h3>
                  <div className="text-[11px] text-slate-500 font-mono">
                    {inspectingLint.req.qms_id || inspectingLint.req.requirement_code}: {inspectingLint.req.title}
                  </div>
                </div>
              </div>
              <button
                onClick={() => setInspectingLint(null)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 text-sm cursor-pointer"
              >
                ✕
              </button>
            </div>

            {/* Score Card */}
            {inspectingLint.result && (
              <div
                className={`p-4 rounded-xl border flex items-center justify-between ${
                  inspectingLint.result.clarity_score >= 70
                    ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-300 dark:border-emerald-800'
                    : 'bg-rose-50 dark:bg-rose-950/30 border-rose-300 dark:border-rose-800'
                }`}
              >
                <div>
                  <div className="text-xs font-semibold text-slate-600 dark:text-slate-400 uppercase tracking-wider">
                    Clarity Score
                  </div>
                  <div
                    className={`text-2xl font-black ${
                      inspectingLint.result.clarity_score >= 70
                        ? 'text-emerald-700 dark:text-emerald-300'
                        : 'text-rose-700 dark:text-rose-300'
                    }`}
                  >
                    {inspectingLint.result.clarity_score}{' '}
                    <span className="text-sm font-normal text-slate-400">/ 100</span>
                  </div>
                  <div className="text-[11px] mt-0.5 text-slate-600 dark:text-slate-400">
                    {inspectingLint.result.clarity_score >= 70
                      ? '✓ Meets minimum review readiness threshold (70/100)'
                      : '⚠ Below threshold (70/100). Can still enter review, but findings attached to review record.'}
                  </div>
                </div>
                <div className="text-right">
                  <span
                    className={`px-2.5 py-1 rounded-full text-xs font-bold uppercase tracking-wider ${
                      inspectingLint.result.clarity_score >= 70
                        ? 'bg-emerald-200 dark:bg-emerald-800 text-emerald-900 dark:text-emerald-100'
                        : 'bg-rose-200 dark:bg-rose-800 text-rose-900 dark:text-rose-100'
                    }`}
                  >
                    {inspectingLint.result.clarity_score >= 70 ? 'Pass' : 'Action Required'}
                  </span>
                  <div className="text-[10px] text-slate-500 mt-1">
                    Total Deductions: -{inspectingLint.result.penalties_total} pts
                  </div>
                </div>
              </div>
            )}

            {/* Statement text display */}
            <div className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 text-xs">
              <div className="text-[10px] font-semibold text-slate-500 uppercase tracking-wider mb-1">
                Evaluated Statement
              </div>
              <p className="text-slate-800 dark:text-slate-200 leading-relaxed font-serif">
                "{inspectingLint.req.statement || inspectingLint.req.description}"
              </p>
            </div>

            {/* Findings list */}
            <div>
              <div className="text-xs font-bold text-slate-900 dark:text-slate-100 mb-2 flex items-center justify-between">
                <span>Rule Findings ({inspectingLint.result?.findings?.length || 0})</span>
                <span className="text-[10px] font-normal text-slate-500">9 deterministic rules evaluated</span>
              </div>

              {!inspectingLint.result || inspectingLint.result.findings.length === 0 ? (
                <div className="p-4 rounded-lg bg-emerald-50 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-900 text-center text-xs text-emerald-800 dark:text-emerald-200">
                  ✓ Zero lint findings detected! This requirement demonstrates pristine clarity, objective testable criteria, and valid quantification.
                </div>
              ) : (
                <div className="space-y-2.5">
                  {inspectingLint.result.findings.map((f, i) => (
                    <div
                      key={i}
                      className="p-3 rounded-lg border bg-white dark:bg-slate-950 border-slate-200 dark:border-slate-800 shadow-xs space-y-1.5"
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <span
                            className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase ${
                              f.severity === 'Critical'
                                ? 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                                : f.severity === 'High'
                                ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                                : 'bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300'
                            }`}
                          >
                            {f.severity}
                          </span>
                          <span className="text-xs font-semibold text-slate-900 dark:text-slate-100">
                            {f.rule_name}
                          </span>
                          <span className="text-[10px] font-mono text-slate-400">[{f.field}]</span>
                        </div>
                        <span className="text-xs font-bold text-rose-600 dark:text-rose-400">
                          -{f.penalty} pts
                        </span>
                      </div>

                      <p className="text-[11px] text-slate-600 dark:text-slate-400">{f.explanation}</p>

                      {f.exact_matches && f.exact_matches.length > 0 && (
                        <div className="flex flex-wrap items-center gap-1 pt-1">
                          <span className="text-[10px] text-slate-400 mr-1">Triggered terms:</span>
                          {f.exact_matches.map((term, tIdx) => (
                            <span
                              key={tIdx}
                              className="px-1.5 py-0.5 rounded font-mono text-[10px] font-bold bg-amber-100 dark:bg-amber-950 text-amber-900 dark:text-amber-200 border border-amber-300 dark:border-amber-700"
                            >
                              "{term}"
                            </span>
                          ))}
                        </div>
                      )}

                      {f.snippet && (
                        <div className="text-[10px] text-slate-500 font-mono bg-slate-50 dark:bg-slate-900 p-1.5 rounded border border-slate-200 dark:border-slate-800 mt-1">
                          {f.snippet}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-slate-200 dark:border-slate-800">
              <button
                type="button"
                onClick={async () => {
                  try {
                    const fresh = await api.lintRDMRequirement(workflowId, inspectingLint.req.id);
                    setInspectingLint({ req: inspectingLint.req, result: fresh, loading: false });
                    await fetchHealthAndCandidates();
                    onRefresh();
                  } catch (e: any) {
                    alert(`Failed to re-lint: ${e.message}`);
                  }
                }}
                className="flex items-center space-x-1.5 px-3 py-1.5 rounded bg-purple-600 hover:bg-purple-700 text-white text-xs font-medium cursor-pointer"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Re-evaluate Linter</span>
              </button>
              <button
                type="button"
                onClick={() => setInspectingLint(null)}
                className="px-3 py-1.5 rounded border border-slate-300 dark:border-slate-700 text-xs font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-100 cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

// ─── Assumptions & Risks Tab ──────────────────────────────────────────────────

function AssumptionsRisksTab({
  workflowId,
  assumptionsRisks,
  providers,
  onRefresh,
  userRole,
}: {
  workflowId: number;
  assumptionsRisks: any[];
  providers: any[];
  onRefresh: () => void;
  userRole: string;
}) {
  const [showForm, setShowForm] = useState(false);
  const [arForm, setArForm] = useState({
    record_type: 'assumption',
    description: '',
    impact: '',
    mitigation: '',
    communicated_to_provider_id: providers.length > 0 ? String(providers[0].id) : '',
  });
  const [saving, setSaving] = useState(false);
  const [actionErr, setActionErr] = useState<string | null>(null);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    setActionErr(null);
    setSaving(true);
    try {
      await api.createRDMAssumptionRisk(workflowId, {
        ...arForm,
        communicated_to_provider_id: arForm.communicated_to_provider_id
          ? Number(arForm.communicated_to_provider_id)
          : undefined,
      });
      setShowForm(false);
      setArForm({
        record_type: 'assumption',
        description: '',
        impact: '',
        mitigation: '',
        communicated_to_provider_id: providers.length > 0 ? String(providers[0].id) : '',
      });
      onRefresh();
    } catch (err: any) {
      setActionErr(err.message || 'Failed to save record.');
    } finally {
      setSaving(false);
    }
  };

  const handleCommunicate = async (id: number) => {
    setActionErr(null);
    try {
      await api.communicateRDMAssumptionRisk(workflowId, id);
      onRefresh();
    } catch (err: any) {
      setActionErr(err.message || 'Failed to communicate assumption/risk.');
    }
  };

  const handleAcknowledge = async (id: number) => {
    setActionErr(null);
    try {
      await api.acknowledgeRDMAssumptionRisk(workflowId, id);
      onRefresh();
    } catch (err: any) {
      setActionErr(err.message || 'Failed to acknowledge assumption/risk.');
    }
  };

  return (
    <div className="space-y-4">
      {actionErr && (
        <div className="p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-800 dark:text-red-200 flex items-start justify-between">
          <span>{actionErr}</span>
          <button onClick={() => setActionErr(null)} className="font-bold text-red-600">✕</button>
        </div>
      )}

      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
            <span>Assumptions and Risks Register ({assumptionsRisks.length})</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowForm(!showForm)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Add Assumption / Risk</span>
          </button>
        }
      >
        {showForm && (
          <form
            onSubmit={handleAdd}
            className="mb-4 p-3.5 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3"
          >
            <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
              <FormSelect
                label="Type"
                value={arForm.record_type}
                onChange={(v) => setArForm({ ...arForm, record_type: v })}
                required
                options={[
                  { value: 'assumption', label: 'Assumption' },
                  { value: 'risk', label: 'Risk' },
                ]}
              />
              <FormSelect
                label="Communicate To Provider"
                value={arForm.communicated_to_provider_id}
                onChange={(v) => setArForm({ ...arForm, communicated_to_provider_id: v })}
                options={providers.map((p) => ({ value: String(p.id), label: `${p.name} (${p.organization})` }))}
              />
              <FormInput
                label="Impact Summary"
                value={arForm.impact}
                onChange={(v) => setArForm({ ...arForm, impact: v })}
                placeholder="Business/Technical impact"
              />
              <div className="sm:col-span-3">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Description <span className="text-red-500">*</span>
                </label>
                <textarea
                  value={arForm.description}
                  onChange={(e) => setArForm({ ...arForm, description: e.target.value })}
                  required
                  rows={2}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  placeholder="Detail assumption or risk regarding payment SLA, inventory locking, etc."
                />
              </div>
              <div className="sm:col-span-3">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">
                  Mitigation Action
                </label>
                <input
                  type="text"
                  value={arForm.mitigation}
                  onChange={(e) => setArForm({ ...arForm, mitigation: e.target.value })}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
                  placeholder="Mitigation or fallback architecture"
                />
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={saving} label="Save Record" />
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="text-xs text-slate-500 hover:text-slate-700 dark:hover:text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {assumptionsRisks.length === 0 ? (
          <EmptyState message="No assumptions or risks documented. All assumptions & risks must be recorded and communicated prior to baseline." />
        ) : (
          <div className="space-y-2">
            {assumptionsRisks.map((ar: any) => {
              const isCommunicated = Boolean(ar.communicated_on);
              const isAcknowledged = Boolean(ar.acknowledged_at);
              return (
                <div
                  key={ar.id}
                  className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3"
                >
                  <div className="flex-1">
                    <div className="flex items-center space-x-2">
                      <span className="font-mono text-[11px] font-semibold text-blue-600 dark:text-blue-400">
                        {ar.qms_id || `AMS-ECOM-ELI-${String(ar.id).padStart(4, '0')}`}
                      </span>
                      <span
                        className={`text-[10px] px-2 py-0.5 rounded font-bold uppercase ${
                          ar.record_type === 'risk'
                            ? 'bg-rose-100 dark:bg-rose-950/40 text-rose-800 dark:text-rose-200 border border-rose-300'
                            : 'bg-sky-100 dark:bg-sky-950/40 text-sky-800 dark:text-sky-200 border border-sky-300'
                        }`}
                      >
                        {ar.record_type}
                      </span>
                      {isAcknowledged ? (
                        <span className="text-[10px] px-2 py-0.5 rounded border bg-green-100 dark:bg-green-950/40 text-green-800 dark:text-green-200 border-green-200 font-semibold flex items-center space-x-1">
                          <CheckCircle className="w-3 h-3" />
                          <span>Acknowledged by Provider</span>
                        </span>
                      ) : isCommunicated ? (
                        <span className="text-[10px] px-2 py-0.5 rounded border bg-blue-100 dark:bg-blue-950/40 text-blue-800 dark:text-blue-200 border-blue-200 font-semibold flex items-center space-x-1">
                          <Send className="w-3 h-3" />
                          <span>Communicated to Provider</span>
                        </span>
                      ) : (
                        <span className="text-[10px] px-2 py-0.5 rounded border bg-amber-100 dark:bg-amber-950/40 text-amber-800 dark:text-amber-200 border-amber-200 font-semibold">
                          Draft / Uncommunicated
                        </span>
                      )}
                    </div>
                    <div className="text-xs text-slate-800 dark:text-slate-200 font-medium mt-1">{ar.description}</div>
                    {(ar.impact || ar.mitigation) && (
                      <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-1 flex flex-wrap gap-x-3">
                        {ar.impact && <span><strong>Impact:</strong> {ar.impact}</span>}
                        {ar.mitigation && <span><strong>Mitigation:</strong> {ar.mitigation}</span>}
                      </div>
                    )}
                    <div className="text-[10px] text-slate-400 mt-1">
                      {ar.communicated_to_provider_name && `Provider: ${ar.communicated_to_provider_name}`}
                      {ar.communicated_on && ` · Communicated: ${fmt(ar.communicated_on)}`}
                      {ar.acknowledged_at && ` · Acknowledged: ${fmt(ar.acknowledged_at)}`}
                    </div>
                  </div>

                  <div className="flex items-center space-x-2 shrink-0">
                    {!isCommunicated && (
                      <button
                        onClick={() => handleCommunicate(ar.id)}
                        className="px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
                      >
                        Communicate (PM)
                      </button>
                    )}
                    {isCommunicated && !isAcknowledged && (
                      <button
                        onClick={() => handleAcknowledge(ar.id)}
                        className="px-2.5 py-1 rounded bg-green-600 hover:bg-green-700 text-white text-xs font-medium cursor-pointer"
                      >
                        Acknowledge
                      </button>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </SectionCard>

    </div>
  );
}

// ─── Stage B Exit & Baseline Tab ──────────────────────────────────────────────

function BaselineTab({
  workflowId,
  baselines,
  coverageWarnings,
  requirements,
  conflicts,
  assumptionsRisks,
  checklistGroups,
  onRefresh,
}: {
  workflowId: number;
  baselines: any[];
  coverageWarnings: any;
  requirements: any[];
  conflicts: any[];
  assumptionsRisks: any[];
  checklistGroups: any[];
  onRefresh: () => void;
}) {
  const [showSignModal, setShowSignModal] = useState(false);
  const [baselineForm, setBaselineForm] = useState({
    version_label: 'v1.0',
    signed_by_customer: 'Sarah Jenkins (Acme VP of Product)',
  });
  const [sealing, setSealing] = useState(false);
  const [sealError, setSealError] = useState<string | null>(null);
  const [sealSuccess, setSealSuccess] = useState<string | null>(null);

  // Snapshot modal
  const [viewSnapshot, setViewSnapshot] = useState<any | null>(null);

  // Compute gating refusal criteria
  const checklistItems = checklistGroups.flatMap((g) => g.items || []);
  const checklistTotal = checklistItems.length;
  const checklistSigned = checklistItems.filter((i: any) => Boolean(i.signed_at)).length;
  const checklistComplete = checklistTotal > 0 && checklistSigned === checklistTotal;

  const openConflicts = conflicts.filter((c: any) => c.status === 'open').length;
  const conflictsOk = openConflicts === 0;

  const uncommunicatedAR = assumptionsRisks.filter((a: any) => !a.communicated_on).length;
  const assumptionsOk = uncommunicatedAR === 0 && assumptionsRisks.length > 0;

  const unsourcedReqs = requirements.filter(
    (r: any) => !r.source_reference && !r.source_provider_id && !r.source_session_id
  ).length;
  const sourcedOk = unsourcedReqs === 0 && requirements.length > 0;

  const allRefusalChecksPass = checklistComplete && conflictsOk && assumptionsOk && sourcedOk;

  const handleSealBaseline = async (e: React.FormEvent) => {
    e.preventDefault();
    setSealError(null);
    setSealSuccess(null);
    setSealing(true);
    try {
      const res = await api.createRDMBaseline(workflowId, baselineForm);
      setSealSuccess(`SRS Baseline ${res.version_label} successfully created and sealed with SHA-256 hash.`);
      setShowSignModal(false);
      onRefresh();
      setTimeout(() => setSealSuccess(null), 5000);
    } catch (err: any) {
      setSealError(err.message || 'Customer sign-off refused. Check gating prerequisites.');
    } finally {
      setSealing(false);
    }
  };

  return (
    <div className="space-y-5">
      {sealError && (
        <div className="p-3 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-800 dark:text-red-200 flex items-start justify-between">
          <div className="flex items-start space-x-2">
            <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
            <span>{sealError}</span>
          </div>
          <button onClick={() => setSealError(null)} className="font-bold ml-2 text-red-600 cursor-pointer">
            ✕
          </button>
        </div>
      )}

      {sealSuccess && (
        <div className="p-3 bg-green-50 dark:bg-green-950/40 border border-green-200 dark:border-green-800 rounded-lg text-xs text-green-800 dark:text-green-200 flex items-start justify-between">
          <div className="flex items-start space-x-2">
            <CheckCircle className="w-4 h-4 text-green-600 shrink-0 mt-0.5" />
            <span>{sealSuccess}</span>
          </div>
          <button onClick={() => setSealSuccess(null)} className="font-bold ml-2 text-green-600 cursor-pointer">
            ✕
          </button>
        </div>
      )}

      {/* 1. Pre-baseline Coverage Warnings Banner */}
      {coverageWarnings && (
        <div className="p-4 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm space-y-2">
          <div className="flex items-center space-x-2">
            <Shield className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider">
              Pre-Baseline Traceability & Coverage Audit
            </h3>
          </div>

          {coverageWarnings.warnings && coverageWarnings.warnings.length > 0 ? (
            <div className="p-3 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 rounded-lg space-y-1">
              {coverageWarnings.warnings.map((w: string, idx: number) => (
                <div key={idx} className="text-xs text-amber-800 dark:text-amber-200 flex items-start space-x-2">
                  <AlertTriangle className="w-3.5 h-3.5 text-amber-600 shrink-0 mt-0.5" />
                  <span>{w}</span>
                </div>
              ))}
            </div>
          ) : (
            <div className="p-2.5 bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-800 rounded-lg text-xs text-green-800 dark:text-green-200 flex items-center space-x-2">
              <CheckCircle className="w-4 h-4 text-green-600 shrink-0" />
              <span>All mandatory providers consulted and all structured needs traced to requirements.</span>
            </div>
          )}
        </div>
      )}

      {/* 2. 4 Refusal Check Gating Cards */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <CheckSquare className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span>Customer Sign-Off Refusal Check Gating Matrix</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowSignModal(true)}
            disabled={!allRefusalChecksPass}
            title={!allRefusalChecksPass ? 'All 4 refusal criteria must pass before customer sign-off' : 'Seal immutable baseline'}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-green-600 hover:bg-green-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-semibold shadow-sm transition-colors cursor-pointer"
          >
            <Shield className="w-3.5 h-3.5" />
            <span>Seal Customer Baseline</span>
          </button>
        }
      >
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-3">
          <div className={`p-3 rounded-lg border text-xs ${checklistComplete ? 'bg-green-50 dark:bg-green-950/20 border-green-200 text-green-900 dark:text-green-200' : 'bg-red-50 dark:bg-red-950/20 border-red-200 text-red-900 dark:text-red-200'}`}>
            <div className="flex items-center space-x-1.5 font-bold mb-1">
              {checklistComplete ? <CheckCircle className="w-4 h-4 text-green-600" /> : <XCircle className="w-4 h-4 text-red-600" />}
              <span>1. Checklist 100% Signed</span>
            </div>
            <div>{checklistSigned} of {checklistTotal} items signed</div>
            {!checklistComplete && <div className="text-[10px] text-red-600 mt-1">Refusal reason: Checklist items pending signature.</div>}
          </div>

          <div className={`p-3 rounded-lg border text-xs ${conflictsOk ? 'bg-green-50 dark:bg-green-950/20 border-green-200 text-green-900 dark:text-green-200' : 'bg-red-50 dark:bg-red-950/20 border-red-200 text-red-900 dark:text-red-200'}`}>
            <div className="flex items-center space-x-1.5 font-bold mb-1">
              {conflictsOk ? <CheckCircle className="w-4 h-4 text-green-600" /> : <XCircle className="w-4 h-4 text-red-600" />}
              <span>2. Zero Open Conflicts</span>
            </div>
            <div>{openConflicts} open conflicts</div>
            {!conflictsOk && <div className="text-[10px] text-red-600 mt-1">Refusal reason: Unresolved coupon or logic conflicts.</div>}
          </div>

          <div className={`p-3 rounded-lg border text-xs ${assumptionsOk ? 'bg-green-50 dark:bg-green-950/20 border-green-200 text-green-900 dark:text-green-200' : 'bg-red-50 dark:bg-red-950/20 border-red-200 text-red-900 dark:text-red-200'}`}>
            <div className="flex items-center space-x-1.5 font-bold mb-1">
              {assumptionsOk ? <CheckCircle className="w-4 h-4 text-green-600" /> : <XCircle className="w-4 h-4 text-red-600" />}
              <span>3. Assumptions Communicated</span>
            </div>
            <div>{uncommunicatedAR} uncommunicated records</div>
            {!assumptionsOk && <div className="text-[10px] text-red-600 mt-1">Refusal reason: Assumptions/risks not communicated to provider.</div>}
          </div>

          <div className={`p-3 rounded-lg border text-xs ${sourcedOk ? 'bg-green-50 dark:bg-green-950/20 border-green-200 text-green-900 dark:text-green-200' : 'bg-red-50 dark:bg-red-950/20 border-red-200 text-red-900 dark:text-red-200'}`}>
            <div className="flex items-center space-x-1.5 font-bold mb-1">
              {sourcedOk ? <CheckCircle className="w-4 h-4 text-green-600" /> : <XCircle className="w-4 h-4 text-red-600" />}
              <span>4. 100% Reqs Sourced</span>
            </div>
            <div>{unsourcedReqs} unsourced requirements</div>
            {!sourcedOk && <div className="text-[10px] text-red-600 mt-1">Refusal reason: Every requirement must trace to provider or session.</div>}
          </div>
        </div>

        {showSignModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-2xl max-w-md w-full p-5 space-y-4">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-2.5">
                <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
                  <Shield className="w-4 h-4 text-green-600" />
                  <span>Seal Immutable SRS Baseline</span>
                </h3>
                <button
                  onClick={() => setShowSignModal(false)}
                  className="text-slate-400 hover:text-slate-600 text-sm cursor-pointer"
                >
                  ✕
                </button>
              </div>

              <div className="text-xs text-slate-600 dark:text-slate-400">
                Signing creates a permanent cryptographic snapshot of all requirements. Once baselined, requirements become immutable and can only be modified via formal Stage E Change Requests.
              </div>

              <form onSubmit={handleSealBaseline} className="space-y-3">
                <FormInput
                  label="Baseline Version Label"
                  value={baselineForm.version_label}
                  onChange={(v) => setBaselineForm({ ...baselineForm, version_label: v })}
                  required
                  placeholder="e.g. v1.0"
                />
                <FormInput
                  label="Signed by Customer Representative"
                  value={baselineForm.signed_by_customer}
                  onChange={(v) => setBaselineForm({ ...baselineForm, signed_by_customer: v })}
                  required
                  placeholder="e.g. Sarah Jenkins (Acme VP of Product)"
                />

                <div className="flex items-center justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                  <button
                    type="button"
                    onClick={() => setShowSignModal(false)}
                    className="px-3 py-1.5 rounded text-xs text-slate-600 cursor-pointer"
                  >
                    Cancel
                  </button>
                  <SubmitButton loading={sealing} label="Sign & Seal Baseline" />
                </div>
              </form>
            </div>
          </div>
        )}
      </SectionCard>

      {/* 3. Sealed SRS Baselines History */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <Shield className="w-3.5 h-3.5 text-green-600 dark:text-green-400" />
            <span>Sealed SRS Baselines Archive ({baselines.length})</span>
          </span>
        }
      >
        {baselines.length === 0 ? (
          <EmptyState message="No sealed SRS baselines in repository yet." />
        ) : (
          <div className="space-y-3">
            {baselines.map((bl: any) => (
              <div
                key={bl.id}
                className="p-3.5 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3"
              >
                <div>
                  <div className="flex items-center space-x-2">
                    <span className="font-mono text-xs font-bold text-green-700 dark:text-green-300">
                      {bl.version_label}
                    </span>
                    <span className="font-mono text-[11px] font-semibold text-blue-600">
                      {bl.qms_id || `AMS-ECOM-BSL-${String(bl.id).padStart(4, '0')}`}
                    </span>
                    <span className="text-[10px] px-2 py-0.5 rounded font-bold bg-green-100 dark:bg-green-950/40 text-green-800 dark:text-green-200 border border-green-300">
                      Immutable / Sealed
                    </span>
                  </div>
                  <div className="text-xs text-slate-700 dark:text-slate-300 mt-1">
                    Signed by customer: <strong>{bl.signed_by_customer}</strong> at {fmt(bl.signed_at || bl.created_at)}
                  </div>
                  {bl.content_hash && (
                    <div className="font-mono text-[10px] text-slate-500 dark:text-slate-400 mt-1 flex items-center space-x-1">
                      <span>SHA-256 Digest:</span>
                      <span className="text-slate-700 dark:text-slate-300 font-semibold">{bl.content_hash}</span>
                    </div>
                  )}
                </div>

                {bl.snapshot_json && (
                  <button
                    onClick={() => {
                      try {
                        setViewSnapshot(JSON.parse(bl.snapshot_json));
                      } catch {
                        setViewSnapshot(bl.snapshot_json);
                      }
                    }}
                    className="text-xs px-2.5 py-1 rounded border border-slate-300 dark:border-slate-700 hover:bg-white dark:hover:bg-slate-900 text-slate-700 dark:text-slate-300 shrink-0 cursor-pointer"
                  >
                    View Snapshot
                  </button>
                )}
              </div>
            ))}
          </div>
        )}

        {viewSnapshot && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
            <div className="bg-white dark:bg-slate-900 rounded-xl border border-slate-200 dark:border-slate-800 shadow-2xl max-w-3xl w-full max-h-[80vh] overflow-y-auto p-5 space-y-3">
              <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-2">
                <h3 className="text-sm font-bold text-slate-900 dark:text-slate-100">
                  SRS Baseline Snapshot Payload
                </h3>
                <button
                  onClick={() => setViewSnapshot(null)}
                  className="text-slate-400 hover:text-slate-600 text-sm cursor-pointer"
                >
                  ✕
                </button>
              </div>
              <pre className="p-3 bg-slate-950 text-emerald-400 rounded-lg text-[11px] font-mono overflow-x-auto max-h-[60vh]">
                {JSON.stringify(viewSnapshot, null, 2)}
              </pre>
            </div>
          </div>
        )}
      </SectionCard>

    </div>
  );
}

// ─── Review Checklist Tab ─────────────────────────────────────────────────────

const CHECKLIST_GROUPS = [
  {
    group: 'Content',
    items: [
      'Each requirement is uniquely identified with a code',
      'Requirements are stated in clear, unambiguous language',
      'Acceptance criteria are defined for each requirement',
      'Requirements reference relevant business objectives',
    ],
  },
  {
    group: 'Consistency',
    items: [
      'No two requirements conflict with each other',
      'Requirements are consistent with the project scope',
      'Terms and definitions are used consistently throughout',
    ],
  },
  {
    group: 'Non-functional',
    items: [
      'Performance, security, and reliability requirements are specified',
      'Non-functional requirements are measurable and verifiable',
    ],
  },
  {
    group: 'Completeness',
    items: [
      'All stakeholder needs have been captured',
      'All assumptions and risks have been documented',
      'Requirements cover all relevant use cases and scenarios',
    ],
  },
  {
    group: 'Sign-off',
    items: [
      'Customer has reviewed and acknowledged the requirements',
      'Quality Manager has approved the SRS baseline',
    ],
  },
];

function ChecklistTab({ workflowId }: { workflowId: number }) {
  const [checklistGroups, setChecklistGroups] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [signingId, setSigningId] = useState<number | null>(null);
  const [signNotes, setSignNotes] = useState('');
  const [signing, setSigning] = useState(false);

  const loadChecklist = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.getRDMChecklist(workflowId);
      setChecklistGroups(data || []);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [workflowId]);

  useEffect(() => {
    loadChecklist();
  }, [loadChecklist]);

  const handleSign = async (item: any) => {
    setError(null);
    setSuccess(null);
    setSigning(true);
    try {
      const res = await api.signRDMChecklistItem(workflowId, item.id, {
        notes: signNotes || undefined,
      });
      setSuccess(`Signed "${res.item_code}" as ${res.signed_by_name} (${res.signed_by_role})`);
      setSigningId(null);
      setSignNotes('');
      await loadChecklist();
      setTimeout(() => setSuccess(null), 4000);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSigning(false);
    }
  };

  if (loading) return <div className="py-8 text-center text-slate-400 text-xs">Loading review checklist…</div>;

  return (
    <div className="space-y-4">
      <div className="p-3 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 rounded-lg text-xs text-amber-800 dark:text-amber-200 flex items-start space-x-2">
        <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-amber-600" />
        <div>
          <strong>Separation of Duties Enforced:</strong> Authors of a requirement cannot sign review items or analyze their own requirements. Signatures are permanently recorded on the server with reviewer name, role, and ISO-8601 timestamp.
        </div>
      </div>

      {error && (
        <div className="p-3 bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800 rounded-lg text-xs text-red-800 dark:text-red-200 flex items-start justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="font-bold ml-2 cursor-pointer">✕</button>
        </div>
      )}

      {success && (
        <div className="p-3 bg-green-50 dark:bg-green-950/30 border border-green-200 dark:border-green-800 rounded-lg text-xs text-green-800 dark:text-green-200 flex items-start justify-between">
          <span>{success}</span>
          <button onClick={() => setSuccess(null)} className="font-bold ml-2 cursor-pointer">✕</button>
        </div>
      )}

      {checklistGroups.length === 0 ? (
        <EmptyState message="No checklist items found." />
      ) : (
        checklistGroups.map((group) => (
          <SectionCard key={group.group_name} title={group.group_name}>
            <div className="space-y-2">
              {group.items.map((item: any) => {
                const sig = item.signed_at;
                const isSigning = signingId === item.id;
                return (
                  <div key={item.id} className="flex items-start justify-between p-2.5 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                    <div className="flex items-start space-x-2.5 flex-1 min-w-0">
                      {sig ? (
                        <CheckCircle className="w-4 h-4 text-green-500 shrink-0 mt-0.5" />
                      ) : (
                        <Circle className="w-4 h-4 text-slate-300 dark:text-slate-600 shrink-0 mt-0.5" />
                      )}
                      <div className="min-w-0 flex-1">
                        <div className="flex items-center space-x-2">
                          <span className="font-mono text-[10px] px-1.5 py-0.5 bg-slate-200 dark:bg-slate-800 rounded text-slate-700 dark:text-slate-300 font-semibold">
                            {item.item_code}
                          </span>
                          <span className="text-xs text-slate-700 dark:text-slate-300 font-medium">
                            {item.item_text}
                          </span>
                        </div>
                        {sig && (
                          <div className="text-[10px] text-green-700 dark:text-green-400 mt-1 flex flex-wrap gap-x-2">
                            <span>Signed by <strong>{item.signed_by_name}</strong> ({item.signed_by_role})</span>
                            <span>at {fmt(item.signed_at)}</span>
                            {item.notes && <span className="italic text-slate-500 dark:text-slate-400">"{item.notes}"</span>}
                          </div>
                        )}
                      </div>
                    </div>
                    {!sig && (
                      <div className="ml-3 shrink-0">
                        {isSigning ? (
                          <div className="flex items-center space-x-1.5">
                            <input
                              value={signNotes}
                              onChange={(e) => setSignNotes(e.target.value)}
                              placeholder="Optional notes…"
                              aria-label="Notes"
                              className="px-2 py-1 border border-slate-300 dark:border-slate-700 rounded text-[11px] bg-white dark:bg-slate-950 text-slate-800 dark:text-slate-200 w-36 focus:outline-none focus:ring-1 focus:ring-blue-500"
                            />
                            <button
                              onClick={() => handleSign(item)}
                              disabled={signing}
                              className="px-2.5 py-1 rounded bg-blue-600 text-white text-[11px] font-medium hover:bg-blue-700 disabled:opacity-50 cursor-pointer"
                            >
                              {signing ? '…' : 'Confirm'}
                            </button>
                            <button
                              onClick={() => { setSigningId(null); setSignNotes(''); }}
                              className="px-2 py-1 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 text-[11px] hover:bg-slate-200 cursor-pointer"
                            >
                              ✕
                            </button>
                          </div>
                        ) : (
                          <button
                            onClick={() => { setSigningId(item.id); setSignNotes(''); }}
                            className="px-2.5 py-1 rounded-md bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800 text-[11px] font-medium hover:bg-blue-100 transition-colors cursor-pointer"
                          >
                            Sign Item
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </SectionCard>
        ))
      )}
    </div>
  );
}

// ─── Analysis & Estimation Tab ────────────────────────────────────────────────

function AnalysisTab({
  workflowId,
  requirements,
  analysisFlags,
  estimation,
  onRefresh,
  userRole,
}: {
  workflowId: number;
  requirements: any[];
  analysisFlags: any[];
  estimation: any;
  onRefresh: () => void;
  userRole: string;
}) {
  const [stageCDocs, setStageCDocs] = useState<any[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const [showDocForm, setShowDocForm] = useState(false);
  const [docForm, setDocForm] = useState({
    doc_type: 'tech_arch_doc',
    title: '',
    version_label: 'v1.0',
    owner_name: '',
    owner_role: 'Technical Architect',
    link_or_ref: '',
  });

  // Estimation state
  const [estimationForm, setEstimationForm] = useState({
    method: 'three-point',
    assumptions: '',
    optimistic_effort: '25',
    most_likely_effort: '35',
    pessimistic_effort: '55',
    contingency_percent: '15',
    requirements_effort: '4',
    design_effort: '6',
    development_effort: '16',
    testing_effort: '8',
    review_effort: '3',
    management_effort: '3',
    schedule_weeks: '8',
    cost_impact: '45000',
    conflict_flag: false,
    conflicts_with_projects: '',
    mitigation: '',
  });
  const [showEstForm, setShowEstForm] = useState(false);
  const [showReviseForm, setShowReviseForm] = useState(false);
  const [showCEODecisionModal, setShowCEODecisionModal] = useState(false);
  const [ceoDecision, setCeoDecision] = useState<'Approved' | 'Approved with conditions' | 'Rejected'>('Approved');
  const [ceoComments, setCeoComments] = useState('');
  const [comparisonData, setComparisonData] = useState<any>(null);

  // PM Variance state
  const [showVarianceForm, setShowVarianceForm] = useState(false);
  const [varianceForm, setVarianceForm] = useState({
    actual_effort: '',
    actual_cost: '',
    actual_schedule_weeks: '',
    variance_explanation: '',
  });

  const [saving, setSaving] = useState(false);

  const normRole = (userRole || '').toLowerCase().replace(/[\s_-]+/g, '');
  const canSubmitEstimation = ['cdo', 'chiefdeliveryofficer', 'qualitymanager', 'admin'].includes(normRole);
  const canApproveEstimation = ['ceo', 'chiefexecutiveofficer', 'admin'].includes(normRole);
  const canAttachArchDoc = ['technicalarchitect', 'architect', 'admin'].includes(normRole);
  const canAttachTestPlan = ['testmanager', 'qa_lead', 'tester', 'admin'].includes(normRole);
  const canUpdateVariance = ['projectmanager', 'qualitymanager', 'deliveryhead', 'admin'].includes(normRole);

  const loadStageCDocs = useCallback(async () => {
    setLoadingDocs(true);
    try {
      const docs = await api.getRDMStageCDocuments(workflowId);
      setStageCDocs(docs);
    } catch (e) {
      console.error('Failed to load Stage C documents', e);
    } finally {
      setLoadingDocs(false);
    }
  }, [workflowId]);

  useEffect(() => {
    loadStageCDocs();
  }, [loadStageCDocs]);

  useEffect(() => {
    if (estimation?.id && estimation?.parent_estimation_id) {
      api.getRDMEstimationComparison(workflowId, estimation.id)
        .then(setComparisonData)
        .catch(() => setComparisonData(null));
    }
  }, [workflowId, estimation]);

  const getFlagForReq = (reqId: number) => analysisFlags.find((f: any) => f.requirement_id === reqId);

  const handleToggleFlag = async (reqId: number, field: string, currentVal: boolean | null) => {
    const existing = getFlagForReq(reqId);
    const newVal = currentVal === true ? false : true;
    let reason = existing?.unmet_reason;

    if (newVal === false) {
      const input = window.prompt(
        "A justification reason (unmet_reason) is mandatory when marking a requirement unfeasible, incomplete, or untestable:",
        reason || "Requires further architectural refinement or technical decomposition"
      );
      if (!input || input.trim().length < 3) {
        alert("Action cancelled: A valid explanation reason (at least 3 characters) is required when setting a flag to false.");
        return;
      }
      reason = input.trim();
    }

    try {
      if (existing) {
        await api.updateRDMAnalysisFlag(workflowId, existing.id, { [field]: newVal, unmet_reason: reason });
      } else {
        await api.createRDMAnalysisFlag(workflowId, { requirement_id: reqId, [field]: newVal, unmet_reason: reason });
      }
      onRefresh();
    } catch (err: any) {
      alert(`Error: ${err.message}`);
    }
  };

  const handleAttachDoc = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.attachRDMStageCDocument(workflowId, docForm);
      setShowDocForm(false);
      setDocForm({
        doc_type: 'tech_arch_doc',
        title: '',
        version_label: 'v1.0',
        owner_name: '',
        owner_role: 'Technical Architect',
        link_or_ref: '',
      });
      loadStageCDocs();
      onRefresh();
    } catch (err: any) {
      alert(`Document attachment rejected: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const calcExpectedEffort = () => {
    const o = Number(estimationForm.optimistic_effort) || 0;
    const m = Number(estimationForm.most_likely_effort) || 0;
    const p = Number(estimationForm.pessimistic_effort) || 0;
    if (o > 0 && m > 0 && p > 0) {
      return ((o + 4 * m + p) / 6).toFixed(2);
    }
    const sum = (Number(estimationForm.requirements_effort) || 0) +
                (Number(estimationForm.design_effort) || 0) +
                (Number(estimationForm.development_effort) || 0) +
                (Number(estimationForm.testing_effort) || 0) +
                (Number(estimationForm.review_effort) || 0) +
                (Number(estimationForm.management_effort) || 0);
    return sum.toFixed(2);
  };

  const calcTotalEffort = () => {
    const exp = Number(calcExpectedEffort()) || 0;
    const contPct = Number(estimationForm.contingency_percent) || 15;
    const contDays = exp * (contPct / 100);
    return (exp + contDays).toFixed(2);
  };

  const handleSubmitEstimation = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = {
        method: estimationForm.method,
        assumptions: estimationForm.assumptions,
        optimistic_effort: Number(estimationForm.optimistic_effort) || undefined,
        most_likely_effort: Number(estimationForm.most_likely_effort) || undefined,
        pessimistic_effort: Number(estimationForm.pessimistic_effort) || undefined,
        contingency_percent: Number(estimationForm.contingency_percent) || 15,
        requirements_effort: Number(estimationForm.requirements_effort) || 0,
        design_effort: Number(estimationForm.design_effort) || 0,
        development_effort: Number(estimationForm.development_effort) || 0,
        testing_effort: Number(estimationForm.testing_effort) || 0,
        review_effort: Number(estimationForm.review_effort) || 0,
        management_effort: Number(estimationForm.management_effort) || 0,
        schedule_weeks: Number(estimationForm.schedule_weeks) || undefined,
        cost_impact: estimationForm.cost_impact ? Number(estimationForm.cost_impact) : undefined,
        conflict_flag: estimationForm.conflict_flag,
        conflicts_with_projects: estimationForm.conflicts_with_projects || undefined,
        mitigation: estimationForm.mitigation || undefined,
      };

      if (showReviseForm && estimation?.id) {
        await api.reviseRDMEstimation(workflowId, estimation.id, payload);
        setShowReviseForm(false);
      } else {
        await api.createRDMEstimation(workflowId, payload);
        setShowEstForm(false);
      }
      onRefresh();
    } catch (err: any) {
      alert(`Estimation submission error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleCEODecision = async () => {
    if (!estimation?.id) return;
    setSaving(true);
    try {
      await api.ceoDecisionRDMEstimation(workflowId, estimation.id, {
        decision: ceoDecision,
        comments: ceoComments || (ceoDecision === 'Approved' ? 'Approved as baselined' : 'Rework requested'),
      });
      setShowCEODecisionModal(false);
      setCeoComments('');
      onRefresh();
    } catch (err: any) {
      alert(`CEO Decision rejected: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleRecordVariance = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!estimation?.id) return;
    setSaving(true);
    try {
      await api.updateRDMEstimationVariance(workflowId, estimation.id, {
        actual_effort: Number(varianceForm.actual_effort),
        actual_cost: varianceForm.actual_cost ? Number(varianceForm.actual_cost) : undefined,
        actual_schedule_weeks: varianceForm.actual_schedule_weeks ? Number(varianceForm.actual_schedule_weeks) : undefined,
        variance_explanation: varianceForm.variance_explanation,
      });
      setShowVarianceForm(false);
      onRefresh();
    } catch (err: any) {
      alert(`Variance update error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const flagFields = [
    { field: 'is_complete', label: 'Complete' },
    { field: 'is_feasible', label: 'Feasible' },
    { field: 'is_realizable', label: 'Realizable' },
    { field: 'is_testable', label: 'Testable' },
  ];

  const hasTechArch = stageCDocs.some((d) => d.doc_type === 'tech_arch_doc');
  const hasDesignDoc = stageCDocs.some((d) => d.doc_type === 'design_doc');
  const hasTestPlan = stageCDocs.some((d) => d.doc_type === 'test_plan');
  const allDocsAttached = hasTechArch && hasDesignDoc && hasTestPlan;

  return (
    <div className="space-y-6">
      {/* Stage C Exit Gate Readiness Banner */}
      <div className={`p-4 rounded-lg border text-xs flex flex-col md:flex-row md:items-center justify-between gap-3 ${
        allDocsAttached && estimation?.status === 'approved'
          ? 'bg-emerald-50 dark:bg-emerald-950/30 border-emerald-300 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200'
          : 'bg-amber-50 dark:bg-amber-950/30 border-amber-300 dark:border-amber-800 text-amber-900 dark:text-amber-200'
      }`}>
        <div className="space-y-1">
          <div className="flex items-center space-x-2 font-semibold text-sm">
            {allDocsAttached && estimation?.status === 'approved' ? (
              <CheckCircle className="w-4 h-4 text-emerald-600 shrink-0" />
            ) : (
              <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0" />
            )}
            <span>Stage C Exit Criteria Gating (Analyse & Validate Requirements)</span>
          </div>
          <div className="flex flex-wrap items-center gap-3 text-[11px] pt-1">
            <span className={allDocsAttached ? 'text-emerald-700 dark:text-emerald-300 font-medium' : 'text-amber-700 dark:text-amber-300'}>
              {allDocsAttached ? '✓ 3 Engineering Docs Attached' : '✗ 3 Required Docs (Arch, Design, Test Plan)'}
            </span>
            <span>•</span>
            <span className={estimation?.status === 'approved' ? 'text-emerald-700 dark:text-emerald-300 font-medium' : 'text-amber-700 dark:text-amber-300'}>
              {estimation?.status === 'approved' ? '✓ Estimation CEO-Approved' : '✗ CEO Estimation Approval Required'}
            </span>
            <span>•</span>
            <span className="text-slate-600 dark:text-slate-400">
              PM 4-Flag Feasibility Check (Complete, Feasible, Realizable, Testable)
            </span>
          </div>
        </div>
      </div>

      {/* 1. Stage C Engineering Documents Card */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <FileText className="w-3.5 h-3.5 text-blue-600" />
            <span>Stage C Required Engineering Documents</span>
          </span>
        }
        action={
          <button
            onClick={() => setShowDocForm(!showDocForm)}
            className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-3.5 h-3.5" />
            <span>Attach Document</span>
          </button>
        }
      >
        <div className="space-y-3">
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Stage C exit requires all three engineering documents: Technical Architecture Document and Design Document (attached by Technical Architect), and Test Plan (attached by Test Manager).
          </p>

          {showDocForm && (
            <form onSubmit={handleAttachDoc} className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
                <div>
                  <label className="block text-[11px] font-medium text-slate-700 dark:text-slate-300 mb-1">Document Type *</label>
                  <select
                    value={docForm.doc_type}
                    onChange={(e) => {
                      const dt = e.target.value;
                      setDocForm({
                        ...docForm,
                        doc_type: dt,
                        owner_role: dt === 'test_plan' ? 'Test Manager' : 'Technical Architect',
                      });
                    }}
                    className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs"
                  >
                    <option value="tech_arch_doc">Technical Architecture Document (Technical Architect)</option>
                    <option value="design_doc">Design Document (Technical Architect)</option>
                    <option value="test_plan">Test Plan (Test Manager)</option>
                  </select>
                </div>
                <FormInput label="Title *" value={docForm.title} onChange={(v) => setDocForm({ ...docForm, title: v })} required placeholder="e.g. Core Microservices Architecture" />
                <FormInput label="Version *" value={docForm.version_label} onChange={(v) => setDocForm({ ...docForm, version_label: v })} required placeholder="e.g. v1.0" />
                <FormInput label="Owner Name *" value={docForm.owner_name} onChange={(v) => setDocForm({ ...docForm, owner_name: v })} required placeholder="e.g. Marcus Vance" />
                <FormInput label="Owner Role" value={docForm.owner_role} onChange={(v) => setDocForm({ ...docForm, owner_role: v })} required />
                <FormInput label="Reference Link / Path *" value={docForm.link_or_ref} onChange={(v) => setDocForm({ ...docForm, link_or_ref: v })} required placeholder="e.g. https://wiki.shopassure.internal/arch/core-v1" />
              </div>
              <div className="flex items-center space-x-2">
                <SubmitButton loading={saving} label="Save Document Reference" />
                <button type="button" onClick={() => setShowDocForm(false)} className="text-xs text-slate-500 hover:text-slate-700 cursor-pointer">Cancel</button>
              </div>
            </form>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            {/* Tech Arch Doc Card */}
            <div className={`p-3 rounded-lg border ${
              hasTechArch ? 'bg-white dark:bg-slate-900 border-emerald-300 dark:border-emerald-800' : 'bg-red-50/50 dark:bg-red-950/20 border-red-200 dark:border-red-900'
            }`}>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[10px] uppercase font-bold tracking-wider text-slate-500">Architecture Spec</span>
                <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${hasTechArch ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200' : 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'}`}>
                  {hasTechArch ? 'ATTACHED' : 'MISSING'}
                </span>
              </div>
              <div className="text-xs font-semibold text-slate-800 dark:text-slate-200">Technical Architecture Document</div>
              <div className="text-[11px] text-slate-500 mt-0.5">Role: Technical Architect</div>
              {stageCDocs.filter((d) => d.doc_type === 'tech_arch_doc').map((d) => (
                <div key={d.id} className="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-[11px]">
                  <div className="font-mono text-blue-600 dark:text-blue-400 font-semibold">{d.qms_id} ({d.version_label})</div>
                  <div className="truncate text-slate-700 dark:text-slate-300">{d.title}</div>
                  <div className="text-[10px] text-slate-400 truncate">{d.link_or_ref}</div>
                </div>
              ))}
            </div>

            {/* Design Doc Card */}
            <div className={`p-3 rounded-lg border ${
              hasDesignDoc ? 'bg-white dark:bg-slate-900 border-emerald-300 dark:border-emerald-800' : 'bg-red-50/50 dark:bg-red-950/20 border-red-200 dark:border-red-900'
            }`}>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[10px] uppercase font-bold tracking-wider text-slate-500">Design Document</span>
                <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${hasDesignDoc ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200' : 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'}`}>
                  {hasDesignDoc ? 'ATTACHED' : 'MISSING'}
                </span>
              </div>
              <div className="text-xs font-semibold text-slate-800 dark:text-slate-200">Design Document</div>
              <div className="text-[11px] text-slate-500 mt-0.5">Role: Technical Architect</div>
              {stageCDocs.filter((d) => d.doc_type === 'design_doc').map((d) => (
                <div key={d.id} className="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-[11px]">
                  <div className="font-mono text-blue-600 dark:text-blue-400 font-semibold">{d.qms_id} ({d.version_label})</div>
                  <div className="truncate text-slate-700 dark:text-slate-300">{d.title}</div>
                  <div className="text-[10px] text-slate-400 truncate">{d.link_or_ref}</div>
                </div>
              ))}
            </div>

            {/* Test Plan Card */}
            <div className={`p-3 rounded-lg border ${
              hasTestPlan ? 'bg-white dark:bg-slate-900 border-emerald-300 dark:border-emerald-800' : 'bg-red-50/50 dark:bg-red-950/20 border-red-200 dark:border-red-900'
            }`}>
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[10px] uppercase font-bold tracking-wider text-slate-500">Test Plan</span>
                <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${hasTestPlan ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900 dark:text-emerald-200' : 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200'}`}>
                  {hasTestPlan ? 'ATTACHED' : 'MISSING'}
                </span>
              </div>
              <div className="text-xs font-semibold text-slate-800 dark:text-slate-200">Master Test Plan</div>
              <div className="text-[11px] text-slate-500 mt-0.5">Role: Test Manager</div>
              {stageCDocs.filter((d) => d.doc_type === 'test_plan').map((d) => (
                <div key={d.id} className="mt-2 pt-2 border-t border-slate-100 dark:border-slate-800 text-[11px]">
                  <div className="font-mono text-blue-600 dark:text-blue-400 font-semibold">{d.qms_id} ({d.version_label})</div>
                  <div className="truncate text-slate-700 dark:text-slate-300">{d.title}</div>
                  <div className="text-[10px] text-slate-400 truncate">{d.link_or_ref}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </SectionCard>

      {/* 2. Feasibility Analysis Flags Card */}
      <SectionCard title={<span className="flex items-center space-x-1.5"><CheckSquare className="w-3.5 h-3.5 text-blue-600" /><span>Project Manager Feasibility Analysis (4-Point Verification)</span></span>}>
        {requirements.length === 0 ? (
          <EmptyState message="No requirements to analyse." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 text-[10px] uppercase tracking-wider">
                <tr>
                  <th className="px-3 py-2">Req Code</th>
                  <th className="px-3 py-2">Requirement Title</th>
                  {flagFields.map((f) => (
                    <th key={f.field} className="px-3 py-2 text-center">{f.label}</th>
                  ))}
                  <th className="px-3 py-2">Overall Gate</th>
                  <th className="px-3 py-2">Justification / Reason</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {requirements.map((req: any) => {
                  const flag = getFlagForReq(req.id);
                  const isPassed = flag && flag.is_complete && flag.is_feasible && flag.is_realizable && flag.is_testable;
                  const hasReason = flag?.unmet_reason;
                  return (
                    <tr
                      key={req.id}
                      className={`hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors ${
                        !isPassed && !hasReason ? 'bg-amber-50/60 dark:bg-amber-950/10' : ''
                      }`}
                    >
                      <td className="px-3 py-2 font-mono text-blue-600 dark:text-blue-400 font-semibold">{req.req_code}</td>
                      <td className="px-3 py-2 text-slate-700 dark:text-slate-300 max-w-[180px] truncate">{req.title}</td>
                      {flagFields.map((f) => {
                        const val = flag ? flag[f.field] : null;
                        return (
                          <td key={f.field} className="px-3 py-2 text-center">
                            <button
                              onClick={() => handleToggleFlag(req.id, f.field, val)}
                              aria-label={`Toggle ${f.label} for ${req.req_code}`}
                              className={`w-7 h-7 rounded flex items-center justify-center mx-auto transition-colors cursor-pointer border ${
                                val === true
                                  ? 'bg-green-50 dark:bg-green-950/40 border-green-300 dark:border-green-700 text-green-600 dark:text-green-400 font-bold'
                                  : val === false
                                  ? 'bg-red-50 dark:bg-red-950/40 border-red-300 dark:border-red-700 text-red-600 dark:text-red-400 font-bold'
                                  : 'bg-slate-100 dark:bg-slate-800 border-slate-300 dark:border-slate-700 text-slate-400'
                              }`}
                            >
                              {val === true ? '✓' : val === false ? '✗' : '·'}
                            </button>
                          </td>
                        );
                      })}
                      <td className="px-3 py-2">
                        {isPassed ? (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-green-100 dark:bg-green-950/40 text-green-700 dark:text-green-300 border border-green-200">
                            PASSED
                          </span>
                        ) : hasReason ? (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border border-amber-200">
                            JUSTIFIED
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-100 dark:bg-red-950/40 text-red-700 dark:text-red-300 border border-red-200">
                            BLOCKED
                          </span>
                        )}
                      </td>
                      <td className="px-3 py-2 text-[11px] text-slate-600 dark:text-slate-400 max-w-[200px] truncate" title={flag?.unmet_reason || ''}>
                        {flag?.unmet_reason || '—'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        <div className="mt-2 text-[10px] text-slate-500 flex items-center space-x-1.5">
          <AlertTriangle className="w-3 h-3 text-amber-500" />
          <span>All 4 flags required to pass. When any flag is set to false, a justification reason is mandatory.</span>
        </div>
      </SectionCard>

      {/* 3. Three-Point PERT Estimation & CEO Approval */}
      <SectionCard
        title={
          <span className="flex items-center space-x-1.5">
            <BarChart3 className="w-3.5 h-3.5 text-indigo-600" />
            <span>Estimation Procedure & Commitment Impact (CDO + CEO)</span>
          </span>
        }
        action={
          <div className="flex items-center space-x-2">
            {!estimation && (
              <button
                onClick={() => setShowEstForm(!showEstForm)}
                disabled={!canSubmitEstimation}
                className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>Create Estimation (CDO)</span>
              </button>
            )}
            {estimation && (
              <button
                onClick={() => {
                  setEstimationForm({
                    method: estimation.method || 'three-point',
                    assumptions: estimation.assumptions || '',
                    optimistic_effort: String(estimation.optimistic_effort || 25),
                    most_likely_effort: String(estimation.most_likely_effort || 35),
                    pessimistic_effort: String(estimation.pessimistic_effort || 55),
                    contingency_percent: String(estimation.contingency_percent || 15),
                    requirements_effort: String(estimation.requirements_effort || 4),
                    design_effort: String(estimation.design_effort || 6),
                    development_effort: String(estimation.development_effort || 16),
                    testing_effort: String(estimation.testing_effort || 8),
                    review_effort: String(estimation.review_effort || 3),
                    management_effort: String(estimation.management_effort || 3),
                    schedule_weeks: String(estimation.schedule_weeks || 8),
                    cost_impact: String(estimation.cost_impact || 45000),
                    conflict_flag: Boolean(estimation.conflict_flag),
                    conflicts_with_projects: estimation.conflicts_with_projects || '',
                    mitigation: estimation.mitigation || '',
                  });
                  setShowReviseForm(true);
                }}
                disabled={!canSubmitEstimation}
                className="flex items-center space-x-1 px-2.5 py-1 rounded-md bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 text-xs font-medium border border-slate-300 dark:border-slate-700 transition-colors cursor-pointer"
              >
                <span>Revise Version (CDO)</span>
              </button>
            )}
          </div>
        }
      >
        {/* Estimation Authoring Form (Create or Revise) */}
        {(showEstForm || showReviseForm) && (
          <form onSubmit={handleSubmitEstimation} className="mb-4 p-4 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-200 dark:border-slate-800 pb-2">
              <h4 className="font-semibold text-xs text-slate-800 dark:text-slate-200">
                {showReviseForm ? `Author Revised Estimation Version (Parent: ${estimation?.qms_id || estimation?.id})` : 'Author New Impact Estimation'}
              </h4>
              <span className="text-[10px] text-slate-500">CDO / Quality Manager</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              <div>
                <label className="block text-[11px] font-medium text-slate-700 dark:text-slate-300 mb-1">Estimation Method</label>
                <select
                  value={estimationForm.method}
                  onChange={(e) => setEstimationForm({ ...estimationForm, method: e.target.value })}
                  className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs"
                >
                  <option value="three-point">Three-point (PERT: E = (O + 4M + P)/6)</option>
                  <option value="analogy">Analogy (Historical E-Commerce Projects)</option>
                  <option value="expert_judgment">Expert Judgment</option>
                  <option value="work_breakdown">Work Breakdown Structure (WBS)</option>
                </select>
              </div>
              <FormInput label="Schedule (weeks)" value={estimationForm.schedule_weeks} onChange={(v) => setEstimationForm({ ...estimationForm, schedule_weeks: v })} type="number" placeholder="e.g. 8" />
              <FormInput label="Cost Impact ($)" value={estimationForm.cost_impact} onChange={(v) => setEstimationForm({ ...estimationForm, cost_impact: v })} type="number" placeholder="e.g. 45000" />
            </div>

            {/* Three-point PERT Inputs */}
            <div className="p-3 bg-indigo-50/50 dark:bg-indigo-950/20 rounded-md border border-indigo-100 dark:border-indigo-900/40 space-y-2">
              <div className="flex items-center justify-between text-xs font-semibold text-indigo-900 dark:text-indigo-200">
                <span>Three-Point PERT Effort Calculation</span>
                <span className="text-[11px] font-mono">Formula: E = (O + 4M + P) / 6</span>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
                <FormInput label="Optimistic (O) days" value={estimationForm.optimistic_effort} onChange={(v) => setEstimationForm({ ...estimationForm, optimistic_effort: v })} type="number" required />
                <FormInput label="Most Likely (M) days" value={estimationForm.most_likely_effort} onChange={(v) => setEstimationForm({ ...estimationForm, most_likely_effort: v })} type="number" required />
                <FormInput label="Pessimistic (P) days" value={estimationForm.pessimistic_effort} onChange={(v) => setEstimationForm({ ...estimationForm, pessimistic_effort: v })} type="number" required />
                <FormInput label="Contingency %" value={estimationForm.contingency_percent} onChange={(v) => setEstimationForm({ ...estimationForm, contingency_percent: v })} type="number" required />
              </div>
              <div className="flex items-center justify-between pt-1 text-xs">
                <span className="text-slate-600 dark:text-slate-400">Calculated Expected Effort: <strong>{calcExpectedEffort()} days</strong></span>
                <span className="text-indigo-700 dark:text-indigo-300 font-bold">Total Effort with Contingency: <strong>{calcTotalEffort()} days</strong></span>
              </div>
            </div>

            {/* Activity Efforts breakdown */}
            <div className="space-y-1.5">
              <label className="block text-[11px] font-semibold text-slate-700 dark:text-slate-300">Effort per Activity (days)</label>
              <div className="grid grid-cols-2 sm:grid-cols-6 gap-2">
                <FormInput label="Reqs" value={estimationForm.requirements_effort} onChange={(v) => setEstimationForm({ ...estimationForm, requirements_effort: v })} type="number" />
                <FormInput label="Design" value={estimationForm.design_effort} onChange={(v) => setEstimationForm({ ...estimationForm, design_effort: v })} type="number" />
                <FormInput label="Dev" value={estimationForm.development_effort} onChange={(v) => setEstimationForm({ ...estimationForm, development_effort: v })} type="number" />
                <FormInput label="Testing" value={estimationForm.testing_effort} onChange={(v) => setEstimationForm({ ...estimationForm, testing_effort: v })} type="number" />
                <FormInput label="Review" value={estimationForm.review_effort} onChange={(v) => setEstimationForm({ ...estimationForm, review_effort: v })} type="number" />
                <FormInput label="Management" value={estimationForm.management_effort} onChange={(v) => setEstimationForm({ ...estimationForm, management_effort: v })} type="number" />
              </div>
            </div>

            {/* Commitments & Conflict Mitigation */}
            <div className="p-3 bg-slate-100 dark:bg-slate-900 rounded-md border border-slate-200 dark:border-slate-800 space-y-2">
              <div className="flex items-center space-x-2">
                <input
                  type="checkbox"
                  id="conflict_flag"
                  checked={estimationForm.conflict_flag}
                  onChange={(e) => setEstimationForm({ ...estimationForm, conflict_flag: e.target.checked })}
                  className="rounded text-indigo-600"
                />
                <label htmlFor="conflict_flag" className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                  Impacts or conflicts with existing commitments / other projects
                </label>
              </div>
              {estimationForm.conflict_flag && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
                  <FormInput
                    label="Conflicting Projects / Environments *"
                    value={estimationForm.conflicts_with_projects}
                    onChange={(v) => setEstimationForm({ ...estimationForm, conflicts_with_projects: v })}
                    required
                    placeholder="e.g. Staging test cluster contention with B2B loyalty points release"
                  />
                  <FormInput
                    label="Mandatory Mitigation Strategy *"
                    value={estimationForm.mitigation}
                    onChange={(v) => setEstimationForm({ ...estimationForm, mitigation: v })}
                    required
                    placeholder="e.g. Deploy dedicated isolated ephemeral cluster namespace"
                  />
                </div>
              )}
            </div>

            <FormInput label="Assumptions" value={estimationForm.assumptions} onChange={(v) => setEstimationForm({ ...estimationForm, assumptions: v })} placeholder="e.g. Based on 5 backend engineers, 3 frontend engineers over 4 sprint cycles" />

            <div className="flex items-center space-x-2 pt-1">
              <SubmitButton loading={saving} label={showReviseForm ? 'Submit Revised Version' : 'Submit Estimation'} />
              <button
                type="button"
                onClick={() => {
                  setShowEstForm(false);
                  setShowReviseForm(false);
                }}
                className="text-xs text-slate-500 hover:text-slate-700 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </form>
        )}

        {/* Existing Estimation Display */}
        {!estimation ? (
          <EmptyState message="No estimation submitted yet. CDO must submit three-point estimation." />
        ) : (
          <div className="space-y-4">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100 dark:border-slate-800">
              <div className="flex items-center space-x-2">
                <span className="font-mono text-xs font-bold text-indigo-600 dark:text-indigo-400">
                  {estimation.qms_id || estimation.estimation_code || `EST-${estimation.id}`}
                </span>
                <span className="text-xs font-medium text-slate-500">v{estimation.version || 1}.0</span>
                <span className="text-[10px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-mono">
                  Method: {estimation.method || 'three-point'}
                </span>
              </div>
              <div className="flex items-center space-x-2">
                <Badge value={estimation.status} />
                {estimation.ceo_decision && estimation.ceo_decision !== 'Pending' && (
                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                    estimation.ceo_decision === 'Approved' ? 'bg-green-100 text-green-800' : estimation.ceo_decision === 'Rejected' ? 'bg-red-100 text-red-800' : 'bg-amber-100 text-amber-800'
                  }`}>
                    CEO: {estimation.ceo_decision}
                  </span>
                )}
              </div>
            </div>

            {/* Metrics Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
              <div className="p-2.5 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                <div className="text-[10px] uppercase font-bold text-slate-500">Total Effort</div>
                <div className="text-base font-bold text-slate-800 dark:text-slate-100">
                  {estimation.total_effort || estimation.effort_days}d
                </div>
                <div className="text-[10px] text-slate-400">Expected: {estimation.expected_effort || estimation.effort_days}d</div>
              </div>
              <div className="p-2.5 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                <div className="text-[10px] uppercase font-bold text-slate-500">Contingency</div>
                <div className="text-base font-bold text-slate-800 dark:text-slate-100">
                  {estimation.contingency_days || 0}d
                </div>
                <div className="text-[10px] text-slate-400">{estimation.contingency_percent || 15}% buffer</div>
              </div>
              <div className="p-2.5 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                <div className="text-[10px] uppercase font-bold text-slate-500">Schedule</div>
                <div className="text-base font-bold text-slate-800 dark:text-slate-100">
                  {estimation.schedule_weeks ? `${estimation.schedule_weeks}w` : `${estimation.schedule_impact_days || '—'}d`}
                </div>
                <div className="text-[10px] text-slate-400">Committed calendar</div>
              </div>
              <div className="p-2.5 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                <div className="text-[10px] uppercase font-bold text-slate-500">Cost Impact</div>
                <div className="text-base font-bold text-slate-800 dark:text-slate-100">
                  {estimation.cost_impact ? `$${Number(estimation.cost_impact).toLocaleString()}` : '—'}
                </div>
                <div className="text-[10px] text-slate-400">Budget impact</div>
              </div>
              <div className="p-2.5 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800">
                <div className="text-[10px] uppercase font-bold text-slate-500">Variance (Actual)</div>
                <div className={`text-base font-bold ${
                  estimation.variance_percent != null
                    ? estimation.variance_percent <= 0 ? 'text-green-600' : 'text-amber-600'
                    : 'text-slate-400'
                }`}>
                  {estimation.variance_percent != null ? `${estimation.variance_percent}%` : 'Pending PM'}
                </div>
                <div className="text-[10px] text-slate-400">
                  {estimation.actual_effort != null ? `Actual: ${estimation.actual_effort}d` : 'Not recorded'}
                </div>
              </div>
            </div>

            {/* Three-point details */}
            {estimation.optimistic_effort && (
              <div className="p-2.5 bg-indigo-50/40 dark:bg-indigo-950/20 rounded border border-indigo-100 dark:border-indigo-900/30 text-[11px] flex items-center justify-between">
                <span>PERT Values: Optimistic = {estimation.optimistic_effort}d, Most Likely = {estimation.most_likely_effort}d, Pessimistic = {estimation.pessimistic_effort}d</span>
                <span className="font-mono font-bold text-indigo-700 dark:text-indigo-300">E = {estimation.expected_effort}d</span>
              </div>
            )}

            {/* Monte Carlo Simulation Distribution & Histogram (Signature Add-on 4) */}
            <div className="p-3 bg-purple-50/40 dark:bg-purple-950/20 rounded-lg border border-purple-200 dark:border-purple-800/40 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-1 text-xs">
                <div className="flex items-center space-x-1.5 font-bold text-purple-900 dark:text-purple-200">
                  <BarChart3 className="w-3.5 h-3.5 text-purple-600" />
                  <span>Monte Carlo Estimation Confidence (10,000 Runs)</span>
                </div>
                <div className="flex items-center space-x-1.5 font-mono text-[10px]">
                  <span className="px-1.5 py-0.5 rounded bg-purple-100 dark:bg-purple-900/40 text-purple-700 dark:text-purple-300">
                    Seed: {estimation.simulation_seed ?? 42}
                  </span>
                  <span className="px-1.5 py-0.5 rounded bg-purple-100 dark:bg-purple-900/40 text-purple-700 dark:text-purple-300 uppercase">
                    {estimation.simulation_method || 'beta-pert'}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-6 gap-2 text-center text-xs">
                <div className="p-1.5 rounded bg-white dark:bg-slate-900 border border-purple-100 dark:border-purple-900/30">
                  <div className="text-[9px] uppercase text-slate-400 font-semibold">Effort P50</div>
                  <div className="font-mono font-bold text-slate-800 dark:text-slate-100">{estimation.simulation_p50_effort || (estimation.simulation?.effort?.p50 ?? '—')}d</div>
                  <div className="text-[9px] text-slate-400">Median</div>
                </div>
                <div className="p-1.5 rounded bg-white dark:bg-slate-900 border border-purple-100 dark:border-purple-900/30">
                  <div className="text-[9px] uppercase text-purple-600 font-semibold">Effort P80</div>
                  <div className="font-mono font-bold text-purple-700 dark:text-purple-300">{estimation.simulation_p80_effort || (estimation.simulation?.effort?.p80 ?? '—')}d</div>
                  <div className="text-[9px] text-slate-400">Target</div>
                </div>
                <div className="p-1.5 rounded bg-white dark:bg-slate-900 border border-purple-100 dark:border-purple-900/30">
                  <div className="text-[9px] uppercase text-rose-600 font-semibold">Effort P90</div>
                  <div className="font-mono font-bold text-rose-700 dark:text-rose-300">{estimation.simulation_p90_effort || (estimation.simulation?.effort?.p90 ?? '—')}d</div>
                  <div className="text-[9px] text-slate-400">High Risk</div>
                </div>
                <div className="p-1.5 rounded bg-white dark:bg-slate-900 border border-purple-100 dark:border-purple-900/30">
                  <div className="text-[9px] uppercase text-slate-400 font-semibold">Sched P50</div>
                  <div className="font-mono font-bold text-slate-800 dark:text-slate-100">{estimation.simulation_p50_schedule || (estimation.simulation?.schedule?.p50 ?? '—')}w</div>
                  <div className="text-[9px] text-slate-400">Median</div>
                </div>
                <div className="p-1.5 rounded bg-white dark:bg-slate-900 border border-purple-100 dark:border-purple-900/30">
                  <div className="text-[9px] uppercase text-purple-600 font-semibold">Sched P80</div>
                  <div className="font-mono font-bold text-purple-700 dark:text-purple-300">{estimation.simulation_p80_schedule || (estimation.simulation?.schedule?.p80 ?? '—')}w</div>
                  <div className="text-[9px] text-slate-400">Target</div>
                </div>
                <div className="p-1.5 rounded bg-white dark:bg-slate-900 border border-purple-100 dark:border-purple-900/30">
                  <div className="text-[9px] uppercase text-rose-600 font-semibold">Sched P90</div>
                  <div className="font-mono font-bold text-rose-700 dark:text-rose-300">{estimation.simulation_p90_schedule || (estimation.simulation?.schedule?.p90 ?? '—')}w</div>
                  <div className="text-[9px] text-slate-400">High Risk</div>
                </div>
              </div>

              {/* Mini Histogram Bar Chart */}
              {estimation.simulation?.effort?.histogram && (
                <div className="pt-1 space-y-1">
                  <div className="text-[10px] text-slate-500 flex justify-between">
                    <span>Effort Density Distribution (10 Bins)</span>
                    <span>Range: {estimation.simulation.effort.min}d - {estimation.simulation.effort.max}d (StdDev: {estimation.simulation.effort.std_dev}d)</span>
                  </div>
                  <div className="flex items-end space-x-1 h-12 bg-white dark:bg-slate-900 p-1.5 rounded border border-purple-100 dark:border-purple-900/30">
                    {estimation.simulation.effort.histogram.map((bin: any, bIdx: number) => {
                      const maxPct = Math.max(...estimation.simulation.effort.histogram.map((b: any) => b.percentage || 1));
                      const heightPct = Math.max(8, Math.round(((bin.percentage || 1) / maxPct) * 100));
                      const isP80P90 = bIdx >= 7;
                      return (
                        <div key={bIdx} className="flex-1 flex flex-col items-center h-full justify-end group relative" title={`${bin.bin_start}-${bin.bin_end}d: ${bin.percentage}% (${bin.count} runs)`}>
                          <div
                            style={{ height: `${heightPct}%` }}
                            className={`w-full rounded-t transition-all ${
                              isP80P90 ? 'bg-purple-600 hover:bg-purple-700' : 'bg-purple-300 dark:bg-purple-700 hover:bg-purple-400'
                            }`}
                          />
                        </div>
                      );
                    })}
                  </div>
                </div>
              )}
            </div>

            {/* Impact Conflict & Mitigation Alert */}
            {estimation.conflict_flag && (
              <div className="p-3 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 rounded-lg text-xs space-y-1">
                <div className="flex items-center space-x-1.5 font-bold text-amber-900 dark:text-amber-200">
                  <AlertTriangle className="w-3.5 h-3.5 text-amber-600" />
                  <span>Conflict with Existing Commitments</span>
                </div>
                <div className="text-amber-800 dark:text-amber-300">{estimation.conflicts_with_projects}</div>
                {estimation.mitigation && (
                  <div className="pt-1 text-[11px] text-amber-900 dark:text-amber-200">
                    <span className="font-semibold">Mitigation Strategy: </span>
                    <span>{estimation.mitigation}</span>
                  </div>
                )}
              </div>
            )}

            {/* Comparison with Previous Version */}
            {comparisonData && (
              <div className="p-3 bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-lg text-xs space-y-1.5">
                <div className="flex items-center justify-between font-semibold">
                  <span>Version Comparison (v{comparisonData.current_version} vs v{comparisonData.previous_version})</span>
                  <span className="text-[11px] text-slate-500">{comparisonData.comparison_summary}</span>
                </div>
                <div className="grid grid-cols-3 gap-2 text-[11px]">
                  <div>Effort Variance: <strong className={comparisonData.effort_variance_days > 0 ? 'text-red-600' : 'text-green-600'}>{comparisonData.effort_variance_days > 0 ? `+${comparisonData.effort_variance_days}` : comparisonData.effort_variance_days}d</strong></div>
                  <div>Schedule Variance: <strong>{comparisonData.schedule_variance_weeks}w</strong></div>
                  <div>Cost Variance: <strong>${comparisonData.cost_variance}</strong></div>
                </div>
              </div>
            )}

            {/* Baselined Revised Plan Deliverable */}
            {estimation.revised_plan_data && (
              <div className="p-3 bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-800 rounded-lg text-xs space-y-2">
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2 font-bold text-emerald-900 dark:text-emerald-200">
                    <CheckCircle className="w-4 h-4 text-emerald-600" />
                    <span>Revised estimation and Revised Plan</span>
                  </div>
                  <span className="font-mono text-[10px] text-emerald-700 dark:text-emerald-300">{estimation.revised_plan_ref}</span>
                </div>
                <p className="text-[11px] text-slate-600 dark:text-slate-400">
                  CEO approval has baselined the revised milestone schedule and resource allocations.
                </p>
                {(() => {
                  try {
                    const milestones = JSON.parse(estimation.revised_plan_data);
                    return (
                      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 pt-1">
                        {milestones.map((m: any, idx: number) => (
                          <div key={idx} className="p-2 bg-white dark:bg-slate-900 rounded border border-slate-200 dark:border-slate-800 flex items-center justify-between text-[11px]">
                            <div>
                              <div className="font-semibold text-slate-800 dark:text-slate-200">{m.milestone}</div>
                              <div className="text-slate-400 text-[10px]">Owner: {m.owner}</div>
                            </div>
                            <div className="text-right">
                              <div className="font-mono font-medium">{m.target_date}</div>
                              <span className="text-[9px] uppercase px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600">{m.status}</span>
                            </div>
                          </div>
                        ))}
                      </div>
                    );
                  } catch {
                    return null;
                  }
                })()}
              </div>
            )}

            {/* Action Bar: CEO Decision & PM Variance */}
            <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
              <div className="flex items-center space-x-2">
                {/* CEO Decision Button */}
                {estimation.status !== 'approved' && (
                  <button
                    onClick={() => setShowCEODecisionModal(true)}
                    disabled={!canApproveEstimation}
                    title={!canApproveEstimation ? 'Only CEO / Administrator can record CEO decision' : 'CEO Decision on Estimation'}
                    className="px-3 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white text-xs font-semibold shadow-sm transition-colors cursor-pointer"
                  >
                    CEO Decision / Approval
                  </button>
                )}

                {/* Project Manager Record Actual Variance */}
                <button
                  onClick={() => {
                    setVarianceForm({
                      actual_effort: String(estimation.actual_effort || estimation.total_effort || ''),
                      actual_cost: String(estimation.actual_cost || estimation.cost_impact || ''),
                      actual_schedule_weeks: String(estimation.actual_schedule_weeks || estimation.schedule_weeks || ''),
                      variance_explanation: estimation.variance_explanation || '',
                    });
                    setShowVarianceForm(!showVarianceForm);
                  }}
                  disabled={!canUpdateVariance}
                  className="px-3 py-1.5 rounded-md bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 text-xs font-medium border border-slate-300 dark:border-slate-700 transition-colors cursor-pointer"
                >
                  Record Actual vs Estimate Variance (PM)
                </button>
              </div>

              {estimation.approved_at && (
                <span className="text-[11px] text-slate-400">
                  Approved on {fmt(estimation.approved_at)} by CEO
                </span>
              )}
            </div>

            {/* PM Variance Form */}
            {showVarianceForm && (
              <form onSubmit={handleRecordVariance} className="p-3 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 space-y-3">
                <div className="font-semibold text-xs text-slate-800 dark:text-slate-200">
                  Project Manager Actual vs Estimate Tracking
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <FormInput label="Actual Effort (days) *" value={varianceForm.actual_effort} onChange={(v) => setVarianceForm({ ...varianceForm, actual_effort: v })} type="number" required />
                  <FormInput label="Actual Cost ($)" value={varianceForm.actual_cost} onChange={(v) => setVarianceForm({ ...varianceForm, actual_cost: v })} type="number" />
                  <FormInput label="Actual Schedule (weeks)" value={varianceForm.actual_schedule_weeks} onChange={(v) => setVarianceForm({ ...varianceForm, actual_schedule_weeks: v })} type="number" />
                </div>
                <FormInput label="Variance Explanation" value={varianceForm.variance_explanation} onChange={(v) => setVarianceForm({ ...varianceForm, variance_explanation: v })} placeholder="e.g. Completed under budget due to high test automation reusability" />
                <div className="flex items-center space-x-2">
                  <SubmitButton loading={saving} label="Calculate & Save Variance" />
                  <button type="button" onClick={() => setShowVarianceForm(false)} className="text-xs text-slate-500 hover:text-slate-700 cursor-pointer">Cancel</button>
                </div>
              </form>
            )}
          </div>
        )}
      </SectionCard>

      {/* CEO Decision Modal */}
      {showCEODecisionModal && (
        <Modal
          isOpen={showCEODecisionModal}
          onClose={() => setShowCEODecisionModal(false)}
          title={`CEO Gating Decision on Estimation ${estimation?.qms_id || estimation?.id}`}
        >
          <div className="space-y-4 text-xs">
            {/* Executive Confidence Briefing (Signature Add-on 4) */}
            <div className="p-3 bg-purple-50/50 dark:bg-purple-950/30 rounded-lg border border-purple-200 dark:border-purple-800/40 space-y-2">
              <div className="flex items-center justify-between font-bold text-purple-900 dark:text-purple-200">
                <div className="flex items-center space-x-1.5">
                  <BarChart3 className="w-4 h-4 text-purple-600" />
                  <span>Monte Carlo Confidence & Contingency Analysis</span>
                </div>
                <span className="font-mono text-[10px] text-purple-700 dark:text-purple-300">
                  Seed #{estimation?.simulation_seed ?? 42} ({estimation?.simulation_method || 'beta-pert'}, 10k runs)
                </span>
              </div>
              <div className="grid grid-cols-2 gap-2 text-[11px]">
                <div className="p-2 rounded bg-white dark:bg-slate-900 border border-purple-100 dark:border-purple-900/30">
                  <div className="text-slate-500 font-medium">Contingency Buffer</div>
                  <div className="text-sm font-bold text-slate-800 dark:text-slate-100">
                    {estimation?.contingency_days || 0}d ({estimation?.contingency_percent || 15}%)
                  </div>
                  <div className="text-[10px] text-slate-400">Total: {estimation?.total_effort || estimation?.effort_days}d</div>
                </div>
                <div className="p-2 rounded bg-white dark:bg-slate-900 border border-purple-100 dark:border-purple-900/30">
                  <div className="text-purple-700 dark:text-purple-300 font-medium">Simulated P50 → P90 Range</div>
                  <div className="text-sm font-bold text-purple-900 dark:text-purple-100 font-mono">
                    {estimation?.simulation_p50_effort || estimation?.simulation?.effort?.p50 || estimation?.total_effort}d → {estimation?.simulation_p90_effort || estimation?.simulation?.effort?.p90 || Math.round((estimation?.total_effort || 25) * 1.15)}d
                  </div>
                  <div className="text-[10px] text-purple-600 dark:text-purple-400">
                    P80 Target: {estimation?.simulation_p80_effort || estimation?.simulation?.effort?.p80 || estimation?.total_effort}d | Sched: {estimation?.simulation_p50_schedule || 6}w - {estimation?.simulation_p90_schedule || 8}w
                  </div>
                </div>
              </div>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Decision</label>
              <select
                value={ceoDecision}
                onChange={(e: any) => setCeoDecision(e.target.value)}
                className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs font-semibold"
              >
                <option value="Approved">Approved (Baseline Revised Plan)</option>
                <option value="Approved with conditions">Approved with Conditions</option>
                <option value="Rejected">Rejected (Return to CDO for Rework)</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">CEO Comments & Guidance</label>
              <textarea
                value={ceoComments}
                onChange={(e) => setCeoComments(e.target.value)}
                rows={3}
                placeholder="e.g. Approved under condition that staging namespace isolation is completed before week 6."
                className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs"
              />
            </div>

            <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
              <button
                type="button"
                onClick={() => setShowCEODecisionModal(false)}
                className="px-3.5 py-1.5 rounded-md border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 text-xs font-medium cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleCEODecision}
                disabled={saving}
                className="px-4 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs shadow-sm cursor-pointer"
              >
                {saving ? 'Recording...' : 'Record CEO Decision'}
              </button>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
}

// ─── RTM Tab ──────────────────────────────────────────────────────────────────

function RTMTab({
  projectId,
  workflowId,
}: {
  projectId: number;
  workflowId: number;
}) {
  const [matrix, setMatrix] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [viewMode, setViewMode] = useState<'forward' | 'backward'>('forward');
  const [statusFilter, setStatusFilter] = useState('');
  const [highlightedReqId, setHighlightedReqId] = useState<number | null>(null);
  const reduced = prefersReducedMotion();

  useEffect(() => {
    setLoading(true);
    api.getRDMRTM(workflowId)
      .catch(() => api.getTraceabilityMatrix(projectId))
      .then(setMatrix)
      .catch(() => setMatrix(null))
      .finally(() => setLoading(false));
  }, [projectId, workflowId]);

  const exportUrl = api.getRDMExportUrl(workflowId, 'rtm');

  if (loading) return <div className="py-8 text-center text-slate-400 text-xs">Loading traceability matrix…</div>;
  if (!matrix) return <EmptyState message="No traceability data available." />;

  const rows: any[] = matrix.rows || [];
  const filtered = statusFilter ? rows.filter((r: any) => r.status === statusFilter) : rows;
  const withTestCoverage = rows.filter((r: any) => r.test_cases && r.test_cases.length > 0);
  const coveragePct = rows.length > 0 ? Math.round((withTestCoverage.length / rows.length) * 100) : 0;
  const orphanTests: any[] = matrix.orphan_tests || [];

  return (
    <div className="space-y-5">
      {/* Controls */}
      <div className="flex flex-wrap items-center gap-2.5 bg-white dark:bg-slate-900 p-3 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm text-xs">
        <div className="flex items-center space-x-1 bg-slate-100 dark:bg-slate-800 rounded-md p-0.5">
          <button
            onClick={() => setViewMode('forward')}
            className={`px-2.5 py-1 rounded text-xs font-medium transition-colors cursor-pointer ${viewMode === 'forward' ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-400 shadow-sm' : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-200'}`}
          >
            Forward
          </button>
          <button
            onClick={() => setViewMode('backward')}
            className={`px-2.5 py-1 rounded text-xs font-medium transition-colors cursor-pointer ${viewMode === 'backward' ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-400 shadow-sm' : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-200'}`}
          >
            Backward
          </button>
        </div>
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1.5 text-slate-700 dark:text-slate-200 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500">
          <option value="">All Statuses</option>
          <option value="approved">Approved</option>
          <option value="submitted">Submitted</option>
          <option value="draft">Draft</option>
        </select>
        <div className="ml-auto flex items-center space-x-2">
          <a
            href={api.getRDMExportUrl(workflowId, 'rtm_xlsx')}
            download
            className="flex items-center space-x-1 px-2.5 py-1.5 rounded-md bg-emerald-50 dark:bg-emerald-950/40 hover:bg-emerald-100 dark:hover:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 text-xs font-medium transition-colors"
          >
            <FileSpreadsheet className="w-3.5 h-3.5" />
            <span>Export Excel</span>
          </a>
          <a
            href={exportUrl}
            download
            className="flex items-center space-x-1 px-2.5 py-1.5 rounded-md bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 text-xs font-medium transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV</span>
          </a>
          <button
            onClick={() => window.print()}
            aria-label="Print RTM"
            className="flex items-center space-x-1 px-2.5 py-1.5 rounded-md bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 text-xs font-medium transition-colors cursor-pointer"
          >
            <Printer className="w-3.5 h-3.5" />
            <span>Print</span>
          </button>
        </div>
      </div>

      {/* Coverage Summary */}
      <div className="grid grid-cols-2 gap-3">
        <KpiTile label="Requirements with test coverage" value={`${coveragePct}%`} color={coveragePct > 80 ? 'text-green-600 dark:text-green-400' : 'text-amber-600 dark:text-amber-400'} />
        <KpiTile label="Traceability completeness" value={rows.length > 0 ? `${Math.round(((rows.length - orphanTests.length) / rows.length) * 100)}%` : '0%'} />
      </div>

      {/* Matrix Table */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 text-[10px] uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
              <tr>
                {viewMode === 'forward' ? (
                  <>
                    <th className="px-3 py-2">Business Need</th>
                    <th className="px-3 py-2">Requirement</th>
                    <th className="px-3 py-2">Design</th>
                    <th className="px-3 py-2">Code</th>
                    <th className="px-3 py-2">Test Cases</th>
                    <th className="px-3 py-2">Status</th>
                  </>
                ) : (
                  <>
                    <th className="px-3 py-2">Test Result</th>
                    <th className="px-3 py-2">Test Case</th>
                    <th className="px-3 py-2">Code</th>
                    <th className="px-3 py-2">Design</th>
                    <th className="px-3 py-2">Requirement</th>
                    <th className="px-3 py-2">Business Need</th>
                  </>
                )}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} className="text-center py-8 text-slate-400">No requirements found.</td>
                </tr>
              ) : (
                filtered.map((row: any) => {
                  const isHighlighted = highlightedReqId === row.requirement_id;
                  const noTests = !row.test_cases || row.test_cases.length === 0;
                  return (
                    <tr
                      key={row.requirement_id}
                      onClick={() => setHighlightedReqId(isHighlighted ? null : row.requirement_id)}
                      className={`cursor-pointer transition-colors ${
                        isHighlighted
                          ? 'bg-blue-50 dark:bg-blue-950/20'
                          : noTests
                          ? 'bg-red-50/40 dark:bg-red-950/10 hover:bg-red-50/60'
                          : 'hover:bg-slate-50/80 dark:hover:bg-slate-800/40'
                      } ${!reduced && isHighlighted ? 'ring-1 ring-blue-400 dark:ring-blue-600' : ''}`}
                    >
                      {viewMode === 'forward' ? (
                        <>
                          <td className="px-3 py-2 text-slate-500">{row.business_need || row.quality_objective || '—'}</td>
                          <td className="px-3 py-2 font-mono text-blue-600 dark:text-blue-400 font-semibold">{row.requirement_code || row.req_code}</td>
                          <td className="px-3 py-2 text-slate-500">{Array.isArray(row.design_elements) ? (row.design_elements.join(', ') || '—') : (row.design_ref || '—')}</td>
                          <td className="px-3 py-2 text-slate-500">{Array.isArray(row.code_modules) ? (row.code_modules.join(', ') || '—') : (row.task_ref || '—')}</td>
                          <td className={`px-3 py-2 ${noTests ? 'text-red-500 dark:text-red-400 font-semibold' : 'text-slate-600 dark:text-slate-400'}`}>
                            {noTests ? 'No Tests ⚠' : (row.test_cases || []).map((tc: any) => tc.tc_code || tc).join(', ')}
                          </td>
                          <td className="px-3 py-2">{statusBadge(row.status)}</td>
                        </>
                      ) : (
                        <>
                          <td className="px-3 py-2 text-slate-500">{row.test_result || '—'}</td>
                          <td className={`px-3 py-2 ${noTests ? 'text-red-500 dark:text-red-400 font-semibold' : 'text-slate-600 dark:text-slate-400'}`}>
                            {noTests ? 'No Tests ⚠' : (row.test_cases || []).map((tc: any) => tc.tc_code || tc).join(', ')}
                          </td>
                          <td className="px-3 py-2 text-slate-500">{Array.isArray(row.code_modules) ? (row.code_modules.join(', ') || '—') : (row.task_ref || '—')}</td>
                          <td className="px-3 py-2 text-slate-500">{Array.isArray(row.design_elements) ? (row.design_elements.join(', ') || '—') : (row.design_ref || '—')}</td>
                          <td className="px-3 py-2 font-mono text-blue-600 dark:text-blue-400 font-semibold">{row.requirement_code || row.req_code}</td>
                          <td className="px-3 py-2 text-slate-500">{row.business_need || row.quality_objective || '—'}</td>
                        </>
                      )}
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Gap Panel */}
      {(orphanTests.length > 0 || filtered.some((r: any) => !r.test_cases || r.test_cases.length === 0)) && (
        <SectionCard title={<span className="flex items-center space-x-1.5 text-red-600 dark:text-red-400"><AlertTriangle className="w-3.5 h-3.5" /><span>Traceability Gaps</span></span>}>
          <div className="space-y-3">
            {filtered.filter((r: any) => !r.test_cases || r.test_cases.length === 0).length > 0 && (
              <div>
                <div className="text-[11px] font-semibold text-red-600 dark:text-red-400 mb-1">Requirements without test cases:</div>
                <div className="flex flex-wrap gap-1.5">
                  {filtered
                    .filter((r: any) => !r.test_cases || r.test_cases.length === 0)
                    .map((r: any) => (
                      <span key={r.requirement_id} className="font-mono text-[10px] px-2 py-0.5 rounded bg-red-100 dark:bg-red-950/40 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800">
                        {r.req_code}
                      </span>
                    ))}
                </div>
              </div>
            )}
            {orphanTests.length > 0 && (
              <div>
                <div className="text-[11px] font-semibold text-amber-600 dark:text-amber-400 mb-1">Orphan test cases (no linked requirement):</div>
                <div className="flex flex-wrap gap-1.5">
                  {orphanTests.map((t: any, i: number) => (
                    <span key={i} className="font-mono text-[10px] px-2 py-0.5 rounded bg-amber-100 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border border-amber-200 dark:border-amber-800">
                      {t.tc_code || t}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        </SectionCard>
      )}
    </div>
  );
}

// ─── Change Requests Tab ──────────────────────────────────────────────────────

const CR_STATUS_FLOW = ['submitted', 'impact_analysed', 'ccb_review', 'approved', 'rejected', 'deferred', 'implemented', 'verified', 'closed'];

function ChangeRequestsTab({
  workflowId,
  changeRequests,
  onRefresh,
  userRole,
}: {
  workflowId: number;
  changeRequests: any[];
  onRefresh: () => void;
  userRole: string;
}) {
  const [selectedCR, setSelectedCR] = useState<any>(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [crForm, setCrForm] = useState({ title: '', description: '', reason_for_change: '', affected_requirements: '' });
  const [ccbForm, setCcbForm] = useState({ decision: 'approved', rationale: '' });
  const [customerForm, setCustomerForm] = useState({ approved_by: '' });
  const [saving, setSaving] = useState(false);

  const normRole = (userRole || '').toLowerCase().replace(/[\s_-]+/g, '');
  const canCCB = ['admin', 'qualitymanager', 'reviewer', 'ccbmember', 'projectmanager', 'technicalarchitect', 'testmanager'].includes(normRole);

  const handleCreateCR = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.createRDMChangeRequest(workflowId, crForm);
      setCrForm({ title: '', description: '', reason_for_change: '', affected_requirements: '' });
      setShowCreateForm(false);
      onRefresh();
    } catch (err: any) {
      alert(`Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleTransition = async (crId: number, newStatus: string) => {
    try {
      await api.transitionRDMCR(workflowId, crId, { new_status: newStatus });
      onRefresh();
      if (selectedCR?.id === crId) setSelectedCR((prev: any) => ({ ...prev, status: newStatus }));
    } catch (err: any) {
      alert(`Error: ${err.message}`);
    }
  };

  const handleCCBDecision = async (crId: number) => {
    try {
      await api.rdmCCBDecision(workflowId, crId, { decision: ccbForm.decision, rationale: ccbForm.rationale });
      setCcbForm({ decision: 'approved', rationale: '' });
      onRefresh();
    } catch (err: any) {
      alert(`Error: ${err.message}`);
    }
  };

  const handleCustomerApprove = async (crId: number) => {
    try {
      await api.rdmCustomerApproveCR(workflowId, crId, { approved_by: customerForm.approved_by });
      setCustomerForm({ approved_by: '' });
      onRefresh();
    } catch (err: any) {
      alert(`Error: ${err.message}`);
    }
  };

  const handleClearSuspect = async (crId: number, artifact: string) => {
    try {
      await api.rdmClearSuspect(workflowId, crId, { artifact });
      onRefresh();
    } catch (err: any) {
      alert(`Error: ${err.message}`);
    }
  };

  const SUSPECT_ARTIFACTS = ['SRS', 'Design', 'Code', 'Test Plan', 'Test Cases', 'Estimate', 'Schedule'];

  return (
    <div className="space-y-5">
      {/* Create CR */}
      <div className="flex justify-end">
        <button
          onClick={() => setShowCreateForm(!showCreateForm)}
          className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
        >
          <Plus className="w-4 h-4" />
          <span>New Change Request</span>
        </button>
      </div>

      {showCreateForm && (
        <SectionCard title="Create Change Request">
          <form onSubmit={handleCreateCR} className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="sm:col-span-2">
                <FormInput label="Title" value={crForm.title} onChange={(v) => setCrForm({ ...crForm, title: v })} required placeholder="Brief description of the change" />
              </div>
              <div className="sm:col-span-2">
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">Description <span className="text-red-500">*</span></label>
                <textarea value={crForm.description} onChange={(e) => setCrForm({ ...crForm, description: e.target.value })} required rows={2} className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-blue-500 text-slate-800 dark:text-slate-200" />
              </div>
              <FormInput label="Reason for Change" value={crForm.reason_for_change} onChange={(v) => setCrForm({ ...crForm, reason_for_change: v })} placeholder="Why is this change needed?" />
              <FormInput label="Affected Requirements" value={crForm.affected_requirements} onChange={(v) => setCrForm({ ...crForm, affected_requirements: v })} placeholder="e.g. REQ-001, REQ-002" />
            </div>
            <div className="flex items-center space-x-2">
              <SubmitButton loading={saving} label="Submit CR" />
              <button type="button" onClick={() => setShowCreateForm(false)} className="text-xs text-slate-500 hover:text-slate-700 cursor-pointer">Cancel</button>
            </div>
          </form>
        </SectionCard>
      )}

      {/* CR List */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 text-[10px] uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="px-3 py-2">CR Code</th>
                <th className="px-3 py-2">Title</th>
                <th className="px-3 py-2">Status</th>
                <th className="px-3 py-2">Suspect</th>
                <th className="px-3 py-2">Created</th>
                <th className="px-3 py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {changeRequests.length === 0 ? (
                <tr><td colSpan={6} className="text-center py-8 text-slate-400">No change requests submitted yet.</td></tr>
              ) : (
                changeRequests.map((cr: any) => {
                  const suspectCount = (cr.suspect_artifacts || []).filter((a: any) => !a.cleared).length;
                  return (
                    <tr key={cr.id} className={`hover:bg-slate-50/80 dark:hover:bg-slate-800/40 cursor-pointer transition-colors ${selectedCR?.id === cr.id ? 'bg-blue-50/50 dark:bg-blue-950/10' : ''}`} onClick={() => setSelectedCR(selectedCR?.id === cr.id ? null : cr)}>
                      <td className="px-3 py-2 font-mono text-blue-600 dark:text-blue-400 font-semibold">{cr.cr_code}</td>
                      <td className="px-3 py-2 text-slate-700 dark:text-slate-300 max-w-xs truncate">{cr.title}</td>
                      <td className="px-3 py-2">{statusBadge(cr.status)}</td>
                      <td className="px-3 py-2">
                        {suspectCount > 0 ? (
                          <span className="text-[10px] px-2 py-0.5 rounded border bg-amber-100 dark:bg-amber-950/40 text-amber-800 dark:text-amber-200 border-amber-200 dark:border-amber-800 font-medium">
                            {suspectCount} pending
                          </span>
                        ) : (
                          <span className="text-[10px] text-slate-400">—</span>
                        )}
                      </td>
                      <td className="px-3 py-2 text-slate-400">{fmt(cr.created_at)}</td>
                      <td className="px-3 py-2 text-right">
                        <div className="flex items-center justify-end space-x-1">
                          {cr.status === 'submitted' && (
                            <button onClick={(e) => { e.stopPropagation(); handleTransition(cr.id, 'impact_analysed'); }} className="px-2 py-1 rounded text-[11px] bg-indigo-50 dark:bg-indigo-950/40 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800 hover:bg-indigo-100 transition-colors cursor-pointer">
                              Analyse
                            </button>
                          )}
                          {cr.status === 'impact_analysed' && (
                            <button onClick={(e) => { e.stopPropagation(); handleTransition(cr.id, 'ccb_review'); }} className="px-2 py-1 rounded text-[11px] bg-orange-50 dark:bg-orange-950/40 text-orange-700 dark:text-orange-300 border border-orange-200 dark:border-orange-800 hover:bg-orange-100 transition-colors cursor-pointer">
                              Send to CCB
                            </button>
                          )}
                          {cr.status === 'approved' && (
                            <button onClick={(e) => { e.stopPropagation(); handleTransition(cr.id, 'implemented'); }} className="px-2 py-1 rounded text-[11px] bg-teal-50 dark:bg-teal-950/40 text-teal-700 dark:text-teal-300 border border-teal-200 dark:border-teal-800 hover:bg-teal-100 transition-colors cursor-pointer">
                              Mark Implemented
                            </button>
                          )}
                          {cr.status === 'implemented' && (
                            <button onClick={(e) => { e.stopPropagation(); handleTransition(cr.id, 'verified'); }} className="px-2 py-1 rounded text-[11px] bg-cyan-50 dark:bg-cyan-950/40 text-cyan-700 dark:text-cyan-300 border border-cyan-200 dark:border-cyan-800 hover:bg-cyan-100 transition-colors cursor-pointer">
                              Verify
                            </button>
                          )}
                          {cr.status === 'verified' && suspectCount === 0 && (
                            <button onClick={(e) => { e.stopPropagation(); handleTransition(cr.id, 'closed'); }} className="px-2 py-1 rounded text-[11px] bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-700 hover:bg-slate-200 transition-colors cursor-pointer">
                              Close
                            </button>
                          )}
                          {cr.status === 'verified' && suspectCount > 0 && (
                            <span className="text-[10px] text-amber-600 dark:text-amber-400">Clear suspects first</span>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* CR Detail Panel */}
      {selectedCR && (
        <SectionCard title={`CR Detail: ${selectedCR.cr_code}`}>
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <div className="text-[11px] text-slate-500 uppercase font-semibold mb-1">Description</div>
                <div className="text-xs text-slate-700 dark:text-slate-300">{selectedCR.description}</div>
              </div>
              <div>
                <div className="text-[11px] text-slate-500 uppercase font-semibold mb-1">Reason</div>
                <div className="text-xs text-slate-700 dark:text-slate-300">{selectedCR.reason_for_change || '—'}</div>
              </div>
              {selectedCR.affected_requirements && (
                <div>
                  <div className="text-[11px] text-slate-500 uppercase font-semibold mb-1">Affected Requirements</div>
                  <div className="text-xs text-slate-700 dark:text-slate-300">{selectedCR.affected_requirements}</div>
                </div>
              )}
            </div>

            {/* Impact Matrix */}
            <div>
              <div className="text-[11px] text-slate-500 uppercase font-semibold mb-2">Impact Matrix</div>
              <div className="flex flex-wrap gap-2">
                {SUSPECT_ARTIFACTS.map((art) => {
                  const suspectEntry = (selectedCR.suspect_artifacts || []).find((a: any) => a.artifact === art);
                  const isCleared = suspectEntry?.cleared;
                  const isSuspect = !!suspectEntry && !isCleared;
                  return (
                    <div key={art} className={`flex items-center space-x-1.5 px-2.5 py-1.5 rounded-lg border text-[11px] font-medium ${
                      isSuspect ? 'bg-amber-50 dark:bg-amber-950/30 border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-200' :
                      isCleared ? 'bg-green-50 dark:bg-green-950/30 border-green-200 dark:border-green-800 text-green-800 dark:text-green-200' :
                      'bg-slate-50 dark:bg-slate-950 border-slate-200 dark:border-slate-800 text-slate-500'
                    }`}>
                      {isSuspect ? <AlertTriangle className="w-3 h-3" /> : isCleared ? <CheckCircle className="w-3 h-3" /> : <Circle className="w-3 h-3" />}
                      <span>{art}</span>
                      {isSuspect && (
                        <button
                          onClick={() => handleClearSuspect(selectedCR.id, art)}
                          className="ml-1 text-[10px] underline cursor-pointer"
                          title={`Mark ${art} as updated`}
                        >
                          Mark Updated
                        </button>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>

            {/* CCB Decision */}
            {selectedCR.status === 'ccb_review' && (
              <div className="p-3 bg-orange-50 dark:bg-orange-950/20 border border-orange-200 dark:border-orange-800 rounded-lg space-y-3">
                <div className="text-xs font-semibold text-orange-800 dark:text-orange-200">CCB Decision (requires 3-member quorum)</div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <FormSelect
                    label="Decision"
                    value={ccbForm.decision}
                    onChange={(v) => setCcbForm({ ...ccbForm, decision: v })}
                    options={[
                      { value: 'approved', label: 'Approved' },
                      { value: 'rejected', label: 'Rejected' },
                      { value: 'deferred', label: 'Deferred' },
                    ]}
                  />
                  <div>
                    <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400 mb-1">Rationale</label>
                    <textarea value={ccbForm.rationale} onChange={(e) => setCcbForm({ ...ccbForm, rationale: e.target.value })} rows={2} className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs focus:outline-none focus:ring-1 focus:ring-blue-500 text-slate-800 dark:text-slate-200" />
                  </div>
                </div>
                <button
                  onClick={() => handleCCBDecision(selectedCR.id)}
                  disabled={!canCCB}
                  title={!canCCB ? 'Only CCB members (QM, Reviewer, Admin) can decide' : 'Submit CCB decision'}
                  className="px-3 py-1.5 rounded-md bg-orange-600 hover:bg-orange-700 disabled:opacity-50 disabled:cursor-not-allowed text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
                >
                  Submit CCB Decision
                </button>
              </div>
            )}

            {/* Customer Approval */}
            {selectedCR.status === 'approved' && !selectedCR.customer_approved_at && (
              <div className="p-3 bg-blue-50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-800 rounded-lg space-y-2">
                <div className="text-xs font-semibold text-blue-800 dark:text-blue-200">Customer Approval</div>
                <div className="flex items-center space-x-2">
                  <FormInput label="Approved By (Customer)" value={customerForm.approved_by} onChange={(v) => setCustomerForm({ approved_by: v })} placeholder="Customer representative name" />
                  <button onClick={() => handleCustomerApprove(selectedCR.id)} className="mt-5 px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer">
                    Record Approval
                  </button>
                </div>
              </div>
            )}
          </div>
        </SectionCard>
      )}
    </div>
  );
}

// ─── Deliverables Tab ─────────────────────────────────────────────────────────

function DeliverablesTab({
  workflowId,
  baselines,
  estimation,
  analysisFlags,
  onNavigateTab,
}: {
  workflowId: number;
  baselines: any[];
  estimation: any;
  analysisFlags: any[];
  onNavigateTab: (tab: TabId) => void;
}) {
  const masterXlsxUrl = api.getRDMExportUrl(workflowId, 'xlsx');
  const dossierPdfUrl = api.getRDMExportUrl(workflowId, 'dossier_pdf');
  const dossierHtmlUrl = api.getRDMExportUrl(workflowId, 'dossier_html');
  const srsExportUrl = api.getRDMExportUrl(workflowId, 'srs');
  const srsXlsxUrl = api.getRDMExportUrl(workflowId, 'srs_xlsx');
  const srsHtmlExportUrl = api.getRDMExportUrl(workflowId, 'srs_html');
  const rtmExportUrl = api.getRDMExportUrl(workflowId, 'rtm');
  const rtmXlsxUrl = api.getRDMExportUrl(workflowId, 'rtm_xlsx');
  const crXlsxUrl = api.getRDMExportUrl(workflowId, 'cr_xlsx');
  const testPlanRef = analysisFlags.find((f: any) => f.test_plan_ref)?.test_plan_ref;

  const deliverables = [
    {
      id: 'srs',
      title: 'Signed-off SRS Document',
      status: baselines.length > 0 ? 'done' : 'in_progress',
      owner: 'Customer / BA Team',
      version: baselines[0]?.version_label || '—',
      lastUpdated: baselines[0]?.created_at,
      action: (
        <div className="flex flex-wrap items-center gap-2">
          <a href={srsXlsxUrl} download className="flex items-center space-x-1 px-2.5 py-1 rounded bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 text-[11px] font-medium hover:bg-emerald-100 transition-colors">
            <FileSpreadsheet className="w-3.5 h-3.5" />
            <span>Excel (.xlsx)</span>
          </a>
          <a href={srsExportUrl} download className="flex items-center space-x-1 text-[11px] text-blue-600 dark:text-blue-400 hover:underline">
            <Download className="w-3 h-3" />
            <span>CSV</span>
          </a>
          <a href={srsHtmlExportUrl} target="_blank" rel="noopener noreferrer" className="flex items-center space-x-1 text-[11px] text-slate-600 dark:text-slate-400 hover:underline">
            <Printer className="w-3 h-3" />
            <span>Print HTML</span>
          </a>
        </div>
      ),
    },
    {
      id: 'rtm',
      title: 'Requirements Traceability Matrix (RTM)',
      status: 'in_progress',
      owner: 'Project Manager',
      version: 'Bi-directional Live',
      lastUpdated: undefined,
      action: (
        <div className="flex flex-wrap items-center gap-2">
          <a href={rtmXlsxUrl} download className="flex items-center space-x-1 px-2.5 py-1 rounded bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 text-[11px] font-medium hover:bg-emerald-100 transition-colors">
            <FileSpreadsheet className="w-3.5 h-3.5" />
            <span>Excel (.xlsx)</span>
          </a>
          <a href={rtmExportUrl} download className="flex items-center space-x-1 text-[11px] text-blue-600 dark:text-blue-400 hover:underline">
            <Download className="w-3 h-3" />
            <span>CSV</span>
          </a>
          <button onClick={() => onNavigateTab('rtm')} className="text-[11px] text-blue-600 dark:text-blue-400 hover:underline cursor-pointer">
            View Live
          </button>
        </div>
      ),
    },
    {
      id: 'changes',
      title: 'Change Requests & CCB Governance Log',
      status: 'in_progress',
      owner: 'Project Manager / CCB',
      version: 'Stage E Active',
      lastUpdated: undefined,
      action: (
        <div className="flex flex-wrap items-center gap-2">
          <a href={crXlsxUrl} download className="flex items-center space-x-1 px-2.5 py-1 rounded bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 text-[11px] font-medium hover:bg-emerald-100 transition-colors">
            <FileSpreadsheet className="w-3.5 h-3.5" />
            <span>Excel (.xlsx)</span>
          </a>
          <button onClick={() => onNavigateTab('changes')} className="text-[11px] text-blue-600 dark:text-blue-400 hover:underline cursor-pointer">
            View CCB Log
          </button>
        </div>
      ),
    },
    {
      id: 'estimation',
      title: 'Revised estimation and Revised Plan',
      status: estimation?.status === 'approved' ? 'done' : estimation ? 'in_progress' : 'not_started',
      owner: 'CDO (Approved by CEO)',
      version: estimation?.qms_id || 'EST-001',
      lastUpdated: estimation?.approved_at || estimation?.assessed_at,
      action: (
        <button onClick={() => onNavigateTab('analysis')} className="text-[11px] text-blue-600 dark:text-blue-400 hover:underline cursor-pointer">
          View Assessment
        </button>
      ),
    },
    {
      id: 'testplan',
      title: 'Test Plan',
      status: testPlanRef ? 'done' : 'not_started',
      owner: 'Test Manager',
      version: '—',
      lastUpdated: undefined,
      action: testPlanRef ? <span className="text-[11px] text-slate-500 font-mono">{testPlanRef}</span> : (
        <button onClick={() => onNavigateTab('analysis')} className="text-[11px] text-blue-600 dark:text-blue-400 hover:underline cursor-pointer">
          Attach in Analysis
        </button>
      ),
    },
  ];

  const statusConfig: Record<string, { label: string; cls: string }> = {
    done: { label: 'Done', cls: 'bg-green-100 dark:bg-green-950/40 text-green-800 dark:text-green-200 border-green-200 dark:border-green-800' },
    in_progress: { label: 'In Progress', cls: 'bg-blue-100 dark:bg-blue-950/40 text-blue-800 dark:text-blue-200 border-blue-200 dark:border-blue-800' },
    not_started: { label: 'Not Started', cls: 'bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 border-slate-200 dark:border-slate-700' },
  };

  return (
    <div className="space-y-6">
      {/* Executive Downloads Hub */}
      <div className="bg-gradient-to-r from-blue-900 via-indigo-900 to-slate-900 text-white p-5 rounded-xl shadow-md border border-blue-700/50 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <FileSpreadsheet className="w-5 h-5 text-emerald-400" />
              <h3 className="font-bold text-base text-white">Consolidated Audit & Reporting Package</h3>
            </div>
            <p className="text-xs text-blue-200 max-w-2xl">
              Export and download all generated requirements management deliverables (uses concepts from ISO/IEC/IEEE 29148:2018; not formally assessed): formatted multi-sheet Excel workbooks, executive PDF dossiers, and standalone printable HTML reports.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2.5">
            <a
              href={masterXlsxUrl}
              download
              className="flex items-center space-x-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold shadow-sm transition-all"
            >
              <FileSpreadsheet className="w-4 h-4" />
              <span>Master Excel (.xlsx)</span>
            </a>
            <a
              href={dossierPdfUrl}
              download
              className="flex items-center space-x-1.5 px-3.5 py-2 rounded-lg bg-rose-600 hover:bg-rose-500 text-white text-xs font-semibold shadow-sm transition-all"
            >
              <Download className="w-4 h-4" />
              <span>Executive PDF</span>
            </a>
            <a
              href={dossierHtmlUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center space-x-1.5 px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold shadow-sm transition-all"
            >
              <Printer className="w-4 h-4" />
              <span>Printable Dossier</span>
            </a>
          </div>
        </div>
      </div>

      {/* Deliverable Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {deliverables.map((d) => {
          const sc = statusConfig[d.status] || statusConfig.not_started;
          return (
            <div key={d.id} className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm space-y-3">
              <div className="flex items-start justify-between">
                <div className="font-semibold text-sm text-slate-900 dark:text-slate-100">{d.title}</div>
                <span className={`text-[10px] px-2 py-0.5 rounded border font-medium ${sc.cls}`}>{sc.label}</span>
              </div>
              <div className="text-[11px] text-slate-500 dark:text-slate-400 space-y-0.5">
                <div>Owner: <span className="text-slate-700 dark:text-slate-300">{d.owner}</span></div>
                <div>Version: <span className="font-mono text-slate-700 dark:text-slate-300">{d.version}</span></div>
                {d.lastUpdated && <div>Last Updated: <span className="text-slate-700 dark:text-slate-300">{fmt(d.lastUpdated)}</span></div>}
              </div>
              {d.action && <div className="pt-1">{d.action}</div>}
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ─── Audit Tab ────────────────────────────────────────────────────────────────

function AuditTab({ workflowId }: { workflowId: number }) {
  const [auditEntries, setAuditEntries] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [entityFilter, setEntityFilter] = useState('');
  const [actionFilter, setActionFilter] = useState('');
  const [search, setSearch] = useState('');

  useEffect(() => {
    setLoading(true);
    api.getRDMAudit(workflowId)
      .then(setAuditEntries)
      .catch(() => setAuditEntries([]))
      .finally(() => setLoading(false));
  }, [workflowId]);

  const filtered = auditEntries.filter((e: any) => {
    if (entityFilter && e.entity_type !== entityFilter) return false;
    if (actionFilter && e.action !== actionFilter) return false;
    if (search && !JSON.stringify(e).toLowerCase().includes(search.toLowerCase())) return false;
    return true;
  });

  const entityTypes = [...new Set(auditEntries.map((e: any) => e.entity_type).filter(Boolean))];
  const actions = [...new Set(auditEntries.map((e: any) => e.action).filter(Boolean))];

  if (loading) return <div className="py-8 text-center text-slate-400 text-xs">Loading audit log…</div>;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-2.5 bg-white dark:bg-slate-900 p-3 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm text-xs">
        <div className="flex items-center space-x-2 bg-slate-50 dark:bg-slate-950 px-2.5 py-1.5 rounded-md border border-slate-300 dark:border-slate-700 flex-1 min-w-[180px]">
          <Search className="w-3.5 h-3.5 text-slate-400" />
          <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search audit log…" className="bg-transparent text-xs text-slate-800 dark:text-slate-200 placeholder-slate-400 focus:outline-none w-full" />
        </div>
        <select value={entityFilter} onChange={(e) => setEntityFilter(e.target.value)} className="bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1.5 text-slate-700 dark:text-slate-200 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500">
          <option value="">All Entities</option>
          {entityTypes.map((et) => <option key={et} value={et}>{et}</option>)}
        </select>
        <select value={actionFilter} onChange={(e) => setActionFilter(e.target.value)} className="bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1.5 text-slate-700 dark:text-slate-200 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500">
          <option value="">All Actions</option>
          {actions.map((a) => <option key={a} value={a}>{a}</option>)}
        </select>
        {(entityFilter || actionFilter || search) && (
          <button onClick={() => { setEntityFilter(''); setActionFilter(''); setSearch(''); }} className="text-blue-600 dark:text-blue-400 hover:underline text-xs font-medium cursor-pointer">Clear</button>
        )}
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 text-[10px] uppercase tracking-wider border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="px-3 py-2">Timestamp</th>
                <th className="px-3 py-2">User</th>
                <th className="px-3 py-2">Role</th>
                <th className="px-3 py-2">Action</th>
                <th className="px-3 py-2">Entity</th>
                <th className="px-3 py-2">Summary</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {filtered.length === 0 ? (
                <tr><td colSpan={6} className="text-center py-8 text-slate-400">No audit entries found.</td></tr>
              ) : (
                filtered.map((e: any, idx: number) => (
                  <tr key={idx} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                    <td className="px-3 py-2 whitespace-nowrap text-slate-500">{fmt(e.created_at || e.timestamp)}</td>
                    <td className="px-3 py-2 text-slate-700 dark:text-slate-300">{e.user_name || e.user || '—'}</td>
                    <td className="px-3 py-2 text-slate-500">{e.user_role || e.role || '—'}</td>
                    <td className="px-3 py-2 font-semibold text-slate-700 dark:text-slate-300">{e.action}</td>
                    <td className="px-3 py-2">
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-400 font-mono">
                        {e.entity_type}
                      </span>
                    </td>
                    <td className="px-3 py-2 text-slate-500 max-w-[200px] truncate">
                      {e.changes_summary || e.summary || (e.before ? `Before: ${JSON.stringify(e.before).substring(0, 40)}…` : '—')}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

// ─── Main Page ────────────────────────────────────────────────────────────────

export const RequirementsDevelopmentPage: React.FC = () => {
  const { user } = useAuth();
  const [activePersona, setActivePersona] = useState<QMSPersona>(getPersona());
  const [resetting, setResetting] = useState(false);
  const [projects, setProjects] = useState<any[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<number>(1);
  const [workflow, setWorkflow] = useState<RDMWorkflow | null>(null);
  const [requirements, setRequirements] = useState<any[]>([]);
  const [providers, setProviders] = useState<any[]>([]);
  const [elicitationPlans, setElicitationPlans] = useState<any[]>([]);
  const [artifactReviews, setArtifactReviews] = useState<any[]>([]);
  const [elicitationSessions, setElicitationSessions] = useState<any[]>([]);
  const [conflicts, setConflicts] = useState<any[]>([]);
  const [assumptionsRisks, setAssumptionsRisks] = useState<any[]>([]);
  const [baselines, setBaselines] = useState<any[]>([]);
  const [analysisFlags, setAnalysisFlags] = useState<any[]>([]);
  const [estimation, setEstimation] = useState<any>(null);
  const [changeRequests, setChangeRequests] = useState<any[]>([]);
  const [coverageWarnings, setCoverageWarnings] = useState<any>(null);
  const [dependencyMap, setDependencyMap] = useState<any>(null);
  const [prototypes, setPrototypes] = useState<any[]>([]);
  const [guidelines, setGuidelines] = useState<Record<string, any>>({});
  const [checklistGroups, setChecklistGroups] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<TabId>(() => {
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search);
      const tabParam = params.get('tab') as TabId;
      if (tabParam) return tabParam;
      const hash = window.location.hash.replace('#', '') as TabId;
      if (hash) return hash;
    }
    return 'overview';
  });

  useEffect(() => {
    const handlePersonaChange = (e: any) => {
      setActivePersona(e.detail || getPersona());
    };
    window.addEventListener('persona:changed', handlePersonaChange);
    return () => window.removeEventListener('persona:changed', handlePersonaChange);
  }, []);

  const userRole = activePersona?.role || user?.role || '';
  const normUserRole = userRole.toLowerCase().replace(/[\s_-]+/g, '');
  const canAdvance = ['admin', 'qualitymanager', 'projectmanager', 'deliveryhead'].includes(normUserRole);
  const canApprove = ['admin', 'qualitymanager', 'projectmanager', 'deliveryhead'].includes(normUserRole);

  const loadAll = useCallback(async () => {
    setLoading(true);
    try {
      const [projs, reqs] = await Promise.all([
        api.getProjects(),
        api.getRequirements({ project_id: selectedProjectId }),
      ]);
      setProjects(projs);
      setRequirements(reqs);

      // Load workflow
      let wf: RDMWorkflow | null = null;
      try {
        wf = await api.getRDMWorkflow(selectedProjectId);
        setWorkflow(wf);
      } catch {
        setWorkflow(null);
      }

      if (wf) {
        const wid = wf.id;
        const [
          provs,
          plans,
          confs,
          ar,
          bls,
          flags,
          est,
          crs,
          reviews,
          sessions,
          warnings,
          depMap,
          protoList,
          glines,
          chkList,
        ] = await Promise.allSettled([
          api.getRDMProviders(wid),
          api.getRDMElicitationPlans(wid),
          api.getRDMConflicts(wid),
          api.getRDMAssumptionsRisks(wid),
          api.getRDMBaselines(wid),
          api.getRDMAnalysisFlags(wid),
          api.getRDMEstimation(wid),
          api.getRDMChangeRequests(wid),
          api.getRDMArtifactReviews(wid),
          api.getRDMElicitationSessions(wid),
          api.getRDMCoverageWarnings(wid),
          api.getRDMDependencyMap(wid),
          api.getRDMPrototypes(wid),
          api.getRDMElicitationGuidelines(),
          api.getRDMChecklist(wid),
        ]);

        setProviders(provs.status === 'fulfilled' ? provs.value : []);
        setElicitationPlans(plans.status === 'fulfilled' ? plans.value : []);
        setConflicts(confs.status === 'fulfilled' ? confs.value : []);
        setAssumptionsRisks(ar.status === 'fulfilled' ? ar.value : []);
        setBaselines(bls.status === 'fulfilled' ? bls.value : []);
        setAnalysisFlags(flags.status === 'fulfilled' ? flags.value : []);
        setEstimation(est.status === 'fulfilled' ? est.value : null);
        setChangeRequests(crs.status === 'fulfilled' ? crs.value : []);
        setArtifactReviews(reviews.status === 'fulfilled' ? reviews.value : []);
        setElicitationSessions(sessions.status === 'fulfilled' ? sessions.value : []);
        setCoverageWarnings(warnings.status === 'fulfilled' ? warnings.value : null);
        setDependencyMap(depMap.status === 'fulfilled' ? depMap.value : null);
        setPrototypes(protoList.status === 'fulfilled' ? protoList.value : []);
        setGuidelines(glines.status === 'fulfilled' ? glines.value : {});
        setChecklistGroups(chkList.status === 'fulfilled' ? chkList.value : []);
      } else {
        setProviders([]);
        setElicitationPlans([]);
        setConflicts([]);
        setAssumptionsRisks([]);
        setBaselines([]);
        setAnalysisFlags([]);
        setEstimation(null);
        setChangeRequests([]);
        setArtifactReviews([]);
        setElicitationSessions([]);
        setCoverageWarnings(null);
        setDependencyMap(null);
        setPrototypes([]);
        setGuidelines({});
        setChecklistGroups([]);
      }
    } catch (e) {
      console.error('Failed to load RDM data', e);
    } finally {
      setLoading(false);
    }
  }, [selectedProjectId]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const handleAdvanceStage = async () => {
    if (!workflow) return;
    try {
      const updated = await api.advanceRDMStage(selectedProjectId);
      setWorkflow(updated);
      await loadAll();
    } catch (err: any) {
      alert(`Error advancing stage: ${err.message}`);
    }
  };

  const handleResetDemo = async () => {
    if (!window.confirm('Reset RDM demo dataset to verified baseline?')) return;
    setResetting(true);
    try {
      await api.resetRDMDemo(selectedProjectId);
      await loadAll();
      alert('RDM demo dataset successfully reset to baseline.');
    } catch (err: any) {
      alert(`Reset failed: ${err.message}`);
    } finally {
      setResetting(false);
    }
  };

  const tabs: { id: TabId; label: string; icon: React.ReactNode }[] = [
    { id: 'overview', label: 'Overview & Stages', icon: <LayoutDashboardIcon /> },
    { id: 'providers', label: 'Stage A: Providers & Elicitation', icon: <Users className="w-3.5 h-3.5" /> },
    { id: 'srs', label: 'Stage B: SRS & Sessions', icon: <FileText className="w-3.5 h-3.5" /> },
    { id: 'checklist', label: 'Review Checklist', icon: <CheckSquare className="w-3.5 h-3.5" /> },
    { id: 'assumptions_risks', label: 'Assumptions & Risks', icon: <AlertTriangle className="w-3.5 h-3.5" /> },
    { id: 'baseline', label: 'Baseline & Coverage', icon: <Shield className="w-3.5 h-3.5" /> },
    { id: 'analysis', label: 'Stage C: Analysis', icon: <BarChart3 className="w-3.5 h-3.5" /> },
    { id: 'rtm', label: 'Stage D: Traceability (RTM)', icon: <GitMerge className="w-3.5 h-3.5" /> },
    { id: 'changes', label: 'Stage E: Change Requests', icon: <Clock className="w-3.5 h-3.5" /> },
    { id: 'deliverables', label: 'Deliverables', icon: <Download className="w-3.5 h-3.5" /> },
    { id: 'audit', label: 'Audit Trail', icon: <Filter className="w-3.5 h-3.5" /> },
  ];

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
              <ClipboardList className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              <span>Requirements Development & Management</span>
            </h2>
            <span className="text-xs px-2 py-0.5 rounded font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
              RDM Module
            </span>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            5-stage procedure: Identify → Develop → Analyse → Manage → Change Requests
          </p>
        </div>

        <div className="flex items-center space-x-2">
          {/* Active Persona indicator */}
          <div className="hidden sm:flex items-center space-x-1.5 px-2.5 py-1.5 rounded-md bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-xs">
            <Shield className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span className="text-slate-500 dark:text-slate-400">Acting as:</span>
            <span className="font-semibold text-slate-800 dark:text-slate-200">{activePersona.role}</span>
          </div>

          <button
            onClick={handleResetDemo}
            disabled={resetting}
            title="Reset RDM demo data to initial verified baseline"
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md text-xs font-medium bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors shadow-sm cursor-pointer disabled:opacity-60"
          >
            <RotateCcw className={`w-3.5 h-3.5 text-blue-600 ${resetting ? 'animate-spin' : ''}`} />
            <span>{resetting ? 'Resetting…' : 'Reset Demo Data'}</span>
          </button>

          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(Number(e.target.value))}
            className="px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-md text-xs font-medium text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
            aria-label="Select project"
          >
            {projects.map((p: any) => (
              <option key={p.id} value={p.id}>
                {p.code} - {p.name}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1 overflow-x-auto border-b border-slate-200 dark:border-slate-800 pb-0">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            aria-label={`Switch to ${tab.label} tab`}
            className={`flex items-center space-x-1.5 px-3 py-2.5 text-xs font-medium whitespace-nowrap border-b-2 transition-colors cursor-pointer ${
              activeTab === tab.id
                ? 'border-blue-600 dark:border-blue-400 text-blue-600 dark:text-blue-400'
                : 'border-transparent text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200 hover:border-slate-300 dark:hover:border-slate-600'
            }`}
          >
            {tab.icon}
            <span>{tab.label}</span>
            {tab.id === 'changes' && changeRequests.filter((cr) => !['closed', 'rejected'].includes(cr.status)).length > 0 && (
              <span className="px-1.5 py-0.5 rounded-full text-[10px] bg-orange-100 dark:bg-orange-950/40 text-orange-700 dark:text-orange-300 font-bold">
                {changeRequests.filter((cr) => !['closed', 'rejected'].includes(cr.status)).length}
              </span>
            )}
            {tab.id === 'checklist' && checklistGroups.length > 0 && (
              <span className="px-1.5 py-0.5 rounded-full text-[10px] bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 font-medium">
                {checklistGroups.flatMap((g) => g.items || []).filter((i: any) => Boolean(i.signed_at)).length}/
                {checklistGroups.flatMap((g) => g.items || []).length}
              </span>
            )}
          </button>
        ))}
      </div>

      {/* Content */}
      {loading ? (
        <div className="py-12 text-center text-slate-400 text-xs">
          <div className="w-6 h-6 border-2 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto mb-2" />
          Loading RDM data…
        </div>
      ) : (
        <>
          {activeTab === 'overview' && (
            <OverviewTab
              workflow={workflow}
              requirements={requirements}
              changeRequests={changeRequests}
              conflicts={conflicts}
              baselines={baselines}
              estimation={estimation}
              onAdvance={handleAdvanceStage}
              canAdvance={canAdvance}
            />
          )}
          {activeTab === 'providers' && workflow && (
            <ProvidersTab
              workflowId={workflow.id}
              workflow={workflow}
              providers={providers}
              elicitationPlans={elicitationPlans}
              artifactReviews={artifactReviews}
              guidelines={guidelines}
              onRefresh={loadAll}
              userRole={userRole}
              canApprove={canApprove}
            />
          )}
          {activeTab === 'providers' && !workflow && (
            <EmptyState message="No workflow found. Use the Overview tab to create or advance one." />
          )}
          {activeTab === 'srs' && workflow && (
            <SRSTab
              workflowId={workflow.id}
              workflow={workflow}
              requirements={requirements}
              sessions={elicitationSessions}
              providers={providers}
              conflicts={conflicts}
              dependencyMap={dependencyMap}
              prototypes={prototypes}
              onRefresh={loadAll}
            />
          )}
          {activeTab === 'srs' && !workflow && <EmptyState message="No workflow found." />}
          {activeTab === 'checklist' && workflow && <ChecklistTab workflowId={workflow.id} />}
          {activeTab === 'checklist' && !workflow && <EmptyState message="No workflow found." />}
          {activeTab === 'assumptions_risks' && workflow && (
            <AssumptionsRisksTab
              workflowId={workflow.id}
              assumptionsRisks={assumptionsRisks}
              providers={providers}
              onRefresh={loadAll}
              userRole={userRole}
            />
          )}
          {activeTab === 'baseline' && workflow && (
            <BaselineTab
              workflowId={workflow.id}
              baselines={baselines}
              coverageWarnings={coverageWarnings}
              requirements={requirements}
              conflicts={conflicts}
              assumptionsRisks={assumptionsRisks}
              checklistGroups={checklistGroups}
              onRefresh={loadAll}
            />
          )}
          {activeTab === 'analysis' && workflow && (
            <AnalysisTab
              workflowId={workflow.id}
              requirements={requirements}
              analysisFlags={analysisFlags}
              estimation={estimation}
              onRefresh={loadAll}
              userRole={userRole}
            />
          )}
          {activeTab === 'analysis' && !workflow && <EmptyState message="No workflow found." />}
          {activeTab === 'rtm' && workflow && (
            <RTMTab projectId={selectedProjectId} workflowId={workflow.id} />
          )}
          {activeTab === 'rtm' && !workflow && <EmptyState message="No workflow found." />}
          {activeTab === 'changes' && workflow && (
            <ChangeRequestsTab
              workflowId={workflow.id}
              changeRequests={changeRequests}
              onRefresh={loadAll}
              userRole={userRole}
            />
          )}
          {activeTab === 'changes' && !workflow && <EmptyState message="No workflow found." />}
          {activeTab === 'deliverables' && workflow && (
            <DeliverablesTab
              workflowId={workflow.id}
              baselines={baselines}
              estimation={estimation}
              analysisFlags={analysisFlags}
              onNavigateTab={setActiveTab}
            />
          )}
          {activeTab === 'deliverables' && !workflow && <EmptyState message="No workflow found." />}
          {activeTab === 'audit' && workflow && <AuditTab workflowId={workflow.id} />}
          {activeTab === 'audit' && !workflow && <EmptyState message="No workflow found." />}
        </>
      )}
    </div>
  );
};

// tiny inline icon to avoid importing LayoutDashboard (already in Sidebar)
function LayoutDashboardIcon() {
  return <ClipboardList className="w-3.5 h-3.5" />;
}


