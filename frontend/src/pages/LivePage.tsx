import { useId, useState } from "react";
import { Camera, Radio, ShieldAlert } from "lucide-react";
import { Link } from "react-router";
import type { CaptureController } from "../capture";
import { labels, type Source } from "../types";

export function LivePage({ sources, loading, error: lookupError, refresh, capture, userRole }: {
  sources: Source[]; loading: boolean; error: string; refresh: () => Promise<void>; capture: CaptureController; userRole: "admin" | "reviewer";
}) {
  const [error, setError] = useState(""), [busy, setBusy] = useState(false);
  const titleId = useId();
  async function toggle() {
    setBusy(true); setError("");
    try { await (capture.live ? capture.stop() : capture.start()); await refresh(); }
    catch (failure) { setError((failure as Error).message); }
    finally { setBusy(false); }
  }
  const chosen = sources.find(source => source.id === capture.sourceId);
  return <section className="page live-page" aria-labelledby={titleId}>
    <div className="page-title"><p className="eyebrow">OPERATIONAL MONITORING</p><h1 id={titleId}>Live monitoring</h1><p>Manage active camera streams and watch source health.</p></div>
    {(error || lookupError) && <div className="page-error" role="alert"><span>{error || lookupError}</span><button type="button" onClick={() => void refresh()}>Retry</button></div>}
    {loading && <output className="page-loading">Loading sources…</output>}
    {!loading && !lookupError &&
      <div className="live-grid"><article className="live-console"><div className="section-head"><h2><Camera size={19} /> Camera control</h2><span className={`live-state ${capture.live ? "active" : ""}`}>{capture.live ? "CAPTURING" : "STANDBY"}</span></div>
        <div className="live-preview">{chosen?.kind === "browser" ? <video ref={capture.video} muted playsInline aria-label="Local camera preview" /> : <div className="live-preview-message"><Camera size={31} /><span>{chosen ? `${chosen.name} is processed by the backend worker.` : "Select a camera source to start."}</span></div>}</div>
        <label>Live source<select aria-label="Live source" disabled={capture.live} value={capture.sourceId} onChange={event => capture.setSourceId(event.target.value)}><option value="">Select camera source</option>{sources.filter(source => source.kind !== "upload").map(source => <option key={source.id} value={source.id}>{source.name}</option>)}</select></label>
        <button type="button" disabled={!capture.sourceId || busy} onClick={() => void toggle()}>{capture.live ? "Stop capture" : "Start capture"} <Radio size={17} /></button>
        <p className="muted">Browser camera permission is requested when you start. Audio is disabled.</p>
      </article><section className="live-sources"><div className="section-head"><h2>Source status</h2><span>{sources.filter(source => source.active).length} active</span></div>{sources.length ? <div className="source-list">{sources.map(source => <article key={source.id} className="source-card"><div><span className={`source-indicator ${source.active ? "active" : ""}`} /><strong>{source.name}</strong><small>{source.kind.toUpperCase()} · {source.health.status || (source.active ? "active" : "idle")}</small></div><p>{source.health.dropped_frames || 0} dropped frames</p><div className="source-models">{source.enabled_models.map(slug => <span key={slug}>{labels[slug]}</span>)}</div></article>)}</div> : <div className="page-empty"><ShieldAlert size={25} /><strong>No sources configured</strong><p>{userRole === "admin" ? <>Add a source in <Link to="/setup">Setup</Link>.</> : "Ask an admin to add a source."}</p></div>}</section></div>
    }
  </section>;
}
