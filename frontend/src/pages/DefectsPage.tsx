import React, { useEffect, useState, useCallback } from 'react';
import { api } from '../api';
import {
  Defect,
  NonConformance,
  InjectedVsDetectedMatrixResult,
  PhaseContainmentResult,
  CostOfDelayResult,
} from '../types';
import { Badge } from '../components/Badge';
import { Modal } from '../components/Modal';
import {
  Bug,
  Plus,
  History,
  CheckCircle2,
  XCircle,
  ArrowRight,
  Filter,
  Eye,
  Grid,
  TrendingUp,
  AlertTriangle,
  FileWarning,
  HelpCircle,
  Shield,
  Layers,
  Sparkles,
} from 'lucide-react';

export const DefectsPage: React.FC = () => {
  const [defects, setDefects] = useState<Defect[]>([]);
  const [loading, setLoading] = useState(true);
  const [severityFilter, setSeverityFilter] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [subTypeFilter, setSubTypeFilter] = useState('');
  const [activeTab, setActiveTab] = useState<'defects' | 'matrix' | 'cost_of_delay' | 'nc_records'>('defects');

  // Signature Add-on 7 Analytics State
  const [matrixData, setMatrixData] = useState<InjectedVsDetectedMatrixResult | null>(null);
  const [containmentData, setContainmentData] = useState<PhaseContainmentResult | null>(null);
  const [costOfDelayData, setCostOfDelayData] = useState<CostOfDelayResult | null>(null);
  const [nonConformances, setNonConformances] = useState<NonConformance[]>([]);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);

  // E-Commerce Severity Guide Modal
  const [showSeverityGuideModal, setShowSeverityGuideModal] = useState(false);

  // Non-Conformance Modals
  const [showNCModal, setShowNCModal] = useState(false);
  const [newNC, setNewNC] = useState({
    title: '',
    description: '',
    deviation_type: 'process_deviation',
    severity: 'Major' as 'Critical' | 'Major' | 'Minor',
    root_cause: '',
  });
  const [selectedNC, setSelectedNC] = useState<NonConformance | null>(null);
  const [showNCStatusModal, setShowNCStatusModal] = useState(false);
  const [targetNCStatus, setTargetNCStatus] = useState<string>('under_investigation');
  const [ncComments, setNcComments] = useState('');
  const [ncRemediation, setNcRemediation] = useState('');
  const [ncVerificationNotes, setNcVerificationNotes] = useState('');

  // Selected Defect for Detail / Lifecycle Transition
  const [selectedDefect, setSelectedDefect] = useState<Defect | null>(null);

  // Status Transition Modal
  const [showStatusModal, setShowStatusModal] = useState(false);
  const [targetStatus, setTargetStatus] = useState<string>('fixed');
  const [retestOutcome, setRetestOutcome] = useState<'passed' | 'failed'>('passed');
  const [transitionComments, setTransitionComments] = useState('');
  const [rootCause, setRootCause] = useState('');
  const [correctiveAction, setCorrectiveAction] = useState('');
  const [preventiveAction, setPreventiveAction] = useState('');
  const [resolutionNotes, setResolutionNotes] = useState('');

  // Create Defect Modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [suggestedSubtypes, setSuggestedSubtypes] = useState<Array<{ sub_type: string; name: string; category: string }>>([]);
  const [newDefect, setNewDefect] = useState({
    title: '',
    description: '',
    category: 'transaction',
    sub_type: 'TXN-DUP',
    severity: 'high',
    priority: 'high',
    affected_module: 'Checkout & Payment Engine',
    steps_to_reproduce: '',
    expected_result: '',
    actual_result: '',
    phase_injected: 'Code',
    phase_detected: 'Test',
  });

  const loadDefects = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getDefects({
        project_id: 1,
        severity: severityFilter || undefined,
        status_filter: statusFilter || undefined,
        sub_type: subTypeFilter || undefined,
      });
      setDefects(data);
      setSelectedDefect((prev) => {
        if (!prev) return null;
        return data.find((d) => d.id === prev.id) || null;
      });
    } catch (e) {
      console.error('Failed to load defects', e);
    } finally {
      setLoading(false);
    }
  }, [severityFilter, statusFilter, subTypeFilter]);

  const loadAnalytics = useCallback(async () => {
    setAnalyticsLoading(true);
    try {
      const [mat, cont, cod, ncs] = await Promise.all([
        api.getInjectedVsDetectedMatrix(1).catch(() => null),
        api.getPhaseContainment(1).catch(() => null),
        api.getCostOfDelay(1).catch(() => null),
        api.getNonConformances({ project_id: 1 }).catch(() => []),
      ]);
      setMatrixData(mat);
      setContainmentData(cont);
      setCostOfDelayData(cod);
      setNonConformances(ncs);
    } catch (e) {
      console.error('Failed to load defect analytics', e);
    } finally {
      setAnalyticsLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDefects();
  }, [loadDefects]);

  useEffect(() => {
    if (activeTab !== 'defects') {
      loadAnalytics();
    }
  }, [activeTab, loadAnalytics]);

  const handleCreateNC = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createNonConformance({
        project_id: 1,
        ...newNC,
      });
      setShowNCModal(false);
      setNewNC({
        title: '',
        description: '',
        deviation_type: 'process_deviation',
        severity: 'Major',
        root_cause: '',
      });
      loadAnalytics();
    } catch (err: any) {
      alert(`Error logging non-conformance: ${err.message}`);
    }
  };

  const openNCStatusModal = (nc: NonConformance) => {
    setSelectedNC(nc);
    setTargetNCStatus(
      nc.status === 'open'
        ? 'under_investigation'
        : nc.status === 'under_investigation'
        ? 'remediation_assigned'
        : nc.status === 'remediation_assigned'
        ? 'verified'
        : 'closed'
    );
    setNcComments('');
    setNcRemediation('');
    setNcVerificationNotes('');
    setShowNCStatusModal(true);
  };

  const handleNCStatusSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedNC) return;
    try {
      await api.updateNonConformanceStatus(selectedNC.id, {
        new_status: targetNCStatus,
        version: selectedNC.version,
        comments: ncComments,
        remediation_action: ncRemediation || undefined,
        verification_notes: ncVerificationNotes || undefined,
      });
      setShowNCStatusModal(false);
      loadAnalytics();
    } catch (err: any) {
      alert(`NC Status update failed: ${err.message}`);
    }
  };

  const openStatusTransition = (def: Defect) => {
    setSelectedDefect(def);
    setRootCause(def.root_cause || '');
    setCorrectiveAction(def.corrective_action || '');
    setPreventiveAction(def.preventive_action || '');
    setResolutionNotes(def.resolution_notes || '');
    setTransitionComments('');

    // Pre-select logical next status
    if (def.status === 'open') setTargetStatus('in_progress');
    else if (def.status === 'in_progress') setTargetStatus('fixed');
    else if (def.status === 'fixed') setTargetStatus('retest');
    else if (def.status === 'retest') setTargetStatus('closed');
    else setTargetStatus(def.status);

    setShowStatusModal(true);
  };

  const handleStatusSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedDefect) return;
    try {
      await api.updateDefectStatus(selectedDefect.id, {
        new_status: targetStatus,
        comments: transitionComments,
        retest_result: targetStatus === 'retest' ? retestOutcome : undefined,
        root_cause: rootCause,
        corrective_action: correctiveAction,
        preventive_action: preventiveAction,
        resolution_notes: resolutionNotes,
      });
      setShowStatusModal(false);
      loadDefects();
    } catch (err: any) {
      alert(`Status transition error: ${err.message}`);
    }
  };

  const handleCreateDefect = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createDefect({
        project_id: 1,
        ...newDefect,
      });
      setShowCreateModal(false);
      setNewDefect({
        title: '',
        description: '',
        category: 'transaction',
        sub_type: 'TXN-DUP',
        severity: 'high',
        priority: 'high',
        affected_module: 'Checkout & Payment Engine',
        steps_to_reproduce: '',
        expected_result: '',
        actual_result: '',
        phase_injected: 'Code',
        phase_detected: 'Test',
      });
      setSuggestedSubtypes([]);
      loadDefects();
    } catch (err: any) {
      alert(`Error logging defect: ${err.message}`);
    }
  };

  const handleTitleOrDescChange = async (title: string, desc: string) => {
    const text = `${title} ${desc}`.trim();
    if (text.length >= 3) {
      try {
        const suggestions = await api.suggestDefectCategory(text);
        setSuggestedSubtypes(suggestions.suggestions);
      } catch {
        // non-blocking
      }
    } else {
      setSuggestedSubtypes([]);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
              <Bug className="w-5 h-5 text-red-600 dark:text-red-400" />
              <span>Defect & Non-Conformance Management</span>
            </h2>
            <span className="text-xs px-2 py-0.5 rounded font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
              Lifecycle Governance
            </span>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Defect tracking through verified lifecycle stages: Open &rarr; Assigned &rarr; In Progress &rarr; Fixed &rarr; Retest &rarr; Closed.
          </p>
        </div>
        <div className="flex items-center space-x-2 self-start sm:self-auto">
          <button
            onClick={() => setShowSeverityGuideModal(true)}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 text-xs font-medium transition-colors cursor-pointer"
          >
            <HelpCircle className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <span>Severity Criteria</span>
          </button>
          {activeTab === 'nc_records' ? (
            <button
              onClick={() => setShowNCModal(true)}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-amber-600 hover:bg-amber-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>Log Non-Conformance</span>
            </button>
          ) : (
            <button
              onClick={() => setShowCreateModal(true)}
              className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>Report Defect</span>
            </button>
          )}
        </div>
      </div>

      {/* View Tabs */}
      <div className="flex border-b border-slate-200 dark:border-slate-800 space-x-1">
        <button
          onClick={() => setActiveTab('defects')}
          className={`flex items-center space-x-2 px-3.5 py-2 text-xs font-medium border-b-2 transition-colors cursor-pointer ${
            activeTab === 'defects'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 dark:border-blue-400 font-semibold'
              : 'border-transparent text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          }`}
        >
          <Bug className="w-4 h-4" />
          <span>Defect Registry ({defects.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('matrix')}
          className={`flex items-center space-x-2 px-3.5 py-2 text-xs font-medium border-b-2 transition-colors cursor-pointer ${
            activeTab === 'matrix'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 dark:border-blue-400 font-semibold'
              : 'border-transparent text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Phase Containment & 6x6 Matrix</span>
        </button>

        <button
          onClick={() => setActiveTab('cost_of_delay')}
          className={`flex items-center space-x-2 px-3.5 py-2 text-xs font-medium border-b-2 transition-colors cursor-pointer ${
            activeTab === 'cost_of_delay'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 dark:border-blue-400 font-semibold'
              : 'border-transparent text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          }`}
        >
          <TrendingUp className="w-4 h-4" />
          <span>Cost of Delay (Barry Boehm Curve)</span>
        </button>

        <button
          onClick={() => setActiveTab('nc_records')}
          className={`flex items-center space-x-2 px-3.5 py-2 text-xs font-medium border-b-2 transition-colors cursor-pointer ${
            activeTab === 'nc_records'
              ? 'border-blue-600 text-blue-600 dark:text-blue-400 dark:border-blue-400 font-semibold'
              : 'border-transparent text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          }`}
        >
          <FileWarning className="w-4 h-4" />
          <span>Non-Conformance Records ({nonConformances.length})</span>
        </button>
      </div>

      {/* View: Defects Register */}
      {activeTab === 'defects' && (
        <>
          {/* Filter Bar */}
      <div className="flex flex-wrap items-center gap-3 bg-white dark:bg-slate-900 p-3 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm text-xs">
        <div className="flex items-center space-x-2 text-slate-500 dark:text-slate-400 pl-1">
          <Filter className="w-3.5 h-3.5" />
          <span className="font-medium">Filter:</span>
        </div>
        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1 text-slate-800 dark:text-slate-200 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
        >
          <option value="">All Severities</option>
          <option value="critical">Critical (Release Blockers)</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
          <option value="low">Low</option>
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1 text-slate-800 dark:text-slate-200 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
        >
          <option value="">All Statuses</option>
          <option value="open">Open</option>
          <option value="assigned">Assigned</option>
          <option value="in_progress">In Progress</option>
          <option value="fixed">Fixed</option>
          <option value="retest">Retest</option>
          <option value="closed">Closed</option>
        </select>
        <select
          value={subTypeFilter}
          onChange={(e) => setSubTypeFilter(e.target.value)}
          className="bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1 text-slate-800 dark:text-slate-200 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
        >
          <option value="">All Sub-Types</option>
          <option value="TXN-DUP">TXN-DUP: Duplicate Payment</option>
          <option value="TXN-FAIL">TXN-FAIL: Gateway Timeout / Missing Order</option>
          <option value="TXN-AMT">TXN-AMT: Amount / Tax / Promo Mismatch</option>
          <option value="TXN-STATE">TXN-STATE: State Machine Desync</option>
          <option value="TXN-INV">TXN-INV: Inventory Oversell / Allocation</option>
          <option value="DAT-PROD">DAT-PROD: Product Info Inconsistency</option>
          <option value="DLV">DLV: Delivery Tracking Desync</option>
          <option value="REQ">REQ: Requirements Ambiguity / Omission</option>
          <option value="SEC">SEC: Security & Tokenization Gap</option>
          <option value="UX">UX: Checkout & Order Flow Friction</option>
        </select>
        {(severityFilter || statusFilter || subTypeFilter) && (
          <button
            onClick={() => {
              setSeverityFilter('');
              setStatusFilter('');
              setSubTypeFilter('');
            }}
            className="text-blue-600 dark:text-blue-400 hover:underline text-xs ml-auto font-medium cursor-pointer"
          >
            Clear filters
          </button>
        )}
      </div>

      {/* Defects Table */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 uppercase tracking-wider text-[11px] font-semibold border-b border-slate-200 dark:border-slate-800">
              <tr>
                <th className="px-4 py-3">Defect ID</th>
                <th className="px-4 py-3">Title & Summary</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Classification</th>
                <th className="px-4 py-3">Phase (Inj &rarr; Det)</th>
                <th className="px-4 py-3">Module</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading ? (
                <tr>
                  <td colSpan={8} className="px-5 py-8 text-center text-slate-400">
                    Loading defects register...
                  </td>
                </tr>
              ) : defects.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-5 py-8 text-center text-slate-400">
                    No defects found matching current filters.
                  </td>
                </tr>
              ) : (
                defects.map((def) => {
                  const isCriticalBlocker = def.severity === 'critical' && def.status !== 'closed';
                  return (
                    <tr
                      key={def.id}
                      className={`transition-colors ${
                        isCriticalBlocker ? 'bg-red-50/50 dark:bg-red-950/20 hover:bg-red-50 dark:hover:bg-red-950/30' : 'hover:bg-slate-50/80 dark:hover:bg-slate-800/40'
                      }`}
                    >
                      <td className="px-4 py-3 font-mono font-semibold text-blue-600 dark:text-blue-400 whitespace-nowrap">
                        {def.defect_code}
                      </td>
                    <td className="px-4 py-3 max-w-sm">
                      <div className="font-medium text-slate-900 dark:text-slate-100 flex items-center space-x-1.5">
                        {isCriticalBlocker && (
                          <span className="w-2 h-2 rounded-full bg-red-600"></span>
                        )}
                        <span>{def.title}</span>
                      </div>
                      <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-1">{def.description}</div>
                    </td>
                    <td className="px-4 py-3">
                      <Badge type="severity" value={def.severity} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-col space-y-1 items-start">
                        <span className="text-[10px] px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 border border-slate-200 dark:border-slate-700 uppercase font-mono font-medium">
                          {def.category.replace(/_/g, ' ')}
                        </span>
                        {def.sub_type && (
                          <span className="text-[10px] px-1.5 py-0.5 rounded font-mono font-bold bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                            {def.sub_type}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-400 text-xs font-mono">
                      <span>{def.phase_injected || 'Code'}</span>
                      <span className="text-slate-400 mx-1">&rarr;</span>
                      <span className="font-medium text-slate-900 dark:text-slate-200">{def.phase_detected || 'Test'}</span>
                    </td>
                    <td className="px-4 py-3 text-slate-600 dark:text-slate-400 text-xs">{def.affected_module}</td>
                    <td className="px-4 py-3">
                      <Badge value={def.status} />
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <div className="flex items-center justify-end space-x-1.5">
                        <button
                          onClick={() => setSelectedDefect(def)}
                          className="px-2.5 py-1 rounded-md bg-white dark:bg-slate-800 hover:bg-slate-50 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-300 border border-slate-300 dark:border-slate-700 flex items-center space-x-1 text-xs cursor-pointer"
                        >
                          <Eye className="w-3 h-3 text-blue-600 dark:text-blue-400" />
                          <span>View</span>
                        </button>
                        <button
                          onClick={() => openStatusTransition(def)}
                          className={`px-2.5 py-1 rounded-md font-medium text-xs flex items-center space-x-1 transition-colors cursor-pointer ${
                            isCriticalBlocker
                              ? 'bg-red-600 hover:bg-red-700 text-white shadow-sm'
                              : 'bg-blue-50 dark:bg-blue-950/50 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800 hover:bg-blue-100 dark:hover:bg-blue-900/50'
                          }`}
                        >
                          <ArrowRight className="w-3 h-3" />
                          <span>Transition</span>
                        </button>
                      </div>
                    </td>
                  </tr>
                );
              }))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )}

      {/* View: Phase Containment & 6x6 Matrix (Signature Add-on 7.1) */}
      {activeTab === 'matrix' && (
        <div className="space-y-6">
          {analyticsLoading ? (
            <div className="p-8 text-center text-slate-400">Loading phase containment telemetry...</div>
          ) : (
            <>
              {/* Containment KPI Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                  <div className="text-xs text-slate-500 dark:text-slate-400">Overall Containment %</div>
                  <div className="text-2xl font-bold text-slate-900 dark:text-slate-100 mt-1 font-mono">
                    {containmentData?.overall_containment_pct ?? 0}%
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">Defects caught in same phase injected</div>
                </div>

                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                  <div className="text-xs text-slate-500 dark:text-slate-400">Total Defects Tracked</div>
                  <div className="text-2xl font-bold text-blue-600 dark:text-blue-400 mt-1 font-mono">
                    {containmentData?.total_defects ?? 0}
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">Across all SDLC phases</div>
                </div>

                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                  <div className="text-xs text-slate-500 dark:text-slate-400">Escaped to Test / UAT</div>
                  <div className="text-2xl font-bold text-amber-600 dark:text-amber-400 mt-1 font-mono">
                    {(containmentData?.escape_distance_distribution?.['1'] || 0) +
                      (containmentData?.escape_distance_distribution?.['2'] || 0)}
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">Distance 1 to 2 phases late</div>
                </div>

                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                  <div className="text-xs text-slate-500 dark:text-slate-400">Production Leakages</div>
                  <div className="text-2xl font-bold text-red-600 dark:text-red-400 mt-1 font-mono">
                    {containmentData?.escape_distance_distribution?.['3'] || 0}
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">Escape distance &ge; 3 phases</div>
                </div>
              </div>

              {/* 6x6 Injected vs Detected Defect Matrix */}
              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-5 shadow-sm">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
                      <Grid className="w-4 h-4 text-blue-600" />
                      <span>6&times;6 Injected vs. Detected Defect Matrix</span>
                    </h3>
                    <p className="text-xs text-slate-500 mt-0.5">
                      Green diagonal = contained in injection phase. Orange/Red off-diagonal = phase escape.
                    </p>
                  </div>
                  <div className="flex items-center space-x-3 text-xs">
                    <span className="flex items-center space-x-1">
                      <span className="w-3 h-3 rounded bg-emerald-100 dark:bg-emerald-950/60 border border-emerald-300" />
                      <span className="text-slate-600 dark:text-slate-400">Contained</span>
                    </span>
                    <span className="flex items-center space-x-1">
                      <span className="w-3 h-3 rounded bg-amber-100 dark:bg-amber-950/60 border border-amber-300" />
                      <span className="text-slate-600 dark:text-slate-400">Escaped</span>
                    </span>
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-center text-xs border-collapse">
                    <thead>
                      <tr className="bg-slate-50 dark:bg-slate-950 text-slate-600 dark:text-slate-400 text-[11px] font-semibold border-b border-slate-200 dark:border-slate-800">
                        <th className="px-3 py-2 text-left font-bold border-r border-slate-200 dark:border-slate-800">
                          Injected &darr; \ Detected &rarr;
                        </th>
                        {(containmentData?.phases || ['Requirements', 'Design', 'Code', 'Test', 'UAT', 'Production']).map((p) => (
                          <th key={p} className="px-3 py-2 border-r border-slate-200 dark:border-slate-800 font-mono">
                            {p}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
                      {(containmentData?.phases || ['Requirements', 'Design', 'Code', 'Test', 'UAT', 'Production']).map((inj) => (
                        <tr key={inj}>
                          <td className="px-3 py-2 text-left font-bold bg-slate-50/50 dark:bg-slate-950/50 text-slate-700 dark:text-slate-300 border-r border-slate-200 dark:border-slate-800">
                            {inj}
                          </td>
                          {(containmentData?.phases || ['Requirements', 'Design', 'Code', 'Test', 'UAT', 'Production']).map((det) => {
                            const val = matrixData?.matrix?.[inj]?.[det] ?? 0;
                            const isDiagonal = inj === det;
                            const isEscaped = !isDiagonal && val > 0;
                            return (
                              <td
                                key={det}
                                className={`px-3 py-2 border-r border-slate-200 dark:border-slate-800 ${
                                  isDiagonal
                                    ? 'bg-emerald-50 dark:bg-emerald-950/40 text-emerald-800 dark:text-emerald-300 font-bold'
                                    : isEscaped
                                    ? 'bg-amber-50 dark:bg-amber-950/40 text-amber-800 dark:text-amber-300 font-bold'
                                    : 'text-slate-400'
                                }`}
                              >
                                {val}
                              </td>
                            );
                          })}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              {/* Escape Distance Distribution */}
              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-5 shadow-sm">
                <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 mb-2">
                  Escape Distance Distribution (SDLC Detection Latency)
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-4 gap-3">
                  {Object.entries(containmentData?.escape_distance_distribution || {}).map(([dist, count]) => (
                    <div key={dist} className="p-3 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950/40">
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-medium text-slate-700 dark:text-slate-300">
                          {dist === '0'
                            ? 'Distance 0 (Contained)'
                            : dist === '1'
                            ? 'Distance 1 (+1 Phase)'
                            : dist === '2'
                            ? 'Distance 2 (+2 Phases)'
                            : `Distance ${dist} (Severe Escape)`}
                        </span>
                        <span className="font-mono font-bold text-sm text-slate-900 dark:text-slate-100">{count}</span>
                      </div>
                      <div className="w-full bg-slate-200 dark:bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
                        <div
                          className={`h-full ${
                            dist === '0'
                              ? 'bg-emerald-500'
                              : dist === '1'
                              ? 'bg-blue-500'
                              : dist === '2'
                              ? 'bg-amber-500'
                              : 'bg-red-500'
                          }`}
                          style={{
                            width: `${
                              containmentData?.total_defects
                                ? (Number(count) / containmentData.total_defects) * 100
                                : 0
                            }%`,
                          }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {/* View: Cost of Delay (Signature Add-on 7.2) */}
      {activeTab === 'cost_of_delay' && (
        <div className="space-y-6">
          {analyticsLoading ? (
            <div className="p-8 text-center text-slate-400">Loading Cost of Delay model...</div>
          ) : (
            <>
              {/* Illustrative Notice Banner */}
              <div className="p-3 bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900 rounded-lg flex items-start space-x-3 text-xs text-blue-900 dark:text-blue-200">
                <HelpCircle className="w-5 h-5 text-blue-600 dark:text-blue-400 shrink-0 mt-0.5" />
                <div>
                  <span className="font-semibold block">Illustrative Assumptions Notice</span>
                  <span>
                    {costOfDelayData?.illustrative_assumptions_label ||
                      'Illustrative relative multipliers based on standard cost-of-change curve'}{' '}
                    (Barry Boehm model: relative effort units; not measured financial currency).
                  </span>
                </div>
              </div>

              {/* Cost of Delay Metric Cards */}
              <div className="grid grid-cols-1 sm:grid-cols-4 gap-4">
                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                  <div className="text-xs text-slate-500 dark:text-slate-400">Actual Relative Effort</div>
                  <div className="text-2xl font-bold text-red-600 dark:text-red-400 mt-1 font-mono">
                    {costOfDelayData?.total_relative_effort_units ?? 0} units
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">Sum of detection phase multipliers</div>
                </div>

                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                  <div className="text-xs text-slate-500 dark:text-slate-400">Optimal Effort (Contained)</div>
                  <div className="text-2xl font-bold text-emerald-600 dark:text-emerald-400 mt-1 font-mono">
                    {costOfDelayData?.optimal_relative_effort_units ?? 0} units
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">If resolved in injection phase</div>
                </div>

                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                  <div className="text-xs text-slate-500 dark:text-slate-400">Avoidable Delay Penalty</div>
                  <div className="text-2xl font-bold text-amber-600 dark:text-amber-400 mt-1 font-mono">
                    +{costOfDelayData?.extra_effort_from_escapes ?? 0} units
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">Extra effort caused by late detection</div>
                </div>

                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                  <div className="text-xs text-slate-500 dark:text-slate-400">Delay Multiplier Ratio</div>
                  <div className="text-2xl font-bold text-purple-600 dark:text-purple-400 mt-1 font-mono">
                    {costOfDelayData?.delay_multiplier_ratio ?? 1.0}&times;
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1">Actual / Optimal effort ratio</div>
                </div>
              </div>

              {/* Multiplier Reference */}
              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg p-4 shadow-sm">
                <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 mb-2">
                  Standard Cost-of-Change Curve (Barry Boehm Relative Multipliers)
                </h3>
                <div className="grid grid-cols-2 sm:grid-cols-6 gap-2 text-center text-xs font-mono">
                  {Object.entries(costOfDelayData?.multipliers || {}).map(([phase, mult]) => (
                    <div key={phase} className="p-2.5 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                      <div className="text-slate-500 text-[11px]">{phase}</div>
                      <div className="text-base font-bold text-slate-900 dark:text-slate-100 mt-0.5">{mult}&times;</div>
                    </div>
                  ))}
                </div>
              </div>

              {/* Per-Defect Delay Breakdown */}
              <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
                <div className="p-3 border-b border-slate-200 dark:border-slate-800 font-semibold text-xs text-slate-900 dark:text-slate-100 bg-slate-50 dark:bg-slate-950">
                  Defect-by-Defect Delay Impact Log
                </div>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 uppercase tracking-wider text-[11px] font-semibold border-b border-slate-200 dark:border-slate-800">
                      <tr>
                        <th className="px-4 py-2.5">Defect</th>
                        <th className="px-4 py-2.5">Title</th>
                        <th className="px-4 py-2.5">Injected &rarr; Detected</th>
                        <th className="px-3 py-2.5 text-center">Injection Mult</th>
                        <th className="px-3 py-2.5 text-center">Detection Mult</th>
                        <th className="px-4 py-2.5 text-right">Avoidable Delay</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono">
                      {(costOfDelayData?.breakdown || []).map((row) => (
                        <tr key={row.defect_code} className="hover:bg-slate-50/50">
                          <td className="px-4 py-2 font-bold text-blue-600 dark:text-blue-400">{row.defect_code}</td>
                          <td className="px-4 py-2 font-sans text-slate-900 dark:text-slate-100 max-w-xs truncate">{row.title}</td>
                          <td className="px-4 py-2 text-slate-600 dark:text-slate-400">
                            {row.phase_injected} &rarr; <span className="font-bold text-slate-900 dark:text-slate-100">{row.phase_detected}</span>
                          </td>
                          <td className="px-3 py-2 text-center text-slate-500">{row.injection_multiplier}&times;</td>
                          <td className="px-3 py-2 text-center font-bold text-red-600">{row.detection_multiplier}&times;</td>
                          <td className="px-4 py-2 text-right text-amber-600 font-bold">
                            {row.avoidable_delay_effort > 0 ? `+${row.avoidable_delay_effort} units` : '0 (contained)'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      {/* View: Non-Conformance Records */}
      {activeTab === 'nc_records' && (
        <div className="space-y-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
            <div className="p-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50 dark:bg-slate-950">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 flex items-center space-x-1.5">
                  <FileWarning className="w-4 h-4 text-amber-600" />
                  <span>Quality Non-Conformance (NC) Register</span>
                </h3>
                <p className="text-xs text-slate-500">
                  Process deviations, unreviewed commits, and specification bypasses under strict QA verification.
                </p>
              </div>
              <span className="text-xs font-mono font-semibold px-2 py-0.5 rounded bg-amber-100 dark:bg-amber-950/60 text-amber-800 dark:text-amber-300">
                {nonConformances.length} Records
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 uppercase tracking-wider text-[11px] font-semibold border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="px-4 py-3">NC ID</th>
                    <th className="px-4 py-3">Title & Root Cause</th>
                    <th className="px-4 py-3">Deviation Type</th>
                    <th className="px-4 py-3">Severity</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {nonConformances.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-5 py-8 text-center text-slate-400">
                        No non-conformance records logged.
                      </td>
                    </tr>
                  ) : (
                    nonConformances.map((nc) => (
                      <tr key={nc.id} className="hover:bg-slate-50/50">
                        <td className="px-4 py-3 font-mono font-bold text-amber-600 whitespace-nowrap">{nc.nc_code}</td>
                        <td className="px-4 py-3 max-w-sm">
                          <div className="font-semibold text-slate-900 dark:text-slate-100">{nc.title}</div>
                          {nc.root_cause && (
                            <div className="text-[11px] text-slate-500 truncate mt-0.5">
                              <span className="text-amber-600 font-medium">Root Cause: </span>
                              {nc.root_cause}
                            </div>
                          )}
                        </td>
                        <td className="px-4 py-3 capitalize text-slate-600 dark:text-slate-400">
                          {nc.deviation_type.replace('_', ' ')}
                        </td>
                        <td className="px-4 py-3">
                          <Badge type="severity" value={nc.severity.toLowerCase()} />
                        </td>
                        <td className="px-4 py-3">
                          <Badge value={nc.status} />
                        </td>
                        <td className="px-4 py-3 text-right whitespace-nowrap">
                          <button
                            onClick={() => openNCStatusModal(nc)}
                            className="px-2.5 py-1 rounded bg-amber-50 text-amber-800 dark:bg-amber-950/40 dark:text-amber-300 border border-amber-300 dark:border-amber-800 hover:bg-amber-100 text-xs font-medium cursor-pointer"
                          >
                            Update Status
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
      )}

      {/* Defect Detail Modal */}
      {selectedDefect && !showStatusModal && (
        <Modal
          isOpen={!!selectedDefect}
          onClose={() => setSelectedDefect(null)}
          title={`Defect Audit: ${selectedDefect.defect_code}`}
          maxWidth="4xl"
        >
          <div className="space-y-6 text-xs">
            <div className="flex items-start justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge type="severity" value={selectedDefect.severity} size="md" />
                  <span className="text-slate-400">•</span>
                  <span className="font-mono text-slate-500 dark:text-slate-400 text-xs">{selectedDefect.affected_module}</span>
                  <span className="text-slate-400">•</span>
                  <span className="text-xs px-2 py-0.5 rounded font-mono font-bold bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800">
                    {selectedDefect.sub_type || selectedDefect.category}
                  </span>
                  <span className="text-slate-400">•</span>
                  <span className="text-xs font-mono text-slate-600 dark:text-slate-400">
                    Phase: {selectedDefect.phase_injected || 'Code'} &rarr; {selectedDefect.phase_detected || 'Test'}
                  </span>
                </div>
                <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100 mt-1">{selectedDefect.title}</h3>
              </div>
              <Badge value={selectedDefect.status} size="md" />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div className="p-3.5 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                <h4 className="font-semibold text-slate-800 dark:text-slate-200 mb-1.5 text-xs">Steps to Reproduce</h4>
                <p className="text-slate-700 dark:text-slate-300 whitespace-pre-wrap leading-relaxed font-mono text-[11px]">
                  {selectedDefect.steps_to_reproduce}
                </p>
              </div>

              <div className="space-y-3">
                <div className="p-3 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                  <h4 className="font-semibold text-blue-700 dark:text-blue-400 mb-1 text-xs">Expected Outcome</h4>
                  <p className="text-slate-700 dark:text-slate-300 text-xs">{selectedDefect.expected_result}</p>
                </div>
                <div className="p-3 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
                  <h4 className="font-semibold text-red-700 dark:text-red-400 mb-1 text-xs">Actual Observed Defect</h4>
                  <p className="text-slate-700 dark:text-slate-300 font-mono text-[11px]">{selectedDefect.actual_result}</p>
                </div>
              </div>
            </div>

            {/* Root Cause & Corrective Action */}
            <div className="p-3.5 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2 text-xs">
              <h4 className="font-semibold text-slate-900 dark:text-slate-100">Engineering Root Cause & Resolution</h4>
              <div className="text-slate-700 dark:text-slate-300">
                <span className="font-medium text-blue-700 dark:text-blue-400">Root Cause: </span>
                {selectedDefect.root_cause || 'Under investigation.'}
              </div>
              <div className="text-slate-700 dark:text-slate-300">
                <span className="font-medium text-green-700 dark:text-green-400">Corrective Action: </span>
                {selectedDefect.corrective_action || 'Pending implementation.'}
              </div>
              <div className="text-slate-700 dark:text-slate-300">
                <span className="font-medium text-slate-600 dark:text-slate-400">Preventive Action: </span>
                {selectedDefect.preventive_action || 'Pending review.'}
              </div>
            </div>

            {/* Defect Lifecycle History Log */}
            <div>
              <h4 className="font-semibold text-slate-900 dark:text-slate-100 mb-2 flex items-center space-x-1.5 text-xs">
                <History className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
                <span>Lifecycle History Trail</span>
              </h4>
              <div className="space-y-1.5">
                {selectedDefect.history && selectedDefect.history.length > 0 ? (
                  selectedDefect.history.map((hist) => (
                    <div
                      key={hist.id}
                      className="p-2.5 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs"
                    >
                      <div>
                        <span className="font-medium text-slate-800 dark:text-slate-200">
                          {hist.old_status.toUpperCase()} &rarr; {hist.new_status.toUpperCase()}
                        </span>
                        <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">{hist.comments}</p>
                      </div>
                      <div className="text-right text-[11px] text-slate-500 font-mono">
                        <div>{hist.changed_by}</div>
                        <div>{new Date(hist.timestamp).toLocaleTimeString()}</div>
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="text-slate-500 text-xs">No lifecycle transitions recorded yet.</p>
                )}
              </div>
            </div>

            <div className="flex justify-end space-x-2 pt-3 border-t border-slate-200 dark:border-slate-800">
              <button
                onClick={() => setSelectedDefect(null)}
                className="px-3.5 py-1.5 border border-slate-300 dark:border-slate-750 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-md text-xs font-medium transition-colors cursor-pointer"
              >
                Close View
              </button>
              <button
                onClick={() => openStatusTransition(selectedDefect)}
                className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-md text-xs font-medium shadow-sm transition-colors cursor-pointer"
              >
                Change Defect Lifecycle Status
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Lifecycle Transition Modal */}
      {selectedDefect && showStatusModal && (
        <Modal
          isOpen={showStatusModal}
          onClose={() => setShowStatusModal(false)}
          title={`Update Lifecycle: ${selectedDefect.defect_code}`}
        >
          <form onSubmit={handleStatusSubmit} className="space-y-3.5 text-xs">
            <div className="p-3 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800">
              <div className="font-semibold text-slate-900 dark:text-slate-100">{selectedDefect.title}</div>
              <div className="text-slate-500 dark:text-slate-400 mt-0.5">
                Current Status: <span className="font-semibold text-blue-600 dark:text-blue-400 uppercase">{selectedDefect.status}</span>
              </div>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Target Lifecycle State</label>
              <select
                value={targetStatus}
                onChange={(e) => setTargetStatus(e.target.value)}
                className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 font-medium text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="open">Open</option>
                <option value="assigned">Assigned</option>
                <option value="in_progress">In Progress</option>
                <option value="fixed">Fixed</option>
                <option value="retest">Retest (Verification)</option>
                <option value="closed">Closed</option>
              </select>
            </div>

            {targetStatus === 'retest' && (
              <div className="p-3 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2">
                <label className="block text-slate-800 dark:text-slate-200 font-semibold">
                  Retest Evaluation (Verification Result)
                </label>
                <p className="text-[11px] text-slate-500 dark:text-slate-400">
                  Note: If retesting fails, the system automatically reopens the defect and records history!
                </p>
                <div className="grid grid-cols-2 gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => setRetestOutcome('passed')}
                    className={`py-2 rounded-md border text-xs font-semibold flex items-center justify-center space-x-1.5 transition-colors cursor-pointer ${
                      retestOutcome === 'passed'
                        ? 'bg-green-50 text-green-800 border-green-300 dark:bg-green-950/60 dark:text-green-300 dark:border-green-800'
                        : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400'
                    }`}
                  >
                    <CheckCircle2 className="w-4 h-4 text-green-600" />
                    <span>RETEST PASSED</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => setRetestOutcome('failed')}
                    className={`py-2 rounded-md border text-xs font-semibold flex items-center justify-center space-x-1.5 transition-colors cursor-pointer ${
                      retestOutcome === 'failed'
                        ? 'bg-red-50 text-red-800 border-red-300 dark:bg-red-950/60 dark:text-red-300 dark:border-red-800'
                        : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400'
                    }`}
                  >
                    <XCircle className="w-4 h-4 text-red-600" />
                    <span>RETEST FAILED (REOPEN)</span>
                  </button>
                </div>
              </div>
            )}

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Root Cause Analysis</label>
              <textarea
                rows={2}
                value={rootCause}
                onChange={(e) => setRootCause(e.target.value)}
                className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                placeholder="Identify underlying architectural or concurrency root cause..."
              />
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Corrective Action Implemented</label>
              <input
                type="text"
                value={correctiveAction}
                onChange={(e) => setCorrectiveAction(e.target.value)}
                className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                placeholder="e.g. Distributed Redis lock applied with unique DB constraint..."
              />
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Resolution & Transition Notes</label>
              <textarea
                rows={2}
                required
                value={transitionComments}
                onChange={(e) => setTransitionComments(e.target.value)}
                className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                placeholder="State commit hash, PR link, or retest evidence..."
              />
            </div>

            <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
              <button
                type="button"
                onClick={() => setShowStatusModal(false)}
                className="px-3.5 py-1.5 border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-md text-xs font-medium transition-colors cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-md text-xs font-medium shadow-sm transition-colors cursor-pointer"
              >
                Apply Lifecycle State
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* Create Defect Modal */}
      <Modal isOpen={showCreateModal} onClose={() => setShowCreateModal(false)} title="Log Defect / Non-Conformance">
        <form onSubmit={handleCreateDefect} className="space-y-3.5 text-xs">
          <div>
            <div className="flex items-center justify-between mb-1">
              <label className="block text-slate-700 dark:text-slate-300 font-medium">Defect Title</label>
              <span className="text-[10px] text-slate-400">Keyword-aware classifier active</span>
            </div>
            <input
              type="text"
              required
              value={newDefect.title}
              onChange={(e) => {
                const val = e.target.value;
                setNewDefect({ ...newDefect, title: val });
                handleTitleOrDescChange(val, newDefect.description);
              }}
              className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              placeholder="e.g. Double payment deduction on network retry"
            />
          </div>

          {/* Classification Suggestions Banner */}
          {suggestedSubtypes.length > 0 && (
            <div className="p-2 rounded bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900">
              <div className="text-[11px] font-semibold text-blue-900 dark:text-blue-200 mb-1 flex items-center space-x-1">
                <span>Suggested Classification:</span>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {suggestedSubtypes.map((s) => (
                  <button
                    key={s.sub_type}
                    type="button"
                    onClick={() => {
                      setNewDefect((prev) => ({
                        ...prev,
                        category: s.category,
                        sub_type: s.sub_type,
                      }));
                    }}
                    className="px-2 py-0.5 rounded bg-white dark:bg-slate-900 text-blue-700 dark:text-blue-300 border border-blue-300 dark:border-blue-700 hover:bg-blue-100 dark:hover:bg-blue-900/60 text-xs font-mono font-medium cursor-pointer"
                  >
                    + {s.sub_type} ({s.name})
                  </button>
                ))}
              </div>
            </div>
          )}

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Category Group</label>
              <select
                value={newDefect.category}
                onChange={(e) => {
                  const cat = e.target.value;
                  let defSub = '';
                  if (cat === 'transaction') defSub = 'TXN-DUP';
                  else if (cat === 'data_integrity') defSub = 'DAT-PROD';
                  else if (cat === 'functional') defSub = 'DLV';
                  setNewDefect({ ...newDefect, category: cat, sub_type: defSub });
                }}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="transaction">transaction (Payment & Core Flow)</option>
                <option value="functional">functional (App Logic & Features)</option>
                <option value="security">security (Vulnerabilities & Auth)</option>
                <option value="performance">performance (Latency & Load)</option>
                <option value="data_integrity">data_integrity (Catalog & DB)</option>
                <option value="usability">usability (UI/UX Defects)</option>
                <option value="requirements">requirements (Ambiguities / Specs)</option>
                <option value="design">design (Architecture Flaws)</option>
                <option value="testing">testing (Test Suite Defect)</option>
                <option value="documentation">documentation (Process & Docs)</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Sub-Type Code {newDefect.category === 'transaction' && <span className="text-red-500">*</span>}
              </label>
              <select
                value={newDefect.sub_type}
                required={newDefect.category === 'transaction'}
                onChange={(e) => setNewDefect({ ...newDefect, sub_type: e.target.value })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs font-mono font-medium focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="">-- None / General --</option>
                <optgroup label="Transaction Sub-Types (Required for transaction)">
                  <option value="TXN-DUP">TXN-DUP: Duplicate Payment</option>
                  <option value="TXN-FAIL">TXN-FAIL: Gateway Timeout / Missing Order</option>
                  <option value="TXN-AMT">TXN-AMT: Amount / Tax / Promo Mismatch</option>
                  <option value="TXN-STATE">TXN-STATE: State Machine Desync</option>
                  <option value="TXN-INV">TXN-INV: Inventory Oversell / Allocation</option>
                </optgroup>
                <optgroup label="Extended Sub-Types">
                  <option value="DAT-PROD">DAT-PROD: Product Info Inconsistency</option>
                  <option value="DLV">DLV: Delivery Tracking Desync</option>
                  <option value="REQ">REQ: Requirements Ambiguity / Omission</option>
                  <option value="SEC">SEC: Security & Tokenization Gap</option>
                  <option value="UX">UX: Checkout & Order Flow Friction</option>
                </optgroup>
              </select>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Severity</label>
              <select
                value={newDefect.severity}
                onChange={(e) => setNewDefect({ ...newDefect, severity: e.target.value as any })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs font-medium focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="critical">Critical (Release Blocker)</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Affected Module</label>
              <input
                type="text"
                required
                value={newDefect.affected_module}
                onChange={(e) => setNewDefect({ ...newDefect, affected_module: e.target.value })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                placeholder="e.g. Webhook Handler"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Phase Injected</label>
              <select
                value={newDefect.phase_injected}
                onChange={(e) => setNewDefect({ ...newDefect, phase_injected: e.target.value })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="Requirements">Requirements</option>
                <option value="Design">Design</option>
                <option value="Code">Code</option>
                <option value="Test">Test</option>
                <option value="UAT">UAT</option>
                <option value="Production">Production</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Phase Detected</label>
              <select
                value={newDefect.phase_detected}
                onChange={(e) => setNewDefect({ ...newDefect, phase_detected: e.target.value })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="Requirements">Requirements</option>
                <option value="Design">Design</option>
                <option value="Code">Code</option>
                <option value="Test">Test</option>
                <option value="UAT">UAT</option>
                <option value="Production">Production</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Detailed Description</label>
            <textarea
              rows={2}
              required
              value={newDefect.description}
              onChange={(e) => {
                const val = e.target.value;
                setNewDefect({ ...newDefect, description: val });
                handleTitleOrDescChange(newDefect.title, val);
              }}
              className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              placeholder="State precise failure behavior..."
            />
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Steps to Reproduce</label>
            <textarea
              rows={2}
              required
              value={newDefect.steps_to_reproduce}
              onChange={(e) => setNewDefect({ ...newDefect, steps_to_reproduce: e.target.value })}
              className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs font-mono focus:ring-1 focus:ring-blue-500 focus:outline-none"
              placeholder="1. Trigger action A...&#10;2. Observe outcome B..."
            />
          </div>

          <div className="grid grid-cols-2 gap-2.5">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Expected Result</label>
              <input
                type="text"
                required
                value={newDefect.expected_result}
                onChange={(e) => setNewDefect({ ...newDefect, expected_result: e.target.value })}
                className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                placeholder="Expected behavior"
              />
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Actual Observed Result</label>
              <input
                type="text"
                required
                value={newDefect.actual_result}
                onChange={(e) => setNewDefect({ ...newDefect, actual_result: e.target.value })}
                className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                placeholder="Observed error"
              />
            </div>
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setShowCreateModal(false)}
              className="px-3.5 py-1.5 border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-md text-xs font-medium transition-colors cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-md text-xs font-medium shadow-sm transition-colors cursor-pointer"
            >
              Record Defect
            </button>
          </div>
        </form>
      </Modal>

      {/* E-Commerce Severity Criteria Guide Modal */}
      <Modal
        isOpen={showSeverityGuideModal}
        onClose={() => setShowSeverityGuideModal(false)}
        title="E-Commerce Quality Severity Criteria Matrix"
        maxWidth="2xl"
      >
        <div className="space-y-4 text-xs">
          <p className="text-slate-600 dark:text-slate-400">
            Severity classifications directly govern release gate decisions. Any open Critical defect unconditionally halts production deployment.
          </p>

          <div className="space-y-3">
            <div className="p-3.5 rounded-lg border border-red-200 dark:border-red-900 bg-red-50/50 dark:bg-red-950/20">
              <div className="flex items-center space-x-2">
                <span className="px-2 py-0.5 rounded font-mono font-bold text-xs bg-red-600 text-white">CRITICAL (10 pts)</span>
                <span className="font-semibold text-red-900 dark:text-red-200">Release Gate Blocker</span>
              </div>
              <p className="text-slate-700 dark:text-slate-300 mt-1.5 leading-relaxed">
                Direct monetary loss, duplicate payment deduction (TXN-DUP), stock corruption/overselling (TXN-INV), PCI/token leak (SEC), or complete checkout crash with zero workaround. Release status forced to <strong>BLOCKED / No-Go</strong>.
              </p>
            </div>

            <div className="p-3.5 rounded-lg border border-amber-200 dark:border-amber-900 bg-amber-50/50 dark:bg-amber-950/20">
              <div className="flex items-center space-x-2">
                <span className="px-2 py-0.5 rounded font-mono font-bold text-xs bg-amber-600 text-white">MAJOR (5 pts)</span>
                <span className="font-semibold text-amber-900 dark:text-amber-200">Core Journey Impaired</span>
              </div>
              <p className="text-slate-700 dark:text-slate-300 mt-1.5 leading-relaxed">
                Primary user journey impaired (e.g. gateway timeout recovery missing, coupon calculations misrounding by pennies, delivery tracking link broken). Workaround exists but impacts customer conversion.
              </p>
            </div>

            <div className="p-3.5 rounded-lg border border-blue-200 dark:border-blue-900 bg-blue-50/50 dark:bg-blue-950/20">
              <div className="flex items-center space-x-2">
                <span className="px-2 py-0.5 rounded font-mono font-bold text-xs bg-blue-600 text-white">MEDIUM (2 pts)</span>
                <span className="font-semibold text-blue-900 dark:text-blue-200">Secondary Flow Flaw</span>
              </div>
              <p className="text-slate-700 dark:text-slate-300 mt-1.5 leading-relaxed">
                Secondary feature failure, catalog image caching delay, product description text truncated, non-blocking UI layout misalignment.
              </p>
            </div>

            <div className="p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900">
              <div className="flex items-center space-x-2">
                <span className="px-2 py-0.5 rounded font-mono font-bold text-xs bg-slate-600 text-white">LOW / MINOR (1 pt)</span>
                <span className="font-semibold text-slate-900 dark:text-slate-200">Cosmetic / Informational</span>
              </div>
              <p className="text-slate-700 dark:text-slate-300 mt-1.5 leading-relaxed">
                Spelling, minor CSS padding discrepancy on mobile, non-critical telemetry latency.
              </p>
            </div>
          </div>

          <div className="pt-3 border-t border-slate-200 dark:border-slate-800 text-right">
            <button
              onClick={() => setShowSeverityGuideModal(false)}
              className="px-4 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
            >
              Understood
            </button>
          </div>
        </div>
      </Modal>

      {/* Log Non-Conformance Modal */}
      <Modal
        isOpen={showNCModal}
        onClose={() => setShowNCModal(false)}
        title="Log Process Non-Conformance (NC)"
        maxWidth="lg"
      >
        <form onSubmit={handleCreateNC} className="space-y-3.5 text-xs">
          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">NC Title</label>
            <input
              type="text"
              required
              value={newNC.title}
              onChange={(e) => setNewNC({ ...newNC, title: e.target.value })}
              className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              placeholder="e.g. Code merged without mandatory 2-peer review signoff"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Deviation Type</label>
              <select
                value={newNC.deviation_type}
                onChange={(e) => setNewNC({ ...newNC, deviation_type: e.target.value })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="process_deviation">Process Deviation</option>
                <option value="specification_bypass">Specification Bypass</option>
                <option value="unreviewed_commit">Unreviewed Commit / Direct Push</option>
                <option value="test_omission">Test Plan Omission</option>
                <option value="audit_finding">Audit Non-Conformance</option>
              </select>
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Severity</label>
              <select
                value={newNC.severity}
                onChange={(e) => setNewNC({ ...newNC, severity: e.target.value as any })}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs font-medium focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="Critical">Critical</option>
                <option value="Major">Major</option>
                <option value="Minor">Minor</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Description of Non-Conformance</label>
            <textarea
              rows={3}
              required
              value={newNC.description}
              onChange={(e) => setNewNC({ ...newNC, description: e.target.value })}
              className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              placeholder="Detail the procedural breakdown, bypassed gate, or standard violation..."
            />
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Root Cause (Preliminary)</label>
            <input
              type="text"
              value={newNC.root_cause}
              onChange={(e) => setNewNC({ ...newNC, root_cause: e.target.value })}
              className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
              placeholder="e.g. Hotfix bypassed CI pipeline due to emergency release window"
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setShowNCModal(false)}
              className="px-3.5 py-1.5 border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 rounded-md text-xs font-medium"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-3.5 py-1.5 bg-amber-600 hover:bg-amber-700 text-white rounded-md text-xs font-medium shadow-sm"
            >
              Log Non-Conformance
            </button>
          </div>
        </form>
      </Modal>

      {/* Non-Conformance Lifecycle Transition Modal */}
      {selectedNC && (
        <Modal
          isOpen={showNCStatusModal}
          onClose={() => setShowNCStatusModal(false)}
          title={`Transition Non-Conformance: ${selectedNC.nc_code}`}
          maxWidth="lg"
        >
          <form onSubmit={handleNCStatusSubmit} className="space-y-4 text-xs">
            <div className="p-3 rounded bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900">
              <div className="font-semibold text-amber-900 dark:text-amber-200">{selectedNC.title}</div>
              <div className="text-slate-600 dark:text-slate-400 mt-1">{selectedNC.description}</div>
              <div className="text-[11px] font-mono text-amber-700 dark:text-amber-400 mt-1">
                Current Status: <span className="font-bold">{selectedNC.status}</span> &bull; Version: {selectedNC.version}
              </div>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Target Status</label>
              <select
                value={targetNCStatus}
                onChange={(e) => setTargetNCStatus(e.target.value)}
                className="w-full px-2.5 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs font-medium focus:ring-1 focus:ring-blue-500 focus:outline-none"
              >
                <option value="under_investigation">Under Investigation</option>
                <option value="remediation_assigned">Remediation Assigned</option>
                <option value="verified">Verified (QA Verification Required)</option>
                <option value="closed">Closed</option>
              </select>
            </div>

            {targetNCStatus === 'remediation_assigned' && (
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Assigned Remediation Action</label>
                <input
                  type="text"
                  required
                  value={ncRemediation}
                  onChange={(e) => setNcRemediation(e.target.value)}
                  className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                  placeholder="e.g. Enforce branch protection rule with 2 required approvers on main"
                />
              </div>
            )}

            {targetNCStatus === 'verified' && (
              <div>
                <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">QA Verification Evidence Notes</label>
                <textarea
                  rows={2}
                  required
                  value={ncVerificationNotes}
                  onChange={(e) => setNcVerificationNotes(e.target.value)}
                  className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                  placeholder="Confirm verified fix and that developer who caused deviation did not self-verify..."
                />
                <span className="text-[10px] text-slate-400 mt-1 block">
                  Strict separation of duties enforced: QA role verified; fixer cannot self-verify.
                </span>
              </div>
            )}

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Transition Comments</label>
              <textarea
                rows={2}
                value={ncComments}
                onChange={(e) => setNcComments(e.target.value)}
                className="w-full px-3 py-1.5 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:ring-1 focus:ring-blue-500 focus:outline-none"
                placeholder="Audit rationale for status update..."
              />
            </div>

            <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
              <button
                type="button"
                onClick={() => setShowNCStatusModal(false)}
                className="px-3.5 py-1.5 border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 rounded-md text-xs font-medium"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-md text-xs font-medium shadow-sm"
              >
                Commit Status Transition
              </button>
            </div>
          </form>
        </Modal>
      )}
    </div>
  );
};
