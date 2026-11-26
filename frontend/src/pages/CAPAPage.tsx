import React, { useEffect, useState, useCallback } from 'react';
import { api } from '../api';
import { CAPA, DefectCAPARankItem, PatternMinerResult, CAPAEffectivenessComparison } from '../types';
import { Badge } from '../components/Badge';
import { Modal } from '../components/Modal';
import {
  RefreshCw,
  Plus,
  AlertCircle,
  Calendar,
  ShieldCheck,
  Eye,
  FileCheck,
  ListOrdered,
  Cpu,
  Layers,
  ArrowRight,
  TrendingDown,
  Info,
  CheckCircle2,
  XCircle,
  HelpCircle,
} from 'lucide-react';

const getDefaultDueDate = () => new Date(Date.now() + 7 * 86400000).toISOString().split('T')[0];

export const CAPAPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'registry' | 'pattern_miner'>('registry');
  const [capas, setCapas] = useState<CAPA[]>([]);
  const [capaRankings, setCapaRankings] = useState<DefectCAPARankItem[]>([]);
  const [patternMiner, setPatternMiner] = useState<PatternMinerResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [selectedCapa, setSelectedCapa] = useState<CAPA | null>(null);
  const [effectivenessData, setEffectivenessData] = useState<CAPAEffectivenessComparison | null>(null);
  const [loadingEffectiveness, setLoadingEffectiveness] = useState(false);

  // Status Modal
  const [showStatusModal, setShowStatusModal] = useState(false);
  const [newStatus, setNewStatus] = useState<string>('in_progress');
  const [verificationEvidence, setVerificationEvidence] = useState('');
  const [effectivenessReview, setEffectivenessReview] = useState('');
  const [isEffective, setIsEffective] = useState(true);
  const [checklistAction, setChecklistAction] = useState('');

  // Create Modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newCapa, setNewCapa] = useState(() => ({
    title: '',
    defect_id: 1,
    root_cause_analysis: '',
    immediate_correction: '',
    corrective_action: '',
    preventive_action: '',
    owner_id: 3, // Liam Patel (Dev)
    due_date: getDefaultDueDate(),
    checklist_action: '',
  }));

  const loadCapas = useCallback(async () => {
    setLoading(true);
    try {
      const [data, rankings, miner] = await Promise.all([
        api.getCapas({ project_id: 1 }),
        api.getDefectCAPARanking().catch(() => []),
        api.getPatternMiner(1).catch(() => null),
      ]);
      setCapas(data);
      setCapaRankings(rankings);
      setPatternMiner(miner);
      setSelectedCapa((prev) => {
        if (!prev) return null;
        return data.find((c) => c.id === prev.id) || null;
      });
    } catch (e) {
      console.error('Failed to load CAPAs', e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCapas();
  }, [loadCapas]);

  const viewCapa = async (c: CAPA) => {
    setSelectedCapa(c);
    setEffectivenessData(null);
    setLoadingEffectiveness(true);
    try {
      const eff = await api.getCAPAEffectivenessComparison(c.id);
      setEffectivenessData(eff);
    } catch (e) {
      console.warn('Could not load effectiveness comparison', e);
      setEffectivenessData(null);
    } finally {
      setLoadingEffectiveness(false);
    }
  };

  const openStatusModal = (c: CAPA) => {
    setSelectedCapa(c);
    setNewStatus(c.status);
    setVerificationEvidence(c.verification_evidence || '');
    setEffectivenessReview(c.effectiveness_review || '');
    setIsEffective(c.is_effective ?? true);
    setChecklistAction(c.checklist_action || '');
    setShowStatusModal(true);
  };

  const handleStatusSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedCapa) return;
    try {
      await api.updateCapa(selectedCapa.id, {
        status: newStatus,
        verification_evidence: verificationEvidence,
        effectiveness_review: effectivenessReview,
        is_effective: isEffective,
        checklist_action: checklistAction,
      });
      setShowStatusModal(false);
      loadCapas();
    } catch (err: any) {
      alert(`Error updating CAPA: ${err.message}`);
    }
  };

  const handleCreateSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.createCapa({
        project_id: 1,
        ...newCapa,
        due_date: new Date(newCapa.due_date).toISOString(),
      });
      setShowCreateModal(false);
      loadCapas();
    } catch (err: any) {
      alert(`Error creating CAPA: ${err.message}`);
    }
  };

  const initiateFromCluster = (cluster: any) => {
    setNewCapa({
      title: `CAPA: Systemic ${cluster.sub_type} Recurrence Guard`,
      defect_id: 1,
      root_cause_analysis: cluster.systemic_root_cause,
      immediate_correction: 'Review affected pull requests and hotfix isolated instances.',
      corrective_action: cluster.proposed_preventive_action,
      preventive_action: cluster.proposed_preventive_action,
      owner_id: 3,
      due_date: getDefaultDueDate(),
      checklist_action: cluster.proposed_checklist_item,
    });
    setShowCreateModal(true);
  };

  if (loading) {
    return <div className="text-center py-12 text-slate-500">Loading CAPA Registry & Pattern Miner...</div>;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
            <RefreshCw className="w-5 h-5 text-blue-600 dark:text-blue-400" />
            <span>Corrective & Preventive Actions (CAPA)</span>
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Phase 7 (IMPROVE): Closed-loop quality remediation eliminating root causes of defect recurrence.
          </p>
        </div>
        <div className="flex items-center space-x-2">
          <button
            onClick={() => setShowCreateModal(true)}
            className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-sm transition-colors cursor-pointer"
          >
            <Plus className="w-4 h-4" />
            <span>Initiate New CAPA</span>
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center space-x-2 border-b border-slate-200 dark:border-slate-800 pb-1">
        <button
          onClick={() => setActiveTab('registry')}
          className={`flex items-center space-x-2 px-3 py-2 text-xs font-medium rounded-t-md transition-colors cursor-pointer ${
            activeTab === 'registry'
              ? 'bg-white dark:bg-slate-900 border-b-2 border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Active CAPA Registry & Matrix</span>
        </button>
        <button
          onClick={() => setActiveTab('pattern_miner')}
          className={`flex items-center space-x-2 px-3 py-2 text-xs font-medium rounded-t-md transition-colors cursor-pointer ${
            activeTab === 'pattern_miner'
              ? 'bg-white dark:bg-slate-900 border-b-2 border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          }`}
        >
          <Cpu className="w-4 h-4 text-purple-500" />
          <span>Pattern Miner & Systemic Causes (Add-on 7.3)</span>
          {patternMiner && patternMiner.systemic_causes_ranked.length > 0 && (
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300 font-bold font-mono">
              {patternMiner.systemic_causes_ranked.length}
            </span>
          )}
        </button>
      </div>

      {activeTab === 'registry' ? (
        <>
          {/* CAPA Records Table */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
            <div className="p-3.5 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between bg-slate-50 dark:bg-slate-950">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">Active CAPA Action Items</h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">Mandatory root-cause resolution for recurring defects</p>
              </div>
              <span className="text-xs font-mono text-slate-500 dark:text-slate-400 font-medium">{capas.length} Items</span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 uppercase tracking-wider text-[11px] font-semibold border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="px-5 py-3">CAPA ID</th>
                    <th className="px-4 py-3">Action Title & Root Cause</th>
                    <th className="px-4 py-3">Due Date</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Effectiveness</th>
                    <th className="px-4 py-3 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {capas.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                      <td className="px-5 py-3.5 font-mono font-bold text-blue-600 dark:text-blue-400 whitespace-nowrap">
                        {c.capa_code}
                      </td>
                      <td className="px-4 py-3.5 max-w-md">
                        <div className="font-semibold text-slate-900 dark:text-slate-100">{c.title}</div>
                        <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 line-clamp-1">
                          <span className="text-blue-600 dark:text-blue-400 font-medium">Root Cause: </span>
                          {c.root_cause_analysis}
                        </div>
                      </td>
                      <td className="px-4 py-3.5 whitespace-nowrap">
                        <div className="flex items-center space-x-1 font-mono text-slate-700 dark:text-slate-300">
                          <Calendar className="w-3.5 h-3.5 text-slate-400" />
                          <span>{new Date(c.due_date).toLocaleDateString()}</span>
                        </div>
                        {c.is_overdue && (
                          <span className="text-[10px] text-red-600 dark:text-red-400 font-semibold flex items-center space-x-1 mt-0.5">
                            <AlertCircle className="w-3 h-3" />
                            <span>OVERDUE</span>
                          </span>
                        )}
                      </td>
                      <td className="px-4 py-3.5">
                        <Badge value={c.status} />
                      </td>
                      <td className="px-4 py-3.5">
                        {c.is_effective === true && (
                          <span className="text-emerald-700 dark:text-emerald-400 font-semibold text-[11px] flex items-center space-x-1">
                            <ShieldCheck className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
                            <span>EFFECTIVE</span>
                          </span>
                        )}
                        {c.is_effective === false && (
                          <span className="text-red-600 dark:text-red-400 font-semibold text-[11px]">NOT EFFECTIVE</span>
                        )}
                        {c.is_effective === undefined && (
                          <span className="text-slate-400 text-[11px]">Pending Review</span>
                        )}
                      </td>
                      <td className="px-4 py-3.5 text-right whitespace-nowrap">
                        <div className="flex items-center justify-end space-x-2">
                          <button
                            onClick={() => viewCapa(c)}
                            className="px-2.5 py-1 rounded-md border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 flex items-center space-x-1 text-xs font-medium transition-colors cursor-pointer"
                          >
                            <Eye className="w-3 h-3 text-blue-600 dark:text-blue-400" />
                            <span>View</span>
                          </button>
                          <button
                            onClick={() => openStatusModal(c)}
                            className="px-2.5 py-1 rounded-md bg-blue-50 text-blue-700 dark:bg-blue-950/40 dark:text-blue-300 border border-blue-200 dark:border-blue-800 hover:bg-blue-100 dark:hover:bg-blue-900/60 flex items-center space-x-1 text-xs font-medium transition-colors cursor-pointer"
                          >
                            <FileCheck className="w-3 h-3" />
                            <span>Update Status</span>
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Sub-Type CAPA Prioritization Matrix (Severity-Weighted Risk Ranking) */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
            <div className="p-3.5 border-b border-slate-200 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-2 bg-slate-50 dark:bg-slate-950">
              <div>
                <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 flex items-center space-x-1.5">
                  <ListOrdered className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                  <span>Transaction Taxonomy CAPA Prioritization Matrix</span>
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Severity-weighted risk scoring: Critical=10pts, High=5pts, Medium=2pts, Low=1pt. Ranks sub-types to guide systemic CAPA.
                </p>
              </div>
              <span className="text-xs font-mono px-2 py-0.5 rounded bg-blue-100 dark:bg-blue-950/60 text-blue-800 dark:text-blue-300 font-semibold self-start sm:self-auto">
                {capaRankings.length} Sub-Types
              </span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 uppercase tracking-wider text-[11px] font-semibold border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Rank & Code</th>
                    <th className="px-4 py-3">Category</th>
                    <th className="px-3 py-3 text-center">Defects</th>
                    <th className="px-3 py-3 text-center">Risk Score</th>
                    <th className="px-4 py-3">Typical Root Cause</th>
                    <th className="px-4 py-3">Corrective Action</th>
                    <th className="px-4 py-3">Preventive Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {capaRankings.map((r, idx) => (
                    <tr key={r.sub_type} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                      <td className="px-4 py-3 whitespace-nowrap">
                        <div className="flex items-center space-x-2">
                          <span className="w-5 h-5 rounded-full bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-bold flex items-center justify-center text-[10px]">
                            #{idx + 1}
                          </span>
                          <div>
                            <div className="font-mono font-bold text-blue-600 dark:text-blue-400">{r.sub_type}</div>
                            <div className="text-[11px] text-slate-600 dark:text-slate-400 font-medium">{r.name}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-4 py-3 whitespace-nowrap">
                        <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-mono">
                          {r.category}
                        </span>
                      </td>
                      <td className="px-3 py-3 text-center font-bold font-mono text-slate-800 dark:text-slate-200">
                        {r.count}
                      </td>
                      <td className="px-3 py-3 text-center">
                        <span className={`px-2 py-0.5 rounded font-mono font-bold text-xs ${
                          r.weighted_points >= 10
                            ? 'bg-red-100 text-red-800 dark:bg-red-950/60 dark:text-red-300'
                            : r.weighted_points >= 5
                            ? 'bg-amber-100 text-amber-800 dark:bg-amber-950/60 dark:text-amber-300'
                            : 'bg-blue-100 text-blue-800 dark:bg-blue-950/60 dark:text-blue-300'
                        }`}>
                          {r.weighted_points} pts
                        </span>
                      </td>
                      <td className="px-4 py-3 max-w-xs text-slate-700 dark:text-slate-300 text-[11px]">
                        {r.typical_root_cause}
                      </td>
                      <td className="px-4 py-3 max-w-xs text-slate-700 dark:text-slate-300 text-[11px]">
                        <span className="text-emerald-700 dark:text-emerald-400 font-medium">{r.corrective_action}</span>
                      </td>
                      <td className="px-4 py-3 max-w-xs text-slate-700 dark:text-slate-300 text-[11px]">
                        <span className="text-blue-700 dark:text-blue-400 font-medium">{r.preventive_action}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      ) : (
        /* Pattern Miner & Systemic Causes View (Signature Add-on 7.3) */
        <div className="space-y-4">
          <div className="p-4 rounded-lg bg-purple-50/70 dark:bg-purple-950/30 border border-purple-200 dark:border-purple-900 flex items-start justify-between">
            <div className="space-y-1">
              <div className="flex items-center space-x-2">
                <span className="font-semibold text-purple-900 dark:text-purple-200 text-sm flex items-center space-x-1.5">
                  <Cpu className="w-4 h-4 text-purple-600" />
                  <span>Deterministic Pattern Miner (Signature Add-on 7.3)</span>
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-purple-200 dark:bg-purple-900 text-purple-800 dark:text-purple-200">
                  Closed-Loop Root Cause Mining
                </span>
              </div>
              <p className="text-xs text-purple-800 dark:text-purple-300/90 leading-relaxed max-w-3xl">
                Clusters defects and process non-conformances by underlying root causes, taxonomy sub-types, and injection phases. Automatically identifies systemic breakdown clusters and synthesizes concrete preventive actions along with governance checklist amendments.
              </p>
            </div>
          </div>

          {/* Metric Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="p-3.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Systemic Causes Identified</div>
              <div className="text-2xl font-bold font-mono text-purple-600 dark:text-purple-400 mt-1">
                {patternMiner?.systemic_causes_ranked.length ?? 0}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">Ranked by composite severity score</div>
            </div>

            <div className="p-3.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Total Defect & NC Clusters</div>
              <div className="text-2xl font-bold font-mono text-blue-600 dark:text-blue-400 mt-1">
                {patternMiner?.clusters.length ?? 0}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">Across Requirements, Design, Code, & Test</div>
            </div>

            <div className="p-3.5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm">
              <div className="text-xs font-semibold text-slate-500 uppercase tracking-wider">Preventive Action Items</div>
              <div className="text-2xl font-bold font-mono text-emerald-600 dark:text-emerald-400 mt-1">
                {patternMiner?.proposed_preventive_actions.length ?? 0}
              </div>
              <div className="text-[11px] text-slate-400 mt-0.5">Actionable governance checklist updates</div>
            </div>
          </div>

          {/* Ranked Systemic Causes Cards */}
          <div className="space-y-3">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
              <ListOrdered className="w-4 h-4 text-purple-600" />
              <span>Ranked Systemic Causes & Governance Checklist Amendments</span>
            </h3>

            {(!patternMiner || patternMiner.systemic_causes_ranked.length === 0) ? (
              <div className="p-8 text-center text-slate-400 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800">
                No systemic cause patterns detected yet.
              </div>
            ) : (
              patternMiner.systemic_causes_ranked.map((cause, idx) => (
                <div
                  key={cause.cluster_key}
                  className="p-4 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm hover:border-purple-300 dark:hover:border-purple-800 transition-all space-y-3"
                >
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-100 dark:border-slate-800 pb-2">
                    <div className="flex items-center space-x-2">
                      <span className="w-6 h-6 rounded-full bg-purple-600 text-white font-bold flex items-center justify-center text-xs">
                        #{idx + 1}
                      </span>
                      <span className="font-mono font-bold text-xs text-blue-600 dark:text-blue-400 px-2 py-0.5 rounded bg-blue-50 dark:bg-blue-950/60 border border-blue-200 dark:border-blue-800">
                        {cause.sub_type}
                      </span>
                      <span className="text-xs text-slate-400 font-mono">Injected in: <strong>{cause.phase_injected}</strong></span>
                    </div>

                    <div className="flex items-center space-x-2 self-start sm:self-auto">
                      <span className="px-2 py-0.5 rounded bg-purple-50 text-purple-700 dark:bg-purple-950/60 dark:text-purple-300 font-mono font-bold text-xs border border-purple-200 dark:border-purple-800">
                        Score: {cause.weighted_score} pts
                      </span>
                      <span className="px-2 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-mono text-xs">
                        {cause.defect_count} Defect(s)
                      </span>
                      <button
                        onClick={() => initiateFromCluster(cause)}
                        className="px-2.5 py-1 rounded bg-purple-600 hover:bg-purple-700 text-white text-xs font-medium cursor-pointer shadow-sm flex items-center space-x-1"
                      >
                        <Plus className="w-3 h-3" />
                        <span>Create CAPA</span>
                      </button>
                    </div>
                  </div>

                  <div>
                    <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">Systemic Root Cause: </span>
                    <p className="text-xs text-slate-600 dark:text-slate-300 mt-0.5 leading-relaxed">
                      {cause.systemic_root_cause}
                    </p>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-3 pt-1">
                    <div className="p-3 rounded-md bg-emerald-50/60 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-900 text-xs">
                      <div className="font-semibold text-emerald-800 dark:text-emerald-300 flex items-center space-x-1 mb-1">
                        <ShieldCheck className="w-3.5 h-3.5 text-emerald-600" />
                        <span>Proposed Preventive Action:</span>
                      </div>
                      <p className="text-slate-700 dark:text-slate-300 leading-relaxed text-[11px]">
                        {cause.proposed_preventive_action}
                      </p>
                    </div>

                    <div className="p-3 rounded-md bg-blue-50/60 dark:bg-blue-950/20 border border-blue-200 dark:border-blue-900 text-xs">
                      <div className="font-semibold text-blue-800 dark:text-blue-300 flex items-center space-x-1 mb-1">
                        <FileCheck className="w-3.5 h-3.5 text-blue-600" />
                        <span>Recommended Governance Checklist Addition:</span>
                      </div>
                      <p className="text-slate-700 dark:text-slate-300 leading-relaxed text-[11px] font-mono">
                        &quot;{cause.proposed_checklist_item}&quot;
                      </p>
                    </div>
                  </div>

                  {cause.defects && cause.defects.length > 0 && (
                    <div className="text-[11px] text-slate-500 flex items-center space-x-1.5 pt-1">
                      <span className="font-medium">Associated Defects:</span>
                      <div className="flex flex-wrap gap-1">
                        {cause.defects.map((code) => (
                          <span key={code} className="px-1.5 py-0.2 rounded font-mono font-semibold bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 text-[10px]">
                            {code}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ))
            )}
          </div>
        </div>
      )}

      {/* Detail Modal with 5 Whys / Fishbone & Closed-Loop Effectiveness Comparison (Add-on 7.4) */}
      {selectedCapa && !showStatusModal && (
        <Modal
          isOpen={!!selectedCapa}
          onClose={() => setSelectedCapa(null)}
          title={`CAPA Audit Record: ${selectedCapa.capa_code}`}
          maxWidth="2xl"
        >
          <div className="space-y-4 text-xs">
            <div className="flex items-start justify-between border-b border-slate-200 dark:border-slate-800 pb-3">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-slate-100">{selectedCapa.title}</h3>
                <div className="text-slate-500 dark:text-slate-400 mt-1 flex items-center space-x-3">
                  <span>Due Date: {new Date(selectedCapa.due_date).toLocaleDateString()}</span>
                  {selectedCapa.non_conformance_id && (
                    <span className="px-2 py-0.5 rounded bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300 font-mono font-bold text-[10px]">
                      Linked to NC #{selectedCapa.non_conformance_id}
                    </span>
                  )}
                  {selectedCapa.rca_method && (
                    <span className="px-2 py-0.5 rounded bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300 font-mono text-[10px]">
                      Method: {selectedCapa.rca_method}
                    </span>
                  )}
                </div>
              </div>
              <Badge value={selectedCapa.status} size="md" />
            </div>

            {/* Structured Remediation Block */}
            <div className="p-3.5 rounded-lg bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 space-y-2.5">
              <h4 className="font-semibold text-slate-900 dark:text-slate-100">Systemic Remediation Actions</h4>
              <div>
                <span className="font-semibold text-blue-600 dark:text-blue-400">Root Cause Analysis: </span>
                <p className="text-slate-700 dark:text-slate-300 mt-0.5 leading-relaxed">{selectedCapa.root_cause_analysis}</p>
              </div>

              {selectedCapa.rca_details && (
                <div className="p-2.5 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 font-mono text-[11px] text-slate-700 dark:text-slate-300 whitespace-pre-wrap">
                  <div className="text-[10px] uppercase font-bold text-slate-400 mb-1">RCA Breakdown Evidence</div>
                  {selectedCapa.rca_details}
                </div>
              )}

              <div>
                <span className="font-semibold text-amber-700 dark:text-amber-400">Immediate Correction: </span>
                <p className="text-slate-700 dark:text-slate-300 mt-0.5 leading-relaxed">{selectedCapa.immediate_correction}</p>
              </div>
              <div>
                <span className="font-semibold text-emerald-700 dark:text-emerald-400">Corrective Action (Permanent Fix): </span>
                <p className="text-slate-700 dark:text-slate-300 mt-0.5 leading-relaxed">{selectedCapa.corrective_action}</p>
              </div>
              <div>
                <span className="font-semibold text-slate-800 dark:text-slate-200">Preventive Action (Recurrence Guard): </span>
                <p className="text-slate-700 dark:text-slate-300 mt-0.5 leading-relaxed">{selectedCapa.preventive_action}</p>
              </div>

              {selectedCapa.checklist_action && (
                <div className="p-2 rounded bg-purple-50 dark:bg-purple-950/30 border border-purple-200 dark:border-purple-900">
                  <span className="font-semibold text-purple-800 dark:text-purple-300 text-xs">Governance Checklist Evolution: </span>
                  <p className="text-purple-900 dark:text-purple-200 text-xs font-mono mt-0.5">
                    &quot;{selectedCapa.checklist_action}&quot;
                  </p>
                </div>
              )}
            </div>

            {/* Signature Add-on 7.4: Closed-Loop Effectiveness Comparison */}
            <div className="p-3.5 rounded-lg border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 space-y-2">
              <div className="flex items-center justify-between">
                <h4 className="font-semibold text-slate-900 dark:text-slate-100 flex items-center space-x-1.5">
                  <TrendingDown className="w-4 h-4 text-emerald-600" />
                  <span>Closed-Loop Statistical Effectiveness Check (Signature Add-on 7.4)</span>
                </h4>
                <span className="text-[10px] text-slate-400 font-mono">ISO 9001:2015 §10.2 / CMMI CAR</span>
              </div>

              {loadingEffectiveness ? (
                <div className="p-4 text-center text-slate-400 text-xs">Evaluating post-closure defect trend...</div>
              ) : !effectivenessData ? (
                <div className="p-3 text-slate-400 text-xs text-center">Effectiveness evaluation not applicable (CAPA is still open).</div>
              ) : !effectivenessData.has_sufficient_data ? (
                /* Clear Insufficient Data State */
                <div className="p-3 rounded-md bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900 space-y-1.5">
                  <div className="flex items-center space-x-1.5 text-amber-900 dark:text-amber-200 font-semibold">
                    <AlertCircle className="w-4 h-4 text-amber-600" />
                    <span>Insufficient Observation Data (Observation Window Underway)</span>
                  </div>
                  <p className="text-amber-800 dark:text-amber-300 text-[11px] leading-relaxed">
                    {effectivenessData.message ||
                      'At least 7 days post-closure observation period or 3 post-closure defects are required before statistical effectiveness can be confirmed.'}
                  </p>
                  <div className="flex items-center space-x-3 text-[10px] text-amber-700 dark:text-amber-400 font-mono pt-1">
                    <span>Days Elapsed: {effectivenessData.days_since_closure ?? 0}d / 7d required</span>
                    <span>•</span>
                    <span>Post-Closure Defects Logged: {effectivenessData.post_closure_defect_count ?? 0}</span>
                  </div>
                </div>
              ) : (
                /* Statistically Verified Comparison */
                <div className="space-y-3">
                  <div className="grid grid-cols-3 gap-2">
                    <div className="p-2.5 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-center">
                      <div className="text-[10px] uppercase font-semibold text-slate-400">Pre-Closure Defects</div>
                      <div className="text-lg font-bold font-mono text-slate-900 dark:text-slate-100 mt-0.5">
                        {effectivenessData.pre_closure_defect_count}
                      </div>
                    </div>
                    <div className="p-2.5 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-center">
                      <div className="text-[10px] uppercase font-semibold text-slate-400">Post-Closure Defects</div>
                      <div className="text-lg font-bold font-mono text-slate-900 dark:text-slate-100 mt-0.5">
                        {effectivenessData.post_closure_defect_count}
                      </div>
                    </div>
                    <div className="p-2.5 rounded bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-center">
                      <div className="text-[10px] uppercase font-semibold text-emerald-700 dark:text-emerald-400">Recurrence Reduction</div>
                      <div className="text-lg font-bold font-mono text-emerald-700 dark:text-emerald-300 mt-0.5">
                        {effectivenessData.defect_reduction_percentage}%
                      </div>
                    </div>
                  </div>

                  <div className={`p-2.5 rounded-md text-xs font-semibold flex items-center space-x-2 ${
                    effectivenessData.is_statistically_effective
                      ? 'bg-emerald-50 text-emerald-800 dark:bg-emerald-950/50 dark:text-emerald-200 border border-emerald-200'
                      : 'bg-red-50 text-red-800 dark:bg-red-950/50 dark:text-red-200 border border-red-200'
                  }`}>
                    {effectivenessData.is_statistically_effective ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    ) : (
                      <XCircle className="w-4 h-4 text-red-600" />
                    )}
                    <span>
                      {effectivenessData.is_statistically_effective
                        ? 'VERIFIED STATISTICALLY EFFECTIVE: Zero recurrence of target failure mode recorded.'
                        : 'INEFFECTIVE REMEDIATION: Target failure mode recurrence detected after closure.'}
                    </span>
                  </div>
                </div>
              )}
            </div>

            <div className="flex justify-end space-x-2 pt-3 border-t border-slate-200 dark:border-slate-800">
              <button
                onClick={() => openStatusModal(selectedCapa)}
                className="px-3.5 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-md font-medium text-xs shadow-sm transition-colors cursor-pointer"
              >
                Update Verification & Effectiveness
              </button>
              <button
                onClick={() => setSelectedCapa(null)}
                className="px-3.5 py-1.5 border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-md text-xs font-medium transition-colors cursor-pointer"
              >
                Close View
              </button>
            </div>
          </div>
        </Modal>
      )}

      {/* Status Modal */}
      {selectedCapa && showStatusModal && (
        <Modal
          isOpen={showStatusModal}
          onClose={() => setShowStatusModal(false)}
          title={`Update CAPA: ${selectedCapa.capa_code}`}
        >
          <form onSubmit={handleStatusSubmit} className="space-y-4 text-xs">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Status Lifecycle</label>
              <select
                value={newStatus}
                onChange={(e) => setNewStatus(e.target.value)}
                className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 font-medium text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
              >
                <option value="open">Open</option>
                <option value="in_progress">In Progress</option>
                <option value="pending_verification">Pending Verification</option>
                <option value="closed">Closed (Requires Evidence & Review)</option>
              </select>
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Verification Evidence</label>
              <textarea
                rows={2}
                required={newStatus === 'closed'}
                value={verificationEvidence}
                onChange={(e) => setVerificationEvidence(e.target.value)}
                className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                placeholder="State automated test suite ID, code review approval, or load test results..."
              />
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Effectiveness Review Notes</label>
              <textarea
                rows={2}
                required={newStatus === 'closed'}
                value={effectivenessReview}
                onChange={(e) => setEffectivenessReview(e.target.value)}
                className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                placeholder="Reviewer confirmation that no duplicate payment race condition has recurred..."
              />
            </div>

            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
                Governance Checklist Amendment (Optional)
              </label>
              <input
                type="text"
                value={checklistAction}
                onChange={(e) => setChecklistAction(e.target.value)}
                className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                placeholder="e.g. Verify idempotency key validation on all payment routes"
              />
              <span className="text-[10px] text-slate-400 mt-1 block">
                Closing with a checklist action automatically evolves the organization&apos;s Review Checklists.
              </span>
            </div>

            <div className="flex items-center space-x-2 pt-1">
              <input
                type="checkbox"
                id="eff-check"
                checked={isEffective}
                onChange={(e) => setIsEffective(e.target.checked)}
                className="rounded border-slate-300 text-blue-600 focus:ring-0 cursor-pointer"
              />
              <label htmlFor="eff-check" className="text-slate-700 dark:text-slate-300 font-medium cursor-pointer">
                Remediation verified effective in preventing recurrence
              </label>
            </div>

            <div className="flex justify-end space-x-2 pt-3 border-t border-slate-200 dark:border-slate-800">
              <button
                type="button"
                onClick={() => setShowStatusModal(false)}
                className="px-3.5 py-1.5 rounded-md border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-medium transition-colors cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-4 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs shadow-sm transition-colors cursor-pointer"
              >
                Save Updates
              </button>
            </div>
          </form>
        </Modal>
      )}

      {/* Create Modal */}
      <Modal isOpen={showCreateModal} onClose={() => setShowCreateModal(false)} title="Initiate CAPA Action Item">
        <form onSubmit={handleCreateSubmit} className="space-y-4 text-xs">
          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Action Title</label>
            <input
              type="text"
              required
              value={newCapa.title}
              onChange={(e) => setNewCapa({ ...newCapa, title: e.target.value })}
              className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
              placeholder="e.g. Prevent Webhook Race Condition Double Deductions"
            />
          </div>
          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Root Cause Analysis</label>
            <textarea
              rows={2}
              required
              value={newCapa.root_cause_analysis}
              onChange={(e) => setNewCapa({ ...newCapa, root_cause_analysis: e.target.value })}
              className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
              placeholder="Underlying flaw..."
            />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Immediate Correction</label>
              <input
                type="text"
                required
                value={newCapa.immediate_correction}
                onChange={(e) => setNewCapa({ ...newCapa, immediate_correction: e.target.value })}
                className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                placeholder="Temporary containment..."
              />
            </div>
            <div>
              <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Corrective Action</label>
              <input
                type="text"
                required
                value={newCapa.corrective_action}
                onChange={(e) => setNewCapa({ ...newCapa, corrective_action: e.target.value })}
                className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
                placeholder="Permanent architectural fix..."
              />
            </div>
          </div>
          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Preventive Action</label>
            <input
              type="text"
              required
              value={newCapa.preventive_action}
              onChange={(e) => setNewCapa({ ...newCapa, preventive_action: e.target.value })}
              className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
              placeholder="e.g. Mandate automated multi-thread concurrency regression..."
            />
          </div>
          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">
              Checklist Amendment (Optional)
            </label>
            <input
              type="text"
              value={newCapa.checklist_action}
              onChange={(e) => setNewCapa({ ...newCapa, checklist_action: e.target.value })}
              className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 text-xs focus:outline-none focus:ring-1 focus:ring-blue-500"
              placeholder="New checklist requirement for review procedures"
            />
          </div>
          <div className="flex justify-end space-x-2 pt-3 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setShowCreateModal(false)}
              className="px-3.5 py-1.5 rounded-md border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 text-xs font-medium transition-colors cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-1.5 rounded-md bg-blue-600 hover:bg-blue-700 text-white font-medium text-xs shadow-sm transition-colors cursor-pointer"
            >
              Initiate CAPA
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
