import { useEffect, useState } from "react";
import { Bell, Volume2 } from "lucide-react";
import { api } from "./api";

interface AlertItem {
  id: string;
  incident_id: string | null;
  title: string;
  kind: string;
  severity: string;
  active: boolean;
  read: boolean;
  acknowledged_at: string | null;
  details: { reason?: string; location?: string };
  created_at: string;
}

export function Alerts({ onError }: { onError: (message: string) => void }) {
  const [items, setItems] = useState<AlertItem[]>([]);
  const [open, setOpen] = useState(false);
  const [sound, setSound] = useState(false);
  const [criticalSeen, setCriticalSeen] = useState("");
  async function refresh() {
    const response = await api<{ items: AlertItem[] }>("/alerts");
    setItems(response.items);
  }
  useEffect(() => {
    let alive = true;
    const poll = () => {
      if (!alive || document.hidden) return;
      refresh().catch((error) => alive && onError(error.message));
    };
    poll();
    const timer = window.setInterval(poll, 5000);
    return () => { alive = false; window.clearInterval(timer); };
  }, []);
  const critical = items.filter((item) => item.active && item.severity === "critical" && !item.acknowledged_at);
  useEffect(() => {
    const latest = critical[0]?.id || "";
    if (!sound || !latest || latest === criticalSeen) return;
    setCriticalSeen(latest);
    const context = new AudioContext();
    const oscillator = context.createOscillator();
    oscillator.frequency.value = 660;
    oscillator.connect(context.destination);
    oscillator.start();
    window.setTimeout(() => { oscillator.stop(); void context.close(); }, 200);
  }, [critical, criticalSeen, sound]);
  async function action(id: string, command: "read" | "acknowledge") {
    try {
      await api(`/alerts/${id}/${command}`, { method: "POST" });
      await refresh();
    } catch (error) { onError((error as Error).message); }
  }
  return <section className="alert-center" aria-label="Safety alerts">
    {critical.length > 0 && <div className="critical-banner" role="alert">Monitoring needs attention: {critical[0].title} ({critical[0].details.location || "unknown location"}). {critical.length > 1 && `${critical.length - 1} more critical alerts.`}</div>}
    <div className="alert-toolbar">
      <button type="button" onClick={() => setOpen(!open)} aria-expanded={open}><Bell size={18} /> Alerts ({items.filter((item) => !item.read).length})</button>
      <button type="button" onClick={() => setSound(!sound)} aria-pressed={sound} title="Enable or disable alert sound"><Volume2 size={18} /> Sound {sound ? "on" : "off"}</button>
    </div>
    {open && <div className="alert-list">
      {items.length === 0 && <p>No alerts recorded.</p>}
      {items.map((item) => <article key={item.id} className={item.severity === "critical" ? "alert-critical" : ""}>
        <strong>{item.severity.toUpperCase()} · {item.title}</strong>
        <span>{item.details.location || "Unknown location"} · {new Date(item.created_at).toLocaleString()}</span>
        <p>{item.kind === "outage" ? item.details.reason?.replaceAll("_", " ") : item.acknowledged_at ? "Acknowledged" : "Needs review"}</p>
        <div>{!item.read && <button onClick={() => action(item.id, "read")}>Mark read</button>}{item.active && !item.acknowledged_at && <button onClick={() => action(item.id, "acknowledge")}>Acknowledge</button>}{item.incident_id && <a href="#incidents">View incidents</a>}</div>
      </article>)}
    </div>}
  </section>;
}
