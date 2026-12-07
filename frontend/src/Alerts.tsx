import { useCallback, useEffect, useId, useRef, useState } from "react";
import { AlertCircle, AlertTriangle, Bell, Check, CheckCheck, Clock3, Flame, Info, ShieldCheck, Volume2, VolumeX } from "lucide-react";
import { api } from "./api";
import type { Incident, Location, Source } from "./types";

interface AlertItem {
  id: string; incident_id: string | null; location_id: string | null;
  title: string; kind: string; severity: string; active: boolean; read: boolean;
  acknowledged_at: string | null;
  details: { reason?: string; location?: string; uncertain?: boolean; delivery_failed?: boolean };
  created_at: string;
}
const SOUND_KEY = "safesight.alertSound";
function storedSound() { try { return localStorage.getItem(SOUND_KEY) === "on"; } catch { return false; } }
function beep() {
  try {
    const context = new AudioContext(), oscillator = context.createOscillator(), gain = context.createGain();
    oscillator.type = "sine"; oscillator.frequency.value = 740;
    gain.gain.setValueAtTime(0.0001, context.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.08, context.currentTime + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.0001, context.currentTime + 0.19);
    oscillator.connect(gain).connect(context.destination);
    oscillator.start(); oscillator.stop(context.currentTime + 0.2);
    oscillator.onended = () => { void context.close(); };
  } catch { /* Audio may be unavailable. */ }
}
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
  const [items, setItems] = useState<AlertItem[]>([]);
  const headingId = useId();
  const [details, setDetails] = useState<Record<string, Incident>>({});
  const [sound, setSound] = useState(storedSound);
  const soundRef = useRef(sound), seen = useRef<Set<string> | null>(null), pending = useRef(false), loadedDetails = useRef(new Set<string>());
  const [state, setState] = useState<"loading" | "ready" | "error">("loading");
  const [error, setError] = useState(""), [now, setNow] = useState(Date.now()), [announcement, setAnnouncement] = useState("");

  const refresh = useCallback(async () => {
    if (pending.current) return;
    pending.current = true;
    try {
      const response = await api<{ items: AlertItem[] }>("/alerts");
      const ids = new Set(response.items.filter(item => item.active && item.severity === "critical" && !item.acknowledged_at).map(item => item.id));
      if (seen.current) {
        const fresh = [...ids].filter(id => !seen.current?.has(id));
        if (fresh.length) { setAnnouncement(`${fresh.length} new critical alert${fresh.length === 1 ? "" : "s"}`); if (soundRef.current) beep(); }
      }
      seen.current = new Set([...(seen.current || []), ...ids]);
      setItems(response.items); setState("ready"); setError("");
      const incidentIds = [...new Set(response.items.map(item => item.incident_id).filter((id): id is string => !!id))].filter(id => !loadedDetails.current.has(id)).slice(0, 20);
      await Promise.all(incidentIds.map(async id => {
        try { const detail = await api<Incident>(`/incidents/${id}`); loadedDetails.current.add(id); setDetails(current => ({ ...current, [id]: detail })); }
        catch { /* Alert remains visible without evidence. */ }
      }));
    } catch (failure) { setError((failure as Error).message); setState("error"); }
    finally { pending.current = false; }
  }, []);
  useEffect(() => {
    let alive = true;
    const poll = () => { if (alive && !document.hidden) void refresh(); };
    poll();
    const timer = window.setInterval(poll, 5000), clock = window.setInterval(() => setNow(Date.now()), 1000);
    return () => { alive = false; window.clearInterval(timer); window.clearInterval(clock); };
  }, [refresh]);
  function toggleSound() {
    const next = !sound; soundRef.current = next; setSound(next);
    try { localStorage.setItem(SOUND_KEY, next ? "on" : "off"); } catch { /* Storage may be disabled. */ }
    if (next) beep();
  }
  async function action(id: string, command: "read" | "acknowledge") {
    try { await api(`/alerts/${id}/${command}`, { method: "POST" }); await refresh(); }
    catch (failure) { setError((failure as Error).message); setState("error"); }
  }
  async function markAllRead() {
    try { for (const item of items.filter(item => !item.read)) await api(`/alerts/${item.id}/read`, { method: "POST" }); await refresh(); }
    catch (failure) { setError((failure as Error).message); setState("error"); }
  }
  const unread = items.filter(item => !item.read);
  const critical = items.filter(item => item.active && item.severity === "critical" && !item.acknowledged_at);
  const sorted = [...items].sort((a, b) => Number(b.severity === "critical" && !b.read) - Number(a.severity === "critical" && !a.read) || new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
  const stale = lastChecked !== null && now - lastChecked > 15000, healthy = monitoring === true && !stale;
  const checked = lastChecked === null ? null : Math.max(0, Math.floor((now - lastChecked) / 1000));
  return <section className="alert-center" aria-labelledby={headingId}>
    <div className="alert-header">
      <div className="alert-heading"><div className="alert-heading-icon"><Bell size={20} aria-hidden="true" /></div><div><p className="alert-kicker">MONITORING DESK</p><h2 id={headingId}>Alerts <output className={`alert-count ${unread.length === 0 ? "zero" : unread.some(item => item.severity === "critical") ? "critical" : "warning"}`} aria-label={`${unread.length} unread alerts`}>{unread.length}</output></h2></div></div>
      <div className="alert-controls"><button type="button" className="alert-control" onClick={toggleSound} aria-pressed={sound} title={sound ? "Mute audible alerts" : "Enable audible alerts and play a test sound"}>{sound ? <Volume2 size={18} /> : <VolumeX size={18} />}<span>Sound alerts: {sound ? "On" : "Off"}</span></button><button type="button" className="alert-control" onClick={() => void markAllRead()} disabled={!unread.length || state !== "ready"}><CheckCheck size={18} /> Mark all read</button></div>
    </div>
    <span className="sr-only" aria-live="assertive">{announcement}</span>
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
