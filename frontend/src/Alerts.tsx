import { useEffect, useId, useRef, useState } from "react";
import { AlertCircle, AlertTriangle, Bell, Check, CheckCheck, Clock3, Flame, Info, ShieldCheck, Volume2, VolumeX } from "lucide-react";
import { api } from "./api";
import { useAlertStore } from "./AlertStore";
import type { Incident, Location, Source } from "./types";
function relative(value: string, now: number) {
  const seconds = Math.max(0, Math.floor((now - new Date(value).getTime()) / 1000));
  if (seconds < 60) return "Just now";
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ago`;
  if (seconds < 86400) return `${Math.floor(seconds / 3600)}h ago`;
  return `${Math.floor(seconds / 86400)}d ago`;
}
function severityIcon(severity: string) {
  if (severity === "critical") return <Flame size={14} aria-hidden="true" />;
  if (severity === "high" || severity === "warning") return <AlertTriangle size={14} aria-hidden="true" />;
  return <Info size={14} aria-hidden="true" />;
}

export function Alerts({ monitoring, lastChecked, locations, sources, zone, onOpenIncident }: {
  monitoring: boolean | null; lastChecked: number | null; locations: Location[]; sources: Source[];
  zone: string; onOpenIncident: (id: string) => void;
}) {
  const { items, unreadCount, state, error, sound, refresh, toggleSound, action, markAllRead } = useAlertStore();
  const headingId = useId();
  const [details, setDetails] = useState<Record<string, Incident>>({});
  const loadedDetails = useRef(new Set<string>());
  const [now, setNow] = useState(Date.now());
  useEffect(() => {
    const clock = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(clock);
  }, []);
  useEffect(() => {
    const ids = [...new Set(items.map(item => item.incident_id).filter((id): id is string => !!id))].filter(id => !loadedDetails.current.has(id)).slice(0, 20);
    void Promise.all(ids.map(async id => {
      try { const detail = await api<Incident>(`/incidents/${id}`); loadedDetails.current.add(id); setDetails(current => ({ ...current, [id]: detail })); }
      catch { /* Alert remains visible without evidence. */ }
    }));
  }, [items]);
  const unread = items.filter(item => !item.read);
  const critical = items.filter(item => item.active && item.severity === "critical" && !item.acknowledged_at);
  const sorted = [...items].sort((a, b) => Number(b.severity === "critical" && !b.read) - Number(a.severity === "critical" && !a.read) || new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
  const stale = lastChecked !== null && now - lastChecked > 15000, healthy = monitoring === true && !stale;
  const checked = lastChecked === null ? null : Math.max(0, Math.floor((now - lastChecked) / 1000));
  return <section className="alert-center" aria-labelledby={headingId}>
    <div className="alert-header">
      <div className="alert-heading"><div className="alert-heading-icon"><Bell size={20} aria-hidden="true" /></div><div><p className="alert-kicker">MONITORING DESK</p><h2 id={headingId}>Alerts <output className={`alert-count ${unreadCount === 0 ? "zero" : unread.some(item => item.severity === "critical") ? "critical" : "warning"}`} aria-label={`${unreadCount} unread alerts`}>{unreadCount}</output></h2></div></div>
      <div className="alert-controls"><button type="button" className="alert-control" onClick={toggleSound} aria-pressed={sound} title={sound ? "Mute audible alerts" : "Enable audible alerts and play a test sound"}>{sound ? <Volume2 size={18} /> : <VolumeX size={18} />}<span>Sound alerts: {sound ? "On" : "Off"}</span></button><button type="button" className="alert-control" onClick={() => void markAllRead()} disabled={!unread.length || state !== "ready"}><CheckCheck size={18} /> Mark all read</button></div>
    </div>
    {state === "loading" && <output className="alert-skeleton" aria-label="Loading alerts"><span /><span /><span /></output>}
    {state === "error" && <div className="alert-error" role="alert"><AlertCircle size={22} /><div><strong>Alerts are unavailable</strong><p>{error || "The alert connection stopped. Monitoring status cannot be confirmed."}</p></div><button type="button" onClick={() => void refresh()}>Retry</button></div>}
    {state === "ready" && <>
      {critical.length > 0 && <div className="critical-banner" role="alert"><div className="critical-banner-icon"><Flame size={22} /></div><div><strong>Critical alert needs acknowledgement</strong><p>{critical[0].title} · {critical[0].details.location || locations.find(location => location.id === critical[0].location_id)?.name || "Unknown location"}{critical.length > 1 ? ` · ${critical.length - 1} more critical` : ""}</p></div><button type="button" onClick={() => void action(critical[0].id, "acknowledge")}>Acknowledge</button></div>}
      {items.length === 0 && <div className={`alert-empty ${healthy ? "healthy" : "disconnected"}`} aria-live="polite"><div className="alert-empty-icon">{healthy ? <ShieldCheck size={25} /> : <AlertTriangle size={25} />}</div><div><strong>{healthy ? "No active alerts" : "Monitoring status needs attention"}</strong><p>{healthy ? "Monitoring is running. New alerts will appear here." : monitoring === false ? "The inference worker is offline. New activity may not be analyzed." : "Monitoring status is unavailable. Check the connection before relying on this view."}</p>{checked !== null && <small><Clock3 size={13} /> Last checked {checked}s ago</small>}</div></div>}
      {items.length > 0 && <div className="alert-list" aria-live="polite">{sorted.map(item => {
        const incidentId = item.incident_id;
        const incident = incidentId ? details[incidentId] : undefined;
        const location = item.details.location || locations.find(entry => entry.id === item.location_id)?.name || "Unknown location";
        const source = sources.find(entry => entry.id === (incident as (Incident & { source_id?: string }) | undefined)?.source_id)?.name;
        const evidence = incident?.evidence?.find(entry => entry.kind === "frame" && entry.state === "ready" && entry.url);
        return <article key={item.id} className={`alert-row ${item.read ? "is-read" : "is-unread"}`}>
          <div className="alert-row-main"><div className="alert-row-top"><span className={`alert-severity severity-${["critical", "high", "warning", "info"].includes(item.severity) ? item.severity : "info"}`}>{severityIcon(item.severity)} {item.severity}</span>{!item.read && <span className="alert-unread-dot">Unread</span>}</div><h3>{item.title}</h3><p className="alert-meta"><span>{item.kind.replaceAll("_", " ")}</span><span>{location}{source ? ` / ${source}` : ""}</span></p><p className="alert-time"><time dateTime={item.created_at} title={new Date(item.created_at).toLocaleString(undefined, { timeZone: zone })}>{relative(item.created_at, now)} · {new Date(item.created_at).toLocaleString(undefined, { timeZone: zone })}</time></p><div className="alert-labels">{(incident?.uncertain || item.details.uncertain) && <span>Uncertain</span>}{incident?.evaluation_only && <span>Evaluation only</span>}{item.details.delivery_failed && <span className="delivery-failed">Email delivery failed</span>}{item.acknowledged_at && <span><Check size={13} /> Acknowledged</span>}</div></div>
          <div className="alert-row-side"><div className="alert-thumb">{evidence?.url ? <img src={evidence.url} alt={`Detection evidence for ${item.title}`} loading="lazy" /> : <span>Evidence unavailable</span>}</div><div className="alert-actions">{incidentId && <button type="button" onClick={() => onOpenIncident(incidentId)}>Open incident</button>}{!item.read && <button type="button" className="alert-text-action" onClick={() => void action(item.id, "read")}>Mark read</button>}{item.active && !item.acknowledged_at && item.severity !== "critical" && <button type="button" className="alert-text-action" onClick={() => void action(item.id, "acknowledge")}>Acknowledge</button>}</div></div>
        </article>;
      })}</div>}
    </>}
  </section>;
}
