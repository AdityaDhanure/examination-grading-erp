import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { RefreshCw } from "lucide-react";
import api, { getErrorMessage } from "../api/client";
import DataTable from "../components/DataTable";
import { PageHeader, Panel, LoadingState, ErrorMessage, StatusBadge } from "../components/UI";
import "./administration.css";

type Value = string | number | boolean | null;
type RecordRow = { id: number; [key: string]: Value };
type User = { id: number; full_name: string; email: string; is_active: boolean; role: { code: string } };
type Field = { key: string; type?: "number" | "date" | "bool" | "choice" | "ref"; options?: string[]; ref?: string; role?: string; initial?: string; locked?: boolean; step?: string };
type Section = { label: string; endpoint: string; fields: Field[]; list: string[] };
const field = (key: string, locked = false): Field => ({ key, locked });
const num = (key: string, locked = false, step = "1"): Field => ({ key, type: "number", locked, step });
const ref = (key: string, endpoint: string, role?: string): Field => ({ key, type: "ref", ref: endpoint, role, locked: true });
const active: Field = { key: "is_active", type: "bool", initial: "true" };
const choice = (key: string, options: string[], locked = false): Field => ({ key, type: "choice", options, initial: options[0], locked });
const sections: Section[] = [
  { label: "Departments", endpoint: "departments", fields: [field("code"), field("name"), active], list: ["id", "code", "name", "is_active"] },
  { label: "Programmes", endpoint: "programmes", fields: [ref("department_id", "departments"), field("code"), field("name"), num("duration_semesters", true), active], list: ["id", "code", "name", "department_id", "duration_semesters", "is_active"] },
  { label: "Academic Terms", endpoint: "terms", fields: [field("academic_year", true), { ...choice("term_number", ["1", "2"], true), type: "choice" }, { key: "start_date", type: "date" }, { key: "end_date", type: "date" }, active], list: ["id", "academic_year", "term_number", "start_date", "end_date", "is_active"] },
  { label: "Courses", endpoint: "courses", fields: [ref("programme_id", "programmes"), field("code"), field("name"), num("credits", true, "0.01"), num("semester_number", true), choice("course_type", ["THEORY", "PRACTICAL", "PROJECT"], true), active], list: ["id", "code", "name", "programme_id", "credits", "semester_number", "course_type", "is_active"] },
  { label: "Students", endpoint: "students", fields: [ref("user_id", "users", "STUDENT"), ref("programme_id", "programmes"), field("registration_number"), field("roll_number"), num("admission_year", true), num("current_semester"), active], list: ["id", "full_name", "registration_number", "roll_number", "programme_id", "current_semester", "is_active"] },
  { label: "Faculty", endpoint: "faculty", fields: [ref("user_id", "users", "FACULTY"), ref("department_id", "departments"), field("employee_code"), field("designation"), active], list: ["id", "full_name", "employee_code", "department_id", "designation", "is_active"] },
  { label: "Enrollments", endpoint: "enrollments", fields: [ref("student_id", "students"), ref("course_id", "courses"), ref("academic_term_id", "terms"), choice("status", ["ENROLLED", "COMPLETED", "WITHDRAWN"])], list: ["id", "student_id", "course_id", "academic_term_id", "status"] },
  { label: "Faculty Assignments", endpoint: "faculty-assignments", fields: [ref("faculty_id", "faculty"), ref("course_id", "courses"), ref("academic_term_id", "terms"), active], list: ["id", "faculty_id", "course_id", "academic_term_id", "is_active"] },
];
const label = (key: string) => key.replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase());
type Option = { value: string; label: string; role?: string };
function option(row: RecordRow): Option {
  return {
    value: String(row.id),
    label: [row.code ?? row.registration_number ?? row.employee_code ?? row.academic_year, row.name ?? row.full_name ?? (row.term_number ? "Term " + row.term_number : null)]
      .filter(Boolean).join(" — ") || "ID " + row.id,
  };
}

function RecordEditor({ section, target, close, saved }: { section: Section; target: RecordRow | null; close: () => void; saved: () => void }) {
  const fields = section.fields.filter(f => !target || !f.locked);
  const [values, setValues] = useState<Record<string, string>>(() => Object.fromEntries(fields.map(f => [f.key, target ? String(target[f.key] ?? "") : f.initial ?? ""])));
  const [refs, setRefs] = useState<Record<string, Option[]>>({});
  const [loading, setLoading] = useState(!target);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  useEffect(() => {
    let alive = true;
    async function load() {
      try {
        const endpoints = target ? [] : [...new Set(section.fields.flatMap(f => f.ref ? [f.ref] : []))];
        const entries = await Promise.all(endpoints.map(async endpoint => {
          if (endpoint === "users") {
            const response = await api.get<User[]>("/users");
            return [endpoint, response.data.filter(u => u.is_active).map(u => ({ value: String(u.id), label: u.full_name + " — " + u.email, role: u.role.code }))] as const;
          }
          const response = await api.get<RecordRow[]>("/academic/" + endpoint);
          return [endpoint, response.data.filter(r => r.is_active !== false).map(option)] as const;
        }));
        if (alive) setRefs(Object.fromEntries(entries));
      } catch (err) {
        if (alive) setError(getErrorMessage(err));
      } finally {
        if (alive) setLoading(false);
      }
    }
    void load();
    return () => { alive = false; };
  }, [section, target]);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setSaving(true); setError("");
    try {
      const payload = Object.fromEntries(fields.map(f => {
        const value = values[f.key];
        return [f.key, f.type === "bool" ? value === "true" : f.type === "ref" || f.type === "number" || f.key === "term_number" ? Number(value) : value];
      }));
      if (target) await api.patch("/academic/" + section.endpoint + "/" + target.id, payload);
      else await api.post("/academic/" + section.endpoint, payload);
      saved();
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setSaving(false); }
  }
  return <Panel title={target ? "Edit " + section.label + " record #" + target.id : "Add " + section.label + " record"}>
    {error && <ErrorMessage message={error} />}
    {loading ? <LoadingState /> : <form onSubmit={submit}>
      <div className="admin-fields">
        {fields.map(f => <label key={f.key}>{label(f.key)}
          {f.type === "bool" || f.type === "choice" || f.type === "ref" ?
            <select required value={values[f.key]} onChange={e => setValues(v => ({ ...v, [f.key]: e.target.value }))}>
              {f.type === "ref" && <option value="">Select {label(f.key)}</option>}
              {f.type === "ref" ? (refs[f.ref ?? ""] ?? []).filter(o => !f.role || o.role === f.role).map(o => <option key={o.value} value={o.value}>{o.label}</option>) :
                (f.type === "bool" ? ["true", "false"] : f.options ?? []).map(o => <option key={o} value={o}>{f.type === "bool" ? o === "true" ? "Active" : "Inactive" : o}</option>)}
            </select> :
            <input required type={f.type === "number" || f.type === "date" ? f.type : "text"} value={values[f.key]} step={f.step} min={f.type === "number" ? f.step ?? "1" : undefined} placeholder={f.key === "academic_year" ? "2026-2027" : undefined} onChange={e => setValues(v => ({ ...v, [f.key]: e.target.value }))} />}
        </label>)}
      </div>
      {target && <p className="admin-note">Existing links and structural fields are protected. Records in use may not be changed or deactivated.</p>}
      <div className="admin-actions">
        <button type="submit" className="btn btn-primary" disabled={saving}>{saving ? "Saving…" : "Save record"}</button>
        <button type="button" className="btn btn-secondary" disabled={saving} onClick={close}>Cancel</button>
      </div>
    </form>}
  </Panel>;
}

function AccountRecovery() {
  const [users, setUsers] = useState<User[]>([]);
  const [selected, setSelected] = useState("");
  const [password, setPassword] = useState("");
  const [confirmation, setConfirmation] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let alive = true;
    api.get<User[]>("/users").then(r => { if (alive) setUsers(r.data.filter(u => u.role.code !== "ADMIN")); })
      .catch(err => { if (alive) setError(getErrorMessage(err)); })
      .finally(() => { if (alive) setLoading(false); });
    return () => { alive = false; };
  }, []);
  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault(); setError(""); setMessage("");
    if (password !== confirmation) { setError("Passwords do not match."); return; }
    if (!window.confirm("Reset this account password? Existing sessions will be invalidated.")) return;
    setBusy(true);
    try {
      const response = await api.post<{ message: string }>("/users/" + selected + "/reset-password", { new_password: password });
      setMessage(response.data.message);
      setPassword(""); setConfirmation("");
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setBusy(false); }
  }
  return <Panel title="Reset account password">
    {error && <ErrorMessage message={error} />}
    {message && <p role="status" className="admin-success">{message}</p>}
    {loading ? <LoadingState /> : <form onSubmit={submit}>
      <div className="admin-fields">
        <label>Account<select required value={selected} onChange={e => { setSelected(e.target.value); setPassword(""); setConfirmation(""); setMessage(""); }}>
          <option value="">Select faculty, student or exam cell account</option>
          {users.map(u => <option key={u.id} value={u.id}>{u.full_name} — {u.email} ({u.role.code}{u.is_active ? "" : ", inactive"})</option>)}
        </select></label>
        <label>New password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={password} onChange={e => setPassword(e.target.value)} /></label>
        <label>Confirm password<input type="password" autoComplete="new-password" minLength={12} maxLength={128} required value={confirmation} onChange={e => setConfirmation(e.target.value)} /></label>
      </div>
      <p className="admin-note">Use a unique temporary password of at least 12 characters and share it privately. The user can change it after login. Inactive accounts must be reactivated in User Management separately.</p>
      <button className="btn btn-primary" disabled={busy} type="submit">{busy ? "Resetting…" : "Reset password"}</button>
    </form>}
  </Panel>;
}

type Completeness = { expected_count: number; scheduled_count: number; complete: boolean; missing_courses: { id: number; code: string; name: string }[] };
function TimetableCorrection() {
  const [exams, setExams] = useState<RecordRow[]>([]);
  const [selected, setSelected] = useState("");
  const [details, setDetails] = useState<Completeness | null>(null);
  const [reason, setReason] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [loadingExams, setLoadingExams] = useState(true);
  const exam = exams.find(e => String(e.id) === selected);
  useEffect(() => {
    let alive = true;
    api.get<RecordRow[]>("/examinations").then(r => { if (alive) setExams(r.data); })
      .catch(err => { if (alive) setError(getErrorMessage(err)); })
      .finally(() => { if (alive) setLoadingExams(false); });
    return () => { alive = false; };
  }, [refresh]);
  useEffect(() => {
    let alive = true;
    if (selected) {
      api.get<Completeness>("/examinations/" + selected + "/completeness").then(r => { if (alive) setDetails(r.data); })
        .catch(err => { if (alive) setError(getErrorMessage(err)); });
    }
    return () => { alive = false; };
  }, [selected, refresh]);
  async function action(kind: "reopen" | "publish") {
    setError(""); setMessage("");
    if (kind === "reopen" && reason.trim().length < 5) { setError("Enter a reason of at least five characters."); return; }
    if (!window.confirm(kind === "reopen" ? "Temporarily unpublish this timetable for correction?" : "Publish this complete timetable?")) return;
    setBusy(true);
    try {
      if (kind === "reopen") await api.post("/examinations/" + selected + "/reopen", { reason: reason.trim() });
      else await api.post("/examinations/" + selected + "/publish?require_complete=true");
      setMessage(kind === "reopen" ? "Reopened. Go to Examination Planning, select this examination and add the missing course schedules." : "Timetable published successfully.");
      setReason(""); setDetails(null); setRefresh(v => v + 1);
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setBusy(false); }
  }
  return <Panel title="Timetable correction">
    {error && <ErrorMessage message={error} />}
    {message && <p className="admin-success" role="status">{message}</p>}
    {loadingExams ? <LoadingState /> : <>
      <div className="admin-fields">
        <label>Examination<select value={selected} onChange={e => { setSelected(e.target.value); setDetails(null); setError(""); setMessage(""); setReason(""); }}>
          <option value="">Select examination</option>
          {exams.map(e => <option key={e.id} value={e.id}>{String(e.name)} — {String(e.status)}</option>)}
        </select></label>
      </div>
      {details && exam && <>
        <div className="admin-summary">
          <StatusBadge status={String(exam.status)} />
          <span>{details.scheduled_count} scheduled / {details.expected_count} expected courses</span>
          <button className="btn btn-secondary" disabled={busy} onClick={() => { setDetails(null); setRefresh(v => v + 1); }}>Refresh</button>
        </div>
        {details.complete ? <p className="admin-success">All expected courses are scheduled.</p> : <>
          <p>Missing course schedules:</p>
          <ul>{details.missing_courses.map(c => <li key={c.id}>{c.code} — {c.name}</li>)}</ul>
          {!details.expected_count && <p>No active enrolled courses found for this term.</p>}
        </>}
        {exam.status === "PUBLISHED" && !details.complete && <>
          <p className="admin-note">Reopening is blocked when hall tickets or results exist. Existing eligibility and assessment records are retained, and affected schedules are locked.</p>
          <label className="admin-reason">Correction reason<textarea value={reason} maxLength={500} onChange={e => setReason(e.target.value)} placeholder="Missing course schedules" /></label>
          <button className="btn btn-primary" disabled={busy || reason.trim().length < 5} onClick={() => void action("reopen")}>Reopen timetable</button>
        </>}
        {exam.status === "SCHEDULED" && <>
          <p className="admin-note">Add missing schedules using Examination Planning before publishing.</p>
          <button className="btn btn-primary" disabled={busy || !details.complete} onClick={() => void action("publish")}>Publish complete timetable</button>
        </>}
      </>}
    </>}
  </Panel>;
}

export default function AcademicData() {
  const [selected, setSelected] = useState(0);
  const [role, setRole] = useState("");
  const [records, setRecords] = useState<RecordRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [refresh, setRefresh] = useState(0);
  const [editor, setEditor] = useState<RecordRow | "new" | null>(null);
  const section = sections[selected];
  useEffect(() => {
    let alive = true;
    api.get<User>("/auth/me").then(r => { if (alive) setRole(r.data.role.code); })
      .catch(err => { if (alive) setError(getErrorMessage(err)); });
    return () => { alive = false; };
  }, []);
  useEffect(() => {
    if (!section) return;
    const controller = new AbortController();
    let alive = true;
    async function load() {
      setLoading(true); setError(""); setRecords([]);
      try {
        const r = await api.get<RecordRow[]>("/academic/" + section.endpoint, { signal: controller.signal });
        if (alive) setRecords(r.data);
      } catch (err) { if (alive) setError(getErrorMessage(err)); }
      finally { if (alive) setLoading(false); }
    }
    void load();
    return () => { alive = false; controller.abort(); };
  }, [section, refresh]);
  const admin = role === "ADMIN";
  const choose = (index: number) => { setSelected(index); setEditor(null); setNotice(""); setError(""); };
  return <>
    <PageHeader title="Academic Data" description="Manage academic master records and administrative corrections." action={
      <button className="btn btn-secondary" onClick={() => setRefresh(v => v + 1)}><RefreshCw size={17} /> Refresh</button>
    } />
    <div className="module-tabs">
      {sections.map((item, index) => <button key={item.endpoint} className={selected === index ? "active" : ""} onClick={() => choose(index)}>{item.label}</button>)}
      <button className={selected === 8 ? "active" : ""} onClick={() => choose(8)}>Timetable Correction</button>
      {admin && <button className={selected === 9 ? "active" : ""} onClick={() => choose(9)}>Account Recovery</button>}
    </div>
    {error && <ErrorMessage message={error} />}
    {notice && <p className="admin-success" role="status">{notice}</p>}
    {section && <>
      {admin && <div className="admin-actions"><button className="btn btn-primary" onClick={() => setEditor("new")}>Add record</button></div>}
      {editor !== null && admin && <RecordEditor key={section.endpoint + (editor === "new" ? "new" : editor.id)} section={section} target={editor === "new" ? null : editor} close={() => setEditor(null)} saved={() => { setEditor(null); setNotice("Record saved successfully."); setRefresh(v => v + 1); }} />}
      <Panel title={section.label}>
        {loading ? <LoadingState /> : <DataTable<RecordRow> key={section.endpoint} records={records} rowKey={record => record.id} columns={[
          ...section.list.map(key => ({
            label: key === "is_active" ? "Status" : label(key),
            render: (record: RecordRow) => {
              const value = record[key];
              if (key === "is_active") return <StatusBadge status={value ? "ACTIVE" : "INACTIVE"} />;
              if (key === "status") return <StatusBadge status={String(value)} />;
              return value == null ? "—" : String(value);
            },
          })),
          ...(admin ? [{ label: "Actions", render: (record: RecordRow) => <button className="btn btn-secondary" onClick={() => setEditor(record)}>Edit</button> }] : []),
        ]} />}
      </Panel>
    </>}
    {selected === 8 && <TimetableCorrection key={refresh} />}
    {selected === 9 && admin && <AccountRecovery key={refresh} />}
  </>;
}
