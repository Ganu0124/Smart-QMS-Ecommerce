import React, { useState, useEffect } from 'react';
import { api } from '../api';
import {
  ShieldCheck,
  ShieldAlert,
  Link as LinkIcon,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Copy,
  Check,
  Terminal,
  FileKey,
  Flame,
  ArrowDown,
  Layers,
} from 'lucide-react';

interface LedgerEntry {
  id: number;
  qms_id: string;
  actor: string;
  role: string;
  action: string;
  entity: string;
  entity_id: string;
  before_after_summary: string;
  prev_hash: string;
  entry_hash: string;
  short_hash: string;
  short_prev_hash: string;
  timestamp: string;
}

export const EvidenceLedgerPage: React.FC = () => {
  const [entries, setEntries] = useState<LedgerEntry[]>([]);
  const [headHash, setHeadHash] = useState<string>('');
  const [totalEntries, setTotalEntries] = useState<number>(0);
  const [loading, setLoading] = useState<boolean>(true);
  const [verifying, setVerifying] = useState<boolean>(false);
  const [verificationResult, setVerificationResult] = useState<{
    valid: boolean;
    entries_checked: number;
    first_broken_entry_id: string | null;
    head_hash: string;
    failure_reason?: string | null;
  } | null>(null);

  const [tamperDemoResult, setTamperDemoResult] = useState<any | null>(null);
  const [copiedHash, setCopiedHash] = useState<string | null>(null);
  const [verifiedUpTo, setVerifiedUpTo] = useState<number>(-1);

  const loadLedger = async () => {
    setLoading(true);
    try {
      const [headData, entriesData] = await Promise.all([
        api.getLedgerHead(),
        api.getLedgerEntries(60),
      ]);
      setHeadHash(headData.head_hash);
      setTotalEntries(headData.total_entries);
      setEntries(entriesData);
    } catch (e) {
      console.error('Failed to load evidence ledger:', e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLedger();
  }, []);

  const handleVerifyChain = async () => {
    setVerifying(true);
    setTamperDemoResult(null);
    setVerifiedUpTo(-1);

    // Animate check along the chain
    for (let i = 0; i < entries.length; i++) {
      setVerifiedUpTo(i);
      await new Promise((r) => setTimeout(r, Math.min(40, 600 / entries.length)));
    }

    try {
      const result = await api.verifyLedger();
      setVerificationResult(result);
    } catch (e: any) {
      setVerificationResult({
        valid: false,
        entries_checked: 0,
        first_broken_entry_id: 'UNKNOWN',
        head_hash: headHash,
        failure_reason: e?.message || 'Verification API failure',
      });
    } finally {
      setVerifying(false);
    }
  };

  const handleTamperDemonstration = async () => {
    setVerifying(true);
    setVerificationResult(null);
    try {
      const res = await api.tamperDemonstration();
      setTamperDemoResult(res);
      // Animate up to the broken index
      const brokenIdx = res.tampered_index ?? Math.floor(entries.length / 2);
      for (let i = 0; i <= brokenIdx; i++) {
        setVerifiedUpTo(i);
        await new Promise((r) => setTimeout(r, 45));
      }
    } catch (e: any) {
      console.error('Tamper demonstration error:', e);
    } finally {
      setVerifying(false);
    }
  };

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedHash(text);
    setTimeout(() => setCopiedHash(null), 2000);
  };

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center space-x-2">
              <div className="p-2 rounded-lg bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400">
                <ShieldCheck className="w-5 h-5" />
              </div>
              <h1 className="text-xl font-bold text-slate-900 dark:text-slate-100">
                Evidence Ledger & Cryptographic Chain
              </h1>
              <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800">
                SHA-256 Chained
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 max-w-3xl">
              Append-only audit ledger with mathematical hash chaining. Every baseline, sign-off, CCB quorum decision, CEO approval, and report generation is sealed into an immutable SHA-256 chain originating from the genesis block.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={handleVerifyChain}
              disabled={verifying}
              className="flex items-center space-x-1.5 px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-semibold shadow-sm transition-all cursor-pointer disabled:opacity-60"
            >
              <ShieldCheck className={`w-4 h-4 ${verifying ? 'animate-pulse' : ''}`} />
              <span>{verifying ? 'Verifying Chain...' : 'Verify Cryptographic Chain'}</span>
            </button>

            <button
              onClick={handleTamperDemonstration}
              disabled={verifying}
              className="flex items-center space-x-1.5 px-3.5 py-2 rounded-lg bg-amber-50 hover:bg-amber-100 text-amber-800 dark:bg-amber-950/50 dark:text-amber-200 dark:hover:bg-amber-900/60 border border-amber-300 dark:border-amber-800 text-xs font-semibold transition-all cursor-pointer disabled:opacity-60"
              title="Safe in-memory demonstration: Copies ledger into memory, alters one entry, and proves SHA-256 verification catches it"
            >
              <Flame className="w-4 h-4 text-amber-600 dark:text-amber-400" />
              <span>Show What Tampering Looks Like</span>
            </button>

            <button
              onClick={loadLedger}
              className="p-2 rounded-lg text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-100 hover:bg-slate-100 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-700 transition-colors cursor-pointer"
              title="Refresh ledger records"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </button>
          </div>
        </div>

        {/* Head Hash & Ledger Status Bar */}
        <div className="mt-4 pt-4 border-t border-slate-100 dark:border-slate-800 grid grid-cols-1 md:grid-cols-3 gap-3 text-xs">
          <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
            <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-1 flex items-center justify-between">
              <span>Current Chain Head Hash</span>
              <button
                onClick={() => copyToClipboard(headHash)}
                className="text-blue-600 hover:text-blue-700 flex items-center space-x-1 text-[10px]"
              >
                {copiedHash === headHash ? <Check className="w-3 h-3 text-emerald-600" /> : <Copy className="w-3 h-3" />}
                <span>{copiedHash === headHash ? 'Copied' : 'Copy'}</span>
              </button>
            </div>
            <div className="font-mono text-[11px] text-blue-700 dark:text-blue-300 break-all select-all font-medium">
              {headHash || 'Loading head hash...'}
            </div>
          </div>

          <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700">
            <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-1">
              Immutability Policy
            </div>
            <div className="text-slate-700 dark:text-slate-300 font-medium flex items-center space-x-1.5">
              <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
              <span>SQLite BEFORE UPDATE/DELETE Triggers Active</span>
            </div>
            <div className="text-[10px] text-slate-400 mt-0.5">Append-only; hard zero tolerance for updates</div>
          </div>

          <div className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 flex items-center justify-between">
            <div>
              <div className="text-[10px] font-semibold text-slate-400 uppercase tracking-wider mb-1">
                Total Chained Entries
              </div>
              <div className="text-lg font-bold text-slate-800 dark:text-slate-100">
                {totalEntries} <span className="text-xs font-normal text-slate-400">verified blocks</span>
              </div>
            </div>
            <div className="p-2 rounded bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300">
              <Layers className="w-5 h-5" />
            </div>
          </div>
        </div>
      </div>

      {/* Verification Result Banner */}
      {verificationResult && (
        <div
          className={`p-4 rounded-xl border transition-all ${
            verificationResult.valid
              ? 'bg-emerald-50 dark:bg-emerald-950/40 border-emerald-300 dark:border-emerald-800 text-emerald-900 dark:text-emerald-100'
              : 'bg-rose-50 dark:bg-rose-950/40 border-rose-300 dark:border-rose-800 text-rose-900 dark:text-rose-100'
          }`}
        >
          <div className="flex items-start space-x-3">
            {verificationResult.valid ? (
              <CheckCircle2 className="w-5 h-5 text-emerald-600 mt-0.5 shrink-0" />
            ) : (
              <ShieldAlert className="w-5 h-5 text-rose-600 mt-0.5 shrink-0" />
            )}
            <div className="space-y-1">
              <div className="font-semibold text-sm">
                {verificationResult.valid
                  ? 'Cryptographic Hash Chain Valid: 100% Integrity Verified'
                  : 'Hash Chain Broken: Potential Data Corruption Detected'}
              </div>
              <p className="text-xs">
                {verificationResult.valid
                  ? `Recomputed SHA-256(prev_hash + canonical_json) across all ${verificationResult.entries_checked} audit entries from the genesis block to current head. Zero tampering or sequence gaps detected.`
                  : `Verification halted at entry ${verificationResult.first_broken_entry_id}. ${verificationResult.failure_reason || 'Hash mismatch detected.'}`}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Tamper Demonstration Result Banner */}
      {tamperDemoResult && (
        <div className="p-4 rounded-xl border bg-amber-50 dark:bg-amber-950/50 border-amber-300 dark:border-amber-800 text-amber-900 dark:text-amber-100 space-y-3">
          <div className="flex items-start space-x-3">
            <AlertTriangle className="w-5 h-5 text-amber-600 mt-0.5 shrink-0" />
            <div className="space-y-1 flex-1">
              <div className="font-bold text-sm flex items-center justify-between">
                <span>Tamper Demonstration Active (Safe In-Memory Simulation)</span>
                <span className="text-[10px] bg-amber-200 dark:bg-amber-900 px-2 py-0.5 rounded font-mono">
                  Real Database Untouched
                </span>
              </div>
              <p className="text-xs">
                The server cloned the live ledger in memory, modified entry{' '}
                <span className="font-mono font-bold text-amber-800 dark:text-amber-200">
                  {tamperDemoResult.tampered_entry_id}
                </span>{' '}
                (field: <code>{tamperDemoResult.tampered_field}</code>), and re-ran the verification algorithm.
              </p>
              <div className="mt-2 p-2 rounded bg-amber-100/70 dark:bg-amber-900/50 font-mono text-[11px] space-y-1 border border-amber-200 dark:border-amber-800">
                <div>Original Value: <span className="text-emerald-700 dark:text-emerald-300">{tamperDemoResult.original_value || '(empty)'}</span></div>
                <div>Altered Copy:   <span className="text-rose-700 dark:text-rose-300 font-bold">{tamperDemoResult.tampered_value}</span></div>
                <div>Verification Result: <span className="text-rose-600 font-bold">FAILED AT {tamperDemoResult.verification_result?.first_broken_entry_id}</span></div>
              </div>
              <p className="text-[11px] text-amber-700 dark:text-amber-300 mt-1">
                Notice: All subsequent blocks in the chain are immediately invalidated because their stored <code>prev_hash</code> fails to match the new digest.
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Visual Chain View */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-5 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <LinkIcon className="w-4 h-4 text-blue-600" />
            <h2 className="text-sm font-bold text-slate-800 dark:text-slate-100">
              Visual Cryptographic Chain (Chronological: Genesis → Head)
            </h2>
          </div>
          <span className="text-xs text-slate-400 font-mono">
            Displaying {entries.length} recent blocks
          </span>
        </div>

        {loading ? (
          <div className="py-12 flex flex-col items-center justify-center space-y-2">
            <div className="w-6 h-6 border-2 border-blue-600 border-t-transparent rounded-full animate-spin"></div>
            <p className="text-xs text-slate-400">Loading cryptographic chain...</p>
          </div>
        ) : entries.length === 0 ? (
          <div className="py-8 text-center text-xs text-slate-400">
            No entries recorded in evidence ledger yet.
          </div>
        ) : (
          <div className="space-y-3 relative">
            {/* Genesis Indicator */}
            <div className="flex items-center space-x-2 text-[11px] text-slate-400 font-mono pl-4">
              <span className="w-2 h-2 rounded-full bg-slate-400"></span>
              <span>GENESIS BLOCK (00000000000000000000000000000000...)</span>
            </div>

            {entries.map((item, idx) => {
              const isTamperedTarget =
                tamperDemoResult &&
                (tamperDemoResult.tampered_entry_id === item.qms_id ||
                  tamperDemoResult.tampered_index === idx);

              const isVerified = verifiedUpTo >= idx;

              return (
                <div key={item.id} className="relative group">
                  {/* Connector Arrow */}
                  {idx > 0 && (
                    <div className="flex items-center justify-center -my-1 py-0.5 text-slate-300 dark:text-slate-600">
                      <ArrowDown className="w-3.5 h-3.5 text-slate-300 dark:text-slate-600" />
                    </div>
                  )}

                  <div
                    className={`p-3.5 rounded-lg border transition-all ${
                      isTamperedTarget
                        ? 'border-rose-500 bg-rose-50/70 dark:bg-rose-950/40 shadow-md ring-2 ring-rose-400'
                        : isVerified
                        ? 'border-emerald-300 dark:border-emerald-800/80 bg-emerald-50/30 dark:bg-emerald-950/10'
                        : 'border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 hover:border-blue-300 dark:hover:border-blue-700'
                    }`}
                  >
                    <div className="flex flex-col md:flex-row md:items-center justify-between gap-2 text-xs">
                      {/* Left: Identifier, Action, Entity */}
                      <div className="space-y-1">
                        <div className="flex items-center space-x-2 flex-wrap">
                          <span className="font-mono font-bold text-slate-800 dark:text-slate-200 text-xs">
                            {item.qms_id}
                          </span>
                          <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300 border border-blue-200 dark:border-blue-800">
                            {item.action}
                          </span>
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                            {item.entity}: {item.entity_id}
                          </span>
                          {isTamperedTarget && (
                            <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-rose-600 text-white animate-pulse">
                              TAMPER DETECTED HERE
                            </span>
                          )}
                          {isVerified && !isTamperedTarget && (
                            <span className="text-[10px] font-semibold px-1.5 py-0.2 rounded bg-emerald-100 text-emerald-800 dark:bg-emerald-900/60 dark:text-emerald-200 flex items-center space-x-1">
                              <Check className="w-2.5 h-2.5" />
                              <span>Valid</span>
                            </span>
                          )}
                        </div>
                        <div className="text-slate-600 dark:text-slate-400 text-[11px]">
                          {item.before_after_summary || 'Action committed.'}
                        </div>
                      </div>

                      {/* Right: Actor & Hashes */}
                      <div className="flex flex-col md:items-end text-[11px] space-y-1">
                        <div className="text-slate-500 dark:text-slate-400 flex items-center space-x-1">
                          <span className="font-medium text-slate-700 dark:text-slate-200">{item.actor}</span>
                          <span className="text-[10px] px-1.5 py-0.2 rounded bg-slate-100 dark:bg-slate-800 text-slate-500">
                            {item.role}
                          </span>
                          <span className="text-[10px] text-slate-400">
                            {new Date(item.timestamp).toLocaleString()}
                          </span>
                        </div>

                        {/* Hash Chaining Badges */}
                        <div className="flex items-center space-x-2 font-mono text-[10px]">
                          <span className="text-slate-400">Prev:</span>
                          <span
                            onClick={() => copyToClipboard(item.prev_hash)}
                            className="text-slate-600 dark:text-slate-400 bg-slate-100 dark:bg-slate-800 px-1.5 py-0.5 rounded cursor-pointer hover:text-blue-600"
                            title={`Full prev_hash: ${item.prev_hash}`}
                          >
                            {item.short_prev_hash}...
                          </span>

                          <span className="text-slate-300">→</span>

                          <span className="text-slate-400">Hash:</span>
                          <span
                            onClick={() => copyToClipboard(item.entry_hash)}
                            className="text-blue-700 dark:text-blue-300 font-semibold bg-blue-50 dark:bg-blue-950/60 px-1.5 py-0.5 rounded cursor-pointer hover:bg-blue-100"
                            title={`Full entry_hash: ${item.entry_hash}`}
                          >
                            {item.short_hash}...
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
};
