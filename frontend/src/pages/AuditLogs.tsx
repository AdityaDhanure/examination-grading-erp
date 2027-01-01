import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { RefreshCw, Search } from "lucide-react";
import api, { getErrorMessage } from "../api/client";
import { PageHeader, Panel, LoadingState, ErrorMessage } from "../components/UI";
import "./reports.css";

type Log = { id: number; user_id: number | null; actor: string | null; action: string; entity_type: string | null; entity_id: number | null; created_at: string };
type History = { items: Log[]; total: number; page: number; page_size: number; actions: string[]; entity_types: string[] };
type Filters = { q: string; action: string; entity_type: string; date_from: string; date_to: string };
const blank: Filters = { q: "", action: "", entity_type: "", date_from: "", date_to: "" };
const PAGE_SIZE = 25;

export default function AuditLogs() {
  const [draft, setDraft] = useState<Filters>(blank);
  const [filters, setFilters] = useState<Filters>(blank);
  const [page, setPage] = useState(1);
  const [history, setHistory] = useState<History | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    async function load() {
      setLoading(true); setError("");
      try {
        const params = { ...Object.fromEntries(Object.entries(filters).filter(([, value]) => value !== "")), page, page_size: PAGE_SIZE };
        const response = await api.get<History>("/reports/audit-logs", { params, signal: controller.signal });
        if (active) setHistory(response.data);
      } catch (err) { if (active) { setError(getErrorMessage(err)); setHistory(null); } }
      finally { if (active) setLoading(false); }
    }
    void load();
    return () => { active = false; controller.abort(); };
  }, [filters, page, refresh]);

  function apply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (draft.date_from && draft.date_to && draft.date_from > draft.date_to) {
      setError("From date must not be after To date.");
      return;
    }
    setFilters({ ...draft }); setPage(1);
  }

  const pages = Math.max(1, Math.ceil((history?.total ?? 0) / PAGE_SIZE));
  return <>
    <PageHeader title="Audit Logs" description="Review recorded administrative and examination operations." action={
      <button className="btn btn-secondary" disabled={loading} onClick={() => setRefresh(v => v + 1)}><RefreshCw size={17} /> Refresh</button>
    } />
    <Panel title="Filter activity">
      <form onSubmit={apply}>
        <div className="report-filter">
          <label>Search<input value={draft.q} maxLength={100} placeholder="Actor, action, entity or ID" onChange={e => setDraft(v => ({ ...v, q: e.target.value }))} /></label>
          <label>Action<select value={draft.action} onChange={e => setDraft(v => ({ ...v, action: e.target.value }))}>
            <option value="">All actions</option>
            {(history?.actions ?? []).map(value => <option key={value} value={value}>{value.replaceAll("_", " ")}</option>)}
          </select></label>
          <label>Entity type<select value={draft.entity_type} onChange={e => setDraft(v => ({ ...v, entity_type: e.target.value }))}>
            <option value="">All entities</option>
            {(history?.entity_types ?? []).map(value => <option key={value} value={value}>{value}</option>)}
          </select></label>
          <label>From date (UTC)<input type="date" value={draft.date_from} onChange={e => setDraft(v => ({ ...v, date_from: e.target.value }))} /></label>
          <label>To date (UTC)<input type="date" value={draft.date_to} onChange={e => setDraft(v => ({ ...v, date_to: e.target.value }))} /></label>
        </div>
        <div className="report-buttons">
          <button type="submit" className="btn btn-primary" disabled={loading}><Search size={16} /> Apply filters</button>
          <button type="button" className="btn btn-secondary" disabled={loading} onClick={() => { setDraft(blank); setFilters({ ...blank }); setPage(1); }}>Clear filters</button>
        </div>
      </form>
    </Panel>
    {error && <ErrorMessage message={error} />}
    <Panel title="Activity history">
      {loading ? <LoadingState /> : history && <>
        <div className="table-wrapper"><table className="data-table">
          <thead><tr><th>Time (local)</th><th>Actor</th><th>Action</th><th>Entity</th><th>Entity ID</th></tr></thead>
          <tbody>{history.items.map(log => <tr key={log.id}>
            <td>{new Date(log.created_at).toLocaleString("en-IN")}</td>
            <td>{log.actor ?? (log.user_id ? "User #" + log.user_id : "System / unknown")}</td>
            <td><span className="report-action">{log.action.replaceAll("_", " ")}</span></td>
            <td>{log.entity_type ?? "—"}</td><td>{log.entity_id ?? "—"}</td>
          </tr>)}
          {!history.items.length && <tr><td className="empty-cell" colSpan={5}>No matching activity found.</td></tr>}</tbody>
        </table></div>
        <div className="report-pagination">
          <span>{history.total} records · Page {history.page} of {pages}</span>
          <div className="report-buttons">
            <button className="btn btn-secondary" disabled={page <= 1} onClick={() => setPage(value => value - 1)}>Previous</button>
            <button className="btn btn-secondary" disabled={page >= pages} onClick={() => setPage(value => value + 1)}>Next</button>
          </div>
        </div>
      </>}
    </Panel>
  </>;
}
