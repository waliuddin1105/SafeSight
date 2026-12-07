import { lazy, Suspense, useCallback, useEffect, useId, useRef, useState } from "react";
import { ArrowUpRight, Bell, Camera, ClipboardList, Flame, LayoutDashboard, LogOut, Menu, Radio, Settings2, X } from "lucide-react";
import { Link, NavLink, Route, Routes, useLocation, useNavigate } from "react-router";
import { AlertProvider, useAlertStore } from "./AlertStore";
import { Alerts } from "./Alerts";
import { api, setCsrf } from "./api";
import { Authentication } from "./Authentication";
import { useCapture } from "./capture";
import { WorkspaceSetup } from "./WorkspaceSetup";
import { OverviewPage } from "./pages/OverviewPage";
import { IncidentsPage } from "./pages/IncidentsPage";
import type { AuthResponse, Collection, Location, ModelsResponse, ModelStatus, Source, User } from "./types";

const LivePage = lazy(() => import("./pages/LivePage").then(module => ({ default: module.LivePage })));
const IncidentDetailPage = lazy(() => import("./pages/IncidentDetailPage").then(module => ({ default: module.IncidentDetailPage })));
const TestingWorkspace = lazy(() => import("./TestingWorkspace").then(module => ({ default: module.TestingWorkspace })));
const titles: Record<string, string> = { "/": "Overview", "/live": "Live monitoring", "/incidents": "Incidents", "/alerts": "Alerts", "/testing": "Testing lab", "/setup": "Setup" };

function AppShell({ user, zone, onLogout }: { user: User; zone: string; onLogout: () => Promise<void> }) {
  const location = useLocation(), navigate = useNavigate();
  const { items: alerts, unreadCount, state: alertState, announcement } = useAlertStore();
  const [navOpen, setNavOpen] = useState(false), [error, setError] = useState("");
  const [sources, setSources] = useState<Source[]>([]), [locations, setLocations] = useState<Location[]>([]);
  const [lookupLoading, setLookupLoading] = useState(true), [lookupError, setLookupError] = useState("");
  const [models, setModels] = useState<Record<string, ModelStatus>>({}), [worker, setWorker] = useState<boolean | null>(null);
  const [healthError, setHealthError] = useState(""), [lastChecked, setLastChecked] = useState<number | null>(null);
  const capture = useCapture(sources, setError);
  const sidebarId = useId();
  const menuButton = useRef<HTMLButtonElement>(null), mainRegion = useRef<HTMLElement>(null);
  const previousPath = useRef(location.pathname), lookupGeneration = useRef(0);

  const refreshLookups = useCallback(async () => {
    const generation = ++lookupGeneration.current;
    try {
      const [sourceResponse, locationResponse] = await Promise.all([api<Collection<Source>>("/sources"), api<Collection<Location>>("/locations")]);
      if (generation !== lookupGeneration.current) return;
      setSources(sourceResponse.items); setLocations(locationResponse.items); setLookupError("");
    } catch (failure) { if (generation === lookupGeneration.current) setLookupError((failure as Error).message); }
    finally { if (generation === lookupGeneration.current) setLookupLoading(false); }
  }, []);
  useEffect(() => {
    const needsLookups = ["/live", "/testing", "/setup", "/alerts"].includes(location.pathname) || location.pathname.startsWith("/incidents");
    if (!needsLookups) return;
    void refreshLookups();
    if (!["/live", "/testing", "/setup"].includes(location.pathname)) return;
    const timer = window.setInterval(() => { if (!document.hidden) void refreshLookups(); }, 5000);
    return () => window.clearInterval(timer);
  }, [location.pathname, refreshLookups]);
  useEffect(() => {
    let active = true, pending = false;
    const poll = async () => {
      if (pending || document.hidden) return;
      pending = true;
      try {
        const status = await api<ModelsResponse>("/models");
        if (active) { setModels(status.items); setWorker(status.worker_alive); setHealthError(""); setLastChecked(Date.now()); }
      } catch (failure) { if (active) { setWorker(null); setHealthError((failure as Error).message); } }
      finally { pending = false; }
    };
    void poll();
    const timer = window.setInterval(poll, 5000);
    return () => { active = false; window.clearInterval(timer); };
  }, []);
  useEffect(() => {
    if (previousPath.current !== location.pathname) {
      if (capture.live) void capture.stop().catch(failure => setError((failure as Error).message));
      previousPath.current = location.pathname; setNavOpen(false); window.scrollTo(0, 0);
      mainRegion.current?.focus();
    }
    document.title = `${location.pathname.startsWith("/incidents/") ? "Incident detail" : titles[location.pathname] || "Page not found"} · SafeSight`;
  }, [location.pathname, capture.live, capture.stop]);
  useEffect(() => {
    if (!navOpen) return;
    document.querySelector<HTMLAnchorElement>(".app-sidebar .nav-links a")?.focus();
    const close = (event: KeyboardEvent) => { if (event.key === "Escape") { setNavOpen(false); menuButton.current?.focus(); } };
    document.addEventListener("keydown", close);
    return () => document.removeEventListener("keydown", close);
  }, [navOpen]);

  const critical = alerts.find(item => item.active && item.severity === "critical" && !item.read && !item.acknowledged_at);
  const health = healthError || worker === null ? "Unknown" : worker && Object.values(models).some(model => model.ready) ? "Monitoring" : "Degraded";
  async function signOut() {
    try { if (capture.live) await capture.stop(); await onLogout(); }
    catch (failure) { setError((failure as Error).message); }
  }
  const nav = [
    { to: "/", label: "Overview", icon: LayoutDashboard, end: true },
    { to: "/live", label: "Live monitoring", icon: Radio },
    { to: "/incidents", label: "Incidents", icon: ClipboardList },
    { to: "/alerts", label: "Alerts", icon: Bell },
    { to: "/testing", label: "Testing lab", icon: Camera },
    ...(user.role === "admin" ? [{ to: "/setup", label: "Setup", icon: Settings2 }] : []),
  ];
  return <div className="shell">
    <aside className="app-sidebar"><div className="aside-top"><Link className="brand brand-link" to="/" onClick={() => setNavOpen(false)}>SafeSight</Link><button ref={menuButton} type="button" className="ghost nav-toggle" aria-label={navOpen ? "Close navigation" : "Open navigation"} aria-expanded={navOpen} aria-controls={sidebarId} onClick={() => setNavOpen(open => !open)}>{navOpen ? <X size={20} /> : <Menu size={20} />}</button></div>
      <div id={sidebarId} className={`aside-panel${navOpen ? " open" : ""}`}><small>SAFETY OPERATIONS / 01</small><nav className="nav-links" aria-label="Primary">{nav.map(item => <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => `nav${isActive ? " active" : ""}`} onClick={() => setNavOpen(false)}><span><item.icon size={17} /> {item.label}</span><ArrowUpRight size={14} /></NavLink>)}</nav><div className="aside-bottom"><small>{user.username} · {user.role}</small><button type="button" className="ghost" onClick={() => void signOut()}><LogOut size={17} /> Sign out</button></div></div>
    </aside>
    <main ref={mainRegion} tabIndex={-1} className="app-main"><header className="app-header"><span className="app-header-label"><i /> SAFESIGHT / MONITOR & REVIEW</span><div className="app-header-actions"><span className={`header-health ${health.toLowerCase()}`} title={healthError || "Worker and model readiness"}><span className="header-health-dot" /> {health}</span><Link className="header-alert-link" to="/alerts" aria-label={`${unreadCount} unread active alerts`}><Bell size={17} /><span>{alertState === "error" ? "?" : unreadCount}</span></Link><span className="header-zone">{zone}</span></div></header>
      <span className="sr-only" aria-live="assertive">{announcement}</span>
      {critical && location.pathname !== "/alerts" && <div className="global-critical" role="alert"><Flame size={19} /><span><strong>Critical alert:</strong> {critical.title}</span><Link to={critical.incident_id ? `/incidents/${critical.incident_id}` : "/alerts"}>Open alert <ArrowUpRight size={15} /></Link></div>}
      {error && <div className="page-error" role="alert"><span>{error}</span><button type="button" onClick={() => setError("")}>Dismiss</button></div>}
      <Suspense fallback={<output className="page-loading">Loading page…</output>}><Routes>
        <Route path="/" element={<OverviewPage zone={zone} userRole={user.role} />} />
        <Route path="/live" element={<LivePage sources={sources} loading={lookupLoading} error={lookupError} refresh={refreshLookups} capture={capture} userRole={user.role} />} />
        <Route path="/incidents" element={<IncidentsPage locations={locations} zone={zone} />} />
        <Route path="/incidents/:id" element={<IncidentDetailPage locations={locations} zone={zone} />} />
        <Route path="/alerts" element={<Alerts monitoring={worker} lastChecked={lastChecked} locations={locations} sources={sources} zone={zone} onOpenIncident={id => navigate(`/incidents/${id}`)} />} />
        <Route path="/testing" element={<TestingWorkspace sources={sources} zone={zone} models={models} capture={capture} />} />
        <Route path="/setup" element={user.role === "admin" ? <section className="page setup-page"><div className="page-title"><p className="eyebrow">WORKSPACE SETTINGS</p><h1>Setup</h1><p>Configure locations, source inputs and model selection.</p></div>{lookupError && <div className="page-error" role="alert"><span>{lookupError}</span><button type="button" onClick={() => void refreshLookups()}>Retry</button></div>}{lookupLoading ? <output className="page-loading">Loading setup…</output> : !lookupError && <WorkspaceSetup zone={zone} locations={locations} refresh={refreshLookups} onError={setError} />}</section> : <section className="page page-empty"><h1>Access denied</h1><p>Only admins can open Setup.</p><Link to="/">Return to Overview</Link></section>} />
        <Route path="*" element={<section className="page page-empty"><h1>Page not found</h1><p>This SafeSight page does not exist.</p><Link to="/">Return to Overview</Link></section>} />
      </Routes></Suspense>
      <footer>SAFESIGHT <span>AI observations require human review.</span></footer>
    </main>
  </div>;
}

export function App() {
  const [user, setUser] = useState<User | null>(null), [loading, setLoading] = useState(true), [error, setError] = useState(""), [zone, setZone] = useState("Asia/Karachi");
  useEffect(() => { if (!loading && !user) document.title = "Sign in · SafeSight"; }, [loading, user]);
  useEffect(() => {
    const expired = () => setUser(null);
    window.addEventListener("auth-expired", expired);
    const controller = new AbortController();
    api<AuthResponse>("/auth/me", { signal: controller.signal }).then(result => { setCsrf(result.csrf_token); setUser(result.user); setZone(result.timezone || "Asia/Karachi"); }).catch(failure => { if ((failure as Error).name !== "AbortError") setError((failure as Error).message); }).finally(() => setLoading(false));
    return () => { controller.abort(); window.removeEventListener("auth-expired", expired); };
  }, []);
  async function logout() {
    try { await api("/auth/logout", { method: "POST" }); setUser(null); const response = await api<AuthResponse>("/auth/me"); setCsrf(response.csrf_token); }
    catch (failure) { setError((failure as Error).message); }
  }
  if (loading) return <main className="signin"><p>Connecting to SafeSight…</p></main>;
  if (!user) return <Authentication initialError={error} onLogin={account => { setError(""); setUser(account); }} />;
  return <AlertProvider><AppShell user={user} zone={zone} onLogout={logout} /></AlertProvider>;
}
