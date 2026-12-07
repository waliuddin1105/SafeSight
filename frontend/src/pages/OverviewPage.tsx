import { useEffect, useId, useState } from "react";
import { Activity, ArrowUpRight, Camera, Flame, ShieldCheck } from "lucide-react";
import { Link } from "react-router";
import { api } from "../api";
import { useAlertStore } from "../AlertStore";
import { date } from "../time";
import { labels, slugs, type OverviewResponse } from "../types";

export function OverviewPage({ zone, userRole }: { zone: string; userRole: "admin" | "reviewer" }) {
  const [snapshot, setSnapshot] = useState<OverviewResponse | null>(null);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const titleId = useId();
  const { items: alerts, unreadCount, state: alertState } = useAlertStore();
  useEffect(() => {
    void retry;
    let active = true, pending = false;
    const poll = async () => {
      if (pending || document.hidden) return;
      pending = true;
      try {
        const result = await api<OverviewResponse>("/overview?page=1");
        if (active) { setSnapshot(result); setError(""); }
      } catch (failure) { if (active) setError((failure as Error).message); }
      finally { pending = false; }
    };
    void poll();
    const timer = window.setInterval(poll, 5000);
    return () => { active = false; window.clearInterval(timer); };
  }, [retry]);
  const critical = alerts.filter(item => item.active && item.severity === "critical" && !item.acknowledged_at).slice(0, 3);
  return <section className="page overview-page" aria-labelledby={titleId}>
    <div className="page-title"><p className="eyebrow">YOUR SAFETY DESK</p><h1 id={titleId}>Safety overview</h1><p>What needs attention across your monitoring workspace.</p></div>
    {error && <div className="page-error" role="alert"><span>Overview is unavailable: {error}</span><button type="button" onClick={() => setRetry(value => value + 1)}>Retry</button></div>}
    {!snapshot && !error && <output className="page-loading">Loading safety overview…</output>}
    {snapshot && !error && <>
      {snapshot.models.items.fusion && !snapshot.models.items.fusion.ready && <output className="page-note">Smoke-source fusion awaits joint validation. Unresolved smoke remains reviewable.</output>}
      <div className="summary-grid">
        <Link to="/incidents" className="summary-card"><span><ShieldCheck size={19} /> Incident register</span><strong>{snapshot.incidents.total}</strong><small>Recorded incidents <ArrowUpRight size={15} /></small></Link>
        <Link to="/alerts" className="summary-card"><span><Flame size={19} /> Alerts</span><strong>{unreadCount}</strong><small>Unread active alerts <ArrowUpRight size={15} /></small></Link>
        <Link to="/live" className="summary-card"><span><Camera size={19} /> Sources</span><strong>{snapshot.sources.filter(source => source.active).length}<em> / {snapshot.sources.length}</em></strong><small>Active sources <ArrowUpRight size={15} /></small></Link>
        <div className="summary-card"><span><Activity size={19} /> Worker</span><strong className="status-word">{snapshot.models.worker_alive ? "Online" : "Offline"}</strong><small>{snapshot.models.worker_alive ? "Inference available" : "Monitoring needs attention"}</small></div>
      </div>
      <div className="overview-columns">
        <section className="overview-panel"><div className="section-head"><h2>Latest critical alerts</h2><Link to="/alerts">View all <ArrowUpRight size={15} /></Link></div>{alertState !== "ready" ? <p className="muted">Alert status is {alertState === "error" ? "unavailable" : "loading"}.</p> : critical.length ? <ul>{critical.map(item => <li key={item.id}><span className="critical-dot" /><div><strong>{item.title}</strong><small>{item.details.location || "Unknown location"} · {date(item.created_at, zone)}</small></div><Link to={item.incident_id ? `/incidents/${item.incident_id}` : "/alerts"}>Open</Link></li>)}</ul> : <p className="muted">No critical alerts awaiting acknowledgement.</p>}</section>
        <section className="overview-panel"><div className="section-head"><h2>Recent incidents</h2><Link to="/incidents">View register <ArrowUpRight size={15} /></Link></div>{snapshot.incidents.items.length ? <ul>{snapshot.incidents.items.slice(0, 5).map(item => <li key={item.id}><div><strong>{labels[item.slug]}</strong><small>{snapshot.locations.find(location => location.id === item.location_id)?.name || "Unknown location"} · {date(item.start_at, zone)}</small></div><Link to={`/incidents/${item.id}`}>Review</Link></li>)}</ul> : <p className="muted">No incidents recorded yet.</p>}</section>
      </div>
      <section className="overview-panel overview-health"><div className="section-head"><h2>Monitoring readiness</h2><Link to="/live">Sources <ArrowUpRight size={15} /></Link></div><div className="health">{slugs.map(slug => <div key={slug}><span className={`dot ${snapshot.models.items[slug]?.ready ? "ok" : ""}`} /><span>{labels[slug]}<small>{snapshot.models.items[slug]?.ready ? snapshot.models.items[slug]?.evaluation_only ? "Evaluation only" : "Ready" : "Unavailable"}</small></span></div>)}</div>{snapshot.sources.length ? <p className="muted">{snapshot.sources.length} configured source{snapshot.sources.length === 1 ? "" : "s"}; {snapshot.sources.filter(source => source.active).length} active.</p> : <p className="muted">No sources configured. {userRole === "admin" ? <>Add one in <Link to="/setup">Setup</Link>.</> : "Ask an admin to add one."}</p>}</section>
    </>}
  </section>;
}
