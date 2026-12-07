import { useEffect, useState } from "react";
import { useLocation, useSearchParams } from "react-router";
import { api } from "../api";
import { Incidents, type Filters } from "../Incidents";
import { localTimeToIso } from "../time";
import type { Incident, ListResponse, Location } from "../types";

const keys = ["type", "location", "status", "from", "to"] as const;
export function IncidentsPage({ locations, zone }: { locations: Location[]; zone: string }) {
  const [search, setSearch] = useSearchParams();
  const location = useLocation();
  const [response, setResponse] = useState<ListResponse<Incident> | null>(null);
  const [error, setError] = useState(""), [retry, setRetry] = useState(0);
  const page = Math.max(1, Number(search.get("page")) || 1);
  const filters: Filters = { type: search.get("type") || "", location: search.get("location") || "", status: search.get("status") || "", from: search.get("from") || "", to: search.get("to") || "" };
  const query = search.toString();
  useEffect(() => {
    void retry;
    let active = true, pending = false;
    const controller = new AbortController();
    const poll = async () => {
      if (pending || document.hidden) return;
      pending = true;
      try {
        const params = new URLSearchParams(query);
        for (const key of ["from", "to"] as const) { const value = params.get(key); if (value) params.set(key, localTimeToIso(value, zone)); }
        const result = await api<ListResponse<Incident>>(`/incidents?${params}`, { signal: controller.signal });
        if (active) { setResponse(result); setError(""); }
      } catch (failure) { if (active && (failure as Error).name !== "AbortError") setError((failure as Error).message); }
      finally { pending = false; }
    };
    void poll();
    const timer = window.setInterval(poll, 5000);
    return () => { active = false; controller.abort(); window.clearInterval(timer); };
  }, [query, zone, retry]);
  function setPage(value: number) { const next = new URLSearchParams(search); next.set("page", String(value)); setSearch(next); }
  function setFilters(value: Filters) { const next = new URLSearchParams(search); keys.forEach(key => { if (value[key]) next.set(key, value[key]); else next.delete(key); }); next.set("page", "1"); setSearch(next); }
  return <div className="page incidents-page">
    {error && <div className="page-error" role="alert"><span>Incidents are unavailable: {error}</span><button type="button" onClick={() => setRetry(value => value + 1)}>Retry</button></div>}
    {!response && !error && <output className="page-loading">Loading incidents…</output>}
    {response && !error && <Incidents items={response.items} locations={locations} total={response.total} page={page} setPage={setPage} filters={filters} setFilters={setFilters} zone={zone} returnTo={location.pathname + location.search} />}
  </div>;
}
