import React, { useState, useEffect } from 'react';
import { useAuth, DEMO_CREDENTIALS } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { api, QMS_PERSONAS, getPersona, setPersona, QMSPersona } from '../api';
import {
  UserCircle,
  RotateCcw,
  LogOut,
  Bell,
  CheckCircle2,
  ChevronDown,
  Building2,
  Check,
  Sun,
  Moon,
  Globe,
  Menu,
  Shield,
  Search,
  Inbox,
  Sparkles,
  ArrowRight,
} from 'lucide-react';

interface NavbarProps {
  onRefreshData?: () => void;
  onNavigatePublic?: () => void;
  onToggleSidebar?: () => void;
  onNavigateTab?: (tab: string) => void;
  pageTitle?: string;
}

export const Navbar: React.FC<NavbarProps> = ({
  onRefreshData,
  onNavigatePublic,
  onToggleSidebar,
  onNavigateTab,
  pageTitle = 'Dashboard',
}) => {
  const { user, logout, quickSwitchUser } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [switching, setSwitching] = useState(false);
  const [reseeding, setReseeding] = useState(false);
  const [showRoleMenu, setShowRoleMenu] = useState(false);
  const [showPersonaMenu, setShowPersonaMenu] = useState(false);
  const [showNotifications, setShowNotifications] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [currentPersona, setCurrentPersona] = useState<QMSPersona>(getPersona());
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [showSearchResults, setShowSearchResults] = useState(false);
  const [inboxData, setInboxData] = useState<{ total_count: number; urgent_count: number; actions: any[] }>({
    total_count: 0,
    urgent_count: 0,
    actions: [],
  });
  const [loadingInbox, setLoadingInbox] = useState(false);

  const fetchInbox = async (roleName?: string) => {
    setLoadingInbox(true);
    try {
      const data = await api.getInboxActions(roleName || currentPersona.role);
      setInboxData(data);
    } catch (e) {
      console.error('Failed to load next best actions:', e);
    } finally {
      setLoadingInbox(false);
    }
  };

  const handleSearchChange = async (val: string) => {
    setSearchQuery(val);
    if (!val.trim()) {
      setSearchResults([]);
      setShowSearchResults(false);
      return;
    }
    try {
      const results = await api.searchById(val.trim());
      setSearchResults(results);
      setShowSearchResults(true);
    } catch (e) {
      console.error('Search error', e);
    }
  };

  const handleSelectResult = (item: any) => {
    setShowSearchResults(false);
    setSearchQuery('');
    if (onNavigateTab) {
      const routeMap: Record<string, string> = {
        '/requirements': 'requirements',
        '/defects': 'defects',
        '/reviews': 'reviews',
        '/tasks': 'tasks',
        '/tests': 'tests',
        '/capa': 'capa',
        '/release-gate': 'releases',
      };
      const tab = routeMap[item.route] || 'dashboard';
      onNavigateTab(tab);
    }
  };

  useEffect(() => {
    fetchInbox(currentPersona.role);
    const handlePersonaChange = (e: any) => {
      const newP = e.detail || getPersona();
      setCurrentPersona(newP);
      fetchInbox(newP.role);
    };
    window.addEventListener('persona:changed', handlePersonaChange);
    return () => window.removeEventListener('persona:changed', handlePersonaChange);
  }, []);

  const handleQuickSwitch = async (username: string) => {
    setSwitching(true);
    setShowRoleMenu(false);
    try {
      await quickSwitchUser(username);
      setNotice(`Active user: ${DEMO_CREDENTIALS[username]?.title || username}`);
      if (onRefreshData) onRefreshData();
      setTimeout(() => setNotice(null), 3000);
    } catch (e: any) {
      alert(`Switch failed: ${e.message}`);
    } finally {
      setSwitching(false);
    }
  };

  const handleReseed = async () => {
    if (!window.confirm('Reset quality dataset to verified baseline?')) return;
    setReseeding(true);
    try {
      await api.reseedSystem();
      setNotice('Quality baseline restored.');
      if (onRefreshData) onRefreshData();
      setTimeout(() => setNotice(null), 3500);
    } catch (e: any) {
      alert(`Reset failed: ${e.message}`);
    } finally {
      setReseeding(false);
    }
  };

  return (
    <header className="h-14 bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 flex items-center justify-between px-4 sm:px-6 sticky top-0 z-30 transition-colors">
      {/* Left: Mobile Menu Toggle & Breadcrumbs */}
      <div className="flex items-center space-x-3">
        {onToggleSidebar && (
          <button
            onClick={onToggleSidebar}
            aria-label="Toggle Navigation"
            className="p-1.5 rounded-md text-slate-500 hover:text-slate-700 hover:bg-slate-100 dark:text-slate-400 dark:hover:text-slate-200 dark:hover:bg-slate-800 lg:hidden"
          >
            <Menu className="w-4 h-4" />
          </button>
        )}

        <div className="flex items-center space-x-2 text-xs">
          <span className="text-slate-400 font-medium">SmartQMS</span>
          <span className="text-slate-300 dark:text-slate-700">/</span>
          <span className="font-semibold text-slate-800 dark:text-slate-100">{pageTitle}</span>
        </div>

        <div className="hidden sm:flex items-center space-x-1.5 text-xs text-slate-500 bg-slate-100 dark:bg-slate-800 px-2.5 py-1 rounded-md border border-slate-200 dark:border-slate-700">
          <Building2 className="w-3.5 h-3.5 text-blue-600" />
          <span className="font-medium text-slate-700 dark:text-slate-200">PRJ-ECOM-001</span>
        </div>

        {notice && (
          <div className="hidden md:flex items-center space-x-1.5 bg-blue-50 border border-blue-200 text-blue-700 px-2.5 py-0.5 rounded text-xs animate-fadeIn">
            <CheckCircle2 className="w-3.5 h-3.5 text-blue-600" />
            <span>{notice}</span>
          </div>
        )}
      </div>

      {/* Center: Search-by-ID Box */}
      <div className="relative hidden md:block w-56 lg:w-72 mx-2">
        <div className="relative flex items-center">
          <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 pointer-events-none" />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => handleSearchChange(e.target.value)}
            onFocus={() => searchQuery.trim() && setShowSearchResults(true)}
            placeholder="Search ID (e.g. AMS-ECOM-REQ-0001)..."
            className="w-full bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-md pl-8 pr-3 py-1 text-xs text-slate-800 dark:text-slate-100 placeholder-slate-400 focus:outline-none focus:ring-1 focus:ring-blue-500 font-mono"
          />
        </div>
        {showSearchResults && searchResults.length > 0 && (
          <div className="absolute left-0 mt-1 w-80 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg shadow-xl p-1 z-50 max-h-72 overflow-y-auto">
            <div className="px-2 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider border-b border-slate-100 dark:border-slate-800">
              Found {searchResults.length} Records
            </div>
            {searchResults.map((item) => (
              <button
                key={`${item.type}-${item.id}`}
                onClick={() => handleSelectResult(item)}
                className="w-full text-left p-2 rounded hover:bg-slate-50 dark:hover:bg-slate-800 flex items-start space-x-2 border-b border-slate-50 dark:border-slate-800/50 last:border-b-0 cursor-pointer"
              >
                <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-blue-50 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-900/60 whitespace-nowrap">
                  {item.qms_id}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="text-xs font-medium text-slate-800 dark:text-slate-200 truncate">{item.title}</div>
                  <div className="text-[10px] text-slate-400 flex items-center space-x-1.5 mt-0.5">
                    <span>{item.type_name}</span>
                    {item.legacy_id && item.legacy_id !== item.qms_id && <span>• Legacy: {item.legacy_id}</span>}
                    {item.status && <span className="capitalize">• {item.status}</span>}
                  </div>
                </div>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Right Controls */}
      <div className="flex items-center space-x-2">
        {onNavigatePublic && (
          <button
            onClick={onNavigatePublic}
            className="hidden sm:inline-flex items-center space-x-1.5 px-2.5 py-1.5 text-xs font-medium text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white rounded-md hover:bg-slate-100 dark:hover:bg-slate-800 border border-transparent hover:border-slate-200 dark:hover:border-slate-700 transition-colors"
          >
            <Globe className="w-3.5 h-3.5 text-blue-600" />
            <span>Public Site</span>
          </button>
        )}

        {/* Theme Toggle */}
        <button
          onClick={toggleTheme}
          aria-label="Toggle Theme"
          className="p-1.5 rounded-md text-slate-500 hover:text-slate-800 hover:bg-slate-100 dark:text-slate-400 dark:hover:text-slate-100 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-700 transition-colors"
          title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
        >
          {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-500" /> : <Moon className="w-4 h-4 text-slate-600" />}
        </button>

        {/* Restore Baseline Button */}
        <button
          onClick={handleReseed}
          disabled={reseeding}
          title="Restore standard quality baseline records"
          className="hidden md:inline-flex items-center space-x-1.5 px-2.5 py-1.5 rounded-md text-xs font-medium text-slate-600 hover:text-slate-900 dark:text-slate-300 dark:hover:text-white bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 hover:bg-slate-50 transition-colors"
        >
          <RotateCcw className={`w-3.5 h-3.5 text-slate-500 ${reseeding ? 'animate-spin' : ''}`} />
          <span>Reset Baseline</span>
        </button>

        {/* Next Best Action Inbox */}
        <div className="relative">
          <button
            onClick={() => {
              setShowNotifications(!showNotifications);
              if (!showNotifications) fetchInbox();
            }}
            className="p-1.5 rounded-md text-slate-600 hover:text-slate-900 hover:bg-slate-100 dark:text-slate-300 dark:hover:text-slate-100 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-700 transition-colors relative flex items-center space-x-1 cursor-pointer"
            title="Next Best Action Inbox (Ranked actions waiting for you or blocking others)"
          >
            <Inbox className="w-4 h-4 text-blue-600 dark:text-blue-400" />
            <span className="hidden sm:inline text-xs font-semibold">Inbox</span>
            {inboxData.total_count > 0 && (
              <span className={`px-1.5 py-0.2 rounded-full font-mono text-[10px] font-bold ${
                inboxData.urgent_count > 0
                  ? 'bg-rose-600 text-white animate-pulse'
                  : 'bg-blue-600 text-white'
              }`}>
                {inboxData.total_count}
              </span>
            )}
          </button>
          {showNotifications && (
            <div className="absolute right-0 mt-2 w-80 md:w-96 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg shadow-xl p-3 z-50 text-xs max-h-[80vh] flex flex-col">
              <div className="font-semibold text-slate-800 dark:text-slate-100 border-b border-slate-100 dark:border-slate-800 pb-2 mb-2 flex items-center justify-between">
                <div className="flex items-center space-x-1.5">
                  <Sparkles className="w-3.5 h-3.5 text-blue-600" />
                  <span>Next Best Action Inbox</span>
                </div>
                <div className="flex items-center space-x-1">
                  <span className="text-[10px] bg-blue-50 text-blue-700 dark:bg-blue-950 dark:text-blue-300 border border-blue-200 dark:border-blue-800 px-1.5 py-0.2 rounded font-medium">
                    {currentPersona.role}
                  </span>
                  <span className="text-[10px] bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 px-1.5 py-0.2 rounded font-mono font-bold">
                    {inboxData.total_count} pending
                  </span>
                </div>
              </div>

              <div className="overflow-y-auto space-y-2 flex-1 pr-1">
                {loadingInbox ? (
                  <div className="py-6 text-center text-slate-400">Loading ranked actions...</div>
                ) : inboxData.actions.length === 0 ? (
                  <div className="py-6 text-center text-slate-400 space-y-1">
                    <CheckCircle2 className="w-6 h-6 text-emerald-500 mx-auto" />
                    <p className="font-medium text-slate-600 dark:text-slate-300">All caught up!</p>
                    <p className="text-[10px]">No actions currently blocking quality gates for this role.</p>
                  </div>
                ) : (
                  inboxData.actions.map((act) => {
                    const isUrgent = act.priority === 'URGENT';
                    const isHigh = act.priority === 'HIGH';
                    return (
                      <div
                        key={act.id}
                        className={`p-2.5 rounded-lg border text-left transition-all ${
                          isUrgent
                            ? 'bg-rose-50/70 dark:bg-rose-950/30 border-rose-200 dark:border-rose-900/40 text-rose-900 dark:text-rose-200'
                            : isHigh
                            ? 'bg-amber-50/70 dark:bg-amber-950/30 border-amber-200 dark:border-amber-900/40 text-amber-900 dark:text-amber-200'
                            : 'bg-slate-50 dark:bg-slate-800/60 border-slate-200 dark:border-slate-700 text-slate-800 dark:text-slate-200'
                        }`}
                      >
                        <div className="flex items-center justify-between gap-1 mb-1">
                          <span className={`text-[9px] font-bold px-1.5 py-0.2 rounded uppercase tracking-wider ${
                            isUrgent
                              ? 'bg-rose-600 text-white'
                              : isHigh
                              ? 'bg-amber-500 text-white'
                              : 'bg-blue-600 text-white'
                          }`}>
                            {act.priority}
                          </span>
                          <span className="text-[10px] text-slate-400 font-mono">
                            {act.category}
                          </span>
                        </div>
                        <div className="font-semibold text-xs leading-tight">{act.title}</div>
                        <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-1 leading-snug">
                          {act.description}
                        </div>
                        <div className="mt-2 pt-2 border-t border-slate-200/50 dark:border-slate-700/50 flex items-center justify-between">
                          <span className="text-[10px] font-mono text-slate-400">{act.entity_id}</span>
                          <button
                            onClick={() => {
                              setShowNotifications(false);
                              if (onNavigateTab) onNavigateTab(act.route);
                            }}
                            className="inline-flex items-center space-x-1 px-2 py-1 rounded bg-white dark:bg-slate-900 border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-[10px] font-semibold text-blue-600 dark:text-blue-400 cursor-pointer shadow-2xs"
                          >
                            <span>{act.action_label || 'Go to screen'}</span>
                            <ArrowRight className="w-2.5 h-2.5" />
                          </button>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          )}
        </div>

        {/* QMS RDM Persona / Role Switcher */}
        <div className="relative">
          <button
            onClick={() => setShowPersonaMenu(!showPersonaMenu)}
            className="flex items-center space-x-1.5 px-2.5 py-1.5 rounded-md bg-blue-50 dark:bg-blue-950/60 border border-blue-200 dark:border-blue-800 text-xs text-blue-800 dark:text-blue-200 hover:bg-blue-100 transition-colors cursor-pointer"
            title="Switch QMS Authority / Persona"
          >
            <Shield className="w-3.5 h-3.5 text-blue-600 dark:text-blue-400" />
            <div className="text-left hidden sm:block">
              <div className="text-[10px] text-blue-500 font-medium leading-none">Authority</div>
              <div className="text-xs font-semibold leading-tight flex items-center space-x-1">
                <span>{currentPersona.role}</span>
                <ChevronDown className="w-2.5 h-2.5 text-blue-400" />
              </div>
            </div>
            <div className="sm:hidden font-semibold text-xs">{currentPersona.role}</div>
          </button>

          {showPersonaMenu && (
            <div className="absolute right-0 mt-2 w-72 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg shadow-xl p-1.5 z-50 text-xs">
              <div className="px-2.5 py-1.5 text-[10px] font-bold text-slate-400 uppercase tracking-wider border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <span>QMS Approval & Roles</span>
                <span className="text-blue-600 font-semibold font-mono text-[9px]">9 Personas</span>
              </div>
              <div className="py-1 space-y-0.5 max-h-80 overflow-y-auto">
                {QMS_PERSONAS.map((p) => {
                  const isSelected = currentPersona.role.toLowerCase() === p.role.toLowerCase();
                  return (
                    <button
                      key={p.role}
                      onClick={() => {
                        setPersona(p);
                        setCurrentPersona(p);
                        fetchInbox(p.role);
                        setShowPersonaMenu(false);
                        setNotice(`Switched Persona to ${p.name} (${p.role})`);
                        if (onRefreshData) onRefreshData();
                        setTimeout(() => setNotice(null), 3000);
                      }}
                      className={`w-full flex items-center justify-between px-2.5 py-1.5 rounded text-left transition-colors cursor-pointer ${
                        isSelected
                          ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300 font-semibold'
                          : 'text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800'
                      }`}
                    >
                      <div>
                        <div className="font-medium text-slate-800 dark:text-slate-200 text-xs">{p.title}</div>
                        <div className="text-[10px] text-slate-400">{p.name}</div>
                      </div>
                      {isSelected && <Check className="w-3.5 h-3.5 text-blue-600" />}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </div>

        {/* User Profile & Role Switcher */}
        <div className="relative">
          <button
            onClick={() => setShowRoleMenu(!showRoleMenu)}
            disabled={switching}
            className="flex items-center space-x-2 px-2 py-1.5 rounded-md hover:bg-slate-100 dark:hover:bg-slate-800 border border-slate-200 dark:border-slate-700 transition-colors"
          >
            <div className="w-6 h-6 rounded bg-blue-600 text-white font-bold text-[10px] flex items-center justify-center">
              {user?.username ? user.username.slice(0, 2).toUpperCase() : <UserCircle className="w-4 h-4" />}
            </div>
            <div className="text-left hidden sm:block">
              <div className="text-xs font-semibold text-slate-800 dark:text-slate-100 flex items-center space-x-1">
                <span>{user?.full_name || 'User'}</span>
                <ChevronDown className="w-3 h-3 text-slate-400" />
              </div>
            </div>
          </button>

          {showRoleMenu && (
            <div className="absolute right-0 mt-2 w-60 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg shadow-xl p-1.5 z-50 text-xs">
              <div className="px-2.5 py-1.5 text-[10px] font-bold text-slate-400 uppercase tracking-wider border-b border-slate-100 dark:border-slate-800">
                Switch Role Profile
              </div>
              <div className="py-1 space-y-0.5">
                {Object.entries(DEMO_CREDENTIALS).map(([uname, info]) => {
                  const isCurrent = user?.username === uname;
                  return (
                    <button
                      key={uname}
                      onClick={() => handleQuickSwitch(uname)}
                      className={`w-full flex items-center justify-between px-2.5 py-1.5 rounded text-left transition-colors ${
                        isCurrent
                          ? 'bg-blue-50 text-blue-700 dark:bg-blue-950/60 dark:text-blue-300 font-semibold'
                          : 'text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800'
                      }`}
                    >
                      <div>
                        <div className="font-medium text-slate-800 dark:text-slate-200 text-xs">{info.title}</div>
                        <div className="text-[10px] text-slate-400">{info.role}</div>
                      </div>
                      {isCurrent && <Check className="w-3.5 h-3.5 text-blue-600" />}
                    </button>
                  );
                })}
              </div>

              <div className="pt-1.5 mt-1 border-t border-slate-100 dark:border-slate-800">
                <button
                  onClick={logout}
                  className="w-full flex items-center space-x-1.5 px-2.5 py-1.5 rounded text-red-600 hover:bg-red-50 dark:hover:bg-red-950/40 transition-colors font-medium text-xs"
                >
                  <LogOut className="w-3.5 h-3.5" />
                  <span>Sign Out</span>
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
