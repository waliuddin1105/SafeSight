import { useEffect, useId, useState } from "react";
import { ArrowLeft, Check, ShieldAlert, X } from "lucide-react";
import { Link, useParams, useSearchParams } from "react-router";
import { api } from "../api";
import { date } from "../time";
import { labels, type Incident, type Location } from "../types";

export function IncidentDetailPage({ locations, zone }: { locations: Location[]; zone: string }) {
  const { id } = useParams();
  const [search] = useSearchParams();
  const requestedReturn = search.get("return") || "";
  const returnTo = requestedReturn === "/incidents" || requestedReturn.startsWith("/incidents?") ? requestedReturn : "/incidents";
  const [incident, setIncident] = useState<Incident | null>(null);
  const titleId = useId();
  const [notes, setNotes] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false), [retry, setRetry] = useState(0);
  useEffect(() => {
    void retry;
    if (!id) return;
    const controller = new AbortController();
    setIncident(null); setError("");
    api<Incident>(`/incidents/${id}`, { signal: controller.signal }).then(setIncident).catch(failure => { if ((failure as Error).name !== "AbortError") setError((failure as Error).message); });
    return () => controller.abort();
  }, [id, retry]);
  async function review(decision: "confirmed" | "dismissed") {
    if (!id) return;
    setBusy(true); setError("");
    try {
      await api(`/incidents/${id}/review`, { method: "POST", body: JSON.stringify({ decision, notes }) });
      setIncident(await api<Incident>(`/incidents/${id}`));
      setNotes("");
    } catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }
  return <section className="page incident-detail" aria-labelledby={titleId}>
    <Link className="back-link" to={returnTo}><ArrowLeft size={17} /> Back to incidents</Link>
    {error && <div className="page-error" role="alert"><span>{error}</span><button type="button" onClick={() => setRetry(value => value + 1)}>Retry</button></div>}
    {!incident && !error && <output className="page-loading">Loading incident…</output>}
    {incident && <>
      <div className="page-title"><p className="eyebrow">INCIDENT EVIDENCE</p><h1 id={titleId}>{labels[incident.slug]}</h1><p>{incident.subtype.replaceAll("_", " ")} · {locations.find(location => location.id === incident.location_id)?.name || "Unknown location"} · {date(incident.start_at, zone)}</p></div>
      {incident.evaluation_only && <div className="evaluation-banner"><ShieldAlert size={19} /> Evaluation artifact: this result is not qualified for production.</div>}
      <div className="incident-detail-grid"><section className="detail-panel"><div className="section-head"><h2>Evidence</h2><span className={`badge ${incident.review_status}`}>{incident.review_status}</span></div>
        {incident.evidence?.length ? <div className="evidence-grid">{incident.evidence.map(evidence => <div key={evidence.id} className="evidence-item">{evidence.state === "ready" && evidence.url ? evidence.kind === "frame" ? <img src={evidence.url} alt="Incident evidence frame" /> : <video controls muted src={evidence.url} aria-label="Incident evidence clip" /> : <p>Evidence {evidence.state}{evidence.error ? `: ${evidence.error}` : ""}</p>}</div>)}</div> : <p className="muted">Evidence is unavailable for this incident.</p>}
        <p className="muted">Detection score: {Math.round(incident.score * 100)}%{incident.uncertain ? " · Uncertain observation" : ""}</p>
      </section><section className="detail-panel"><h2>Review incident</h2><p className="muted">Confirm or dismiss the observation after checking the evidence.</p><label>Review notes<textarea value={notes} onChange={event => setNotes(event.target.value)} maxLength={4000} /></label><div className="actions"><button type="button" disabled={busy} onClick={() => void review("confirmed")}><Check size={18} /> Confirm</button><button type="button" className="ghost" disabled={busy} onClick={() => void review("dismissed")}><X size={18} /> Dismiss</button></div>
        <h3>Review history</h3>{incident.reviews?.length ? <ol className="review-history">{incident.reviews.map(item => <li key={item.id}><strong>{item.decision}</strong><span>{date(item.created_at, zone)}</span>{item.notes && <p>{item.notes}</p>}</li>)}</ol> : <p className="muted">No reviews recorded yet.</p>}</section></div>
    </>}
  </section>;
}
