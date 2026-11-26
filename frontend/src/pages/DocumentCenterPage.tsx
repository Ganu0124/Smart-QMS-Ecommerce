import React, { useState, useEffect, useMemo } from 'react';
import {
  FileText,
  FileDown,
  Upload,
  FileUp,
  Search,
  Filter,
  RefreshCw,
  Eye,
  Trash2,
  CheckCircle,
  AlertTriangle,
  XCircle,
  Clock,
  Shield,
  Layers,
  ChevronDown,
  X,
  Database,
  ExternalLink,
  BookOpen,
} from 'lucide-react';
import { api } from '../api';
import type { DocumentRecord, DocumentVersion, CSVImportPreview } from '../types';

export const DocumentCenterPage: React.FC = () => {
  const [documents, setDocuments] = useState<DocumentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [activeTab, setActiveTab] = useState<'all' | 'word_report' | 'csv_export' | 'uploaded_document' | 'archived'>('all');
  const [selectedModule, setSelectedModule] = useState<string>('all');

  // Modals state
  const [showWordModal, setShowWordModal] = useState(false);
  const [showCSVModal, setShowCSVModal] = useState(false);
  const [showUploadModal, setShowUploadModal] = useState(false);
  const [showImportModal, setShowImportModal] = useState(false);
  const [previewDoc, setPreviewDoc] = useState<DocumentRecord | null>(null);
  const [previewData, setPreviewData] = useState<any>(null);
  const [versionsDoc, setVersionsDoc] = useState<DocumentRecord | null>(null);
  const [versionsList, setVersionsList] = useState<DocumentVersion[]>([]);

  // Generation forms
  const [generating, setGenerating] = useState(false);
  const [wordForm, setWordForm] = useState({
    report_type: 'release_readiness',
    title: '',
    notes: '',
  });
  const [csvForm, setCsvForm] = useState({
    module: 'defects',
    status: '',
    category: '',
    limit: 100,
    title: '',
  });
  const [uploadForm, setUploadForm] = useState<{
    file: File | null;
    title: string;
    module: string;
    document_type: string;
  }>({
    file: null,
    title: '',
    module: 'general',
    document_type: 'uploaded_document',
  });

  // Import wizard state
  const [importModule, setImportModule] = useState('requirements');
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importPreview, setImportPreview] = useState<CSVImportPreview | null>(null);
  const [importing, setImporting] = useState(false);
  const [importResult, setImportResult] = useState<any>(null);

  const fetchDocuments = async () => {
    setLoading(true);
    setError(null);
    try {
      const docs = await api.getDocuments({
        document_type: activeTab === 'archived' ? undefined : (activeTab === 'all' ? undefined : activeTab),
        module: selectedModule === 'all' ? undefined : selectedModule,
        status: activeTab === 'archived' ? 'archived' : undefined,
      });
      setDocuments(docs);
    } catch (err: any) {
      setError(err?.message || 'Failed to fetch documents from server');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, [activeTab, selectedModule]);

  const filteredDocs = useMemo(() => {
    return documents.filter((doc) => {
      const q = search.toLowerCase();
      return (
        doc.title.toLowerCase().includes(q) ||
        doc.doc_code.toLowerCase().includes(q) ||
        doc.file_name.toLowerCase().includes(q) ||
        (doc.qms_id && doc.qms_id.toLowerCase().includes(q)) ||
        doc.module.toLowerCase().includes(q)
      );
    });
  }, [documents, search]);

  const handleGenerateWord = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const res = await api.exportWord({
        report_type: wordForm.report_type,
        title: wordForm.title || undefined,
        notes: wordForm.notes || undefined,
      });
      setShowWordModal(false);
      setWordForm({ report_type: 'release_readiness', title: '', notes: '' });
      await fetchDocuments();
      if (res && res.id) {
        await api.downloadBlobFile(api.getDocumentDownloadUrl(res.id), res.file_name);
      }
    } catch (err: any) {
      alert(`Word generation error: ${err.message}`);
    } finally {
      setGenerating(false);
    }
  };

  const handleGenerateCSV = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const res = await api.exportCSV({
        module: csvForm.module,
        status: csvForm.status || undefined,
        category: csvForm.category || undefined,
        limit: Number(csvForm.limit) || undefined,
        title: csvForm.title || undefined,
      });
      setShowCSVModal(false);
      setCsvForm({ module: 'defects', status: '', category: '', limit: 100, title: '' });
      await fetchDocuments();
      if (res && res.id) {
        await api.downloadBlobFile(api.getDocumentDownloadUrl(res.id), res.file_name);
      }
    } catch (err: any) {
      alert(`CSV export error: ${err.message}`);
    } finally {
      setGenerating(false);
    }
  };

  const handleUploadSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!uploadForm.file) {
      alert('Please select a file to upload');
      return;
    }
    setGenerating(true);
    try {
      const fd = new FormData();
      fd.append('file', uploadForm.file);
      fd.append('title', uploadForm.title || uploadForm.file.name);
      fd.append('module', uploadForm.module);
      fd.append('document_type', uploadForm.document_type);
      await api.uploadDocument(fd);
      setShowUploadModal(false);
      setUploadForm({ file: null, title: '', module: 'general', document_type: 'uploaded_document' });
      await fetchDocuments();
    } catch (err: any) {
      alert(`Upload error: ${err.message}`);
    } finally {
      setGenerating(false);
    }
  };

  const handleOpenPreview = async (doc: DocumentRecord) => {
    setPreviewDoc(doc);
    setPreviewData(null);
    try {
      const res = await api.getDocumentPreview(doc.id);
      setPreviewData(res);
    } catch (err: any) {
      setPreviewData({ type: 'error', message: err.message });
    }
  };

  const handleOpenVersions = async (doc: DocumentRecord) => {
    setVersionsDoc(doc);
    setVersionsList([]);
    try {
      const v = await api.getDocumentVersions(doc.id);
      setVersionsList(v);
    } catch (err: any) {
      console.error(err);
    }
  };

  const handleArchive = async (doc: DocumentRecord) => {
    if (!confirm(`Are you sure you want to archive document '${doc.title}'?`)) return;
    try {
      await api.archiveDocument(doc.id);
      await fetchDocuments();
    } catch (err: any) {
      alert(`Archive error: ${err.message}`);
    }
  };

  const handleImportPreview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!importFile) {
      alert('Please choose a CSV file to inspect');
      return;
    }
    setImporting(true);
    setImportPreview(null);
    setImportResult(null);
    try {
      const fd = new FormData();
      fd.append('file', importFile);
      fd.append('module', importModule);
      const res = await api.previewCSVImport(fd);
      setImportPreview(res);
    } catch (err: any) {
      alert(`Preview error: ${err.message}`);
    } finally {
      setImporting(false);
    }
  };

  const handleImportCommit = async (dryRun = false) => {
    if (!importPreview || !importPreview.preview_rows.length) return;
    setImporting(true);
    try {
      const res = await api.commitCSVImport({
        module: importModule,
        rows: importPreview.preview_rows,
        dry_run: dryRun,
      });
      setImportResult(res);
      if (!dryRun) {
        await fetchDocuments();
      }
    } catch (err: any) {
      alert(`Commit error: ${err.message}`);
    } finally {
      setImporting(false);
    }
  };

  const formatBytes = (bytes: number) => {
    if (bytes === 0) return '0 B';
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(1)) + ' ' + sizes[i];
  };

  return (
    <div className="space-y-6">
      {/* Top Header Banner */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl p-6 shadow-xs">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <div className="flex items-center space-x-2">
              <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300">
                ISO 9001 / IEEE 829 Governance
              </span>
              <span className="text-xs text-slate-400">Strict Cryptographic Audit Attestation</span>
            </div>
            <h1 className="text-2xl font-bold text-slate-900 dark:text-white mt-1">
              Document Management & Download Center
            </h1>
            <p className="text-sm text-slate-500 dark:text-slate-400 mt-1 max-w-3xl">
              Centralized repository for generating, exporting, inspecting, and archiving audit-ready Microsoft Word (.docx) reports,
              full-spectrum CSV datasets with cryptographic ledger headers, and bulk bidirectional import wizards.
            </p>
          </div>

          {/* Quick Action Buttons */}
          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setShowWordModal(true)}
              className="inline-flex items-center px-3.5 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium shadow-xs transition-colors"
            >
              <FileText className="w-4 h-4 mr-1.5" />
              Generate Word (.docx)
            </button>
            <button
              onClick={() => setShowCSVModal(true)}
              className="inline-flex items-center px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium shadow-xs transition-colors"
            >
              <FileDown className="w-4 h-4 mr-1.5" />
              Export CSV
            </button>
            <button
              onClick={() => setShowImportModal(true)}
              className="inline-flex items-center px-3.5 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-medium shadow-xs transition-colors"
            >
              <FileUp className="w-4 h-4 mr-1.5" />
              Import CSV
            </button>
            <button
              onClick={() => setShowUploadModal(true)}
              className="inline-flex items-center px-3.5 py-2 rounded-lg border border-slate-300 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-medium transition-colors"
            >
              <Upload className="w-4 h-4 mr-1.5" />
              Upload Document
            </button>
          </div>
        </div>

        {/* Master Deliverables Fast Access Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3 mt-5 pt-5 border-t border-slate-100 dark:border-slate-800">
          <div className="p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-700 flex items-center justify-between">
            <div>
              <div className="text-[11px] font-semibold text-blue-600 dark:text-blue-400 uppercase tracking-wider">
                Phase Deliverable 1
              </div>
              <div className="text-xs font-bold text-slate-800 dark:text-slate-200">gap_tracker.csv</div>
              <div className="text-[10px] text-slate-400">15-Module Gap Audit & Traceability</div>
            </div>
            <button
              onClick={() => {
                setCsvForm({ module: 'requirements', status: '', category: '', limit: 100, title: 'Gap Audit Tracker' });
                setShowCSVModal(true);
              }}
              className="p-1.5 text-blue-600 hover:bg-blue-50 dark:hover:bg-blue-900/30 rounded"
              title="Export gap_tracker.csv"
            >
              <FileDown className="w-4 h-4" />
            </button>
          </div>

          <div className="p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-700 flex items-center justify-between">
            <div>
              <div className="text-[11px] font-semibold text-emerald-600 dark:text-emerald-400 uppercase tracking-wider">
                Phase Deliverable 2
              </div>
              <div className="text-xs font-bold text-slate-800 dark:text-slate-200">test_execution_summary.csv</div>
              <div className="text-[10px] text-slate-400">IEEE 829 Verification Executions</div>
            </div>
            <button
              onClick={() => {
                setCsvForm({ module: 'test_executions', status: '', category: '', limit: 100, title: 'Test Execution Summary' });
                setShowCSVModal(true);
              }}
              className="p-1.5 text-emerald-600 hover:bg-emerald-50 dark:hover:bg-emerald-900/30 rounded"
              title="Export test_execution_summary.csv"
            >
              <FileDown className="w-4 h-4" />
            </button>
          </div>

          <div className="p-3 bg-slate-50 dark:bg-slate-800/50 rounded-lg border border-slate-200 dark:border-slate-700 flex items-center justify-between">
            <div>
              <div className="text-[11px] font-semibold text-indigo-600 dark:text-indigo-400 uppercase tracking-wider">
                Phase Deliverable 3
              </div>
              <div className="text-xs font-bold text-slate-800 dark:text-slate-200">ShopAssure_QMS_Technical_Report.docx</div>
              <div className="text-[10px] text-slate-400">Full 18-Section Technical Dossier</div>
            </div>
            <button
              onClick={() => {
                setWordForm({ report_type: 'complete_qms', title: 'ShopAssure QMS Technical Report', notes: 'Master Technical & Governance Completion Dossier' });
                setShowWordModal(true);
              }}
              className="p-1.5 text-indigo-600 hover:bg-indigo-50 dark:hover:bg-indigo-900/30 rounded"
              title="Generate Technical Report DOCX"
            >
              <FileText className="w-4 h-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Tabs & Search Filter Controls */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 bg-white dark:bg-slate-900 p-3 rounded-xl border border-slate-200 dark:border-slate-800">
        <div className="flex items-center space-x-1 overflow-x-auto pb-1 md:pb-0">
          {[
            { id: 'all', label: 'All Documents' },
            { id: 'word_report', label: 'Word (.docx)' },
            { id: 'csv_export', label: 'CSV Exports' },
            { id: 'uploaded_document', label: 'Uploads' },
            { id: 'archived', label: 'Archived' },
          ].map((tab) => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id as any)}
              className={`px-3 py-1.5 text-xs font-medium rounded-lg whitespace-nowrap transition-colors ${
                activeTab === tab.id
                  ? 'bg-blue-50 text-blue-700 dark:bg-blue-900/40 dark:text-blue-300'
                  : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>

        <div className="flex items-center space-x-2">
          {/* Module Filter */}
          <select
            value={selectedModule}
            onChange={(e) => setSelectedModule(e.target.value)}
            className="px-2.5 py-1.5 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-700 dark:text-slate-300"
          >
            <option value="all">All Modules</option>
            <option value="requirements">Requirements</option>
            <option value="rtm">Traceability (RTM)</option>
            <option value="tests">Tests</option>
            <option value="test_executions">Test Executions</option>
            <option value="defects">Defects</option>
            <option value="non_conformances">Non-Conformances</option>
            <option value="capa">CAPA</option>
            <option value="reviews">Reviews</option>
            <option value="releases">Releases</option>
            <option value="risks">Risks</option>
            <option value="metrics">Metrics</option>
            <option value="audit_logs">Audit Logs</option>
          </select>

          {/* Search Input */}
          <div className="relative">
            <Search className="w-3.5 h-3.5 absolute left-2.5 top-2.5 text-slate-400" />
            <input
              type="text"
              placeholder="Search documents..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="pl-8 pr-3 py-1.5 text-xs bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200 placeholder-slate-400 w-48 md:w-64"
            />
          </div>

          <button
            onClick={fetchDocuments}
            className="p-1.5 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {/* Document Records Table */}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl overflow-hidden shadow-xs">
        {loading ? (
          <div className="py-12 flex flex-col items-center justify-center text-slate-400">
            <div className="w-6 h-6 border-2 border-blue-600 border-t-transparent rounded-full animate-spin mb-2" />
            <span className="text-xs">Loading documents...</span>
          </div>
        ) : error ? (
          <div className="p-6 text-center text-red-600 text-xs">{error}</div>
        ) : filteredDocs.length === 0 ? (
          <div className="py-12 text-center text-slate-400 text-xs">
            No documents found matching the selected filter criteria.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 text-slate-600 dark:text-slate-400 font-semibold uppercase tracking-wider text-[10px]">
                  <th className="py-3 px-4">Identifier / Code</th>
                  <th className="py-3 px-4">Document Title</th>
                  <th className="py-3 px-4">Type</th>
                  <th className="py-3 px-4">Module</th>
                  <th className="py-3 px-4">File Size</th>
                  <th className="py-3 px-4">Author</th>
                  <th className="py-3 px-4">Generated / Date</th>
                  <th className="py-3 px-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {filteredDocs.map((doc) => {
                  const isWord = doc.document_type === 'word_report';
                  const isCSV = doc.document_type === 'csv_export';
                  return (
                    <tr
                      key={doc.id}
                      className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40 transition-colors"
                    >
                      <td className="py-3 px-4">
                        <div className="font-mono font-medium text-slate-900 dark:text-white">
                          {doc.doc_code}
                        </div>
                        {doc.qms_id && (
                          <div className="text-[10px] text-blue-600 dark:text-blue-400 font-mono">
                            {doc.qms_id}
                          </div>
                        )}
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-medium text-slate-800 dark:text-slate-200">
                          {doc.title}
                        </div>
                        <div className="text-[11px] text-slate-400 truncate max-w-xs">
                          {doc.file_name}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <span
                          className={`inline-flex items-center px-2 py-0.5 rounded text-[10px] font-medium ${
                            isWord
                              ? 'bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300'
                              : isCSV
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300'
                              : 'bg-purple-100 text-purple-800 dark:bg-purple-900/40 dark:text-purple-300'
                          }`}
                        >
                          {isWord ? 'Word Report' : isCSV ? 'CSV Export' : 'Upload'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-slate-600 dark:text-slate-400 capitalize">
                        {doc.module.replace('_', ' ')}
                      </td>
                      <td className="py-3 px-4 text-slate-500 font-mono">
                        {formatBytes(doc.file_size_bytes)}
                      </td>
                      <td className="py-3 px-4 text-slate-600 dark:text-slate-300">
                        {doc.author_name || 'System QA'}
                      </td>
                      <td className="py-3 px-4 text-slate-500">
                        {new Date(doc.created_at).toLocaleDateString()}{' '}
                        <span className="text-[10px] text-slate-400">
                          {new Date(doc.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end space-x-1.5">
                          {/* Download Button */}
                          <a
                            href={api.getDocumentDownloadUrl(doc.id)}
                            download={doc.file_name}
                            onClick={async (e) => {
                              try {
                                e.preventDefault();
                                await api.downloadBlobFile(api.getDocumentDownloadUrl(doc.id), doc.file_name);
                              } catch (err: any) {
                                console.error('Blob download fallback', err);
                                window.location.href = api.getDocumentDownloadUrl(doc.id);
                              }
                            }}
                            className="p-1.5 text-blue-600 hover:bg-blue-50 dark:hover:bg-blue-900/40 rounded transition-colors"
                            title={`Download ${doc.file_name}`}
                          >
                            <FileDown className="w-4 h-4" />
                          </a>

                          {/* Preview Button */}
                          <button
                            onClick={() => handleOpenPreview(doc)}
                            className="p-1.5 text-slate-600 hover:bg-slate-100 dark:hover:bg-slate-800 rounded transition-colors"
                            title="Preview file contents"
                          >
                            <Eye className="w-4 h-4" />
                          </button>

                          {/* Revisions History */}
                          <button
                            onClick={() => handleOpenVersions(doc)}
                            className="p-1.5 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 rounded transition-colors"
                            title="View versions"
                          >
                            <Clock className="w-4 h-4" />
                          </button>

                          {/* Soft Delete */}
                          {doc.status !== 'archived' && (
                            <button
                              onClick={() => handleArchive(doc)}
                              className="p-1.5 text-red-500 hover:bg-red-50 dark:hover:bg-red-900/30 rounded transition-colors"
                              title="Archive document"
                            >
                              <Trash2 className="w-4 h-4" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* ───────────────────────────────────────────────────────────── */}
      {/* 1. Modal: Generate Word (.docx) Report                         */}
      {/* ───────────────────────────────────────────────────────────── */}
      {showWordModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-lg w-full p-6 shadow-xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center">
                <FileText className="w-5 h-5 mr-2 text-blue-600" />
                Generate Formal Microsoft Word Report
              </h3>
              <button
                onClick={() => setShowWordModal(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleGenerateWord} className="space-y-4 mt-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Report Specification (18 Standards-Aligned Types)
                </label>
                <select
                  value={wordForm.report_type}
                  onChange={(e) => setWordForm({ ...wordForm, report_type: e.target.value })}
                  className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                >
                  <option value="release_readiness">Release Readiness & Gate Verification (REL-2026.01-RC1)</option>
                  <option value="quality_plan">Software Quality Assurance Plan (SQAP)</option>
                  <option value="test_plan">Master Test Strategy & Test Plan (IEEE 829)</option>
                  <option value="test_report">Test Execution Summary & Verification Report</option>
                  <option value="requirements_spec">Software Requirements Specification (SRS)</option>
                  <option value="rtm_report">Requirements Traceability Matrix (RTM)</option>
                  <option value="defect_report">Defect Log & Severity Taxonomy Report</option>
                  <option value="nc_report">Non-Conformance (NC) Register</option>
                  <option value="capa_report">Corrective & Preventive Action (CAPA) Dossier</option>
                  <option value="rca_report">Root Cause Analysis (RCA) & 5-Whys Log</option>
                  <option value="review_report">Formal Technical Review (FTR) Log</option>
                  <option value="release_approval">Release Approval Certificate & Sign-Off</option>
                  <option value="audit_report">Quality Audit Trail & Cryptographic Ledger</option>
                  <option value="risk_report">Failure Mode & Risk Management Register</option>
                  <option value="progress_report">Quality Progress & Milestone S-Curve</option>
                  <option value="management_review">Management Review & Quality Performance</option>
                  <option value="phase_completion">Phase 7 Technical Completion Report</option>
                  <option value="complete_qms">Comprehensive Integrated QMS Master Dossier</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Custom Title (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. Master Release Verification Assessment"
                  value={wordForm.title}
                  onChange={(e) => setWordForm({ ...wordForm, title: e.target.value })}
                  className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Executive Context / Scope Notes (Optional)
                </label>
                <textarea
                  rows={3}
                  placeholder="Additional context or audit observations to include in the executive summary..."
                  value={wordForm.notes}
                  onChange={(e) => setWordForm({ ...wordForm, notes: e.target.value })}
                  className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                />
              </div>

              <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowWordModal(false)}
                  className="px-3.5 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={generating}
                  className="px-4 py-1.5 text-xs rounded-lg bg-blue-600 hover:bg-blue-700 text-white font-medium flex items-center disabled:opacity-50"
                >
                  {generating && <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1.5" />}
                  Generate .DOCX Report
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ───────────────────────────────────────────────────────────── */}
      {/* 2. Modal: Export CSV Dataset                                   */}
      {/* ───────────────────────────────────────────────────────────── */}
      {showCSVModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-lg w-full p-6 shadow-xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center">
                <FileDown className="w-5 h-5 mr-2 text-emerald-600" />
                Export QMS Data to CSV (15 Modules)
              </h3>
              <button
                onClick={() => setShowCSVModal(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleGenerateCSV} className="space-y-4 mt-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Target QMS Module
                </label>
                <select
                  value={csvForm.module}
                  onChange={(e) => setCsvForm({ ...csvForm, module: e.target.value })}
                  className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                >
                  <option value="requirements">Requirements Repository (REQ)</option>
                  <option value="rtm">Requirements Traceability Matrix (RTM)</option>
                  <option value="tests">Test Cases & Test Suites (TC)</option>
                  <option value="test_executions">Test Executions & Results</option>
                  <option value="defects">Defect Log & Life Cycle (DEF)</option>
                  <option value="defect_taxonomy">Defect Taxonomy & Sub-Types</option>
                  <option value="non_conformances">Non-Conformance Register (NC)</option>
                  <option value="capa">Corrective & Preventive Actions (CAPA)</option>
                  <option value="reviews">Technical Reviews (FTR)</option>
                  <option value="milestone_reviews">Milestone Reviews & Gates</option>
                  <option value="releases">Releases & Quality Gates</option>
                  <option value="risks">Risk Assessments & RPN (RSK)</option>
                  <option value="metrics">Quality Objectives & Metrics</option>
                  <option value="audit_logs">Append-Only Audit Logs & Hashes</option>
                  <option value="reports">Generated Document Index</option>
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Status Filter (Optional)
                  </label>
                  <input
                    type="text"
                    placeholder="e.g. Open, Verified, Blocked"
                    value={csvForm.status}
                    onChange={(e) => setCsvForm({ ...csvForm, status: e.target.value })}
                    className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Max Rows Limit
                  </label>
                  <input
                    type="number"
                    value={csvForm.limit}
                    onChange={(e) => setCsvForm({ ...csvForm, limit: Number(e.target.value) })}
                    className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                  />
                </div>
              </div>

              <div className="p-3 bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800 rounded-lg text-[11px] text-emerald-800 dark:text-emerald-300">
                Notice: All exported CSVs include an immutable cryptographic governance verification block with the SHA-256 ledger head hash.
              </div>

              <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowCSVModal(false)}
                  className="px-3.5 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={generating}
                  className="px-4 py-1.5 text-xs rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-medium flex items-center disabled:opacity-50"
                >
                  {generating && <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1.5" />}
                  Export CSV
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ───────────────────────────────────────────────────────────── */}
      {/* 3. Modal: Upload Document                                      */}
      {/* ───────────────────────────────────────────────────────────── */}
      {showUploadModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-lg w-full p-6 shadow-xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center">
                <Upload className="w-5 h-5 mr-2 text-purple-600" />
                Upload Document to Repository
              </h3>
              <button
                onClick={() => setShowUploadModal(false)}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleUploadSubmit} className="space-y-4 mt-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  File (.csv, .docx, .pdf, .txt, .json, .xlsx up to 15MB)
                </label>
                <input
                  type="file"
                  required
                  accept=".csv,.docx,.pdf,.txt,.json,.xlsx"
                  onChange={(e) => {
                    const f = e.target.files?.[0] || null;
                    setUploadForm({
                      ...uploadForm,
                      file: f,
                      title: uploadForm.title || (f ? f.name.replace(/\.[^/.]+$/, '') : ''),
                    });
                  }}
                  className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Document Title
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Third-Party Payment Gateway API Compliance"
                  value={uploadForm.title}
                  onChange={(e) => setUploadForm({ ...uploadForm, title: e.target.value })}
                  className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Module Category
                </label>
                <select
                  value={uploadForm.module}
                  onChange={(e) => setUploadForm({ ...uploadForm, module: e.target.value })}
                  className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                >
                  <option value="general">General Quality Governance</option>
                  <option value="requirements">Requirements</option>
                  <option value="tests">Verification & Tests</option>
                  <option value="defects">Defect Investigation</option>
                  <option value="reviews">Review Audit Evidence</option>
                  <option value="releases">Release Certifications</option>
                </select>
              </div>

              <div className="pt-3 border-t border-slate-100 dark:border-slate-800 flex justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setShowUploadModal(false)}
                  className="px-3.5 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 text-slate-600 dark:text-slate-400 hover:bg-slate-100"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={generating}
                  className="px-4 py-1.5 text-xs rounded-lg bg-purple-600 hover:bg-purple-700 text-white font-medium flex items-center disabled:opacity-50"
                >
                  {generating && <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1.5" />}
                  Upload & Secure
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* ───────────────────────────────────────────────────────────── */}
      {/* 4. Modal: CSV Import Wizard (Validation, Duplicate & Commit)  */}
      {/* ───────────────────────────────────────────────────────────── */}
      {showImportModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-2xl w-full p-6 shadow-xl max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center">
                <FileUp className="w-5 h-5 mr-2 text-indigo-600" />
                CSV Data Import Engine (2-Stage Validation)
              </h3>
              <button
                onClick={() => {
                  setShowImportModal(false);
                  setImportPreview(null);
                  setImportResult(null);
                }}
                className="text-slate-400 hover:text-slate-600"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Step 1: Select Module & File */}
            <form onSubmit={handleImportPreview} className="space-y-4 mt-4">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Destination Module
                  </label>
                  <select
                    value={importModule}
                    onChange={(e) => {
                      setImportModule(e.target.value);
                      setImportPreview(null);
                      setImportResult(null);
                    }}
                    className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                  >
                    <option value="requirements">Requirements (REQ)</option>
                    <option value="tests">Test Cases (TC)</option>
                    <option value="defects">Defects (DEF)</option>
                    <option value="non_conformances">Non-Conformances (NC)</option>
                    <option value="risks">Risk Assessments (RSK)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    CSV File
                  </label>
                  <input
                    type="file"
                    required
                    accept=".csv"
                    onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                    className="w-full text-xs p-2 bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 rounded-lg text-slate-800 dark:text-slate-200"
                  />
                </div>
              </div>

              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={importing || !importFile}
                  className="px-4 py-1.5 text-xs rounded-lg bg-indigo-600 hover:bg-indigo-700 text-white font-medium flex items-center disabled:opacity-50"
                >
                  {importing && <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1.5" />}
                  Inspect & Validate File
                </button>
              </div>
            </form>

            {/* Step 2: Validation Preview Report */}
            {importPreview && (
              <div className="mt-5 pt-5 border-t border-slate-100 dark:border-slate-800 space-y-4">
                <div className="flex items-center justify-between">
                  <h4 className="text-xs font-bold text-slate-800 dark:text-slate-200">
                    Pre-Flight Validation Assessment
                  </h4>
                  <div className="flex items-center space-x-2">
                    <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-blue-100 text-blue-800 dark:bg-blue-900/40 dark:text-blue-300">
                      Total: {importPreview.total_rows}
                    </span>
                    <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-emerald-100 text-emerald-800 dark:bg-emerald-900/40 dark:text-emerald-300">
                      Valid: {importPreview.valid_rows_count}
                    </span>
                    {importPreview.invalid_rows_count > 0 && (
                      <span className="px-2 py-0.5 rounded text-[11px] font-semibold bg-red-100 text-red-800 dark:bg-red-900/40 dark:text-red-300">
                        Errors: {importPreview.invalid_rows_count}
                      </span>
                    )}
                  </div>
                </div>

                {/* Validation Errors Box */}
                {importPreview.validation_errors.length > 0 && (
                  <div className="p-3 bg-red-50 dark:bg-red-950/30 border border-red-200 dark:border-red-800 rounded-lg space-y-1">
                    <div className="text-xs font-semibold text-red-700 dark:text-red-400">
                      Found {importPreview.validation_errors.length} validation issue(s):
                    </div>
                    <ul className="list-disc list-inside text-[11px] text-red-600 dark:text-red-300 max-h-24 overflow-y-auto">
                      {importPreview.validation_errors.map((err, i) => (
                        <li key={i}>
                          Row {err.row}: {err.field} — {err.error}
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Duplicate Keys */}
                {importPreview.duplicate_keys.length > 0 && (
                  <div className="p-3 bg-amber-50 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800 rounded-lg space-y-1">
                    <div className="text-xs font-semibold text-amber-700 dark:text-amber-400">
                      Duplicate Keys Detected ({importPreview.duplicate_keys.length}):
                    </div>
                    <ul className="list-disc list-inside text-[11px] text-amber-600 dark:text-amber-300 max-h-20 overflow-y-auto">
                      {importPreview.duplicate_keys.map((k, i) => (
                        <li key={i}>{k}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Preview Table */}
                {importPreview.preview_rows.length > 0 && (
                  <div className="border border-slate-200 dark:border-slate-800 rounded-lg overflow-x-auto">
                    <table className="w-full text-left border-collapse text-[11px]">
                      <thead className="bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-400 font-semibold">
                        <tr>
                          {importPreview.headers.map((h, i) => (
                            <th key={i} className="py-2 px-3 border-b border-slate-200 dark:border-slate-700">
                              {h}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {importPreview.preview_rows.map((row, idx) => (
                          <tr key={idx} className="hover:bg-slate-50/50">
                            {importPreview.headers.map((h, i) => (
                              <td key={i} className="py-1.5 px-3 truncate max-w-xs text-slate-700 dark:text-slate-300">
                                {String(row[h] || '')}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}

                {/* Step 3: Commit Actions */}
                <div className="flex items-center justify-between pt-3 border-t border-slate-100 dark:border-slate-800">
                  <span className="text-xs text-slate-500">
                    {importPreview.can_commit
                      ? 'Ready for database persistence.'
                      : 'Please fix validation errors in your CSV before committing.'}
                  </span>
                  <div className="flex items-center space-x-2">
                    <button
                      type="button"
                      disabled={importing || !importPreview.can_commit}
                      onClick={() => handleImportCommit(true)}
                      className="px-3 py-1.5 text-xs rounded-lg border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 hover:bg-slate-100 disabled:opacity-50"
                    >
                      Dry Run (Simulate)
                    </button>
                    <button
                      type="button"
                      disabled={importing || !importPreview.can_commit}
                      onClick={() => handleImportCommit(false)}
                      className="px-4 py-1.5 text-xs rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white font-medium flex items-center disabled:opacity-50"
                    >
                      {importing && <RefreshCw className="w-3.5 h-3.5 animate-spin mr-1.5" />}
                      Commit Import
                    </button>
                  </div>
                </div>

                {importResult && (
                  <div className="p-3 bg-emerald-50 dark:bg-emerald-950/30 border border-emerald-200 dark:border-emerald-800 rounded-lg text-xs text-emerald-800 dark:text-emerald-300">
                    <div className="font-semibold">{importResult.message}</div>
                    {importResult.imported_ids?.length > 0 && (
                      <div className="text-[11px] text-emerald-600 dark:text-emerald-400 mt-1">
                        Generated QMS Identifiers: {importResult.imported_ids.slice(0, 8).join(', ')}...
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}

      {/* ───────────────────────────────────────────────────────────── */}
      {/* 5. Modal: Document Preview                                     */}
      {/* ───────────────────────────────────────────────────────────── */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-3xl w-full p-6 shadow-xl max-h-[85vh] flex flex-col">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <div>
                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                  {previewDoc.title}
                </h3>
                <span className="text-xs text-blue-600 font-mono">{previewDoc.doc_code}</span>
              </div>
              <button onClick={() => setPreviewDoc(null)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="flex-1 overflow-y-auto mt-4 space-y-4">
              {!previewData ? (
                <div className="py-8 text-center text-slate-400 text-xs">Parsing file content...</div>
              ) : previewData.type === 'csv' ? (
                <div className="space-y-2">
                  <div className="text-xs font-semibold text-slate-600 dark:text-slate-400">
                    Displaying first 25 rows of {previewData.total_rows} records:
                  </div>
                  <div className="border border-slate-200 dark:border-slate-800 rounded-lg overflow-x-auto">
                    <table className="w-full text-left border-collapse text-[11px]">
                      <thead className="bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-300">
                        <tr>
                          {previewData.headers.map((h: string, i: number) => (
                            <th key={i} className="py-2 px-3 border-b border-slate-200 dark:border-slate-700">
                              {h}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {previewData.preview_rows.map((row: string[], idx: number) => (
                          <tr key={idx} className="hover:bg-slate-50/50">
                            {row.map((cell: string, i: number) => (
                              <td key={i} className="py-1.5 px-3 truncate max-w-xs text-slate-700 dark:text-slate-300">
                                {cell}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              ) : (
                <div className="p-4 bg-slate-50 dark:bg-slate-800 rounded-lg space-y-2 text-xs">
                  <div className="font-semibold text-slate-800 dark:text-slate-200">
                    Binary Document Details
                  </div>
                  <p className="text-slate-600 dark:text-slate-400">{previewData.message}</p>
                  <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-700 flex justify-end">
                    <a
                      href={api.getDocumentDownloadUrl(previewDoc.id)}
                      download={previewDoc.file_name}
                      onClick={async (e) => {
                        try {
                          e.preventDefault();
                          await api.downloadBlobFile(api.getDocumentDownloadUrl(previewDoc.id), previewDoc.file_name);
                        } catch (err: any) {
                          console.error('Blob download fallback', err);
                          window.location.href = api.getDocumentDownloadUrl(previewDoc.id);
                        }
                      }}
                      className="inline-flex items-center px-4 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium cursor-pointer"
                    >
                      <FileDown className="w-4 h-4 mr-1.5" />
                      Download {previewDoc.file_name}
                    </a>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* ───────────────────────────────────────────────────────────── */}
      {/* 6. Modal: Document Versions                                    */}
      {/* ───────────────────────────────────────────────────────────── */}
      {versionsDoc && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl max-w-md w-full p-6 shadow-xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center">
                <Clock className="w-5 h-5 mr-2 text-slate-500" />
                Revision History
              </h3>
              <button onClick={() => setVersionsDoc(null)} className="text-slate-400 hover:text-slate-600">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="mt-4 space-y-3 max-h-64 overflow-y-auto">
              {versionsList.length === 0 ? (
                <div className="text-xs text-slate-400 py-4 text-center">No version logs recorded.</div>
              ) : (
                versionsList.map((ver) => (
                  <div
                    key={ver.id}
                    className="p-3 bg-slate-50 dark:bg-slate-800/60 rounded-lg border border-slate-200 dark:border-slate-700 text-xs"
                  >
                    <div className="flex items-center justify-between font-semibold">
                      <span className="text-blue-600">Version {ver.version_number}</span>
                      <span className="text-slate-400 text-[10px]">
                        {new Date(ver.created_at).toLocaleString()}
                      </span>
                    </div>
                    <div className="text-slate-600 dark:text-slate-300 mt-1">
                      {ver.change_summary || 'Standard version iteration'}
                    </div>
                    <div className="text-[10px] text-slate-400 mt-1">
                      By: {ver.created_by_name || 'System QA'} | Size: {formatBytes(ver.file_size_bytes)}
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
