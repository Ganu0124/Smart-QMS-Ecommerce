import React, { useEffect, useState, useCallback } from 'react';
import { api } from '../api';
import {
  Search,
  Filter,
  ShieldCheck,
  Clock,
  RefreshCw,
  User,
} from 'lucide-react';

interface AuditLogItem {
  id: number;
  qms_id?: string;
  user_id?: number;
  username: string;
  actor?: string;
  role?: string;
  action: string;
  entity_type: string;
  entity?: string;
  entity_id: string;
  change_details?: string;
  before_after_summary?: string;
  timestamp: string;
  time?: string;
}

export const AuditTrailPage: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [entityFilter, setEntityFilter] = useState('');
  const [actionFilter, setActionFilter] = useState('');
  const [roleFilter, setRoleFilter] = useState('');

  const loadAuditLogs = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.getAuditLogs({ limit: 150 });
      setLogs(data);
    } catch (e) {
      console.error('Failed to load audit logs', e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadAuditLogs();
  }, [loadAuditLogs]);

  const filteredLogs = logs.filter((log) => {
    const actorName = log.actor || log.username || '';
    const details = log.before_after_summary || log.change_details || '';
    const qId = log.qms_id || '';
    const entityId = log.entity_id || '';
    const logRole = log.role || '';

    const matchesSearch =
      !search ||
      actorName.toLowerCase().includes(search.toLowerCase()) ||
      entityId.toLowerCase().includes(search.toLowerCase()) ||
      qId.toLowerCase().includes(search.toLowerCase()) ||
      logRole.toLowerCase().includes(search.toLowerCase()) ||
      details.toLowerCase().includes(search.toLowerCase());

    const matchesEntity = !entityFilter || (log.entity || log.entity_type) === entityFilter;
    const matchesAction = !actionFilter || log.action.toUpperCase() === actionFilter.toUpperCase();
    const matchesRole = !roleFilter || (log.role && log.role.toLowerCase() === roleFilter.toLowerCase());

    return matchesSearch && matchesEntity && matchesAction && matchesRole;
  });

  const getActionBadge = (action: string) => {
    const a = action.toUpperCase();
    if (a.includes('APPROV') || a.includes('PASS') || a.includes('BASELINED')) {
      return 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-400 border-emerald-200 dark:border-emerald-900/60';
    }
    if (a.includes('REJECT') || a.includes('FAIL') || a.includes('BLOCK') || a.includes('DELETE')) {
      return 'bg-red-50 dark:bg-red-950/60 text-red-700 dark:text-red-400 border-red-200 dark:border-red-900/60';
    }
    if (a.includes('CREATE') || a.includes('SUBMIT')) {
      return 'bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-400 border-blue-200 dark:border-blue-900/60';
    }
    return 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-xl font-bold tracking-tight text-slate-900 dark:text-slate-100 flex items-center space-x-2">
            <ShieldCheck className="w-5 h-5 text-emerald-600 dark:text-emerald-400" />
            <span>Immutable Audit Trail & Governance Ledger</span>
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Append-only audit logging: tracks actor, role, action, entity, entity ID, before/after summary, and time for every write (uses concepts from ISO 9001 and 21 CFR Part 11; not formally assessed).
          </p>
        </div>
        <button
          onClick={loadAuditLogs}
          className="inline-flex items-center space-x-1.5 px-3 py-1.5 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-md text-xs font-medium text-slate-700 dark:text-slate-300 shadow-sm transition-colors cursor-pointer"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {/* Filters Bar */}
      <div className="flex flex-col lg:flex-row items-center gap-3 bg-white dark:bg-slate-900 p-3 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm text-xs">
        <div className="relative flex-1 w-full">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by ID, actor, role, or change summary..."
            className="w-full bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md pl-8 pr-3 py-1.5 text-xs text-slate-900 dark:text-slate-100 placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2 w-full lg:w-auto">
          <Filter className="w-3.5 h-3.5 text-slate-400" />
          <select
            value={entityFilter}
            onChange={(e) => setEntityFilter(e.target.value)}
            className="bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1.5 text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="">All Entities</option>
            <option value="Requirement">Requirement</option>
            <option value="Review">Review</option>
            <option value="Release">Release</option>
            <option value="Defect">Defect</option>
            <option value="QualityObjective">Quality Objective</option>
            <option value="DevTask">Development Task</option>
            <option value="TestCase">Test Case</option>
            <option value="CAPA">CAPA</option>
            <option value="User">User</option>
            <option value="Project">Project</option>
          </select>
          <select
            value={actionFilter}
            onChange={(e) => setActionFilter(e.target.value)}
            className="bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1.5 text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="">All Actions</option>
            <option value="CREATE">CREATE</option>
            <option value="UPDATE">UPDATE</option>
            <option value="SUBMIT">SUBMIT</option>
            <option value="APPROVE">APPROVE</option>
            <option value="REJECT">REJECT</option>
            <option value="BASELINE">BASELINE</option>
            <option value="GATE_EVALUATION">GATE_EVALUATION</option>
            <option value="RELEASE_APPROVAL">RELEASE_APPROVAL</option>
            <option value="DEFECT_STATUS">DEFECT_STATUS</option>
          </select>
          <select
            value={roleFilter}
            onChange={(e) => setRoleFilter(e.target.value)}
            className="bg-slate-50 dark:bg-slate-950 border border-slate-300 dark:border-slate-700 rounded-md px-2.5 py-1.5 text-xs text-slate-800 dark:text-slate-200 focus:outline-none focus:ring-1 focus:ring-blue-500"
          >
            <option value="">All Roles</option>
            <option value="Administrator">Administrator</option>
            <option value="CEO">CEO</option>
            <option value="CDO">CDO</option>
            <option value="Delivery Head">Delivery Head</option>
            <option value="Project Manager">Project Manager</option>
            <option value="BA Team">BA Team</option>
            <option value="Technical Architect">Technical Architect</option>
            <option value="Test Manager">Test Manager</option>
            <option value="Customer">Customer</option>
            <option value="CCB Member">CCB Member</option>
            <option value="QA Lead">QA Lead</option>
            <option value="Developer">Developer</option>
            <option value="Tester">Tester</option>
          </select>
        </div>
      </div>

      {/* Audit Log Table */}
      {loading ? (
        <div className="text-center py-12 text-slate-400 text-xs">Loading audit records...</div>
      ) : filteredLogs.length === 0 ? (
        <div className="text-center py-16 bg-white dark:bg-slate-900 rounded-lg border border-slate-200 dark:border-slate-800 shadow-sm">
          <ShieldCheck className="w-10 h-10 text-slate-400 mx-auto mb-2" />
          <h3 className="text-sm font-semibold text-slate-800 dark:text-slate-200">No Audit Logs Found</h3>
          <p className="text-xs text-slate-500 max-w-sm mx-auto mt-1">
            No audit records match the current filter criteria.
          </p>
        </div>
      ) : (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-lg overflow-hidden shadow-sm">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-950 text-slate-500 dark:text-slate-400 uppercase tracking-wider text-[11px] font-semibold border-b border-slate-200 dark:border-slate-800">
                <tr>
                  <th className="px-4 py-3">Audit ID</th>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor & Role</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Entity & Target ID</th>
                  <th className="px-4 py-3">Before / After Summary</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {filteredLogs.map((log) => {
                  const actorName = log.actor || log.username || 'SYSTEM';
                  const summary = log.before_after_summary || log.change_details || '—';
                  const entityName = log.entity || log.entity_type;
                  const displayTime = log.time || log.timestamp;
                  return (
                    <tr key={log.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40 transition-colors">
                      <td className="px-4 py-3 font-mono font-bold text-slate-700 dark:text-slate-300 whitespace-nowrap">
                        {log.qms_id || `AUD-${String(log.id).padStart(4, '0')}`}
                      </td>
                      <td className="px-4 py-3 font-mono text-slate-500 whitespace-nowrap">
                        <div className="flex items-center space-x-1.5">
                          <Clock className="w-3.5 h-3.5 text-slate-400" />
                          <span>{new Date(displayTime).toLocaleString()}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-col">
                          <div className="flex items-center space-x-1.5 font-medium text-slate-800 dark:text-slate-200">
                            <User className="w-3 h-3 text-slate-400" />
                            <span>@{actorName}</span>
                          </div>
                          {log.role && (
                            <span className="text-[10px] text-blue-600 dark:text-blue-400 font-medium">
                              {log.role}
                            </span>
                          )}
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-mono font-semibold border ${getActionBadge(log.action)}`}>
                          {log.action}
                        </span>
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex flex-col space-y-0.5">
                          <span className="w-fit px-1.5 py-0.2 rounded bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 font-mono text-[10px] border border-slate-200 dark:border-slate-700">
                            {entityName}
                          </span>
                          <span className="font-mono font-semibold text-blue-700 dark:text-blue-400 text-xs">
                            {log.entity_id}
                          </span>
                        </div>
                      </td>
                      <td className="px-4 py-3 text-slate-600 dark:text-slate-400 max-w-md">
                        <p className="line-clamp-2 leading-relaxed font-mono text-[11px]">{summary}</p>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
