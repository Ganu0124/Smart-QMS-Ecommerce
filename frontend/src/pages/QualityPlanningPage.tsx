import React, { useEffect, useState, useCallback } from 'react';
import { api } from '../api';
import { QualityObjective, QualityFactorsResult, QualityFactor, RiskAssessment, QAPlan, ProjectMilestone, Project } from '../types';
import { useAuth } from '../context/AuthContext';
import { Badge } from '../components/Badge';
import { Modal } from '../components/Modal';
import {
  Target,
  AlertTriangle,
  ShieldCheck,
  Plus,
  Calendar,
  User,
  Flag,
  Search,
  Edit2,
  Trash2,
  Clock,
  CheckCircle2,
  TrendingUp,
  BarChart3,
  Calculator,
  Award,
  Layers,
  FileText,
  RotateCcw,
  Check,
  Sparkles,
  ChevronRight,
  Lock,
} from 'lucide-react';

export const QualityPlanningPage: React.FC = () => {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<'objectives' | 'factors' | 'plan' | 'risks'>('objectives');
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState<number>(1);
  const [objectives, setObjectives] = useState<QualityObjective[]>([]);
  const [factorsResult, setFactorsResult] = useState<QualityFactorsResult | null>(null);
  const [qaPlans, setQaPlans] = useState<QAPlan[]>([]);
  const [selectedPlanId, setSelectedPlanId] = useState<number | null>(null);
  const [risks, setRisks] = useState<RiskAssessment[]>([]);
  const [milestones, setMilestones] = useState<ProjectMilestone[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionMessage, setActionMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null);

  // Filters & Search
  const [searchQuery, setSearchQuery] = useState('');
  const [factorFilter, setFactorFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');

  // Interactive Factor Scores Simulator State
  const [factorScores, setFactorScores] = useState<Record<string, { business_impact: number; problem_history: number; regulatory_need: number }>>({});
  const [isSimulating, setIsSimulating] = useState(false);

  // Modals
  const [showObjModal, setShowObjModal] = useState(false);
  const [showPlanModal, setShowPlanModal] = useState(false);
  const [showRiskModal, setShowRiskModal] = useState(false);
  const [editingObjective, setEditingObjective] = useState<QualityObjective | null>(null);

  // Objective Form State
  const [objForm, setObjForm] = useState({
    title: '',
    description: '',
    quality_factor: 'reliability',
    target_value: 0.0,
    measurement_unit: '%',
    measure: '',
    data_source: '',
    problem_addressed: '',
    responsible_owner: '',
    priority: 'high',
    status: 'in_progress',
    due_date: '',
  });

  // Quality Plan Form State
  const [planForm, setPlanForm] = useState({
    title: 'E-Commerce Core Platform Quality Assurance Plan (QAP)',
    version: '1.1',
    scope: '',
    quality_standards: 'ISO 9001:2015, ISO/IEC/IEEE 12207, IEEE 730, IEEE 829, ISO/IEC 25010 (not formally assessed)',
    review_cadence: 'Bi-weekly sprint peer code reviews, milestone architectural baselines, weekly defect triage',
    release_criteria_summary: 'Zero open Critical/High transaction defects; 100% mandatory checklist items passed; SRS baselined; DRE >= 90%',
    revision_notes: 'Version upgrade reflecting refined transaction reliability targets.',
  });

  // Risk Form State
  const [newRisk, setNewRisk] = useState({
    risk_item: '',
    category: 'payment',
    probability: 'medium',
    impact: 'high',
    risk_score: 15,
    mitigation_strategy: '',
  });

  const normRole = (user?.role || '').toLowerCase();
  const isPM = ['project manager', 'project_manager', 'pm', 'administrator', 'admin'].includes(normRole);
  const canManage = ['quality manager', 'quality_manager', 'project manager', 'project_manager', 'administrator', 'admin'].includes(normRole);

  const loadData = useCallback(async () => {
    setLoading(true);
    try {
      const [projs, objs, factors, qps, mls, rks] = await Promise.all([
        api.getProjects(),
        api.getObjectives({
          project_id: selectedProjectId,
          quality_factor: factorFilter || undefined,
          status: statusFilter || undefined,
          priority: priorityFilter || undefined,
          search: searchQuery || undefined,
        }),
        api.getQualityFactors(),
        api.getQAPlans(selectedProjectId),
        api.getMilestones(selectedProjectId),
        api.getRisks(selectedProjectId),
      ]);
      setProjects(projs);
      setObjectives(objs);
      setFactorsResult(factors);
      setQaPlans(qps);
      setMilestones(mls);
      setRisks(rks);

      if (qps.length > 0 && selectedPlanId === null) {
        const approvedPlan = qps.find((p: QAPlan) => p.status === 'approved');
        setSelectedPlanId(approvedPlan ? approvedPlan.id : qps[0].id);
      }

      // Initialize interactive scores from loaded factors
      if (factors?.factors) {
        const scoresMap: Record<string, { business_impact: number; problem_history: number; regulatory_need: number }> = {};
        factors.factors.forEach((f: QualityFactor) => {
          scoresMap[f.id] = { ...f.criteria_scores };
        });
        setFactorScores(scoresMap);
      }
    } catch (e) {
      console.error('Failed to load quality planning data', e);
    } finally {
      setLoading(false);
    }
  }, [selectedProjectId, factorFilter, statusFilter, priorityFilter, searchQuery, selectedPlanId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Recalculate Factor Weights
  const handleRecalculateFactors = async () => {
    try {
      setIsSimulating(true);
      const res = await api.recalculateQualityFactors({ custom_scores: factorScores });
      setFactorsResult(res);
      setActionMessage({ type: 'success', text: 'Factor weights successfully recalculated and normalized to 1.0000!' });
      setTimeout(() => setActionMessage(null), 4000);
    } catch (e: any) {
      setActionMessage({ type: 'error', text: e.message || 'Failed to recalculate factor weights' });
    } finally {
      setIsSimulating(false);
    }
  };

  const handleResetFactors = async () => {
    try {
      const factors = await api.getQualityFactors();
      setFactorsResult(factors);
      if (factors?.factors) {
        const scoresMap: Record<string, { business_impact: number; problem_history: number; regulatory_need: number }> = {};
        factors.factors.forEach((f: QualityFactor) => {
          scoresMap[f.id] = { ...f.criteria_scores };
        });
        setFactorScores(scoresMap);
      }
      setActionMessage({ type: 'success', text: 'Reset factor criteria scores to canonical e-commerce defaults.' });
      setTimeout(() => setActionMessage(null), 3000);
    } catch (e: any) {
      setActionMessage({ type: 'error', text: 'Failed to reset factors' });
    }
  };

  const handleScoreChange = (factorId: string, criterion: 'business_impact' | 'problem_history' | 'regulatory_need', val: number) => {
    setFactorScores((prev) => ({
      ...prev,
      [factorId]: {
        ...(prev[factorId] || { business_impact: 3, problem_history: 3, regulatory_need: 3 }),
        [criterion]: val,
      },
    }));
  };

  // Objective Handlers
  const handleOpenCreateModal = () => {
    setEditingObjective(null);
    setObjForm({
      title: '',
      description: '',
      quality_factor: 'reliability',
      target_value: 0.0,
      measurement_unit: '%',
      measure: '',
      data_source: '',
      problem_addressed: '',
      responsible_owner: user?.username || 'Sarah Jenkins (Project Manager)',
      priority: 'high',
      status: 'in_progress',
      due_date: new Date(Date.now() + 30 * 86400000).toISOString().split('T')[0],
    });
    setShowObjModal(true);
  };

  const handleOpenEditModal = (obj: QualityObjective) => {
    setEditingObjective(obj);
    setObjForm({
      title: obj.title,
      description: obj.description || '',
      quality_factor: obj.quality_factor,
      target_value: obj.target_value ?? 0.0,
      measurement_unit: obj.measurement_unit || obj.unit || '%',
      measure: obj.measure || '',
      data_source: obj.data_source || '',
      problem_addressed: obj.problem_addressed || '',
      responsible_owner: obj.responsible_owner || '',
      priority: (obj.priority as any) || 'high',
      status: (obj.status as any) || 'in_progress',
      due_date: obj.due_date ? obj.due_date.split('T')[0] : '',
    });
    setShowObjModal(true);
  };

  const handleSaveObjective = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingObjective) {
        await api.updateObjective(editingObjective.id, {
          ...objForm,
          target_value: parseFloat(String(objForm.target_value)),
        });
        setActionMessage({ type: 'success', text: `Updated objective '${objForm.title}'` });
      } else {
        await api.createObjective({
          ...objForm,
          project_id: selectedProjectId,
          target_value: parseFloat(String(objForm.target_value)),
        });
        setActionMessage({ type: 'success', text: `Created new measurable objective '${objForm.title}'` });
      }
      setShowObjModal(false);
      loadData();
      setTimeout(() => setActionMessage(null), 3000);
    } catch (err: any) {
      setActionMessage({ type: 'error', text: err.message || 'Failed to save objective' });
    }
  };

  const handleDeleteObjective = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this quality objective?')) return;
    try {
      await api.deleteObjective(id);
      setActionMessage({ type: 'success', text: 'Quality objective deleted successfully' });
      loadData();
      setTimeout(() => setActionMessage(null), 3000);
    } catch (err: any) {
      setActionMessage({ type: 'error', text: err.message || 'Failed to delete objective' });
    }
  };

  // Plan Versioning & Approval
  const handleOpenNewPlanModal = () => {
    const current = qaPlans.find((p) => p.id === selectedPlanId) || qaPlans[0];
    let nextVer = '1.1';
    if (current?.version) {
      const parts = current.version.split('.');
      if (parts.length === 2 && !isNaN(parseInt(parts[1]))) {
        nextVer = `${parts[0]}.${parseInt(parts[1]) + 1}`;
      } else {
        nextVer = `${current.version}.1`;
      }
    }
    setPlanForm({
      title: current?.title || 'E-Commerce Core Platform Quality Assurance Plan (QAP)',
      version: nextVer,
      scope: current?.scope || 'Comprehensive quality management across browse, cart, checkout, payments, and delivery tracking.',
      quality_standards: current?.quality_standards || 'ISO 9001:2015, ISO/IEC/IEEE 12207, IEEE 730, IEEE 829, ISO/IEC 25010',
      review_cadence: current?.review_cadence || 'Bi-weekly sprint peer code reviews, milestone architectural baselines, weekly defect triage',
      release_criteria_summary: current?.release_criteria_summary || 'Zero open Critical/High transaction defects; 100% mandatory checklist items passed; SRS baselined; DRE >= 90%',
      revision_notes: `Revision upgrade to v${nextVer} updating governance controls.`,
    });
    setShowPlanModal(true);
  };

  const handleSavePlanVersion = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const current = qaPlans.find((p) => p.id === selectedPlanId) || qaPlans[0];
      const payload = {
        project_id: selectedProjectId,
        version: planForm.version,
        title: planForm.title,
        scope: planForm.scope,
        quality_standards: planForm.quality_standards,
        review_cadence: planForm.review_cadence,
        release_criteria_summary: planForm.release_criteria_summary,
        status: isPM ? 'approved' : 'submitted',
        revision_notes: planForm.revision_notes,
        objectives_summary: current?.objectives_summary,
        selected_factors: current?.selected_factors,
        planned_reviews_tests: current?.planned_reviews_tests,
        metrics_and_targets: current?.metrics_and_targets,
        release_gate_criteria: current?.release_gate_criteria,
        owners: current?.owners,
      };

      const newPlan = await api.createQAPlan(payload);
      setShowPlanModal(false);
      setActionMessage({
        type: 'success',
        text: `Successfully created Quality Plan v${newPlan.version} (${newPlan.qms_id})${newPlan.status === 'approved' ? ' - Approved by Project Manager' : ' - Submitted for PM Approval'}`,
      });
      setSelectedPlanId(newPlan.id);
      loadData();
      setTimeout(() => setActionMessage(null), 4000);
    } catch (err: any) {
      setActionMessage({ type: 'error', text: err.message || 'Failed to create new plan version' });
    }
  };

  const handleApprovePlan = async (planId: number) => {
    try {
      const res = await api.approveQAPlan(planId);
      setActionMessage({ type: 'success', text: `Quality Plan v${res.version} approved by Project Manager!` });
      loadData();
      setTimeout(() => setActionMessage(null), 4000);
    } catch (err: any) {
      setActionMessage({ type: 'error', text: err.message || 'Failed to approve plan' });
    }
  };

  const currentPlan = qaPlans.find((p) => p.id === selectedPlanId) || qaPlans[0];

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2.5">
              <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold font-mono uppercase bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                PLAN Stage
              </span>
              <span className="text-xs text-slate-400 font-mono">QMS Lifecycle: PLAN → DEFINE → EXECUTE → VERIFY → MEASURE → REPORT → IMPROVE</span>
            </div>
            <h1 className="text-xl font-bold text-slate-900 dark:text-slate-100 mt-1 flex items-center space-x-2">
              <Target className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
              <span>Quality Objectives & Factors Architecture</span>
            </h1>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Measurable objectives tied to organizational problems, McCall & ISO 25010 multi-criteria factor weighting, and versioned Quality Assurance Plan.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {canManage && (
              <button
                onClick={handleOpenCreateModal}
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-medium text-white bg-indigo-600 hover:bg-indigo-700 rounded-lg shadow-sm transition-colors"
              >
                <Plus className="w-3.5 h-3.5" />
                <span>New Objective</span>
              </button>
            )}
            {canManage && (
              <button
                onClick={handleOpenNewPlanModal}
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 text-xs font-medium text-slate-700 dark:text-slate-200 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 rounded-lg border border-slate-300 dark:border-slate-700 transition-colors"
              >
                <Layers className="w-3.5 h-3.5" />
                <span>New Plan Version</span>
              </button>
            )}
          </div>
        </div>

        {/* Action Message Alert */}
        {actionMessage && (
          <div
            className={`mt-4 p-3 rounded-lg text-xs flex items-center space-x-2 ${
              actionMessage.type === 'success'
                ? 'bg-emerald-50 text-emerald-800 border border-emerald-200 dark:bg-emerald-950/60 dark:text-emerald-300 dark:border-emerald-800'
                : 'bg-rose-50 text-rose-800 border border-rose-200 dark:bg-rose-950/60 dark:text-rose-300 dark:border-rose-800'
            }`}
          >
            {actionMessage.type === 'success' ? <CheckCircle2 className="w-4 h-4 shrink-0" /> : <AlertTriangle className="w-4 h-4 shrink-0" />}
            <span>{actionMessage.text}</span>
          </div>
        )}

        {/* Navigation Tabs */}
        <div className="flex border-b border-slate-200 dark:border-slate-800 mt-6 space-x-6 text-xs font-medium">
          <button
            onClick={() => setActiveTab('objectives')}
            className={`pb-2.5 flex items-center space-x-1.5 transition-colors border-b-2 ${
              activeTab === 'objectives'
                ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400 font-bold'
                : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
            }`}
          >
            <Target className="w-4 h-4" />
            <span>Quality Objectives ({objectives.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('factors')}
            className={`pb-2.5 flex items-center space-x-1.5 transition-colors border-b-2 ${
              activeTab === 'factors'
                ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400 font-bold'
                : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
            }`}
          >
            <BarChart3 className="w-4 h-4" />
            <span>Quality Factors & Weighting ({factorsResult?.factors_count || 11})</span>
          </button>

          <button
            onClick={() => setActiveTab('plan')}
            className={`pb-2.5 flex items-center space-x-1.5 transition-colors border-b-2 ${
              activeTab === 'plan'
                ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400 font-bold'
                : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
            }`}
          >
            <ShieldCheck className="w-4 h-4" />
            <span>Quality Assurance Plan ({qaPlans.length} Versions)</span>
          </button>

          <button
            onClick={() => setActiveTab('risks')}
            className={`pb-2.5 flex items-center space-x-1.5 transition-colors border-b-2 ${
              activeTab === 'risks'
                ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400 font-bold'
                : 'border-transparent text-slate-500 hover:text-slate-800 dark:hover:text-slate-200'
            }`}
          >
            <AlertTriangle className="w-4 h-4" />
            <span>Proactive Risks & Milestones ({risks.length})</span>
          </button>
        </div>
      </div>

      {/* ===================================================================== */}
      {/* TAB 1: QUALITY OBJECTIVES CARDS & METRICS                             */}
      {/* ===================================================================== */}
      {activeTab === 'objectives' && (
        <div className="space-y-6">
          {/* Organizational Problems Mapping Banner */}
          <div className="grid grid-cols-1 md:grid-cols-5 gap-3">
            {[
              { label: 'Failed/Duplicate Transactions', obj: 'Zero Open Critical TXN Defects', target: '0 defects', factor: 'Reliability', color: 'bg-rose-50 border-rose-200 text-rose-800 dark:bg-rose-950/40 dark:border-rose-900/60 dark:text-rose-300' },
              { label: 'Incorrect Product Info', obj: '100% Master Catalog Match', target: '100%', factor: 'Correctness', color: 'bg-amber-50 border-amber-200 text-amber-800 dark:bg-amber-950/40 dark:border-amber-900/60 dark:text-amber-300' },
              { label: 'Inconsistent Requirements', obj: '100% Baselined Prior to Design', target: '100%', factor: 'Correctness', color: 'bg-blue-50 border-blue-200 text-blue-800 dark:bg-blue-950/40 dark:border-blue-900/60 dark:text-blue-300' },
              { label: 'Defects Found Late', obj: '≥90% Defect Removal Efficiency (DRE)', target: '≥ 90%', factor: 'Testability', color: 'bg-indigo-50 border-indigo-200 text-indigo-800 dark:bg-indigo-950/40 dark:border-indigo-900/60 dark:text-indigo-300' },
              { label: 'Untracked Reviews', obj: '100% Reviews Recorded in Ledger', target: '100%', factor: 'Integrity', color: 'bg-emerald-50 border-emerald-200 text-emerald-800 dark:bg-emerald-950/40 dark:border-emerald-900/60 dark:text-emerald-300' },
            ].map((p, i) => (
              <div key={i} className={`p-3 rounded-lg border text-xs ${p.color}`}>
                <div className="text-[10px] font-bold uppercase tracking-wider opacity-75">Problem #{i + 1}</div>
                <div className="font-semibold text-xs mt-0.5">{p.label}</div>
                <div className="text-[11px] font-mono mt-1 opacity-90">{p.obj}</div>
                <div className="mt-1 flex items-center justify-between text-[10px]">
                  <span className="font-bold">Target: {p.target}</span>
                  <span className="px-1.5 py-0.2 rounded bg-white/60 dark:bg-black/30 font-mono">{p.factor}</span>
                </div>
              </div>
            ))}
          </div>

          {/* Search & Filter Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 bg-white dark:bg-slate-900 p-3 rounded-lg border border-slate-200 dark:border-slate-800 text-xs">
            <div className="relative flex-1 min-w-[240px]">
              <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
              <input
                type="text"
                placeholder="Search objectives by title, problem, measure, or owner..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="w-full pl-9 pr-3 py-1.5 bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-md text-xs focus:ring-1 focus:ring-indigo-500 outline-none"
              />
            </div>
            <div className="flex items-center gap-2">
              <select
                value={factorFilter}
                onChange={(e) => setFactorFilter(e.target.value)}
                className="px-2.5 py-1.5 bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-md text-xs"
              >
                <option value="">All Quality Factors</option>
                <option value="reliability">Reliability</option>
                <option value="correctness">Correctness</option>
                <option value="security">Security / Integrity</option>
                <option value="testability">Testability</option>
                <option value="maintainability">Maintainability</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className="px-2.5 py-1.5 bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-md text-xs"
              >
                <option value="">All Statuses</option>
                <option value="achieved">Achieved</option>
                <option value="in_progress">In Progress</option>
                <option value="at_risk">At Risk</option>
              </select>
            </div>
          </div>

          {/* Measurable Objective Cards Grid */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {objectives.map((obj) => (
              <div
                key={obj.id}
                className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm hover:border-indigo-300 dark:hover:border-indigo-700 transition-all flex flex-col justify-between"
              >
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                      {obj.qms_id || `OBJ-${obj.id}`}
                    </span>
                    <Badge value={obj.status} />
                  </div>

                  <h3 className="font-bold text-xs text-slate-900 dark:text-slate-100 mt-2 line-clamp-2">
                    {obj.title}
                  </h3>
                  <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-1 line-clamp-2">
                    {obj.description}
                  </p>

                  {/* Problem Addressed Pill */}
                  {obj.problem_addressed && (
                    <div className="mt-2.5 px-2 py-1 rounded-md bg-amber-50/80 dark:bg-amber-950/40 border border-amber-200/80 dark:border-amber-900/50 text-[10px] text-amber-900 dark:text-amber-200 flex items-center space-x-1.5">
                      <AlertTriangle className="w-3 h-3 text-amber-600 dark:text-amber-400 shrink-0" />
                      <span><strong>Problem:</strong> {obj.problem_addressed}</span>
                    </div>
                  )}

                  {/* Measurable Target & Formula */}
                  <div className="mt-3 p-2.5 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-1.5">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-slate-500 font-medium">Measurable Target:</span>
                      <span className="font-mono font-bold text-indigo-700 dark:text-indigo-400 text-sm">
                        {obj.target_value !== null ? `${obj.target_value} ${obj.measurement_unit || '%'}` : obj.measurable_target || 'Defined'}
                      </span>
                    </div>
                    {obj.measure && (
                      <div className="text-[11px] text-slate-600 dark:text-slate-300 border-t border-slate-200/60 dark:border-slate-800 pt-1.5">
                        <span className="text-slate-400 font-semibold">Measure: </span>
                        <span>{obj.measure}</span>
                      </div>
                    )}
                    {obj.data_source && (
                      <div className="text-[10px] text-slate-500 font-mono">
                        <span className="text-slate-400">Data Source: </span>
                        <span>{obj.data_source}</span>
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-4 pt-3 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between text-[11px] text-slate-500">
                  <div className="flex items-center space-x-1.5 truncate max-w-[200px]">
                    <User className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                    <span className="truncate">{obj.responsible_owner || 'Elena Rostova (QA)'}</span>
                  </div>

                  <div className="flex items-center space-x-1">
                    {canManage && (
                      <button
                        onClick={() => handleOpenEditModal(obj)}
                        className="p-1 rounded hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-500 hover:text-slate-800 dark:hover:text-slate-200"
                        title="Edit Objective"
                      >
                        <Edit2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                    {canManage && (
                      <button
                        onClick={() => handleDeleteObjective(obj.id)}
                        className="p-1 rounded hover:bg-rose-50 dark:hover:bg-rose-950/60 text-slate-400 hover:text-rose-600"
                        title="Delete Objective"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ===================================================================== */}
      {/* TAB 2: QUALITY FACTORS & MATHEMATICAL WEIGHTING                       */}
      {/* ===================================================================== */}
      {activeTab === 'factors' && factorsResult && (
        <div className="space-y-6">
          {/* Mathematical Formula Explanation Card */}
          <div className="bg-gradient-to-r from-indigo-900 to-slate-900 text-white rounded-xl p-5 shadow-sm border border-indigo-800/60">
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div>
                <div className="flex items-center space-x-2">
                  <Calculator className="w-4 h-4 text-indigo-300" />
                  <span className="text-xs font-mono font-bold uppercase tracking-wider text-indigo-300">
                    McCall & ISO 25010 Multi-Criteria Calibration Model
                  </span>
                </div>
                <h2 className="text-lg font-bold mt-1">Quality Factor Weighting Formula & Normalization</h2>
                <p className="text-xs text-indigo-200 mt-1 max-w-2xl leading-relaxed">
                  Weights are computed from three stated criteria scored 1 to 5: <strong>Business Impact of Failure (40%)</strong>,{' '}
                  <strong>Problem History at this Organization (35%)</strong>, and <strong>Regulatory / Compliance Need (25%)</strong>.
                  Normalized across all 11 factors so weights strictly sum to <strong>1.0000 (100.00%)</strong>.
                </p>
              </div>

              <div className="flex items-center gap-3 bg-white/10 p-3 rounded-lg border border-white/20 shrink-0">
                <div className="text-center px-3 border-r border-white/20">
                  <div className="text-[10px] text-indigo-200 uppercase font-mono">Total Raw Score</div>
                  <div className="text-base font-bold font-mono">{factorsResult.total_raw_score.toFixed(2)}</div>
                </div>
                <div className="text-center px-3">
                  <div className="text-[10px] text-emerald-300 uppercase font-mono">Total Normalized Weight</div>
                  <div className="text-base font-bold font-mono text-emerald-400">
                    {factorsResult.total_weight.toFixed(4)} ({factorsResult.total_weight_percentage}%)
                  </div>
                </div>
              </div>
            </div>

            {/* Formula Expression Box */}
            <div className="mt-4 p-3 rounded-lg bg-black/40 border border-indigo-700/50 font-mono text-xs text-indigo-200 flex flex-col md:flex-row md:items-center justify-between gap-2">
              <div>
                <span className="text-indigo-400 font-bold">Raw Score: </span>
                <span>Raw_i = (Impact_i × 0.40) + (History_i × 0.35) + (Regulatory_i × 0.25)</span>
              </div>
              <div>
                <span className="text-emerald-400 font-bold">Normalized Weight: </span>
                <span>Weight_i = Raw_i / Σ(Raw) ⇒ Σ(Weights) ≡ 1.0000</span>
              </div>
            </div>
          </div>

          {/* Quick Controls: Interactive Simulation */}
          <div className="flex flex-wrap items-center justify-between gap-3 bg-white dark:bg-slate-900 p-3 rounded-lg border border-slate-200 dark:border-slate-800 text-xs">
            <div className="flex items-center space-x-2">
              <span className="font-semibold text-slate-800 dark:text-slate-200">Interactive Criteria Simulator:</span>
              <span className="text-slate-500">Adjust scores below (1 to 5) to test dynamic weight recalculation and stability.</span>
            </div>
            <div className="flex items-center space-x-2">
              <button
                onClick={handleResetFactors}
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-md border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 text-xs transition-colors"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span>Reset to Defaults</span>
              </button>
              <button
                onClick={handleRecalculateFactors}
                disabled={isSimulating}
                className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-indigo-600 hover:bg-indigo-700 text-white font-medium text-xs shadow-sm transition-colors"
              >
                <Sparkles className="w-3.5 h-3.5" />
                <span>{isSimulating ? 'Recalculating...' : 'Recalculate & Re-normalize'}</span>
              </button>
            </div>
          </div>

          {/* Factor Ranking Visual Bar Chart */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm space-y-3">
            <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center space-x-2">
              <BarChart3 className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
              <span>Comparative Factor Weight Distribution (Highest to Lowest)</span>
            </h3>

            <div className="space-y-2 pt-2">
              {factorsResult.factors.map((f) => {
                const isCritical = f.assurance_level === 'Critical';
                const isImportant = f.assurance_level === 'Important';
                const barColor = isCritical
                  ? 'bg-rose-500'
                  : isImportant
                  ? 'bg-indigo-500'
                  : 'bg-slate-400 dark:bg-slate-600';

                return (
                  <div key={f.id} className="space-y-1">
                    <div className="flex items-center justify-between text-xs">
                      <div className="flex items-center space-x-2 font-medium">
                        <span className="font-mono text-[10px] text-slate-400 w-5">#{f.rank}</span>
                        <span className="text-slate-900 dark:text-slate-100 font-semibold">{f.mccall_factor}</span>
                        <span className="text-[10px] text-slate-400 font-normal truncate max-w-[280px]">({f.iso_25010_equivalent})</span>
                      </div>
                      <div className="flex items-center space-x-2 font-mono">
                        <span className="text-[10px] text-slate-500">{f.raw_score.toFixed(2)} pts</span>
                        <span className="font-bold text-indigo-700 dark:text-indigo-300 w-14 text-right">
                          {f.weight_percentage.toFixed(2)}%
                        </span>
                      </div>
                    </div>
                    <div className="w-full bg-slate-100 dark:bg-slate-800 h-2.5 rounded-full overflow-hidden">
                      <div
                        className={`${barColor} h-full rounded-full transition-all duration-500`}
                        style={{ width: `${Math.min(100, f.weight * 100 * 6.5)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Comprehensive Factors Table with Stated Criteria & Arithmetic */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <div>
                <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
                  <Award className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                  <span>McCall Factors & ISO 25010 Calibration Ledger</span>
                </h3>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Full arithmetic proof showing criteria scores, weighted raw sum, normalized weights, justification, and evidence.
                </p>
              </div>
              <span className="text-xs font-mono font-bold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950 px-2.5 py-1 rounded-md border border-emerald-200 dark:border-emerald-800">
                Sum = {factorsResult.total_weight.toFixed(4)} (100.00%)
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 uppercase tracking-wider text-[10px] font-semibold border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-2.5 px-3">Rank</th>
                    <th className="py-2.5 px-3">Factor & ISO Equivalent</th>
                    <th className="py-2.5 px-3">Criteria Scores (1-5)</th>
                    <th className="py-2.5 px-3">Raw Arithmetic</th>
                    <th className="py-2.5 px-3">Weight (w_i)</th>
                    <th className="py-2.5 px-3">Assurance Level</th>
                    <th className="py-2.5 px-3 min-w-[260px]">Justification & Evidence</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {factorsResult.factors.map((f) => {
                    const currentScore = factorScores[f.id] || f.criteria_scores;

                    return (
                      <tr key={f.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                        <td className="py-3 px-3 font-mono font-bold text-slate-400">
                          #{f.rank}
                        </td>
                        <td className="py-3 px-3">
                          <div className="font-bold text-slate-900 dark:text-slate-100 text-xs">
                            {f.mccall_factor}
                          </div>
                          <div className="text-[10px] text-slate-500 dark:text-slate-400 font-mono">
                            {f.iso_25010_equivalent}
                          </div>
                        </td>
                        <td className="py-3 px-3">
                          <div className="space-y-1">
                            <div className="flex items-center space-x-1.5 text-[11px]">
                              <span className="text-slate-400 text-[10px] w-12 font-mono">Impact:</span>
                              <input
                                type="number"
                                min={1}
                                max={5}
                                value={currentScore.business_impact}
                                onChange={(e) => handleScoreChange(f.id, 'business_impact', parseInt(e.target.value) || 1)}
                                className="w-10 px-1 py-0.5 rounded border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 font-mono text-center text-xs"
                              />
                            </div>
                            <div className="flex items-center space-x-1.5 text-[11px]">
                              <span className="text-slate-400 text-[10px] w-12 font-mono">History:</span>
                              <input
                                type="number"
                                min={1}
                                max={5}
                                value={currentScore.problem_history}
                                onChange={(e) => handleScoreChange(f.id, 'problem_history', parseInt(e.target.value) || 1)}
                                className="w-10 px-1 py-0.5 rounded border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 font-mono text-center text-xs"
                              />
                            </div>
                            <div className="flex items-center space-x-1.5 text-[11px]">
                              <span className="text-slate-400 text-[10px] w-12 font-mono">Reg Need:</span>
                              <input
                                type="number"
                                min={1}
                                max={5}
                                value={currentScore.regulatory_need}
                                onChange={(e) => handleScoreChange(f.id, 'regulatory_need', parseInt(e.target.value) || 1)}
                                className="w-10 px-1 py-0.5 rounded border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-950 font-mono text-center text-xs"
                              />
                            </div>
                          </div>
                        </td>
                        <td className="py-3 px-3 font-mono text-[11px] text-slate-600 dark:text-slate-400">
                          <div>{f.raw_arithmetic}</div>
                          <div className="text-[10px] text-slate-400 font-sans mt-0.5">
                            Raw = {f.raw_score.toFixed(2)} pts
                          </div>
                        </td>
                        <td className="py-3 px-3 font-mono">
                          <div className="font-bold text-indigo-700 dark:text-indigo-400 text-xs">
                            {f.weight.toFixed(4)}
                          </div>
                          <div className="text-[10px] text-slate-500 font-semibold">
                            {f.weight_percentage.toFixed(2)}%
                          </div>
                        </td>
                        <td className="py-3 px-3">
                          <span
                            className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider font-mono border ${
                              f.assurance_level === 'Critical'
                                ? 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950 dark:text-rose-300 dark:border-rose-800'
                                : f.assurance_level === 'Important'
                                ? 'bg-indigo-50 text-indigo-700 border-indigo-200 dark:bg-indigo-950 dark:text-indigo-300 dark:border-indigo-800'
                                : 'bg-slate-100 text-slate-600 border-slate-200 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700'
                            }`}
                          >
                            {f.assurance_level}
                          </span>
                          <div className="text-[10px] text-slate-400 mt-1">{f.assurance_protocol}</div>
                        </td>
                        <td className="py-3 px-3 space-y-1 text-slate-700 dark:text-slate-300">
                          <div className="text-[11px] leading-snug">
                            <span className="font-semibold text-slate-900 dark:text-slate-100">Justification: </span>
                            {f.justification}
                          </div>
                          <div className="text-[10px] text-slate-500 dark:text-slate-400">
                            <span className="font-semibold text-slate-600 dark:text-slate-300">Evidence: </span>
                            {f.evidence}
                          </div>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* ===================================================================== */}
      {/* TAB 3: QUALITY ASSURANCE PLAN (VERSIONED RECORD)                      */}
      {/* ===================================================================== */}
      {activeTab === 'plan' && currentPlan && (
        <div className="space-y-6">
          {/* Plan Header & Version Selector */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <div className="flex items-center space-x-2.5">
                  <span className="px-2.5 py-0.5 rounded text-[11px] font-mono font-bold bg-indigo-50 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                    {currentPlan.qms_id || `PLN-${currentPlan.id}`}
                  </span>
                  <span className="px-2 py-0.5 rounded text-[11px] font-mono font-bold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                    Version {currentPlan.version}
                  </span>
                  <Badge value={currentPlan.status} />
                </div>
                <h2 className="text-lg font-bold text-slate-900 dark:text-slate-100 mt-1.5">{currentPlan.title}</h2>
                <div className="text-xs text-slate-500 dark:text-slate-400 mt-1 flex flex-wrap items-center gap-3">
                  <span>Approved By: <strong>{currentPlan.approved_by_name || 'Sarah Jenkins (Project Manager)'}</strong></span>
                  {currentPlan.approved_at && (
                    <span>Approved At: {new Date(currentPlan.approved_at).toLocaleDateString()}</span>
                  )}
                  {currentPlan.revision_notes && (
                    <span className="italic">Note: {currentPlan.revision_notes}</span>
                  )}
                </div>
              </div>

              {/* Version History Selector & Approval Action */}
              <div className="flex items-center gap-2">
                <select
                  value={selectedPlanId || currentPlan.id}
                  onChange={(e) => setSelectedPlanId(parseInt(e.target.value))}
                  className="px-3 py-1.5 bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 rounded-lg text-xs font-mono"
                >
                  {qaPlans.map((p) => (
                    <option key={p.id} value={p.id}>
                      v{p.version} ({p.status.toUpperCase()}) - {p.qms_id || `PLN-${p.id}`}
                    </option>
                  ))}
                </select>

                {currentPlan.status !== 'approved' && isPM && (
                  <button
                    onClick={() => handleApprovePlan(currentPlan.id)}
                    className="inline-flex items-center space-x-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-medium text-xs shadow-sm transition-colors"
                  >
                    <Check className="w-3.5 h-3.5" />
                    <span>Approve (PM Sign-off)</span>
                  </button>
                )}
              </div>
            </div>
          </div>

          {/* Section 1: Scope & Standards */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm space-y-2">
              <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center space-x-2">
                <FileText className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                <span>Scope of Quality Management</span>
              </h3>
              <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{currentPlan.scope}</p>
            </div>

            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm space-y-2">
              <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center space-x-2">
                <ShieldCheck className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                <span>Quality Standards & Cadence</span>
              </h3>
              <div className="text-xs space-y-1.5">
                <div>
                  <span className="font-semibold text-slate-700 dark:text-slate-200">Applicable Standards: </span>
                  <span className="text-indigo-600 dark:text-indigo-400">{currentPlan.quality_standards}</span>
                </div>
                <div>
                  <span className="font-semibold text-slate-700 dark:text-slate-200">Review Cadence: </span>
                  <span className="text-slate-500">{currentPlan.review_cadence}</span>
                </div>
                <div>
                  <span className="font-semibold text-slate-700 dark:text-slate-200">Release Gate Summary: </span>
                  <span className="text-slate-500">{currentPlan.release_criteria_summary}</span>
                </div>
              </div>
            </div>
          </div>

          {/* Section 2: Planned Reviews & Tests per Stage */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800">
              <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center space-x-2">
                <Layers className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                <span>Planned Reviews & Verification Activities per QMS Stage</span>
              </h3>
              <p className="text-[11px] text-slate-500 mt-0.5">
                Mandatory engineering gates from PLAN through RELEASE governed by the Quality Assurance Plan.
              </p>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 uppercase tracking-wider text-[10px] font-semibold border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="py-2.5 px-3">Stage</th>
                    <th className="py-2.5 px-3">Planned Review Activity</th>
                    <th className="py-2.5 px-3">Planned Verification & Testing</th>
                    <th className="py-2.5 px-3">Responsible Owner</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {[
                    { stage: 'PLAN', review: 'Quality Assurance Plan Review & McCall Factor Calibration', test: 'QMS System Diagnostics & Environment Health Check (Doctor)', owner: 'Sarah Jenkins (Project Manager)' },
                    { stage: 'DEFINE', review: 'Requirements Elicitation Inspection & Conflict Resolution Sign-off', test: 'Acceptance Criteria & Non-Functional Traceability Verification', owner: 'Priya Sharma (Lead Business Analyst)' },
                    { stage: 'DESIGN', review: 'Architecture Design Review (DR-01-001/002) & Distributed Mutex Verification', test: 'High-Concurrency Lock Simulation & Circuit Breaker Tests', owner: 'Marcus Vance (Principal Technical Architect)' },
                    { stage: 'CODE', review: 'Two-Person Peer Code Review (Strict Segregation of Duties Enforcement)', test: 'Static Analysis (SAST), Unit Test Suite (>85% Code Coverage)', owner: 'Alex Rivera (Developer / QA)' },
                    { stage: 'VERIFY', review: 'Defect Triage, Root-Cause Analysis, & Retest Verification Review', test: 'Integration Test Suite, Idempotency Retries, DRE Gate (≥90%)', owner: 'Elena Rostova (Senior Test Manager)' },
                    { stage: 'RELEASE', review: 'Pre-Deployment Release Gate Audit & Cryptographic Hash Chain Check', test: 'Release Passport Generation & Immutable Ledger Head Sealing', owner: 'Sarah Jenkins (Project Manager)' },
                  ].map((row, idx) => (
                    <tr key={idx} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                      <td className="py-2.5 px-3">
                        <span className="px-2 py-0.5 rounded font-mono font-bold text-[10px] bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                          {row.stage}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 font-semibold text-slate-800 dark:text-slate-200">
                        {row.review}
                      </td>
                      <td className="py-2.5 px-3 text-slate-600 dark:text-slate-300">
                        {row.test}
                      </td>
                      <td className="py-2.5 px-3 text-slate-500 font-mono text-[11px]">
                        {row.owner}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Section 3: Metrics & Release Gate Criteria */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm space-y-2">
              <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center space-x-2">
                <TrendingUp className="w-4 h-4 text-indigo-600 dark:text-indigo-400" />
                <span>Governed Quality Metrics & Targets</span>
              </h3>
              <div className="space-y-1.5 text-xs">
                {[
                  { name: 'Defect Removal Efficiency (DRE)', target: '≥ 90.0%', cadence: 'Pre-UAT Milestone' },
                  { name: 'Development Productivity (DevP)', target: '≥ 85.0%', cadence: 'Sprint Milestone' },
                  { name: 'Code Review Efficiency (CRe)', target: '≥ 80.0%', cadence: 'Weekly' },
                  { name: 'Documentation Review Efficiency (DocRe)', target: '≥ 85.0%', cadence: 'Milestone Baseline' },
                  { name: 'Open Critical / High Transaction Defects', target: '0 defects', cadence: 'Release Gate Evaluation' },
                  { name: 'Test Suite Execution Pass Rate', target: '100.0%', cadence: 'Continuous Integration' },
                ].map((m, i) => (
                  <div key={i} className="flex items-center justify-between p-2 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                    <span className="font-medium text-slate-800 dark:text-slate-200">{m.name}</span>
                    <div className="flex items-center space-x-2 font-mono">
                      <span className="font-bold text-indigo-600 dark:text-indigo-400">{m.target}</span>
                      <span className="text-[10px] text-slate-400">({m.cadence})</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm space-y-2">
              <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 uppercase tracking-wider flex items-center space-x-2">
                <Lock className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                <span>Mandatory Release Gate Criteria</span>
              </h3>
              <div className="space-y-1.5 text-xs">
                {[
                  { code: 'RG-REQ', desc: '100% functional requirements approved & baselined in SRS v1.0' },
                  { code: 'RG-DES', desc: 'Architectural design reviews passed with distributed mutex lock' },
                  { code: 'RG-CODE', desc: '100% development tasks code-reviewed without self-approval' },
                  { code: 'RG-TEST', desc: '0 failing mandatory test executions across unit & integration suites' },
                  { code: 'RG-DEF', desc: '0 open Critical or High severity transaction defects' },
                  { code: 'RG-AUD', desc: 'Evidence Ledger SHA-256 hash chain verified intact from genesis' },
                ].map((g, i) => (
                  <div key={i} className="flex items-start space-x-2 p-2 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                    <span className="px-1.5 py-0.2 rounded font-mono font-bold text-[10px] bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 shrink-0">
                      {g.code}
                    </span>
                    <span className="text-slate-700 dark:text-slate-300 text-[11px]">{g.desc}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ===================================================================== */}
      {/* TAB 4: PROACTIVE RISKS & MILESTONES                                  */}
      {/* ===================================================================== */}
      {activeTab === 'risks' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-sm">
            <div className="p-4 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <div>
                <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
                  <AlertTriangle className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                  <span>Proactive Quality Risks & Mitigation Actions</span>
                </h3>
                <p className="text-xs text-slate-500 mt-0.5">Payment race conditions, inventory oversell, and pricing tampering mitigations</p>
              </div>
              <span className="text-xs font-mono text-slate-500">{risks.length} Logged</span>
            </div>

            <div className="divide-y divide-slate-100 dark:divide-slate-800">
              {risks.map((risk) => (
                <div key={risk.id} className="p-4 hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-semibold text-slate-900 dark:text-slate-100 text-xs flex items-center space-x-2">
                        <span>{risk.risk_item}</span>
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 font-mono uppercase">
                          {risk.category}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-700 dark:text-slate-300 mt-1.5 bg-slate-50 dark:bg-slate-950 p-2.5 rounded-md border border-slate-200 dark:border-slate-800">
                        <span className="text-indigo-700 dark:text-indigo-400 font-semibold">Mitigation Strategy: </span>
                        {risk.mitigation_strategy}
                      </div>
                    </div>
                    <div className="flex flex-col items-end shrink-0 space-y-1">
                      <span className="px-2 py-0.5 rounded text-[10px] font-bold font-mono bg-amber-50 dark:bg-amber-950/60 text-amber-700 dark:text-amber-400 border border-amber-200 dark:border-amber-900/60">
                        Score: {risk.risk_score}/25
                      </span>
                      <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-400 uppercase font-mono">
                        {risk.status}
                      </span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Project Milestones */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-4 shadow-sm space-y-3">
            <h3 className="text-xs font-bold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
              <Flag className="w-4 h-4 text-blue-600 dark:text-blue-400" />
              <span>Project Quality Milestones</span>
            </h3>
            <div className="space-y-2">
              {milestones.map((ms) => (
                <div key={ms.id} className="text-xs p-2.5 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                  <div className="flex items-center justify-between">
                    <span className="font-medium text-slate-800 dark:text-slate-200">{ms.name}</span>
                    <Badge value={ms.status} />
                  </div>
                  <p className="text-[11px] text-slate-500 mt-1">{ms.criteria}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ===================================================================== */}
      {/* MODAL: CREATE / EDIT MEASURABLE OBJECTIVE                             */}
      {/* ===================================================================== */}
      <Modal
        isOpen={showObjModal}
        onClose={() => setShowObjModal(false)}
        title={editingObjective ? 'Edit Quality Objective' : 'Create Measurable Quality Objective'}
      >
        <form onSubmit={handleSaveObjective} className="space-y-3 text-xs">
          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Objective Title <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              placeholder="e.g. Zero Open Critical/High Transaction Defects at Release"
              value={objForm.title}
              onChange={(e) => setObjForm({ ...objForm, title: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
            />
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Organizational Problem Addressed <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              placeholder="e.g. Failed or duplicate transactions, Inconsistent requirements"
              value={objForm.problem_addressed}
              onChange={(e) => setObjForm({ ...objForm, problem_addressed: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Target Value <span className="text-red-500">*</span>
              </label>
              <input
                type="number"
                step="any"
                required
                value={objForm.target_value}
                onChange={(e) => setObjForm({ ...objForm, target_value: parseFloat(e.target.value) || 0 })}
                className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Measurement Unit
              </label>
              <input
                type="text"
                placeholder="%, defects, ms"
                value={objForm.measurement_unit}
                onChange={(e) => setObjForm({ ...objForm, measurement_unit: e.target.value })}
                className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
              />
            </div>
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Measure / Measurement Metric Formula <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              placeholder="e.g. Count of open Critical/High defects at release gate"
              value={objForm.measure}
              onChange={(e) => setObjForm({ ...objForm, measure: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
            />
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Data Source <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              placeholder="e.g. Defects database, test execution logs, release gate checklist"
              value={objForm.data_source}
              onChange={(e) => setObjForm({ ...objForm, data_source: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Responsible Owner <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                required
                placeholder="e.g. Elena Rostova (Test Manager)"
                value={objForm.responsible_owner}
                onChange={(e) => setObjForm({ ...objForm, responsible_owner: e.target.value })}
                className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Quality Factor
              </label>
              <select
                value={objForm.quality_factor}
                onChange={(e) => setObjForm({ ...objForm, quality_factor: e.target.value })}
                className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
              >
                <option value="correctness">Correctness</option>
                <option value="reliability">Reliability</option>
                <option value="security">Security / Integrity</option>
                <option value="testability">Testability</option>
                <option value="maintainability">Maintainability</option>
                <option value="efficiency">Efficiency</option>
                <option value="usability">Usability</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Description
            </label>
            <textarea
              rows={2}
              value={objForm.description}
              onChange={(e) => setObjForm({ ...objForm, description: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-700">
            <button
              type="button"
              onClick={() => setShowObjModal(false)}
              className="px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md text-slate-700 dark:text-slate-300"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-md font-medium"
            >
              Save Objective
            </button>
          </div>
        </form>
      </Modal>

      {/* ===================================================================== */}
      {/* MODAL: CREATE NEW PLAN VERSION                                       */}
      {/* ===================================================================== */}
      <Modal
        isOpen={showPlanModal}
        onClose={() => setShowPlanModal(false)}
        title="Create New Quality Assurance Plan Version"
      >
        <form onSubmit={handleSavePlanVersion} className="space-y-3 text-xs">
          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2">
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Plan Title <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                required
                value={planForm.title}
                onChange={(e) => setPlanForm({ ...planForm, title: e.target.value })}
                className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
              />
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                New Version <span className="text-red-500">*</span>
              </label>
              <input
                type="text"
                required
                value={planForm.version}
                onChange={(e) => setPlanForm({ ...planForm, version: e.target.value })}
                className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100 font-mono"
              />
            </div>
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Revision Summary & Rationale <span className="text-red-500">*</span>
            </label>
            <input
              type="text"
              required
              value={planForm.revision_notes}
              onChange={(e) => setPlanForm({ ...planForm, revision_notes: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
            />
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Scope of Quality Assurance
            </label>
            <textarea
              rows={2}
              required
              value={planForm.scope}
              onChange={(e) => setPlanForm({ ...planForm, scope: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
            />
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Release Gate Criteria Summary
            </label>
            <textarea
              rows={2}
              required
              value={planForm.release_criteria_summary}
              onChange={(e) => setPlanForm({ ...planForm, release_criteria_summary: e.target.value })}
              className="w-full px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md bg-white dark:bg-slate-800 text-slate-900 dark:text-slate-100"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-700">
            <button
              type="button"
              onClick={() => setShowPlanModal(false)}
              className="px-3 py-1.5 border border-slate-300 dark:border-slate-700 rounded-md text-slate-700 dark:text-slate-300"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-md font-medium"
            >
              {isPM ? 'Create & Approve Version' : 'Submit Plan for PM Approval'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
