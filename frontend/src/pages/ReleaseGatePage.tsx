import React, { useEffect, useState, useCallback } from 'react';
import { api } from '../api';
import { Release, ReviewDebtBoard, ReleaseVerificationMatrix } from '../types';
import { useAuth } from '../context/AuthContext';
import { Modal } from '../components/Modal';
import {
  ShieldCheck,
  ShieldAlert,
  CheckCircle2,
  XCircle,
  RotateCw,
  Lock,
  Info,
  AlertCircle,
  Clock,
  ClipboardList,
  CheckSquare,
} from 'lucide-react';

interface ReleaseGatePageProps {
  onNavigateTab?: (tab: string) => void;
}

export const ReleaseGatePage: React.FC<ReleaseGatePageProps> = ({ onNavigateTab }) => {
  const { user } = useAuth();
  const [releases, setReleases] = useState<Release[]>([]);
  const [selectedRelease, setSelectedRelease] = useState<Release | null>(null);
  const [loading, setLoading] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [approving, setApproving] = useState(false);

  // Tab: Automated Gates vs Required-Review Tracker (VERIFY Plan)
  const [viewTab, setViewTab] = useState<'gates' | 'verify_plan'>('gates');

  // Signature Add-on 4: Review Debt state
  const [reviewDebt, setReviewDebt] = useState<ReviewDebtBoard | null>(null);

  // Phase 7: Required-Review Tracker Matrix (9 Stages)
  const [verificationMatrix, setVerificationMatrix] = useState<ReleaseVerificationMatrix | null>(null);
  const [loadingMatrix, setLoadingMatrix] = useState(false);

  // Approval Modal
  const [showApproveModal, setShowApproveModal] = useState(false);
  const [approvalNotes, setApprovalNotes] = useState('');

  const loadReleases = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getReleases(1);
      setReleases(data);
      if (data.length > 0) {
        setSelectedRelease((prev) => {
          if (!prev) return data[0];
          return data.find((r) => r.id === prev.id) || data[0];
        });
      }
    } catch (e) {
      console.error('Failed to load releases', e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReleases();
  }, [loadReleases]);

  const loadReviewDebt = useCallback(async (releaseId: number) => {
    try {
      const data = await api.getReleaseReviewDebt(releaseId);
      setReviewDebt(data);
    } catch (e) {
      console.warn('Could not load release review debt', e);
      setReviewDebt(null);
    }
  }, []);

  const loadVerificationMatrix = useCallback(async (releaseId: number) => {
    setLoadingMatrix(true);
    try {
      const data = await api.getReleaseVerificationMatrix(releaseId);
      setVerificationMatrix(data);
    } catch (e) {
      console.warn('Could not load verification matrix', e);
      setVerificationMatrix(null);
    } finally {
      setLoadingMatrix(false);
    }
  }, []);

  useEffect(() => {
    if (selectedRelease) {
      loadReviewDebt(selectedRelease.id);
      loadVerificationMatrix(selectedRelease.id);
    }
  }, [selectedRelease, loadReviewDebt, loadVerificationMatrix]);

  const handleEvaluateGate = async () => {
    if (!selectedRelease) return;
    setEvaluating(true);
    try {
      const updated = await api.evaluateReleaseGate(selectedRelease.id);
      setSelectedRelease(updated);
      loadReleases();
      if (selectedRelease) {
        loadVerificationMatrix(selectedRelease.id);
      }
    } catch (err: any) {
      alert(`Gate Evaluation Error: ${err.message}`);
    } finally {
      setEvaluating(false);
    }
  };

  const handleApproveRelease = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedRelease) return;
    setApproving(true);
    try {
      const updated = await api.approveRelease(selectedRelease.id, { notes: approvalNotes });
      setShowApproveModal(false);
      setApprovalNotes('');
      setSelectedRelease(updated);
      loadReleases();
      alert(`Release ${updated.release_code} has been officially approved for ${updated.target_environment}!`);
    } catch (err: any) {
      alert(`Approval Blocked: ${err.message}`);
    } finally {
      setApproving(false);
    }
  };

  const isQualityDirector = ['admin', 'quality_manager'].includes(user?.role || '');
  const isBlocked = selectedRelease?.release_decision === 'BLOCKED';
  const isApproved = selectedRelease?.release_decision === 'APPROVED';
  const isReady = selectedRelease?.release_decision === 'READY_FOR_APPROVAL';

  if (loading && !selectedRelease) {
    return <div className="text-center py-12 text-slate-400">Loading Smart Release Gates...</div>;
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100 flex items-center space-x-2">
              <ShieldCheck className="w-5 h-5 text-blue-600 dark:text-blue-400" />
              <span>Smart Release Readiness Gate</span>
            </h2>
            <span className="text-xs px-2 py-0.5 rounded font-medium bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
              Automated Governance
            </span>
          </div>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Strict policy enforcement engine evaluating 8 automated quality criteria across live test runs, defects, and verification logs.
          </p>
        </div>

        {/* Release Selector and Action buttons */}
        <div className="flex items-center space-x-2">
          {releases.length > 1 && (
            <select
              value={selectedRelease?.id}
              onChange={(e) => {
                const found = releases.find((r) => r.id === Number(e.target.value));
                if (found) setSelectedRelease(found);
              }}
              className="bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1.5 text-slate-700 dark:text-slate-300 text-xs font-medium focus:ring-1 focus:ring-blue-500 shadow-sm"
            >
              {releases.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.release_code} - {r.target_environment}
                </option>
              ))}
            </select>
          )}

          <button
            onClick={handleEvaluateGate}
            disabled={evaluating}
            className="flex items-center space-x-1.5 px-3 py-1.5 rounded-md bg-white dark:bg-slate-800 border border-slate-300 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-750 text-slate-700 dark:text-slate-300 text-xs font-medium transition-colors shadow-sm cursor-pointer"
          >
            <RotateCw className={`w-3.5 h-3.5 text-blue-600 dark:text-blue-400 ${evaluating ? 'animate-spin' : ''}`} />
            <span>{evaluating ? 'Evaluating Gates...' : 'Re-Evaluate Gates'}</span>
          </button>

          {isApproved ? (
            <div className="px-3.5 py-1.5 rounded-md bg-green-50 dark:bg-green-950/60 border border-green-200 dark:border-green-800 text-green-800 dark:text-green-300 text-xs font-semibold flex items-center space-x-1.5">
              <Lock className="w-3.5 h-3.5 text-green-700 dark:text-green-400" />
              <span>RELEASE FORMALLY APPROVED</span>
            </div>
          ) : (
            <button
              onClick={() => setShowApproveModal(true)}
              disabled={isBlocked || !isQualityDirector}
              className={`flex items-center space-x-1.5 px-3.5 py-1.5 rounded-md text-xs font-medium transition-all shadow-sm ${
                isBlocked
                  ? 'bg-slate-100 dark:bg-slate-800 text-slate-400 border border-slate-200 dark:border-slate-700 cursor-not-allowed'
                  : 'bg-green-700 hover:bg-green-800 text-white cursor-pointer'
              }`}
            >
              <ShieldCheck className="w-4 h-4" />
              <span>Approve Release</span>
            </button>
          )}
        </div>
      </div>

      {/* Release Decision Summary Banner */}
      {selectedRelease && (
        <div
          className={`p-5 rounded-lg border shadow-sm transition-all ${
            isApproved
              ? 'bg-green-50/70 dark:bg-green-950/30 border-green-200 dark:border-green-900'
              : isBlocked
              ? 'bg-red-50/70 dark:bg-red-950/30 border-red-200 dark:border-red-900'
              : 'bg-blue-50/70 dark:bg-blue-950/30 border-blue-200 dark:border-blue-900'
          }`}
        >
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center space-x-2">
                <span className="font-mono text-xs font-semibold text-blue-700 dark:text-blue-400">
                  {selectedRelease.release_code}
                </span>
                <span className="text-slate-400">•</span>
                <span className="text-xs font-medium text-slate-600 dark:text-slate-400">
                  Target: {selectedRelease.target_environment}
                </span>
              </div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-slate-100">{selectedRelease.version_name}</h3>
              <p className="text-xs text-slate-600 dark:text-slate-300 max-w-2xl">
                {isApproved
                  ? `Approved for production deployment by Quality Management.`
                  : isBlocked
                  ? `Release deployment blocked: 1 or more mandatory quality criteria failed. Resolve the highlighted action items below to qualify for deployment.`
                  : isReady
                  ? `Release cleared for sign-off: All 8 automated quality criteria have passed successfully.`
                  : `Release evaluation status: ${selectedRelease.release_decision}.`}
              </p>
            </div>

            <div className="flex flex-col items-start md:items-end shrink-0 space-y-1">
              <div className="text-[10px] uppercase font-semibold text-slate-500 dark:text-slate-400 tracking-wider">
                Automated Gate Verdict
              </div>
              <div
                className={`px-3 py-1.5 rounded-md border text-xs font-bold tracking-wider uppercase flex items-center space-x-1.5 shadow-sm ${
                  isApproved
                    ? 'bg-green-50 dark:bg-green-950 text-green-800 dark:text-green-300 border-green-200 dark:border-green-800'
                    : isBlocked
                    ? 'bg-red-50 dark:bg-red-950 text-red-800 dark:text-red-300 border-red-200 dark:border-red-800'
                    : 'bg-blue-50 dark:bg-blue-950 text-blue-800 dark:text-blue-300 border-blue-200 dark:border-blue-800'
                }`}
              >
                {isBlocked ? <ShieldAlert className="w-4 h-4 text-red-600" /> : <ShieldCheck className="w-4 h-4 text-green-700" />}
                <span>{selectedRelease.release_decision}</span>
              </div>
              <span className="text-[11px] text-slate-500 dark:text-slate-400 font-mono">
                Evaluated: {selectedRelease.evaluated_at ? new Date(selectedRelease.evaluated_at).toLocaleTimeString() : 'Pending'}
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Signature Add-on 4: Review Debt Summary Banner */}
      {reviewDebt && (
        <div className="p-4 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <span className="font-semibold text-xs text-slate-900 dark:text-slate-100 flex items-center space-x-1.5">
                <AlertCircle className="w-4 h-4 text-red-500" />
                <span>Review Debt Exposure</span>
              </span>
              <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase font-mono ${
                reviewDebt.review_debt_count === 0
                  ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200'
                  : 'bg-red-50 dark:bg-red-950/60 text-red-700 dark:text-red-300 border border-red-200'
              }`}>
                {reviewDebt.review_debt_count === 0 ? 'Zero Review Debt' : `${reviewDebt.review_debt_count} Debt Items`}
              </span>
              {reviewDebt.open_major_findings_count > 0 && (
                <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-red-100 dark:bg-red-950 text-red-800 dark:text-red-200 border border-red-300 dark:border-red-800">
                  {reviewDebt.open_major_findings_count} Major Open
                </span>
              )}
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              {reviewDebt.review_debt_count > 0
                ? `Release has ${reviewDebt.overdue_findings_count} overdue finding(s), ${reviewDebt.unclosed_reviews_count} unclosed review(s), and ${reviewDebt.unreviewed_artifacts_count} unreviewed artifact(s).`
                : 'All engineering artifacts and reviews are fully verified and baselined against quality SLA thresholds.'}
            </p>
          </div>

          <div className="flex items-center space-x-2 shrink-0">
            {onNavigateTab && (
              <button
                onClick={() => onNavigateTab('reviews')}
                className="px-3 py-1.5 rounded-md bg-slate-100 hover:bg-slate-200 dark:bg-slate-800 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 text-xs font-medium transition-colors cursor-pointer flex items-center space-x-1"
              >
                <span>View Review Debt Board</span>
              </button>
            )}
          </div>
        </div>
      )}

      {/* Tabs Switcher: Automated Gates vs Required-Review Tracker (VERIFY Plan) */}
      <div className="flex items-center space-x-2 border-b border-slate-200 dark:border-slate-800 pb-1">
        <button
          onClick={() => setViewTab('gates')}
          className={`flex items-center space-x-2 px-3 py-2 text-xs font-medium rounded-t-md transition-colors cursor-pointer ${
            viewTab === 'gates'
              ? 'bg-white dark:bg-slate-900 border-b-2 border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          }`}
        >
          <CheckSquare className="w-4 h-4" />
          <span>Release Gate Verification Matrix (8 Criteria)</span>
        </button>
        <button
          onClick={() => setViewTab('verify_plan')}
          className={`flex items-center space-x-2 px-3 py-2 text-xs font-medium rounded-t-md transition-colors cursor-pointer ${
            viewTab === 'verify_plan'
              ? 'bg-white dark:bg-slate-900 border-b-2 border-blue-600 text-blue-600 dark:text-blue-400 font-semibold'
              : 'text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-200'
          }`}
        >
          <ClipboardList className="w-4 h-4 text-emerald-600" />
          <span>Required-Review Tracker & VERIFY Plan (9 Stages)</span>
          {verificationMatrix && (
            <span className="px-1.5 py-0.2 rounded-full text-[10px] bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300 font-mono font-bold">
              {verificationMatrix.summary.compliance_pct}% Done
            </span>
          )}
        </button>
      </div>

      {viewTab === 'gates' ? (
        /* The 8 Automated Quality Gate Cards */
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
              Evaluated Criteria Breakdown
            </h3>
            <span className="text-xs text-slate-500 dark:text-slate-400">Evaluates actual stored database entities</span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {selectedRelease?.gate_results.map((gate) => {
              const isPass = gate.status === 'PASS';
              return (
                <div
                  key={gate.id}
                  className={`p-4 rounded-lg border transition-all ${
                    isPass
                      ? 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 shadow-sm'
                      : 'bg-red-50/30 dark:bg-red-950/20 border-red-200 dark:border-red-900 shadow-sm'
                  }`}
                >
                  <div className="flex items-start justify-between gap-3 mb-2">
                    <div className="flex items-center space-x-2">
                      <span className="font-mono text-xs font-semibold text-blue-600 dark:text-blue-400">{gate.check_code}</span>
                      <span className="text-slate-300 dark:text-slate-700">•</span>
                      <h4 className="text-xs font-semibold text-slate-900 dark:text-slate-100">{gate.check_name}</h4>
                    </div>
                    <div
                      className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider border flex items-center space-x-1 shrink-0 ${
                        isPass
                          ? 'bg-green-50 text-green-700 border-green-200 dark:bg-green-950/50 dark:text-green-300 dark:border-green-900'
                          : 'bg-red-50 text-red-700 border-red-200 dark:bg-red-950/50 dark:text-red-300 dark:border-red-900'
                      }`}
                    >
                      {isPass ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />}
                      <span>{gate.status}</span>
                    </div>
                  </div>

                  <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">{gate.explanation}</p>

                  {gate.related_record && (
                    <div className="mt-2 text-[11px] text-slate-500 font-mono">
                      <span className="text-slate-400">Related Record: </span>
                      <span className="text-blue-600 dark:text-blue-400">{gate.related_record}</span>
                    </div>
                  )}

                  {!isPass && gate.required_corrective_action && (
                    <div className="mt-2.5 p-2.5 rounded-md bg-red-50 dark:bg-red-950/50 border border-red-200 dark:border-red-900 text-xs text-red-800 dark:text-red-300">
                      <span className="font-semibold">Required Action: </span>
                      {gate.required_corrective_action}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        /* Required-Review Tracker & VERIFY Plan (9 Stages) */
        <div className="space-y-4">
          <div className="p-4 rounded-lg bg-emerald-50/70 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-900 flex items-start justify-between">
            <div className="space-y-1">
              <div className="flex items-center space-x-2">
                <span className="font-semibold text-emerald-900 dark:text-emerald-200 text-sm flex items-center space-x-1.5">
                  <ClipboardList className="w-4 h-4 text-emerald-600" />
                  <span>Required-Review Tracker & VERIFY Plan Matrix (Phase 6 / Phase 7)</span>
                </span>
                <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold bg-emerald-200 dark:bg-emerald-900 text-emerald-800 dark:text-emerald-200">
                  ISO/IEC/IEEE 12207 & IEEE 730
                </span>
              </div>
              <p className="text-xs text-emerald-800 dark:text-emerald-300/90 leading-relaxed max-w-3xl">
                Comprehensive verification matrix mapping all 9 required verification stages: 6 formal peer reviews and 3 test execution levels. Each stage requires an identified owner, standard checklist, executed record, and verified exit criteria before production gate sign-off.
              </p>
            </div>
          </div>

          {/* Verification Progress KPI Banner */}
          {verificationMatrix && (
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm text-center">
                <div className="text-[10px] uppercase font-semibold text-slate-500">Total Stages</div>
                <div className="text-xl font-bold font-mono text-slate-900 dark:text-slate-100 mt-0.5">
                  {verificationMatrix.summary.total}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-emerald-50/60 dark:bg-emerald-950/20 border border-emerald-200 dark:border-emerald-800 shadow-sm text-center">
                <div className="text-[10px] uppercase font-semibold text-emerald-700 dark:text-emerald-300">Verified Completed</div>
                <div className="text-xl font-bold font-mono text-emerald-700 dark:text-emerald-300 mt-0.5">
                  {verificationMatrix.summary.done}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-amber-50/60 dark:bg-amber-950/20 border border-amber-200 dark:border-amber-800 shadow-sm text-center">
                <div className="text-[10px] uppercase font-semibold text-amber-700 dark:text-amber-300">Pending Execution</div>
                <div className="text-xl font-bold font-mono text-amber-700 dark:text-amber-300 mt-0.5">
                  {verificationMatrix.summary.pending}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-purple-50/60 dark:bg-purple-950/20 border border-purple-200 dark:border-purple-800 shadow-sm text-center">
                <div className="text-[10px] uppercase font-semibold text-purple-700 dark:text-purple-300">Verification Compliance</div>
                <div className="text-xl font-bold font-mono text-purple-700 dark:text-purple-300 mt-0.5">
                  {verificationMatrix.summary.compliance_pct}%
                </div>
              </div>
            </div>
          )}

          {/* Matrix Table */}
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 uppercase tracking-wider text-[11px] font-semibold border-b border-slate-200 dark:border-slate-800">
                  <tr>
                    <th className="px-4 py-3">Stage</th>
                    <th className="px-4 py-3">Verification Activity</th>
                    <th className="px-3 py-3">Type</th>
                    <th className="px-4 py-3">Assigned Owner</th>
                    <th className="px-4 py-3">Checklist</th>
                    <th className="px-3 py-3">Record ID</th>
                    <th className="px-4 py-3">Exit Criterion</th>
                    <th className="px-3 py-3 text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {loadingMatrix ? (
                    <tr>
                      <td colSpan={8} className="px-4 py-8 text-center text-slate-400">
                        Loading verification plan matrix...
                      </td>
                    </tr>
                  ) : !verificationMatrix || verificationMatrix.matrix.length === 0 ? (
                    <tr>
                      <td colSpan={8} className="px-4 py-8 text-center text-slate-400">
                        No verification matrix records found.
                      </td>
                    </tr>
                  ) : (
                    verificationMatrix.matrix.map((row, idx) => (
                      <tr key={idx} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                        <td className="px-4 py-3 font-mono font-bold text-slate-700 dark:text-slate-300 whitespace-nowrap">
                          {row.stage}
                        </td>
                        <td className="px-4 py-3 font-semibold text-slate-900 dark:text-slate-100 max-w-xs">
                          {row.activity}
                        </td>
                        <td className="px-3 py-3 whitespace-nowrap">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-mono font-semibold uppercase ${
                            row.type === 'review'
                              ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300 border border-blue-200'
                              : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 border border-emerald-200'
                          }`}>
                            {row.type}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-slate-600 dark:text-slate-400 whitespace-nowrap">
                          {row.owner}
                        </td>
                        <td className="px-4 py-3 text-slate-600 dark:text-slate-400 font-mono text-[11px] max-w-xs">
                          {row.checklist}
                        </td>
                        <td className="px-3 py-3 font-mono text-blue-600 dark:text-blue-400 font-semibold whitespace-nowrap">
                          {row.record_id || <span className="text-slate-400 font-normal">Pending</span>}
                        </td>
                        <td className="px-4 py-3 text-slate-600 dark:text-slate-400 text-[11px] max-w-xs leading-relaxed">
                          {row.exit_criterion}
                        </td>
                        <td className="px-3 py-3 text-center whitespace-nowrap">
                          {row.status === 'done' ? (
                            <span className="px-2 py-0.5 rounded bg-green-50 text-green-700 dark:bg-green-950/60 dark:text-green-300 border border-green-200 text-[10px] font-bold uppercase inline-flex items-center space-x-1">
                              <CheckCircle2 className="w-3 h-3 text-green-600" />
                              <span>DONE</span>
                            </span>
                          ) : row.status === 'failed' ? (
                            <span className="px-2 py-0.5 rounded bg-red-50 text-red-700 dark:bg-red-950/60 dark:text-red-300 border border-red-200 text-[10px] font-bold uppercase inline-flex items-center space-x-1">
                              <XCircle className="w-3 h-3 text-red-600" />
                              <span>FAILED</span>
                            </span>
                          ) : (
                            <span className="px-2 py-0.5 rounded bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300 border border-amber-200 text-[10px] font-bold uppercase inline-flex items-center space-x-1">
                              <Clock className="w-3 h-3 text-amber-600" />
                              <span>PENDING</span>
                            </span>
                          )}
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

      {/* Release Audit History */}
      {selectedRelease?.approval_history && (
        <div className="p-5 rounded-lg bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-sm space-y-2">
          <h4 className="text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider flex items-center space-x-2">
            <Info className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <span>Formal Release Evaluation & Approval Audit Trail</span>
          </h4>
          <div className="p-3 rounded-md bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 font-mono text-[11px] text-slate-700 dark:text-slate-300 whitespace-pre-wrap leading-relaxed">
            {selectedRelease.approval_history}
          </div>
        </div>
      )}

      {/* Approve Release Sign-Off Modal */}
      <Modal
        isOpen={showApproveModal}
        onClose={() => setShowApproveModal(false)}
        title={`Authorize Production Release: ${selectedRelease?.release_code}`}
      >
        <form onSubmit={handleApproveRelease} className="space-y-4 text-xs">
          <div className="p-3.5 rounded-md bg-green-50 dark:bg-green-950/40 border border-green-200 dark:border-green-900 text-green-900 dark:text-green-200">
            <div className="font-semibold flex items-center space-x-1.5 mb-1">
              <ShieldCheck className="w-4 h-4 text-green-700 dark:text-green-400" />
              <span>All 8 Mandatory Quality Gates Cleared</span>
            </div>
            <p className="text-[11px] text-green-800 dark:text-green-300/90 leading-relaxed">
              Zero open Critical/High defects detected. 100% mandatory tests passed with execution evidence. Architecture baselined.
            </p>
          </div>

          <div>
            <label className="block text-slate-700 dark:text-slate-300 font-medium mb-1">Formal Sign-Off Notes</label>
            <textarea
              rows={3}
              required
              value={approvalNotes}
              onChange={(e) => setApprovalNotes(e.target.value)}
              className="w-full px-3 py-2 bg-white dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md text-slate-900 dark:text-slate-100 focus:outline-none focus:ring-1 focus:ring-blue-500 focus:border-blue-500 font-mono text-xs"
              placeholder="e.g. Verified against E-Commerce Zero-Double-Charge quality criteria. Approved for production deploy."
            />
          </div>

          <div className="flex justify-end space-x-2 pt-2">
            <button
              type="button"
              onClick={() => setShowApproveModal(false)}
              className="px-3.5 py-1.5 border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-md text-xs font-medium transition-colors cursor-pointer"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={approving}
              className="px-3.5 py-1.5 rounded-md bg-green-700 hover:bg-green-800 text-white font-medium text-xs shadow-sm transition-colors cursor-pointer"
            >
              {approving ? 'Authorizing...' : 'Authorize Release'}
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
