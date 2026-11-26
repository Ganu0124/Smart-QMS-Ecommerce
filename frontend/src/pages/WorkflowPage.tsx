import React, { useEffect, useMemo, useState } from 'react';
import { api } from '../api';
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  Download,
  FileText,
  Printer,
  Route,
  Search,
  ShieldCheck,
  Target,
  Users,
} from 'lucide-react';

type TabId = 'overview' | 'executive' | 'clients' | 'team';

type StageInfo = {
  id: 'A' | 'B' | 'C' | 'D' | 'E';
  title: string;
  phase: string;
  goal: string;
  roles: string[];
  records: string[];
  exit: string;
  screen: string;
  tab: string;
};

const STAGES: StageInfo[] = [
  {
    id: 'A',
    title: 'Identify Providers',
    phase: 'PLAN',
    goal: 'Assign the lead BA and establish who provides the project requirements.',
    roles: ['Project Manager', 'Delivery Head', 'BA Team'],
    records: ['Provider roster', 'Elicitation plan', 'Acceptance criteria'],
    exit: 'At least one provider is recorded and one plan is approved by PM or Quality Manager.',
    screen: 'Requirements Development',
    tab: 'requirements',
  },
  {
    id: 'B',
    title: 'Develop Requirements',
    phase: 'DEFINE',
    goal: 'Write the requirement baseline and resolve business conflicts before sign-off.',
    roles: ['BA Team', 'Customer', 'PM'],
    records: ['SRS draft', 'Conflict log', 'Assumptions and risks'],
    exit: 'Customer-signed baseline exists and unresolved conflicts are cleared.',
    screen: 'Requirements Development',
    tab: 'requirements',
  },
  {
    id: 'C',
    title: 'Analyse & Validate',
    phase: 'EXECUTE',
    goal: 'Prove requirements are complete, feasible, realizable, and testable.',
    roles: ['Technical Architect', 'CDO', 'CEO', 'Quality Manager'],
    records: ['Analysis flags', 'Impact estimation', 'Design review evidence'],
    exit: 'All requirements have the four-point review and impact estimate is approved.',
    screen: 'Requirements Development',
    tab: 'requirements',
  },
  {
    id: 'D',
    title: 'Manage Requirements',
    phase: 'MEASURE',
    goal: 'Maintain traceability and milestone evidence across the work products.',
    roles: ['Project Manager', 'QA', 'Architect'],
    records: ['RTM', 'Milestone review', 'Traceability matrix'],
    exit: 'At least one milestone review is completed and traceability remains consistent.',
    screen: 'Traceability Matrix',
    tab: 'traceability',
  },
  {
    id: 'E',
    title: 'Change Requests',
    phase: 'IMPROVE',
    goal: 'Handle controlled change and keep the release gate and baseline aligned.',
    roles: ['CCB', 'PM', 'Customer', 'QA'],
    records: ['Change requests', 'CCB decision log', 'Suspect artifact notes'],
    exit: 'No open CR blocks the release and suspect artifacts are cleared.',
    screen: 'Release Gate',
    tab: 'releases',
  },
];

const glossary = [
  { term: 'QMS', meaning: 'Quality Management System: the governance framework used to plan, review, release, and improve work.' },
  { term: 'SRS', meaning: 'Software Requirements Specification: the approved baseline for requirement intent and acceptance.' },
  { term: 'RTM', meaning: 'Requirements Traceability Matrix: links requirement, design, code, test, defect, and release evidence.' },
  { term: 'CCB', meaning: 'Change Control Board: the review group that decides whether a change is approved, deferred, or rejected.' },
  { term: 'CAPA', meaning: 'Corrective and Preventive Action: the loop used to remove root cause and stop recurrence.' },
  { term: 'CDO', meaning: 'Chief Delivery Officer: the role responsible for assessing impact on delivery commitments.' },
  { term: 'PM', meaning: 'Project Manager: accountable for planning, gate discipline, and traceability.' },
  { term: 'DRE', meaning: 'Defect Removal Efficiency: measure of how effectively defects are found before release.' },
  { term: 'UAT', meaning: 'User Acceptance Testing: customer-facing validation before sign-off.' },
  { term: 'Gate', meaning: 'A mandatory release check such as GATE-REQ or GATE-DEFECT.' },
  { term: 'Suspect artifact', meaning: 'A work product that may be affected by a change and therefore needs review.' },
  { term: 'Baseline', meaning: 'An approved requirement set that is protected from direct editing without a change request.' },
  { term: 'Quorum', meaning: 'The minimum number and mix of people required for a valid change control decision.' },
  { term: 'Release decision', meaning: 'The app state used for approval: BLOCKED, READY_FOR_APPROVAL, or APPROVED.' },
];

const faq = [
  { q: 'Why can’t I approve my own requirement?', a: 'The app enforces separation of duties. The author of a requirement cannot review or sign their own requirement.' },
  { q: 'What happens if the customer does not sign?', a: 'The SRS baseline is not considered complete and the release risk remains open.' },
  { q: 'Can a baselined requirement be changed?', a: 'Not directly. The flow requires a change request and then a controlled re-baseline.' },
  { q: 'What makes the release gate turn red?', a: 'A mandatory gate such as GATE-DEFECT, GATE-TEST, or GATE-SRS-BASELINE fails.' },
  { q: 'What is a suspect artifact?', a: 'A linked requirement, design, test, or document that may need re-check after a change request.' },
  { q: 'Why is the RTM important?', a: 'It proves a requirement is connected to evidence rather than being a stand-alone document.' },
  { q: 'Is this a formally certified QMS?', a: 'No. It is a functional prototype and demo-grade governance workflow, not a formally assessed production system.' },
  { q: 'What are the real release states in the app?', a: 'The actual values are BLOCKED, READY_FOR_APPROVAL, and APPROVED.' },
  { q: 'What is the CCB quorum?', a: 'The change control decision requires a valid voting quorum and the required role mix.' },
  { q: 'Why treat transaction defects specially?', a: 'They can affect money movement, stock, and customer trust.' },
];

const guideSources: Record<TabId, { title: string; summary: string; bullets: string[] }> = {
  overview: {
    title: 'Workflow Master Guide',
    summary: 'The app follows a gated, evidence-based lifecycle from requirement identification through release decision.',
    bullets: ['PLAN', 'DEFINE', 'EXECUTE', 'VERIFY', 'MEASURE', 'REPORT', 'IMPROVE'],
  },
  executive: {
    title: 'Executive Brief',
    summary: 'Management should watch release blockers, review completion, and requirement baselines before approval.',
    bullets: ['Mandatory gate checks', 'Open critical defects', 'Evidence before approval'],
  },
  clients: {
    title: 'Client Guide',
    summary: 'The customer participates in review, baseline sign-off, risk communication, and change approval.',
    bullets: ['Review SRS', 'Approve baseline', 'Approve material change'],
  },
  team: {
    title: 'Team Handbook',
    summary: 'Teams must follow role-specific checks, evidence capture, and separation of duties.',
    bullets: ['Role-based task cards', 'Review checklist', 'Do and do-not lists'],
  },
};

export const WorkflowPage: React.FC<{ onNavigateTab?: (tab: string) => void }> = ({ onNavigateTab }) => {
  const [activeTab, setActiveTab] = useState<TabId>('overview');
  const [selectedStage, setSelectedStage] = useState<StageInfo>(STAGES[0]);
  const [selectedProjectId, setSelectedProjectId] = useState<number>(1);
  const [workflow, setWorkflow] = useState<any | null>(null);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);

  const loadWorkflow = async () => {
    setLoading(true);
    try {
      const wf = await api.getRDMWorkflow(selectedProjectId);
      setWorkflow(wf);
      const stage = STAGES.find((s) => s.id === (wf?.current_stage || 'A')) || STAGES[0];
      setSelectedStage(stage);
    } catch (error) {
      console.error('Failed to load workflow', error);
      setWorkflow(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadWorkflow();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedProjectId]);

  const filteredGlossary = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return glossary;
    return glossary.filter((item) => `${item.term} ${item.meaning}`.toLowerCase().includes(term));
  }, [search]);

  const filteredFaq = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return faq;
    return faq.filter((item) => `${item.q} ${item.a}`.toLowerCase().includes(term));
  }, [search]);

  const stageIndex = STAGES.findIndex((stage) => stage.id === (workflow?.current_stage || 'A'));
  const activeStage = STAGES[stageIndex >= 0 ? stageIndex : 0];
  const nextStage = STAGES[Math.min(stageIndex + 1, STAGES.length - 1)];

  const appendToPage = (title: string, summary: string, bullets: string[]) => {
    const html = `
      <html><head><title>${title}</title><style>body{font-family:Arial,sans-serif;padding:24px;color:#0f172a;} ul{line-height:1.7;} strong{color:#1d4ed8;}</style></head>
      <body>
        <h1>${title}</h1>
        <p>${summary}</p>
        <ul>${bullets.map((item) => `<li>${item}</li>`).join('')}</ul>
      </body></html>
    `;
    return html;
  };

  const downloadGuide = (tab: TabId) => {
    const source = guideSources[tab];
    const html = appendToPage(source.title, source.summary, source.bullets);
    const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${source.title.replace(/\s+/g, '_')}.html`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const printGuide = () => {
    window.print();
  };

  const jumpToScreen = (stage: StageInfo) => {
    if (onNavigateTab) {
      onNavigateTab(stage.tab);
      return;
    }
    window.alert(`Open the ${stage.screen} screen to continue this workflow stage.`);
  };

  const renderOverview = () => (
    <div className="space-y-6">
      <div className="grid gap-4 lg:grid-cols-[1.4fr_0.8fr]">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">
            <Route className="h-4 w-4 text-blue-600" />
            Lifecycle overview
          </div>
          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {STAGES.map((stage) => {
              const isActive = selectedStage.id === stage.id;
              return (
                <button
                  key={stage.id}
                  type="button"
                  onClick={() => setSelectedStage(stage)}
                  className={`rounded-lg border p-3 text-left transition-colors ${
                    isActive
                      ? 'border-blue-500 bg-blue-50 dark:border-blue-500 dark:bg-blue-950/40'
                      : 'border-slate-200 bg-slate-50 hover:border-slate-300 dark:border-slate-700 dark:bg-slate-950 dark:hover:border-slate-600'
                  }`}
                >
                  <div className="mb-2 flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase tracking-[0.12em] text-slate-500">{stage.phase}</span>
                    <span className="rounded-full bg-slate-900 px-2 py-0.5 text-[10px] font-semibold text-white dark:bg-slate-100 dark:text-slate-900">
                      {stage.id}
                    </span>
                  </div>
                  <div className="text-sm font-semibold text-slate-800 dark:text-slate-100">{stage.title}</div>
                  <div className="mt-2 text-[11px] leading-5 text-slate-600 dark:text-slate-300">{stage.goal}</div>
                </button>
              );
            })}
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">
            <ShieldCheck className="h-4 w-4 text-emerald-600" />
            Where am I?
          </div>
          {loading ? (
            <div className="text-xs text-slate-500">Loading project stage…</div>
          ) : (
            <div className="space-y-3 text-xs">
              <div className="rounded-md bg-slate-100 p-3 dark:bg-slate-800">
                <div className="text-slate-500 dark:text-slate-400">Current project stage</div>
                <div className="mt-1 text-base font-semibold text-slate-900 dark:text-slate-100">
                  {workflow?.current_stage || 'A'} · {activeStage.title}
                </div>
              </div>
              <div>
                <div className="font-medium text-slate-600 dark:text-slate-300">What is complete</div>
                <div className="mt-1 text-slate-700 dark:text-slate-200">
                  {STAGES.slice(0, Math.max(stageIndex + 1, 1)).map((stage) => stage.title).join(', ')}
                </div>
              </div>
              <div>
                <div className="font-medium text-slate-600 dark:text-slate-300">What blocks the next stage</div>
                <div className="mt-1 text-slate-700 dark:text-slate-200">
                  {stageIndex < STAGES.length - 1
                    ? `Next gate is ${nextStage.title}. Maintain stage evidence and clear the blockers before advancing.`
                    : 'Release gate review is active; any unresolved mandatory gate keeps the project in BLOCKED.'}
                </div>
              </div>
              <div>
                <div className="font-medium text-slate-600 dark:text-slate-300">Who must act</div>
                <div className="mt-1 text-slate-700 dark:text-slate-200">{activeStage.roles.join(', ')}</div>
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">
          <Target className="h-4 w-4 text-indigo-600" />
          Selected stage: {selectedStage.phase} · {selectedStage.title}
        </div>
        <div className="grid gap-4 lg:grid-cols-[1.4fr_0.8fr]">
          <div className="space-y-3 text-sm text-slate-700 dark:text-slate-200">
            <div>
              <div className="font-semibold text-slate-900 dark:text-slate-100">Goal</div>
              <p className="mt-1">{selectedStage.goal}</p>
            </div>
            <div>
              <div className="font-semibold text-slate-900 dark:text-slate-100">Role set</div>
              <div className="mt-1 flex flex-wrap gap-2">
                {selectedStage.roles.map((role) => (
                  <span key={role} className="rounded-full border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200">
                    {role}
                  </span>
                ))}
              </div>
            </div>
            <div>
              <div className="font-semibold text-slate-900 dark:text-slate-100">Records</div>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {selectedStage.records.map((record) => (
                  <li key={record}>{record}</li>
                ))}
              </ul>
            </div>
            <div>
              <div className="font-semibold text-slate-900 dark:text-slate-100">Exit criteria</div>
              <p className="mt-1">{selectedStage.exit}</p>
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-950">
            <div className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">Jump to screen</div>
            <div className="mt-3 text-sm font-medium text-slate-800 dark:text-slate-100">{selectedStage.screen}</div>
            <button
              type="button"
              onClick={() => jumpToScreen(selectedStage)}
              className="mt-4 inline-flex items-center gap-2 rounded-md bg-blue-600 px-3 py-2 text-xs font-medium text-white hover:bg-blue-700"
            >
              Open {selectedStage.screen}
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  );

  const renderAudience = (tab: Exclude<TabId, 'overview'>) => {
    const title = tab === 'executive' ? 'For executives' : tab === 'clients' ? 'For clients' : 'For teams';
    const contentMap = {
      executive: [
        'Management decisions are grounded in real gate checks rather than general status comments.',
        'The key release states are BLOCKED, READY_FOR_APPROVAL, and APPROVED.',
        'The most important blockers include GATE-DEFECT, GATE-SRS-BASELINE, and GATE-CR-OPEN.',
      ],
      clients: [
        'Clients provide business requirements, review assumptions, and verify the SRS before baseline sign-off.',
        'A change request is how the project handles scope and commitment impact in a controlled way.',
        'The customer receives release evidence and records of the review decisions.',
      ],
      team: [
        'Role-specific task cards are enforced by the screens and by separation-of-duties checks in the backend.',
        'Checklist sign-off, traceability, defect handling, and release evidence must be recorded for each stage.',
        'The project is intentionally evidence-driven, not “done” by verbal confirmation alone.',
      ],
    }[tab];

    return (
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">
            {tab === 'executive' ? <ShieldCheck className="h-4 w-4 text-emerald-600" /> : tab === 'clients' ? <Users className="h-4 w-4 text-violet-600" /> : <ClipboardList className="h-4 w-4 text-cyan-600" />}
            {title}
          </div>
          <ul className="space-y-3 text-sm text-slate-700 dark:text-slate-200">
            {contentMap.map((item, index) => (
              <li key={`${tab}-${index}`} className="flex gap-3">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 md:flex-row md:items-center md:justify-between">
        <div>
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-slate-500">
            <FileText className="h-4 w-4 text-blue-600" />
            Workflow documentation
          </div>
          <h2 className="mt-1 text-2xl font-semibold text-slate-900 dark:text-slate-100">ShopAssure QMS workflow</h2>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <label className="text-[11px] font-medium text-slate-600 dark:text-slate-300">Project</label>
          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(Number(e.target.value))}
            className="rounded-md border border-slate-300 bg-white px-2 py-1.5 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
          >
            <option value={1}>Project ECOMM-CORE</option>
          </select>

          <button
            type="button"
            onClick={() => downloadGuide(activeTab)}
            className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
          >
            <Download className="h-3.5 w-3.5" />
            HTML
          </button>
          <button
            type="button"
            onClick={printGuide}
            className="inline-flex items-center gap-2 rounded-md border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
          >
            <Printer className="h-3.5 w-3.5" />
            PDF
          </button>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-1 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap gap-2">
          {(['overview', 'executive', 'clients', 'team'] as TabId[]).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setActiveTab(tab)}
              className={`rounded-md px-3 py-2 text-xs font-medium transition-colors ${
                activeTab === tab
                  ? 'bg-blue-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700'
              }`}
            >
              {tab === 'overview' ? 'Overview' : tab === 'executive' ? 'For executives' : tab === 'clients' ? 'For clients' : 'For teams'}
            </button>
          ))}
        </div>
      </div>

      {activeTab === 'overview' ? renderOverview() : renderAudience(activeTab)}

      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-4 flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">
          <BookOpen className="h-4 w-4 text-amber-600" />
          Glossary and FAQ
        </div>

        <label className="relative block">
          <span className="sr-only">Search glossary and FAQ</span>
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search terms and questions"
            className="w-full rounded-md border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-sm text-slate-800 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200"
          />
        </label>

        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <div>
            <div className="mb-2 text-sm font-semibold text-slate-800 dark:text-slate-100">Glossary</div>
            <div className="space-y-2">
              {filteredGlossary.length ? filteredGlossary.map((item) => (
                <div key={item.term} className="rounded-md border border-slate-200 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-950">
                  <div className="text-xs font-semibold uppercase tracking-[0.12em] text-blue-700 dark:text-blue-400">{item.term}</div>
                  <p className="mt-1 text-xs text-slate-700 dark:text-slate-200">{item.meaning}</p>
                </div>
              )) : <div className="text-xs text-slate-500">No matching glossary terms.</div>}
            </div>
          </div>

          <div>
            <div className="mb-2 text-sm font-semibold text-slate-800 dark:text-slate-100">FAQ</div>
            <div className="space-y-2">
              {filteredFaq.length ? filteredFaq.map((item) => (
                <div key={item.q} className="rounded-md border border-slate-200 bg-slate-50 p-3 dark:border-slate-700 dark:bg-slate-950">
                  <div className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-600 dark:text-slate-300">Question</div>
                  <div className="mt-1 text-sm font-medium text-slate-800 dark:text-slate-100">{item.q}</div>
                  <div className="mt-2 text-xs text-slate-700 dark:text-slate-200">{item.a}</div>
                </div>
              )) : <div className="text-xs text-slate-500">No matching FAQ entries.</div>}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default WorkflowPage;
