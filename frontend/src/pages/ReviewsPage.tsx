import React, { useEffect, useState, useCallback } from 'react';
import { api } from '../api';
import { Review, Project, Requirement, ReviewIndependenceAssessment, ReviewDebtBoard, ReviewDebtItem, TopDebtor } from '../types';
import { useAuth } from '../context/AuthContext';
import { Badge } from '../components/Badge';
import { Modal } from '../components/Modal';
import {
  CheckSquare,
  ShieldCheck,
  CheckCircle2,
  XCircle,
  ExternalLink,
  Lock,
  AlertTriangle,
  Layers,
  Code2,
  Plus,
  AlertCircle,
  CheckCircle,
  GitBranch,
  FileCheck,
  BarChart3,
  TrendingUp,
  Tag,
  UserCheck,
  Clock,
  RotateCw,
  Users,
  Flame,
  ArrowRight,
  Filter,
} from 'lucide-react';

export type ReviewTabType = 'design' | 'code' | 'requirement' | 'estimation' | 'milestone' | 'all' | 'review_debt';

interface ReviewsPageProps {
  initialTab?: ReviewTabType;
}

export const ReviewsPage: React.FC<ReviewsPageProps> = ({ initialTab = 'design' }) => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<ReviewTabType>(initialTab);
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<number>(1);
  const [reviews, setReviews] = useState<Review[]>([]);
  const [requirements, setRequirements] = useState<Requirement[]>([]);
  const [selectedReview, setSelectedReview] = useState<Review | null>(null);
  const selectedReviewIdRef = React.useRef<number | null>(null);
  const [loading, setLoading] = useState(true);

  // Procedure metrics
  const [procedureMetrics, setProcedureMetrics] = useState<any>(null);

  // Signature Add-on 4: Review Debt Board state
  const [debtBoard, setDebtBoard] = useState<ReviewDebtBoard | null>(null);
  const [loadingDebt, setLoadingDebt] = useState(false);
  const [debtSeverityFilter, setDebtSeverityFilter] = useState<'all' | 'Major' | 'Minor' | 'Observation'>('all');

  // Signature Add-on 4: Reviewer Independence assessment
  const [selectedIndependence, setSelectedIndependence] = useState<ReviewIndependenceAssessment | null>(null);

  // Findings for the selected review
  const [findings, setFindings] = useState<any[]>([]);
  const [loadingFindings, setLoadingFindings] = useState(false);
  const [detailSubTab, setDetailSubTab] = useState<'checklist' | 'findings'>('checklist');

  // Modals & Forms
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newReviewForm, setNewReviewForm] = useState({
    title: '',
    target_ref: '',
    review_type: 'design',
    artifact_type: 'design',
    requirement_id: undefined as number | undefined,
  });

  // Add Finding Modal
  const [showAddFindingModal, setShowAddFindingModal] = useState(false);
  const [newFindingForm, setNewFindingForm] = useState({
    location: '',
    description: '',
    severity: 'Major',
    category: 'omission',
    owner: '',
  });

  // Verify Finding Modal
  const [verifyFindingId, setVerifyFindingId] = useState<number | null>(null);
  const [verifyNotes, setVerifyNotes] = useState('');

  // Formal Review Decision Modal
  const [showDecisionModal, setShowDecisionModal] = useState(false);
  const [decisionOutcome, setDecisionOutcome] = useState<'Accepted' | 'Accepted with actions' | 'Re-review required' | 'Rejected'>('Accepted');
  const [exitCriteriaMet, setExitCriteriaMet] = useState(true);
  const [reworkOwner, setReworkOwner] = useState('');
  const [reworkDueDate, setReworkDueDate] = useState('');
  const [decisionComments, setDecisionComments] = useState('');
  const [actionError, setActionError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    selectedReviewIdRef.current = selectedReview?.id || null;
  }, [selectedReview]);

  useEffect(() => {
    if (initialTab && initialTab !== activeTab) {
      setActiveTab(initialTab);
    }
  }, [initialTab, activeTab]);

  const loadMetrics = async () => {
    try {
      const data = await api.getReviewProcedureMetrics();
      setProcedureMetrics(data);
    } catch (e) {
      console.error('Failed to load review procedure metrics', e);
    }
  };

  const loadReviewDebt = useCallback(async () => {
    setLoadingDebt(true);
    try {
      const data = await api.getReviewDebt({ projectId: selectedProjectId });
      setDebtBoard(data);
    } catch (e) {
      console.error('Failed to load review debt', e);
    } finally {
      setLoadingDebt(false);
    }
  }, [selectedProjectId]);

  const loadFindings = useCallback(async (reviewId: number) => {
    setLoadingFindings(true);
    try {
      const data = await api.getReviewFindings(reviewId);
      setFindings(data);
    } catch (e) {
      console.error('Failed to load review findings', e);
      setFindings([]);
    } finally {
      setLoadingFindings(false);
    }
  }, []);

  const loadData = useCallback(async () => {
    if (activeTab === 'review_debt') {
      loadReviewDebt();
      return;
    }
    setLoading(true);
    setActionError(null);
    try {
      const params: any = { project_id: selectedProjectId };
      if (activeTab !== 'all') {
        params.review_type = activeTab;
      }
      const [projs, revs, reqs] = await Promise.all([
        api.getProjects(),
        api.getReviews(params),
        api.getRequirements({ project_id: selectedProjectId }),
      ]);
      setProjects(projs);
      setReviews(revs);
      setRequirements(reqs);

      if (revs.length > 0) {
        const currentId = selectedReviewIdRef.current;
        const target = currentId ? revs.find((r) => r.id === currentId) || revs[0] : revs[0];
        const full = await api.getReview(target.id);
        setSelectedReview(full);
        loadFindings(full.id);
      } else {
        setSelectedReview(null);
        setFindings([]);
      }
    } catch (e) {
      console.error('Failed to load reviews data', e);
    } finally {
      setLoading(false);
    }
  }, [selectedProjectId, activeTab, loadFindings, loadReviewDebt]);

  useEffect(() => {
    loadData();
    loadMetrics();
    loadReviewDebt();
  }, [loadData, loadReviewDebt]);

  useEffect(() => {
    if (selectedReview) {
      if (selectedReview.independence_assessment) {
        setSelectedIndependence(selectedReview.independence_assessment as ReviewIndependenceAssessment);
      } else {
        api.getReviewIndependence(selectedReview.id)
          .then(setSelectedIndependence)
          .catch((err) => {
            console.warn('Could not load independence assessment', err);
            setSelectedIndependence(null);
          });
      }
    } else {
      setSelectedIndependence(null);
    }
  }, [selectedReview]);

  const handleSelectReview = async (rev: Review) => {
    setActionError(null);
    try {
      const full = await api.getReview(rev.id);
      setSelectedReview(full);
      loadFindings(full.id);
    } catch (err: any) {
      alert(`Failed to load review: ${err.message}`);
    }
  };

  const handleChecklistResult = async (
    itemId: number,
    newResult: 'pass' | 'fail' | 'not_applicable' | 'pending'
  ) => {
    setActionError(null);
    let comments = '';
    if (newResult === 'fail' || newResult === 'not_applicable') {
      const promptComment = window.prompt(
        `Please provide mandatory explanation for marking this checklist item as ${newResult.toUpperCase()}:`
      );
      if (!promptComment || promptComment.trim().length === 0) {
        alert('An explanation is required when an item fails or is marked Not Applicable.');
        return;
      }
      comments = promptComment.trim();
    }

    try {
      await api.updateChecklistItem(itemId, { result: newResult, comments: comments || undefined });
      if (selectedReview) {
        const full = await api.getReview(selectedReview.id);
        setSelectedReview(full);
      }
    } catch (err: any) {
      alert(`Error updating checklist item: ${err.message}`);
    }
  };

  const handleAddFinding = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedReview) return;
    setSaving(true);
    setActionError(null);
    try {
      await api.createReviewFinding(selectedReview.id, newFindingForm);
      setShowAddFindingModal(false);
      setNewFindingForm({
        location: '',
        description: '',
        severity: 'Major',
        category: 'omission',
        owner: '',
      });
      loadFindings(selectedReview.id);
      loadMetrics();
      loadReviewDebt();
    } catch (err: any) {
      setActionError(err.message || 'Failed to add review finding.');
    } finally {
      setSaving(false);
    }
  };

  const handleVerifyFinding = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!verifyFindingId || !selectedReview) return;
    setSaving(true);
    setActionError(null);
    try {
      await api.verifyReviewFinding(verifyFindingId, { notes: verifyNotes });
      setVerifyFindingId(null);
      setVerifyNotes('');
      loadFindings(selectedReview.id);
      loadMetrics();
      loadReviewDebt();
      alert('Finding successfully verified by independent reviewer!');
    } catch (err: any) {
      setActionError(err.message || 'Verification rejected by server.');
    } finally {
      setSaving(false);
    }
  };

  const handleUpdateFindingStatus = async (findingId: number, status: string) => {
    if (!selectedReview) return;
    try {
      await api.updateReviewFinding(findingId, { status });
      loadFindings(selectedReview.id);
      loadMetrics();
      loadReviewDebt();
    } catch (err: any) {
      alert(`Error updating finding status: ${err.message}`);
    }
  };

  const handleDecisionSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedReview) return;
    setSaving(true);
    setActionError(null);
    try {
      await api.updateReview(selectedReview.id, {
        decision: decisionOutcome,
        status: decisionOutcome === 'Accepted' ? 'passed' : decisionOutcome === 'Rejected' ? 'failed' : 'in_progress',
        outcome: decisionOutcome === 'Accepted' ? 'approved' : decisionOutcome === 'Rejected' ? 'rejected' : 'rework_required',
        outcome_notes: decisionComments,
        exit_criteria_met: exitCriteriaMet,
        rework_owner: reworkOwner || undefined,
        rework_due_date: reworkDueDate ? new Date(reworkDueDate).toISOString() : undefined,
      });

      setShowDecisionModal(false);
      setDecisionComments('');
      loadData();
      loadMetrics();
      loadReviewDebt();
      alert(`Review decision '${decisionOutcome.toUpperCase()}' recorded successfully.`);
    } catch (err: any) {
      setActionError(err.message || 'Review decision rejected by server.');
    } finally {
      setSaving(false);
    }
  };

  const openMajorFindings = findings.filter((f) => f.severity === 'Major' && f.status === 'Open');
  const hasOpenMajorFindings = openMajorFindings.length > 0;

  return (
    <div className="space-y-6">
      {/* Review Procedure Header & Metrics Bar */}
      <div className="flex flex-col gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2">
              <FileCheck className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                Review Procedure Engine & Review Debt
              </h2>
              <span className="text-xs px-2 py-0.5 rounded font-medium bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 border border-blue-200">
                Phase 4 + Add-on 4
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
              Reusable procedure engine across Requirements, Architecture, Code, Estimation, and Milestones with Review Debt ageing and Reviewer Independence verification.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* Project Selector */}
            <select
              value={selectedProjectId}
              onChange={(e) => setSelectedProjectId(Number(e.target.value))}
              className="px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded-md text-xs font-medium text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.code} - {p.name}
                </option>
              ))}
            </select>

            <button
              onClick={() => setShowCreateModal(true)}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>Initiate Review</span>
            </button>
          </div>
        </div>

        {/* Review Procedure Metrics Cards */}
        {procedureMetrics && (
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <div className="p-3 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="flex items-center justify-between text-[11px] text-slate-500">
                <span>Effectiveness</span>
                <TrendingUp className="w-3.5 h-3.5 text-blue-500" />
              </div>
              <div className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-0.5">
                {procedureMetrics.review_effectiveness_pct}%
              </div>
              <div className="text-[10px] text-slate-400">Found in review vs total</div>
            </div>

            <div className="p-3 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="flex items-center justify-between text-[11px] text-slate-500">
                <span>Active Findings</span>
                <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
              </div>
              <div className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-0.5">
                {procedureMetrics.open_findings_count} / {procedureMetrics.total_findings_count}
              </div>
              <div className="text-[10px] text-slate-400">{procedureMetrics.major_open_findings_count} Major open</div>
            </div>

            <div className="p-3 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="flex items-center justify-between text-[11px] text-slate-500">
                <span>Resolution Rate</span>
                <CheckCircle className="w-3.5 h-3.5 text-emerald-500" />
              </div>
              <div className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-0.5">
                {procedureMetrics.completion_percentage}%
              </div>
              <div className="text-[10px] text-slate-400">Verified or closed</div>
            </div>

            <div className="p-3 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="flex items-center justify-between text-[11px] text-slate-500">
                <span>Mean Turnaround</span>
                <BarChart3 className="w-3.5 h-3.5 text-indigo-500" />
              </div>
              <div className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-0.5">
                {procedureMetrics.average_days_to_close}d
              </div>
              <div className="text-[10px] text-slate-400">Avg days to close</div>
            </div>

            <div className="p-3 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="flex items-center justify-between text-[11px] text-slate-500">
                <span>Total Reviews</span>
                <ShieldCheck className="w-3.5 h-3.5 text-purple-500" />
              </div>
              <div className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-0.5">
                {procedureMetrics.total_reviews_count}
              </div>
              <div className="text-[10px] text-slate-400">{procedureMetrics.closed_reviews_count} closed & immutable</div>
            </div>
          </div>
        )}

        {/* Tab Toggle for Review Types */}
        <div className="flex flex-wrap items-center bg-slate-100 dark:bg-slate-800 p-1 rounded-md text-xs">
          {[
            { id: 'design', label: 'Design', icon: Layers },
            { id: 'code', label: 'Code', icon: Code2 },
            { id: 'requirement', label: 'Requirements', icon: FileCheck },
            { id: 'estimation', label: 'Estimation', icon: BarChart3 },
            { id: 'milestone', label: 'Milestone', icon: ShieldCheck },
            { id: 'all', label: 'All Reviews', icon: CheckSquare },
            { id: 'review_debt', label: 'Review Debt Board', icon: AlertCircle },
          ].map((t) => {
            const Icon = t.icon;
            const isActive = activeTab === t.id;
            return (
              <button
                key={t.id}
                onClick={() => {
                  setActiveTab(t.id as any);
                  setSelectedReview(null);
                }}
                className={`px-3 py-1 rounded text-xs font-medium flex items-center space-x-1.5 transition-colors cursor-pointer ${
                  isActive
                    ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-400 font-semibold shadow-sm'
                    : 'text-slate-600 dark:text-slate-400 hover:text-slate-900'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                <span>{t.label}</span>
                {t.id === 'review_debt' && debtBoard && debtBoard.review_debt_count > 0 && (
                  <span className="px-1.5 py-0.2 rounded-full text-[10px] font-bold bg-red-600 text-white ml-1">
                    {debtBoard.review_debt_count}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* Main Review View or Review Debt Board View */}
      {activeTab === 'review_debt' ? (
        /* REVIEW DEBT BOARD VIEW */
        <div className="space-y-6">
          {/* Header & Controls */}
          <div className="p-4 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div className="flex items-center space-x-2">
                <AlertCircle className="w-5 h-5 text-red-600 dark:text-red-400" />
                <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                  Review Debt Board & Ageing Engine
                </h3>
                <span className="text-xs px-2 py-0.5 rounded font-mono font-medium bg-red-100 dark:bg-red-950/60 text-red-800 dark:text-red-300 border border-red-200 dark:border-red-800">
                  Signature Add-on 4
                </span>
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
                Monitors unreviewed engineering artifacts, unclosed reviews, findings exceeding resolution SLA, and reviewer debt accountability.
              </p>
            </div>

            <div className="flex items-center space-x-2">
              <button
                onClick={loadReviewDebt}
                disabled={loadingDebt}
                className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-medium transition-colors shadow-sm cursor-pointer"
              >
                <RotateCw className={`w-3.5 h-3.5 text-blue-600 dark:text-blue-400 ${loadingDebt ? 'animate-spin' : ''}`} />
                <span>{loadingDebt ? 'Refreshing...' : 'Refresh Debt Analytics'}</span>
              </button>
            </div>
          </div>

          {loadingDebt && !debtBoard ? (
            <div className="p-12 text-center text-xs text-slate-500">
              Calculating organization review debt, ageing distribution, and top debtors...
            </div>
          ) : !debtBoard ? (
            <div className="p-8 text-center text-xs text-slate-500 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800">
              No review debt telemetry available for this project.
            </div>
          ) : (
            <>
              {/* Summary KPI Cards */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                <div className="p-4 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
                  <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                    <span>Total Review Debt</span>
                    <AlertTriangle className="w-4 h-4 text-red-500" />
                  </div>
                  <div className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                    {debtBoard.review_debt_count}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    {debtBoard.review_debt_count === 0 ? 'Zero outstanding debt' : 'Unresolved debt items'}
                  </div>
                </div>

                <div className="p-4 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
                  <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                    <span>Overdue Findings</span>
                    <Flame className="w-4 h-4 text-amber-500" />
                  </div>
                  <div className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                    {debtBoard.overdue_findings_count}
                  </div>
                  <div className="text-[11px] text-red-600 dark:text-red-400 font-semibold mt-1">
                    {debtBoard.open_major_findings_count} Major findings open
                  </div>
                </div>

                <div className="p-4 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
                  <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                    <span>Unclosed Reviews</span>
                    <Clock className="w-4 h-4 text-blue-500" />
                  </div>
                  <div className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                    {debtBoard.unclosed_reviews_count}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    Reviews past planned date
                  </div>
                </div>

                <div className="p-4 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
                  <div className="flex items-center justify-between text-xs text-slate-500 mb-1">
                    <span>Unreviewed Artifacts</span>
                    <FileCheck className="w-4 h-4 text-purple-500" />
                  </div>
                  <div className="text-2xl font-bold text-slate-900 dark:text-slate-100">
                    {debtBoard.unreviewed_artifacts_count}
                  </div>
                  <div className="text-[11px] text-slate-400 mt-1">
                    Artifacts lacking formal review
                  </div>
                </div>
              </div>

              {/* Ageing Distribution Section */}
              <div className="p-5 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm space-y-3">
                <div className="flex items-center justify-between">
                  <div>
                    <h4 className="text-xs font-semibold text-slate-900 dark:text-slate-100 uppercase tracking-wider">
                      Review Debt Ageing Distribution (SLA Exposure)
                    </h4>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      Categorized by time elapsed since artifact release, review creation, or finding logging.
                    </p>
                  </div>
                  <div className="text-xs font-mono text-slate-500">
                    SLA Max: Major (3d), Minor (7d), Review (5d)
                  </div>
                </div>

                {/* Progress Bar Representation */}
                <div className="w-full bg-slate-100 dark:bg-slate-800 rounded-full h-3 overflow-hidden flex">
                  {(() => {
                    const total = debtBoard.review_debt_count || 1;
                    const b1 = ((debtBoard.ageing_summary['< 7 days'] || 0) / total) * 100;
                    const b2 = ((debtBoard.ageing_summary['7-14 days'] || 0) / total) * 100;
                    const b3 = ((debtBoard.ageing_summary['15-30 days'] || 0) / total) * 100;
                    const b4 = ((debtBoard.ageing_summary['> 30 days'] || 0) / total) * 100;
                    return (
                      <>
                        <div style={{ width: `${b1}%` }} className="bg-emerald-500 h-full" title={`< 7 days: ${debtBoard.ageing_summary['< 7 days']}`} />
                        <div style={{ width: `${b2}%` }} className="bg-blue-500 h-full" title={`7-14 days: ${debtBoard.ageing_summary['7-14 days']}`} />
                        <div style={{ width: `${b3}%` }} className="bg-amber-500 h-full" title={`15-30 days: ${debtBoard.ageing_summary['15-30 days']}`} />
                        <div style={{ width: `${b4}%` }} className="bg-red-600 h-full" title={`> 30 days: ${debtBoard.ageing_summary['> 30 days']}`} />
                      </>
                    );
                  })()}
                </div>

                {/* 4 Ageing Cards */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-2">
                  <div className="p-3 bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-900 rounded-lg">
                    <div className="text-[11px] font-semibold text-emerald-800 dark:text-emerald-300">
                      &lt; 7 Days (Low)
                    </div>
                    <div className="text-lg font-bold text-emerald-900 dark:text-emerald-200 mt-0.5">
                      {debtBoard.ageing_summary['< 7 days']}
                    </div>
                    <div className="text-[10px] text-emerald-700/70 dark:text-emerald-400">Within normal review cycle</div>
                  </div>

                  <div className="p-3 bg-blue-50/50 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-900 rounded-lg">
                    <div className="text-[11px] font-semibold text-blue-800 dark:text-blue-300">
                      7 - 14 Days (Moderate)
                    </div>
                    <div className="text-lg font-bold text-blue-900 dark:text-blue-200 mt-0.5">
                      {debtBoard.ageing_summary['7-14 days']}
                    </div>
                    <div className="text-[10px] text-blue-700/70 dark:text-blue-400">Approaching escalation threshold</div>
                  </div>

                  <div className="p-3 bg-amber-50/50 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-900 rounded-lg">
                    <div className="text-[11px] font-semibold text-amber-800 dark:text-amber-300">
                      15 - 30 Days (Elevated)
                    </div>
                    <div className="text-lg font-bold text-amber-900 dark:text-amber-200 mt-0.5">
                      {debtBoard.ageing_summary['15-30 days']}
                    </div>
                    <div className="text-[10px] text-amber-700/70 dark:text-amber-400">Past standard resolution window</div>
                  </div>

                  <div className="p-3 bg-red-50/50 dark:bg-red-950/20 border border-red-200 dark:border-red-900 rounded-lg">
                    <div className="text-[11px] font-semibold text-red-800 dark:text-red-300">
                      &gt; 30 Days (Critical)
                    </div>
                    <div className="text-lg font-bold text-red-900 dark:text-red-200 mt-0.5">
                      {debtBoard.ageing_summary['> 30 days']}
                    </div>
                    <div className="text-[10px] text-red-700/70 dark:text-red-400">Severe review debt breach</div>
                  </div>
                </div>
              </div>

              {/* Top Debtors Leaderboard */}
              <div className="bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
                <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
                  <div className="flex items-center space-x-2">
                    <Users className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                    <h4 className="text-xs font-semibold text-slate-900 dark:text-slate-100 uppercase tracking-wider">
                      Top Debtors Leaderboard (Review Accountability)
                    </h4>
                  </div>
                  <span className="text-xs text-slate-500 font-mono">
                    {debtBoard.top_debtors.length} Action Owners
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-950 border-b border-slate-200 dark:border-slate-800 text-[11px] text-slate-500">
                        <th className="py-2.5 px-4 font-semibold">Rank</th>
                        <th className="py-2.5 px-4 font-semibold">Owner / Reviewer</th>
                        <th className="py-2.5 px-4 font-semibold">Role</th>
                        <th className="py-2.5 px-4 font-semibold text-center">Open Findings</th>
                        <th className="py-2.5 px-4 font-semibold text-center">Unclosed Reviews</th>
                        <th className="py-2.5 px-4 font-semibold text-center">Total Debt Score</th>
                        <th className="py-2.5 px-4 font-semibold text-right">Oldest Item</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {debtBoard.top_debtors.length === 0 ? (
                        <tr>
                          <td colSpan={7} className="py-6 text-center text-slate-400 text-xs">
                            No active debtors. All review findings and actions are up to date!
                          </td>
                        </tr>
                      ) : (
                        debtBoard.top_debtors.map((debtor, idx) => (
                          <tr key={debtor.name} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                            <td className="py-2.5 px-4 font-mono font-bold text-slate-400">
                              #{idx + 1}
                            </td>
                            <td className="py-2.5 px-4 font-semibold text-slate-900 dark:text-slate-100">
                              {debtor.name}
                            </td>
                            <td className="py-2.5 px-4 text-slate-500">
                              <span className="px-2 py-0.5 rounded text-[10px] bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-mono">
                                {debtor.role}
                              </span>
                            </td>
                            <td className="py-2.5 px-4 text-center font-mono">
                              <span className={debtor.open_findings_count > 0 ? 'text-red-600 dark:text-red-400 font-bold' : 'text-slate-400'}>
                                {debtor.open_findings_count}
                              </span>
                            </td>
                            <td className="py-2.5 px-4 text-center font-mono">
                              <span className={debtor.unclosed_reviews_count > 0 ? 'text-amber-600 dark:text-amber-400 font-bold' : 'text-slate-400'}>
                                {debtor.unclosed_reviews_count}
                              </span>
                            </td>
                            <td className="py-2.5 px-4 text-center font-mono">
                              <span className="px-2 py-0.5 rounded font-bold text-xs bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800">
                                {debtor.total_debt}
                              </span>
                            </td>
                            <td className="py-2.5 px-4 text-right font-mono text-slate-500">
                              {debtor.oldest_age_days}d
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Overdue Findings Table (Highlighting Seeded Major Finding) */}
              <div className="bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden space-y-0">
                <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center space-x-2">
                      <Flame className="w-4 h-4 text-red-500" />
                      <h4 className="text-xs font-semibold text-slate-900 dark:text-slate-100 uppercase tracking-wider">
                        Overdue Review Findings (Exceeding SLA)
                      </h4>
                    </div>
                    <p className="text-[11px] text-slate-500 mt-0.5">
                      Findings that remain open beyond resolution turnaround SLA. Open Major findings block release qualification.
                    </p>
                  </div>

                  {/* Severity Filter */}
                  <div className="flex items-center space-x-1 bg-slate-100 dark:bg-slate-800 p-1 rounded text-xs">
                    {(['all', 'Major', 'Minor', 'Observation'] as const).map((sev) => (
                      <button
                        key={sev}
                        onClick={() => setDebtSeverityFilter(sev)}
                        className={`px-2 py-0.5 rounded text-[10px] font-semibold transition-colors cursor-pointer ${
                          debtSeverityFilter === sev
                            ? 'bg-white dark:bg-slate-700 text-blue-600 dark:text-blue-400 shadow-sm'
                            : 'text-slate-500 hover:text-slate-900 dark:hover:text-slate-200'
                        }`}
                      >
                        {sev === 'all' ? 'All Severities' : sev}
                      </button>
                    ))}
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-950 border-b border-slate-200 dark:border-slate-800 text-[11px] text-slate-500">
                        <th className="py-2.5 px-4 font-semibold">Finding ID</th>
                        <th className="py-2.5 px-4 font-semibold">Location</th>
                        <th className="py-2.5 px-4 font-semibold">Description</th>
                        <th className="py-2.5 px-4 font-semibold">Severity</th>
                        <th className="py-2.5 px-4 font-semibold">Category</th>
                        <th className="py-2.5 px-4 font-semibold">Owner</th>
                        <th className="py-2.5 px-4 font-semibold">Age / SLA Breached</th>
                        <th className="py-2.5 px-4 font-semibold">Status</th>
                        <th className="py-2.5 px-4 font-semibold text-right">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {debtBoard.overdue_findings.length === 0 ? (
                        <tr>
                          <td colSpan={9} className="py-6 text-center text-slate-400 text-xs">
                            No overdue review findings logged.
                          </td>
                        </tr>
                      ) : (
                        debtBoard.overdue_findings
                          .filter((f) => debtSeverityFilter === 'all' || f.severity === debtSeverityFilter)
                          .map((f) => {
                            const isMajor = f.severity === 'Major';
                            return (
                              <tr
                                key={f.qms_id}
                                className={`hover:bg-slate-50 dark:hover:bg-slate-800/50 ${
                                  isMajor ? 'bg-red-50/20 dark:bg-red-950/10' : ''
                                }`}
                              >
                                <td className="py-2.5 px-4 font-mono font-bold text-blue-600 dark:text-blue-400">
                                  {f.qms_id}
                                </td>
                                <td className="py-2.5 px-4 font-mono text-slate-500 text-[11px]">
                                  {f.location || 'Artifact'}
                                </td>
                                <td className="py-2.5 px-4 text-slate-800 dark:text-slate-200 max-w-xs">
                                  <div className="font-medium line-clamp-2">{f.description}</div>
                                </td>
                                <td className="py-2.5 px-4">
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${
                                    isMajor
                                      ? 'bg-red-100 text-red-800 border-red-300 dark:bg-red-950 dark:text-red-300 dark:border-red-800'
                                      : 'bg-amber-100 text-amber-800 border-amber-300 dark:bg-amber-950 dark:text-amber-300 dark:border-amber-800'
                                  }`}>
                                    {f.severity}
                                  </span>
                                </td>
                                <td className="py-2.5 px-4">
                                  <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 uppercase font-mono">
                                    {f.category}
                                  </span>
                                </td>
                                <td className="py-2.5 px-4 text-slate-600 dark:text-slate-300">
                                  {f.owner || 'Lead BA'}
                                </td>
                                <td className="py-2.5 px-4">
                                  <div className="flex items-center space-x-1.5">
                                    <span className="font-mono font-bold text-red-600 dark:text-red-400">
                                      {f.age_days}d
                                    </span>
                                    <span className="text-[10px] px-1.5 py-0.2 rounded bg-red-100 dark:bg-red-950 text-red-700 dark:text-red-300 font-mono">
                                      {f.ageing_bucket}
                                    </span>
                                  </div>
                                </td>
                                <td className="py-2.5 px-4">
                                  <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-red-50 dark:bg-red-950 text-red-700 dark:text-red-300 border border-red-200">
                                    {f.status || 'Open'}
                                  </span>
                                </td>
                                <td className="py-2.5 px-4 text-right">
                                  {f.review_id && (
                                    <button
                                      onClick={async () => {
                                        setActiveTab('all');
                                        const rev = await api.getReview(f.review_id!);
                                        setSelectedReview(rev);
                                        loadFindings(rev.id);
                                        setDetailSubTab('findings');
                                      }}
                                      className="px-2.5 py-1 rounded bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300 hover:bg-blue-100 text-[11px] font-medium transition-colors cursor-pointer"
                                    >
                                      Inspect Review
                                    </button>
                                  )}
                                </td>
                              </tr>
                            );
                          })
                      )}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Unclosed Reviews & Unreviewed Artifacts (Two Column Grid) */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                {/* Unclosed Reviews Table */}
                <div className="bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
                  <div className="p-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <Clock className="w-4 h-4 text-blue-500" />
                      <h4 className="text-xs font-semibold text-slate-900 dark:text-slate-100 uppercase tracking-wider">
                        Unclosed Reviews ({debtBoard.unclosed_reviews.length})
                      </h4>
                    </div>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse text-xs">
                      <thead>
                        <tr className="bg-slate-50 dark:bg-slate-950 border-b border-slate-200 dark:border-slate-800 text-[11px] text-slate-500">
                          <th className="py-2 px-3 font-semibold">Review ID</th>
                          <th className="py-2 px-3 font-semibold">Title</th>
                          <th className="py-2 px-3 font-semibold">Type</th>
                          <th className="py-2 px-3 font-semibold">Age</th>
                          <th className="py-2 px-3 font-semibold text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {debtBoard.unclosed_reviews.length === 0 ? (
                          <tr>
                            <td colSpan={5} className="py-4 text-center text-slate-400 text-xs">
                              All reviews are formally closed and baselined.
                            </td>
                          </tr>
                        ) : (
                          debtBoard.unclosed_reviews.map((r) => (
                            <tr key={r.qms_id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                              <td className="py-2 px-3 font-mono font-bold text-blue-600 dark:text-blue-400 text-[11px]">
                                {r.qms_id}
                              </td>
                              <td className="py-2 px-3 font-medium text-slate-900 dark:text-slate-100">
                                {r.title}
                              </td>
                              <td className="py-2 px-3">
                                <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 dark:bg-slate-800 text-slate-600 uppercase font-mono">
                                  {r.artifact_type}
                                </span>
                              </td>
                              <td className="py-2 px-3 font-mono text-slate-500">
                                {r.age_days}d
                              </td>
                              <td className="py-2 px-3 text-right">
                                {r.review_id && (
                                  <button
                                    onClick={async () => {
                                      setActiveTab('all');
                                      const rev = await api.getReview(r.review_id!);
                                      setSelectedReview(rev);
                                      loadFindings(rev.id);
                                    }}
                                    className="px-2 py-0.5 rounded bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300 hover:bg-blue-100 text-[10px] font-medium cursor-pointer"
                                  >
                                    Open
                                  </button>
                                )}
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* Unreviewed Artifacts Table */}
                <div className="bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
                  <div className="p-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
                    <div className="flex items-center space-x-2">
                      <FileCheck className="w-4 h-4 text-purple-500" />
                      <h4 className="text-xs font-semibold text-slate-900 dark:text-slate-100 uppercase tracking-wider">
                        Unreviewed Artifacts ({debtBoard.unreviewed_artifacts.length})
                      </h4>
                    </div>
                  </div>

                  <div className="overflow-x-auto">
                    <table className="w-full text-left border-collapse text-xs">
                      <thead>
                        <tr className="bg-slate-50 dark:bg-slate-950 border-b border-slate-200 dark:border-slate-800 text-[11px] text-slate-500">
                          <th className="py-2 px-3 font-semibold">Artifact Code</th>
                          <th className="py-2 px-3 font-semibold">Type</th>
                          <th className="py-2 px-3 font-semibold">Title</th>
                          <th className="py-2 px-3 font-semibold">Age</th>
                          <th className="py-2 px-3 font-semibold text-right">Action</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {debtBoard.unreviewed_artifacts.length === 0 ? (
                          <tr>
                            <td colSpan={5} className="py-4 text-center text-slate-400 text-xs">
                              All engineering artifacts have formal review records.
                            </td>
                          </tr>
                        ) : (
                          debtBoard.unreviewed_artifacts.map((a) => (
                            <tr key={a.qms_id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50">
                              <td className="py-2 px-3 font-mono font-bold text-blue-600 dark:text-blue-400 text-[11px]">
                                {a.qms_id}
                              </td>
                              <td className="py-2 px-3">
                                <span className="px-1.5 py-0.5 rounded text-[10px] bg-purple-50 dark:bg-purple-950 text-purple-700 dark:text-purple-300 font-mono">
                                  {a.artifact_type}
                                </span>
                              </td>
                              <td className="py-2 px-3 font-medium text-slate-900 dark:text-slate-100 max-w-xs truncate">
                                {a.title}
                              </td>
                              <td className="py-2 px-3 font-mono text-slate-500">
                                {a.age_days}d
                              </td>
                              <td className="py-2 px-3 text-right">
                                <button
                                  onClick={() => {
                                    setNewReviewForm({
                                      title: `Formal Review of ${a.qms_id}`,
                                      target_ref: a.qms_id,
                                      review_type: a.artifact_type === 'Requirement' ? 'requirement' : a.artifact_type === 'Architecture' ? 'design' : 'code',
                                      artifact_type: a.artifact_type === 'Requirement' ? 'requirement' : a.artifact_type === 'Architecture' ? 'design' : 'code',
                                      requirement_id: undefined,
                                    });
                                    setShowCreateModal(true);
                                  }}
                                  className="px-2 py-0.5 rounded bg-purple-50 text-purple-700 dark:bg-purple-950/60 dark:text-purple-300 hover:bg-purple-100 text-[10px] font-medium cursor-pointer"
                                >
                                  Initiate
                                </button>
                              </td>
                            </tr>
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      ) : (
        /* MAIN REVIEW LAYOUT (Left and Right columns) */
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* Left Column: Review Records List */}
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">
                {activeTab === 'all' ? 'All Reviews' : `${activeTab.toUpperCase()} Reviews`}
              </h3>
              <span className="text-xs font-mono text-slate-500">{reviews.length} Total</span>
            </div>

            {loading ? (
              <div className="p-6 text-center text-slate-500 text-xs">Loading reviews...</div>
            ) : reviews.length === 0 ? (
              <div className="p-6 text-center text-slate-500 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg text-xs">
                No reviews found under {activeTab} for this project.
              </div>
            ) : (
              reviews.map((rev) => {
                const isSelected = selectedReview?.id === rev.id;
                return (
                  <div
                    key={rev.id}
                    onClick={() => handleSelectReview(rev)}
                    className={`p-3.5 rounded-lg border cursor-pointer transition-all ${
                      isSelected
                        ? 'bg-blue-50/50 dark:bg-slate-800 border-blue-400 dark:border-blue-600 shadow-sm'
                        : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 shadow-sm'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-1">
                      <span className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                        {rev.qms_id || rev.review_code}
                      </span>
                      <Badge value={rev.decision || rev.status} />
                    </div>
                    <h4 className="text-xs font-semibold text-slate-900 dark:text-slate-100">{rev.title}</h4>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5 font-mono text-[11px] truncate">
                      Ref: {rev.target_ref}
                    </p>

                    {/* Reviewer Independence Indicator Pill */}
                    {rev.independence_assessment && (
                      <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
                        <span className={`px-1.5 py-0.5 rounded text-[10px] font-semibold border flex items-center space-x-1 ${
                          rev.independence_assessment.independence_status === 'INDEPENDENT'
                            ? 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800'
                            : rev.independence_assessment.independence_status === 'PARTIALLY_INDEPENDENT'
                            ? 'bg-amber-50 dark:bg-amber-950/50 text-amber-700 dark:text-amber-300 border-amber-300 dark:border-amber-800'
                            : 'bg-red-50 dark:bg-red-950/50 text-red-700 dark:text-red-300 border-red-300 dark:border-red-800'
                        }`}>
                          <UserCheck className="w-2.5 h-2.5" />
                          <span>{rev.independence_assessment.independence_status.replace(/_/g, ' ')} ({rev.independence_assessment.independence_score}%)</span>
                        </span>
                        {rev.independence_assessment.is_single_role && (
                          <span className="px-1.5 py-0.5 rounded text-[9px] font-semibold bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300 border border-amber-300 dark:border-amber-800">
                            Single Role
                          </span>
                        )}
                      </div>
                    )}

                    <div className="mt-2.5 flex items-center justify-between text-[11px] pt-2 border-t border-slate-100 dark:border-slate-800">
                      <span className="text-slate-500 dark:text-slate-400 uppercase text-[10px]">
                        {rev.review_type} Review
                      </span>
                      {rev.is_closed ? (
                        <span className="text-emerald-700 dark:text-emerald-400 font-semibold flex items-center space-x-1">
                          <Lock className="w-3 h-3" />
                          <span>CLOSED (IMMUTABLE)</span>
                        </span>
                      ) : (
                        <span className="text-amber-700 dark:text-amber-400 font-medium">IN PROGRESS</span>
                      )}
                    </div>
                  </div>
                );
              })
            )}
          </div>

          {/* Right Column (2 spans): Active Review Details & Sub-Tabs */}
          <div className="lg:col-span-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm flex flex-col">
            {selectedReview ? (
              <>
                {/* Review Header */}
                <div className="p-4 border-b border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">
                        {selectedReview.qms_id || selectedReview.review_code}
                      </span>
                      <span className="text-slate-300 dark:text-slate-700">•</span>
                      <span className="text-xs text-slate-500 font-mono">{selectedReview.target_ref}</span>
                      <span className="text-slate-300 dark:text-slate-700">•</span>
                      <span className="text-xs px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 font-mono uppercase text-[10px]">
                        {selectedReview.review_type} v{selectedReview.artifact_version || '1.0'}
                      </span>
                    </div>
                    <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100 mt-0.5">{selectedReview.title}</h3>
                    <div className="flex items-center space-x-3 text-[11px] text-slate-500 mt-1">
                      <span>Author: <strong>{selectedReview.author_name || 'Author'}</strong></span>
                      <span>•</span>
                      <span>Moderator: <strong>{selectedReview.moderator_name || 'Quality Manager'}</strong></span>
                    </div>
                  </div>

                  <div className="flex items-center space-x-2 self-start sm:self-auto">
                    {!selectedReview.is_closed ? (
                      <button
                        onClick={() => {
                          setShowDecisionModal(true);
                          setActionError(null);
                        }}
                        className="px-3.5 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-700 text-white font-semibold text-xs shadow-sm flex items-center space-x-1.5 transition-colors cursor-pointer"
                      >
                        <CheckCircle className="w-3.5 h-3.5" />
                        <span>Close Review / Record Decision</span>
                      </button>
                    ) : (
                      <span className="px-3 py-1.5 rounded-md bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 text-xs font-bold flex items-center space-x-1 border border-slate-200 dark:border-slate-700">
                        <Lock className="w-3.5 h-3.5 text-slate-500" />
                        <span>Review Closed (Immutable)</span>
                      </span>
                    )}
                  </div>
                </div>

                {/* Reviewer Independence Indicator Panel (Signature Add-on 4) */}
                {selectedIndependence && (
                  <div className="p-3 bg-slate-50 dark:bg-slate-950 border-b border-slate-200 dark:border-slate-800 text-xs">
                    <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                      <div className="flex items-center space-x-2">
                        <span className="font-semibold text-slate-700 dark:text-slate-300 flex items-center space-x-1">
                          <UserCheck className="w-3.5 h-3.5 text-blue-500" />
                          <span>Reviewer Independence:</span>
                        </span>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border uppercase tracking-wider ${
                          selectedIndependence.independence_status === 'INDEPENDENT'
                            ? 'bg-emerald-100 dark:bg-emerald-950/70 text-emerald-800 dark:text-emerald-300 border-emerald-300 dark:border-emerald-800'
                            : selectedIndependence.independence_status === 'PARTIALLY_INDEPENDENT'
                            ? 'bg-amber-100 dark:bg-amber-950/70 text-amber-800 dark:text-amber-300 border-amber-300 dark:border-amber-800'
                            : 'bg-red-100 dark:bg-red-950/70 text-red-800 dark:text-red-300 border-red-300 dark:border-red-800'
                        }`}>
                          {selectedIndependence.independence_status.replace(/_/g, ' ')}
                        </span>
                        <span className="font-mono text-xs font-semibold text-slate-600 dark:text-slate-400">
                          {selectedIndependence.independence_score}% Score
                        </span>
                      </div>

                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="text-[10px] text-slate-500">Roles:</span>
                        {selectedIndependence.roles_involved.map((r) => (
                          <span key={r} className="px-1.5 py-0.5 rounded text-[10px] bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-mono">
                            {r}
                          </span>
                        ))}
                      </div>
                    </div>

                    <p className="text-[11px] text-slate-600 dark:text-slate-400">
                      {selectedIndependence.summary}
                    </p>

                    {selectedIndependence.is_single_role && (
                      <div className="mt-2 p-2 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-800 rounded text-amber-800 dark:text-amber-300 flex items-center space-x-1.5 text-[11px]">
                        <AlertTriangle className="w-3.5 h-3.5 shrink-0" />
                        <span>
                          <strong>Single-Role Review Warning:</strong> Artifact was reviewed only by '{selectedIndependence.roles_involved[0]}'. Multi-perspective cross-functional review is recommended to prevent blind spots.
                        </span>
                      </div>
                    )}

                    {selectedIndependence.conflicts.length > 0 && (
                      <div className="mt-1.5 p-2 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 rounded text-red-800 dark:text-red-300 space-y-0.5 text-[11px]">
                        <span className="font-bold flex items-center space-x-1">
                          <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                          <span>Independence Conflicts Detected:</span>
                        </span>
                        <ul className="list-disc list-inside pl-1 space-y-0.5">
                          {selectedIndependence.conflicts.map((c, i) => (
                            <li key={i}>{c}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {selectedIndependence.warnings.length > 0 && (
                      <div className="mt-1.5 p-2 bg-slate-100 dark:bg-slate-900 border border-slate-300 dark:border-slate-800 rounded text-slate-700 dark:text-slate-300 space-y-0.5 text-[11px]">
                        <span className="font-semibold">Reviewer Observations:</span>
                        <ul className="list-disc list-inside pl-1 space-y-0.5">
                          {selectedIndependence.warnings.map((w, i) => (
                            <li key={i}>{w}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )}

                {/* Action Error Banner */}
                {actionError && (
                  <div className="p-3 bg-red-50 dark:bg-red-950/50 border-b border-red-200 dark:border-red-900 text-red-700 dark:text-red-300 text-xs flex items-start space-x-2">
                    <AlertCircle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                    <div>
                      <span className="font-semibold">Review Procedure Rule Blocked: </span>
                      <span>{actionError}</span>
                    </div>
                  </div>
                )}

                {/* Open Major Findings Warning Banner */}
                {hasOpenMajorFindings && (
                  <div className="p-3 bg-red-50 dark:bg-red-950/40 border-b border-red-200 dark:border-red-900 text-red-800 dark:text-red-200 text-xs flex items-start space-x-2">
                    <AlertTriangle className="w-4 h-4 text-red-600 shrink-0 mt-0.5" />
                    <div>
                      <span className="font-bold">Cannot Close Review: </span>
                      <span>
                        {openMajorFindings.length} open Major finding(s) exist ({openMajorFindings.map((f) => f.qms_id).join(', ')}). All Major findings must be fixed and independently verified before review can be closed or accepted.
                      </span>
                    </div>
                  </div>
                )}

                {/* Sub-tab navigation */}
                <div className="px-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50 dark:bg-slate-950">
                  <div className="flex items-center space-x-4">
                    <button
                      onClick={() => setDetailSubTab('checklist')}
                      className={`py-2 text-xs font-semibold border-b-2 transition-colors cursor-pointer flex items-center space-x-1.5 ${
                        detailSubTab === 'checklist'
                          ? 'border-blue-600 text-blue-600 dark:text-blue-400'
                          : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
                      }`}
                    >
                      <CheckSquare className="w-3.5 h-3.5" />
                      <span>Checklist Items ({selectedReview.checklist_items ? selectedReview.checklist_items.length : 10})</span>
                    </button>

                    <button
                      onClick={() => setDetailSubTab('findings')}
                      className={`py-2 text-xs font-semibold border-b-2 transition-colors cursor-pointer flex items-center space-x-1.5 ${
                        detailSubTab === 'findings'
                          ? 'border-blue-600 text-blue-600 dark:text-blue-400'
                          : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
                      }`}
                    >
                      <Tag className="w-3.5 h-3.5" />
                      <span>Procedure Findings ({findings.length})</span>
                      {openMajorFindings.length > 0 && (
                        <span className="px-1.5 py-0.2 rounded-full text-[10px] font-bold bg-red-600 text-white">
                          {openMajorFindings.length}
                        </span>
                      )}
                    </button>
                  </div>

                  {detailSubTab === 'findings' && !selectedReview.is_closed && (
                    <button
                      onClick={() => setShowAddFindingModal(true)}
                      className="flex items-center space-x-1 px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
                    >
                      <Plus className="w-3.5 h-3.5" />
                      <span>Log Finding</span>
                    </button>
                  )}
                </div>

                {/* SUB-TAB 1: Checklist items */}
                {detailSubTab === 'checklist' && (
                  <div className="p-4 flex-1 overflow-y-auto space-y-2.5">
                    {selectedReview.checklist_items?.map((item, idx) => (
                      <div
                        key={item.id}
                        className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700 transition-colors"
                      >
                        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                          <div className="space-y-0.5 max-w-lg">
                            <div className="flex items-center space-x-2">
                              <span className="font-mono text-slate-400 font-bold text-xs">{idx + 1}.</span>
                              <span className="font-semibold text-slate-900 dark:text-slate-100 text-xs">{item.item_name}</span>
                              <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 uppercase font-mono">
                                {item.category.replace(/_/g, ' ')}
                              </span>
                              {item.is_mandatory && (
                                <span className="text-[9px] px-1.5 py-0.5 rounded bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 border border-red-200 dark:border-red-800 uppercase font-bold">
                                  Mandatory
                                </span>
                              )}
                            </div>
                            {item.description && (
                              <p className="text-[11px] text-slate-500 dark:text-slate-400 ml-4">{item.description}</p>
                            )}
                            {item.comments && (
                              <p className="text-[11px] text-amber-700 dark:text-amber-300 font-mono mt-1 ml-4 italic">
                                Evidence/Comment: {item.comments}
                              </p>
                            )}
                          </div>

                          {/* Interactive Result Selector */}
                          <div className="flex items-center space-x-1.5 shrink-0 ml-4 sm:ml-0">
                            {!selectedReview.is_closed ? (
                              <>
                                <button
                                  onClick={() => handleChecklistResult(item.id, 'pass')}
                                  className={`px-2.5 py-1 rounded text-xs font-semibold flex items-center space-x-1 transition-colors cursor-pointer ${
                                    item.result === 'pass'
                                      ? 'bg-emerald-50 dark:bg-emerald-950/50 text-emerald-700 dark:text-emerald-300 border border-emerald-500'
                                      : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 border border-slate-300 dark:border-slate-700'
                                  }`}
                                >
                                  <CheckCircle2 className="w-3 h-3" />
                                  <span>PASS</span>
                                </button>
                                <button
                                  onClick={() => handleChecklistResult(item.id, 'fail')}
                                  className={`px-2.5 py-1 rounded text-xs font-semibold flex items-center space-x-1 transition-colors cursor-pointer ${
                                    item.result === 'fail'
                                      ? 'bg-red-50 dark:bg-red-950/50 text-red-700 dark:text-red-300 border border-red-500'
                                      : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 border border-slate-300 dark:border-slate-700'
                                  }`}
                                >
                                  <XCircle className="w-3 h-3" />
                                  <span>FAIL</span>
                                </button>
                                <button
                                  onClick={() => handleChecklistResult(item.id, 'not_applicable')}
                                  className={`px-2.5 py-1 rounded text-xs font-semibold flex items-center space-x-1 transition-colors cursor-pointer ${
                                    item.result === 'not_applicable'
                                      ? 'bg-amber-50 dark:bg-amber-950/50 text-amber-700 dark:text-amber-300 border border-amber-500'
                                      : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 border border-slate-300 dark:border-slate-700'
                                  }`}
                                >
                                  <span>N.A.</span>
                                </button>
                              </>
                            ) : (
                              <Badge value={item.result} />
                            )}
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}

                {/* SUB-TAB 2: Findings table */}
                {detailSubTab === 'findings' && (
                  <div className="p-4 flex-1 overflow-y-auto space-y-3">
                    {loadingFindings ? (
                      <div className="text-center py-6 text-slate-500 text-xs">Loading findings...</div>
                    ) : findings.length === 0 ? (
                      <div className="text-center py-8 bg-slate-50 dark:bg-slate-950 rounded-lg border border-slate-200 dark:border-slate-800 text-xs text-slate-500">
                        No findings logged for this review record.
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {findings.map((f) => (
                          <div
                            key={f.id}
                            className="p-3 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg shadow-sm space-y-2"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex items-center space-x-2">
                                <span className="font-mono text-xs font-bold text-blue-600 dark:text-blue-400">
                                  {f.qms_id}
                                </span>
                                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                  f.severity === 'Major' ? 'bg-red-100 text-red-800 border border-red-300' : f.severity === 'Minor' ? 'bg-amber-100 text-amber-800 border border-amber-300' : 'bg-blue-100 text-blue-800 border border-blue-300'
                                }`}>
                                  {f.severity}
                                </span>
                                <span className="px-1.5 py-0.5 rounded text-[10px] bg-slate-100 dark:bg-slate-800 text-slate-600 uppercase font-mono">
                                  {f.category}
                                </span>
                                <span className="text-[11px] text-slate-500 font-mono">{f.location}</span>
                              </div>

                              <div className="flex items-center space-x-2">
                                <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                  f.status === 'Verified' || f.status === 'Closed' ? 'bg-green-100 text-green-800' : f.status === 'Fixed' ? 'bg-blue-100 text-blue-800' : 'bg-red-100 text-red-800'
                                }`}>
                                  {f.status}
                                </span>
                              </div>
                            </div>

                            <div className="text-xs text-slate-800 dark:text-slate-200 font-medium">
                              {f.description}
                            </div>

                            {f.verification_notes && (
                              <div className="p-2 bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-100 dark:border-emerald-900 rounded text-[11px] text-emerald-800 dark:text-emerald-300">
                                <span className="font-semibold">Verification: </span>
                                <span>{f.verification_notes}</span>
                              </div>
                            )}

                            {/* Action row */}
                            {!selectedReview.is_closed && (
                              <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-xs">
                                <span className="text-[11px] text-slate-400">
                                  Owner: {f.owner || 'Lead BA'}
                                </span>

                                <div className="flex items-center space-x-2">
                                  {f.status === 'Open' && (
                                    <button
                                      onClick={() => handleUpdateFindingStatus(f.id, 'Fixed')}
                                      className="px-2.5 py-1 rounded bg-blue-50 text-blue-700 hover:bg-blue-100 border border-blue-200 text-[11px] font-medium cursor-pointer"
                                    >
                                      Mark Fixed
                                    </button>
                                  )}

                                  {f.status !== 'Verified' && f.status !== 'Closed' && (
                                    <button
                                      onClick={() => {
                                        setVerifyFindingId(f.id);
                                        setVerifyNotes(`Verified resolution in updated artifact specification by ${user?.full_name}`);
                                        setActionError(null);
                                      }}
                                      className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-700 text-white text-[11px] font-semibold flex items-center space-x-1 cursor-pointer"
                                    >
                                      <UserCheck className="w-3 h-3" />
                                      <span>Verify (Non-Author)</span>
                                    </button>
                                  )}

                                  {f.status === 'Verified' && (
                                    <button
                                      onClick={() => handleUpdateFindingStatus(f.id, 'Closed')}
                                      className="px-2.5 py-1 rounded bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-300 text-[11px] font-medium cursor-pointer"
                                    >
                                      Close Finding
                                    </button>
                                  )}
                                </div>
                              </div>
                            )}
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </>
            ) : (
              <div className="flex-1 flex items-center justify-center p-12 text-slate-500 text-xs">
                Select a review from the left panel to inspect the review procedure details and findings.
              </div>
            )}
          </div>
        </div>
      )}

      {/* Initiate New Review Modal */}
      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Initiate Formal Review (Review Procedure Engine)"
      >
        <form onSubmit={async (e) => {
          e.preventDefault();
          try {
            await api.createReview({
              project_id: selectedProjectId,
              review_type: newReviewForm.review_type,
              artifact_type: newReviewForm.artifact_type,
              title: newReviewForm.title,
              target_ref: newReviewForm.target_ref,
              requirement_id: newReviewForm.requirement_id || undefined,
            });
            setShowCreateModal(false);
            setNewReviewForm({ title: '', target_ref: '', review_type: 'design', artifact_type: 'design', requirement_id: undefined });
            loadData();
            loadMetrics();
            loadReviewDebt();
            alert(`Review initiated under Review Procedure Engine.`);
          } catch (err: any) {
            alert(`Error creating review: ${err.message}`);
          }
        }} className="space-y-4 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Review Type *</label>
              <select
                value={newReviewForm.review_type}
                onChange={(e) => {
                  const rt = e.target.value;
                  setNewReviewForm({ ...newReviewForm, review_type: rt, artifact_type: rt });
                }}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs"
              >
                <option value="requirement">Requirement Review (SRS)</option>
                <option value="design">Design / Architecture Review</option>
                <option value="code">Peer Code Review</option>
                <option value="estimation">Estimation Review</option>
                <option value="milestone">Milestone Review</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Artifact Target Ref *</label>
              <input
                type="text"
                required
                value={newReviewForm.target_ref}
                onChange={(e) => setNewReviewForm({ ...newReviewForm, target_ref: e.target.value })}
                placeholder="e.g. SRS Baseline v1.0 / PR #42"
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Review Title *</label>
            <input
              type="text"
              required
              value={newReviewForm.title}
              onChange={(e) => setNewReviewForm({ ...newReviewForm, title: e.target.value })}
              placeholder="e.g. Formal Inspection of Checkout Requirements"
              className="w-full px-3 py-2 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setShowCreateModal(false)}
              className="px-3.5 py-1.5 rounded-md border border-slate-300 text-slate-700 text-xs font-medium cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs shadow-sm cursor-pointer"
            >
              Create Review
            </button>
          </div>
        </form>
      </Modal>

      {/* Add Finding Modal */}
      <Modal
        isOpen={showAddFindingModal}
        onClose={() => setShowAddFindingModal(false)}
        title={`Log Review Finding: ${selectedReview?.qms_id || selectedReview?.review_code}`}
      >
        <form onSubmit={handleAddFinding} className="space-y-4 text-xs">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Severity *</label>
              <select
                value={newFindingForm.severity}
                onChange={(e) => setNewFindingForm({ ...newFindingForm, severity: e.target.value })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs font-semibold"
              >
                <option value="Major">Major (Blocks review acceptance until resolved)</option>
                <option value="Minor">Minor (Non-blocking defect / clarity issue)</option>
                <option value="Observation">Observation (Improvement suggestion / note)</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Category *</label>
              <select
                value={newFindingForm.category}
                onChange={(e) => setNewFindingForm({ ...newFindingForm, category: e.target.value })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs"
              >
                <option value="omission">Omission (Missing requirement / edge-case)</option>
                <option value="ambiguity">Ambiguity (Vague / non-specific phrasing)</option>
                <option value="conflict">Conflict (Contradicts another requirement)</option>
                <option value="not testable">Not Testable (Lacks measurable acceptance criteria)</option>
                <option value="not traceable">Not Traceable (Missing source / regulatory reference)</option>
                <option value="standard violation">Standard Violation (Violates ISO/IEEE standard)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Location in Artifact *</label>
            <input
              type="text"
              required
              value={newFindingForm.location}
              onChange={(e) => setNewFindingForm({ ...newFindingForm, location: e.target.value })}
              placeholder="e.g. REQ-ECOM-001 Statement or Section 3.2"
              className="w-full px-3 py-2 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs font-mono"
            />
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Finding Description *</label>
            <textarea
              required
              rows={3}
              value={newFindingForm.description}
              onChange={(e) => setNewFindingForm({ ...newFindingForm, description: e.target.value })}
              placeholder="Detailed description of defect finding and expected correction..."
              className="w-full px-3 py-2 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs"
            />
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Rework Owner</label>
            <input
              type="text"
              value={newFindingForm.owner}
              onChange={(e) => setNewFindingForm({ ...newFindingForm, owner: e.target.value })}
              placeholder="e.g. Priya Sharma (Lead BA)"
              className="w-full px-3 py-2 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setShowAddFindingModal(false)}
              className="px-3.5 py-1.5 rounded border border-slate-300 text-slate-700 text-xs font-medium cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs shadow-sm cursor-pointer"
            >
              {saving ? 'Logging...' : 'Log Finding'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Verify Finding Modal (Enforces Non-Author Rule) */}
      <Modal
        isOpen={verifyFindingId !== null}
        onClose={() => setVerifyFindingId(null)}
        title="Verify Review Finding (Independent Verifier)"
      >
        <form onSubmit={handleVerifyFinding} className="space-y-4 text-xs">
          <div className="p-3 bg-indigo-50/50 dark:bg-indigo-950/20 border border-indigo-100 rounded text-indigo-900 dark:text-indigo-200">
            <span className="font-semibold">Review Procedure Separation of Duties: </span>
            <span>
              Findings must be verified by someone other than the finding author or artifact owner.
            </span>
          </div>

          {actionError && (
            <div className="p-3 bg-red-50 text-red-700 rounded border border-red-200 text-xs">
              <strong>Verification Blocked: </strong>{actionError}
            </div>
          )}

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Verification Evidence & Notes *</label>
            <textarea
              required
              rows={3}
              value={verifyNotes}
              onChange={(e) => setVerifyNotes(e.target.value)}
              placeholder="Document evidence that the finding was properly addressed and verified in the updated artifact..."
              className="w-full px-3 py-2 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setVerifyFindingId(null)}
              className="px-3.5 py-1.5 rounded border border-slate-300 text-slate-700 text-xs font-medium cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs shadow-sm cursor-pointer"
            >
              {saving ? 'Verifying...' : 'Confirm Verification'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Formal Decision Modal */}
      <Modal
        isOpen={showDecisionModal}
        onClose={() => setShowDecisionModal(false)}
        title={`Record Formal Review Decision: ${selectedReview?.qms_id || selectedReview?.review_code}`}
      >
        <form onSubmit={handleDecisionSubmit} className="space-y-4 text-xs">
          <div className="p-3 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
            <div className="font-semibold text-slate-900 dark:text-slate-100">{selectedReview?.title}</div>
            <div className="text-slate-500 mt-1 text-[11px]">
              Author: <strong>{selectedReview?.author_name}</strong> | Moderator: <strong>{selectedReview?.moderator_name}</strong>
            </div>
          </div>

          {hasOpenMajorFindings && (
            <div className="p-3 bg-red-50 text-red-800 rounded border border-red-200 text-xs">
              <span className="font-bold">Blocking Alert: </span>
              Review has {openMajorFindings.length} open Major finding(s). The review engine will reject closing this review until all Major findings are verified or closed.
            </div>
          )}

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1.5">Decision Outcome</label>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
              {[
                { val: 'Accepted', label: 'ACCEPTED', color: 'emerald' },
                { val: 'Accepted with actions', label: 'WITH ACTIONS', color: 'blue' },
                { val: 'Re-review required', label: 'RE-REVIEW', color: 'amber' },
                { val: 'Rejected', label: 'REJECTED', color: 'red' },
              ].map((d) => (
                <button
                  key={d.val}
                  type="button"
                  onClick={() => setDecisionOutcome(d.val as any)}
                  className={`py-2 rounded-md border font-semibold text-center transition-colors cursor-pointer text-xs ${
                    decisionOutcome === d.val
                      ? 'bg-blue-50 dark:bg-blue-950/50 text-blue-700 dark:text-blue-300 border-blue-500'
                      : 'bg-white dark:bg-slate-900 border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:bg-slate-50'
                  }`}
                >
                  {d.label}
                </button>
              ))}
            </div>
          </div>

          {(decisionOutcome === 'Accepted with actions' || decisionOutcome === 'Re-review required') && (
            <div className="grid grid-cols-2 gap-3 p-3 bg-slate-50 dark:bg-slate-950 rounded border border-slate-200">
              <FormInput label="Rework Owner *" value={reworkOwner} onChange={setReworkOwner} required placeholder="e.g. Priya Sharma" />
              <FormInput label="Rework Due Date" value={reworkDueDate} onChange={setReworkDueDate} type="date" />
            </div>
          )}

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Decision Comments / Exit Evaluation
            </label>
            <textarea
              rows={3}
              value={decisionComments}
              onChange={(e) => setDecisionComments(e.target.value)}
              className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-xs"
              placeholder="Document review exit rationale, checklist verification result, and follow-up guidance..."
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setShowDecisionModal(false)}
              className="px-3.5 py-1.5 rounded-md border border-slate-300 text-slate-700 text-xs font-medium cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="px-4 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs shadow-sm cursor-pointer"
            >
              {saving ? 'Recording...' : 'Confirm Formal Decision'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};

function FormInput({ label, value, onChange, type = 'text', required = false, placeholder = '' }: any) {
  return (
    <div>
      <label className="block text-[11px] font-medium text-slate-700 dark:text-slate-300 mb-1">{label}</label>
      <input
        type={type}
        required={required}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder={placeholder}
        className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 rounded text-xs text-slate-800 dark:text-slate-200"
      />
    </div>
  );
}
