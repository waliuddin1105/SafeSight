import { ArrowUpRight, ShieldCheck } from "lucide-react";
import { Link } from "react-router";
import { date } from "./time";
import { labels, slugs, type Incident, type Location } from "./types";

export interface Filters { type: string; location: string; status: string; from: string; to: string; }
export function Incidents({ items, locations, total, page, setPage, filters, setFilters, zone, returnTo }: {
  items: Incident[];
  locations: Location[];
  total: number;
  page: number;
  setPage: (page: number) => void;
  filters: Filters;
  setFilters: (filters: Filters) => void;
  zone: string;
  returnTo: string;
}) {
  return <section>
    <div className="section-head"><h1>Incidents</h1><span>Evidence first. Review with context.</span></div>
    <div className="filters">
      {(["type", "location", "status"] as const).map(key => <label key={key}>{key}
        <select aria-label={`${key} filter`} value={filters[key]} onChange={event => { setPage(1); setFilters({ ...filters, [key]: event.target.value }); }}>
          <option value="">All {key}</option>
          {(key === "type" ? slugs.map(slug => [slug, labels[slug]]) : key === "location" ? locations.map(location => [location.id, location.name]) : ["pending", "confirmed", "dismissed"].map(status => [status, status])).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
        </select>
      </label>)}
      {(["from", "to"] as const).map(key => <label key={key}>{key} ({zone})
        <input type="datetime-local" value={filters[key]} onChange={event => { setPage(1); setFilters({ ...filters, [key]: event.target.value }); }} />
      </label>)}
    </div>
    {/* biome-ignore lint/a11y/useSemanticElements: A focusable scroll container needs an accessible region name. */}
    {/* biome-ignore lint/a11y/noNoninteractiveTabindex: Keyboard users need to scroll a wide register. */}
    <div className="table-wrap" role="region" aria-label="Incident register table" tabIndex={0}>
      <table aria-label="Incident register"><thead><tr><th>Behavior / evidence</th><th>Recorded</th><th>Location</th><th>Detection score</th><th>Review</th><th /></tr></thead><tbody>
        {items.map(item => <tr key={item.id}>
          <td data-label="Behavior / evidence"><span><b>{labels[item.slug]}</b><small>{item.subtype.replaceAll("_", " ")}{item.uncertain ? " · uncertain" : ""}{item.evaluation_only ? " · evaluation" : ""}</small></span></td>
          <td data-label="Recorded"><span>{date(item.start_at, zone)}<small>Video +{item.start_offset.toFixed(1)}s</small></span></td>
          <td data-label="Location"><span>{locations.find(location => location.id === item.location_id)?.name || "Unknown location"}</span></td>
          <td data-label="Detection score"><span>{Math.round(item.score * 100)}%</span></td>
          <td data-label="Review"><span className={`badge ${item.review_status}`}>{item.review_status}</span></td>
          <td><Link className="button ghost" to={`/incidents/${item.id}?return=${encodeURIComponent(returnTo)}`}>Review <ArrowUpRight size={16} /></Link></td>
        </tr>)}
      </tbody></table>
      {!items.length && <div className="empty"><ShieldCheck size={32} /><h3>No incidents in this view</h3><p>Adjust the filters or connect a source.</p></div>}
    </div>
    <div className="pagination"><button type="button" className="ghost" disabled={page === 1} onClick={() => setPage(page - 1)}>Previous</button><span>Page {page}</span><button type="button" className="ghost" disabled={page * 25 >= total} onClick={() => setPage(page + 1)}>Next</button></div>
  </section>;
}
