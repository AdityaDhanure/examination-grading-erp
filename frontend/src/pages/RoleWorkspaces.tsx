import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, RefreshCw } from "lucide-react";
import api, { getErrorMessage } from "../api/client";
import { PageHeader, Panel, LoadingState, ErrorMessage, StatusBadge } from "../components/UI";
import "./reports.css";

type CourseInfo = { id?: number; code?: string; name?: string };
type TermInfo = { id?: number; academic_year?: string; term_number?: number };
type Assignment = {
  id?: number; assignment_id?: number; course_id?: number; academic_term_id?: number;
  course_code?: string; course_name?: string; academic_year?: string; term_number?: number;
  is_active?: boolean; course?: CourseInfo; academic_term?: TermInfo;
};
type Component = {
  id: number; code?: string; name?: string; component_type?: string; course_id?: number;
  course_code?: string; course_name?: string; examination_id?: number; examination_name?: string;
};
type Submission = {
  id: number; component_id?: number; assessment_component_id?: number; component_name?: string;
  component_code?: string; course_id?: number; course_code?: string; course_name?: string;
  examination_id?: number; examination_name?: string; status: string;
  submitted_at?: string | null; reviewed_at?: string | null;
  review_remarks?: string | null; remarks?: string | null; review_comments?: string | null;
  component?: Component;
};
type Schedule = {
  id: number; examination_id: number; examination_name: string; course_id: number;
  course_code: string; course_name: string; exam_date: string; start_time: string;
  end_time: string; room_code: string; building: string; status: string;
};

function useList<T>(path: string, refresh: number) {
  const [records, setRecords] = useState<T[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    async function load() {
      setLoading(true);
      setError("");
      try {
        const response = await api.get<T[]>(path, { signal: controller.signal });
        if (!Array.isArray(response.data)) throw new Error("Unexpected response format.");
        if (active) setRecords(response.data);
      } catch (err) {
        if (active) {
          setError(getErrorMessage(err));
          setRecords([]);
        }
      } finally {
        if (active) setLoading(false);
      }
    }
    void load();
    return () => { active = false; controller.abort(); };
  }, [path, refresh]);
  return { records, loading, error };
}

function refreshAction(loading: boolean, refresh: () => void) {
  return <button type="button" className="btn btn-secondary" disabled={loading} onClick={refresh}>
    <RefreshCw size={17} /> Refresh
  </button>;
}

function courseLabel(code?: string, name?: string, id?: number) {
  return [code, name].filter(Boolean).join(" — ") || (id !== undefined ? "Course #" + id : "—");
}

function assignmentCourse(item: Assignment) {
  return courseLabel(item.course_code ?? item.course?.code, item.course_name ?? item.course?.name,
                     item.course_id ?? item.course?.id);
}

function termLabel(item: Assignment) {
  const year = item.academic_year ?? item.academic_term?.academic_year;
  const term = item.term_number ?? item.academic_term?.term_number;
  const id = item.academic_term_id ?? item.academic_term?.id;
  const text = [year, term ? "Term " + term : ""].filter(Boolean).join(" · ");
  return text || (id !== undefined ? "Term #" + id : "—");
}

function localDate(value?: string | null) {
  if (!value) return "—";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("en-IN");
}

function prettyStatus(value: string) {
  return value.toLowerCase().replaceAll("_", " ").replace(/\b\w/g, c => c.toUpperCase());
}

export function FacultyCourses() {
  const [refresh, setRefresh] = useState(0);
  const [query, setQuery] = useState("");
  const { records, loading, error } = useList<Assignment>("/faculty/assignments", refresh);
  const visible = records.filter(item => (assignmentCourse(item) + " " + termLabel(item))
    .toLowerCase().includes(query.trim().toLowerCase()));

  return <>
    <PageHeader title="Assigned Courses" description="Your course and teaching-term assignments." action={refreshAction(loading, () => setRefresh(v => v + 1))} />
    {error && <ErrorMessage message={error} />}
    <Panel title="My course assignments">
      <div className="report-filter">
        <label>Search courses
          <input value={query} placeholder="Course code, name or term" onChange={e => setQuery(e.target.value)} />
        </label>
        <Link to="/assessment" className="btn btn-primary">Assessment and Marks <ArrowRight size={16} /></Link>
      </div>
      {loading ? <LoadingState /> : <div className="table-wrapper">
        <table className="data-table">
          <thead><tr><th>Course</th><th>Academic term</th><th>Status</th></tr></thead>
          <tbody>
            {visible.map((item, index) => <tr key={item.id ?? item.assignment_id ?? (String(item.course_id) + "-" + String(item.academic_term_id) + "-" + index)}>
              <td><strong>{assignmentCourse(item)}</strong></td>
              <td>{termLabel(item)}</td>
              <td><StatusBadge status={item.is_active === false ? "INACTIVE" : item.is_active === true ? "ACTIVE" : "ASSIGNED"} /></td>
            </tr>)}
            {!visible.length && <tr><td colSpan={3} className="empty-cell">{records.length ? "No matching courses." : "No course assignments available."}</td></tr>}
          </tbody>
        </table>
      </div>}
    </Panel>
  </>;
}

export function FacultySubmissions() {
  const [refresh, setRefresh] = useState(0);
  const [status, setStatus] = useState("");
  const [query, setQuery] = useState("");
  const submissionList = useList<Submission>("/marks-submissions", refresh);
  const componentList = useList<Component>("/assessment-components", refresh);
  const assignmentList = useList<Assignment>("/faculty/assignments", refresh);
  const components = new Map(componentList.records.map(item => [item.id, item]));
  const assignments = new Map(assignmentList.records.map(item => [item.course_id ?? item.course?.id, item]));
  const statusCounts = submissionList.records.reduce<Record<string, number>>((counts, record) => {
    counts[record.status] = (counts[record.status] ?? 0) + 1;
    return counts;
  }, {});
  const statuses = [...new Set(["DRAFT", "SUBMITTED", "APPROVED", "RETURNED", ...Object.keys(statusCounts)])];

  const rows = submissionList.records.map(item => {
    const componentId = item.component_id ?? item.assessment_component_id ?? item.component?.id;
    const component = item.component ?? (componentId === undefined ? undefined : components.get(componentId));
    const courseId = item.course_id ?? component?.course_id;
    const assignment = courseId === undefined ? undefined : assignments.get(courseId);
    const componentLabel = [item.component_code ?? component?.code, item.component_name ?? component?.name]
      .filter(Boolean).join(" — ") || (componentId !== undefined ? "Component #" + componentId : "—");
    const course = courseLabel(item.course_code ?? component?.course_code ?? assignment?.course_code ?? assignment?.course?.code,
      item.course_name ?? component?.course_name ?? assignment?.course_name ?? assignment?.course?.name, courseId);
    const examId = item.examination_id ?? component?.examination_id;
    const examination = item.examination_name ?? component?.examination_name ?? (examId !== undefined ? "Examination #" + examId : "—");
    return { item, componentLabel, course, examination };
  });
  const visible = rows.filter(row => (!status || row.item.status === status)
    && [row.componentLabel, row.course, row.examination].join(" ").toLowerCase().includes(query.trim().toLowerCase()));
  const loading = submissionList.loading || componentList.loading || assignmentList.loading;

  return <>
    <PageHeader title="My Submissions" description="Track your marks submissions and examination-cell reviews." action={refreshAction(loading, () => setRefresh(v => v + 1))} />
    {submissionList.error && <ErrorMessage message={submissionList.error} />}
    {(componentList.error || assignmentList.error) && !submissionList.error && <ErrorMessage message="Some course or component labels could not be loaded. Submission records remain available." />}
    {!submissionList.loading && <Panel title="Submission status">
      <div className="report-metrics">
        {statuses.map(value => <div key={value} className="report-metric"><span>{prettyStatus(value)}</span><strong>{statusCounts[value] ?? 0}</strong></div>)}
      </div>
    </Panel>}
    <Panel title="Marks submission history">
      <div className="report-filter">
        <label>Status
          <select value={status} onChange={e => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {statuses.map(value => <option value={value} key={value}>{prettyStatus(value)}</option>)}
          </select>
        </label>
        <label>Search
          <input value={query} placeholder="Course or component" onChange={e => setQuery(e.target.value)} />
        </label>
        <Link to="/assessment" className="btn btn-primary">Open Assessment <ArrowRight size={16} /></Link>
      </div>
      {loading ? <LoadingState /> : <div className="table-wrapper">
        <table className="data-table">
          <thead><tr><th>Examination / Course</th><th>Component</th><th>Status</th><th>Submitted on</th><th>Reviewed on</th><th>Remarks</th></tr></thead>
          <tbody>
            {visible.map(({ item, componentLabel, course, examination }) => <tr key={item.id}>
              <td><strong>{course}</strong><small className="report-cell-note">{examination}</small></td>
              <td>{componentLabel}</td><td><StatusBadge status={item.status} /></td>
              <td>{localDate(item.submitted_at)}</td><td>{localDate(item.reviewed_at)}</td>
              <td>{item.review_remarks ?? item.review_comments ?? item.remarks ?? "—"}</td>
            </tr>)}
            {!visible.length && <tr><td colSpan={6} className="empty-cell">{rows.length ? "No matching submissions." : "No marks submissions available."}</td></tr>}
          </tbody>
        </table>
      </div>}
    </Panel>
  </>;
}

export function StudentTimetable() {
  const [refresh, setRefresh] = useState(0);
  const [examId, setExamId] = useState("");
  const { records, loading, error } = useList<Schedule>("/student/examination-schedules", refresh);
  const examinations = [...new Map(records.map(record => [record.examination_id, record.examination_name])).entries()];
  const visible = records.filter(record => !examId || String(record.examination_id) === examId)
    .slice().sort((a, b) => (a.exam_date + "T" + a.start_time).localeCompare(b.exam_date + "T" + b.start_time));
  return <>
    <PageHeader title="My Timetable" description="Your scheduled course examinations and examination rooms." action={refreshAction(loading, () => setRefresh(v => v + 1))} />
    {error && <ErrorMessage message={error} />}
    <Panel title="Published examination timetable">
      <div className="report-filter">
        <label>Examination
          <select value={examId} onChange={e => setExamId(e.target.value)}>
            <option value="">All examinations</option>
            {examinations.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
          </select>
        </label>
        <Link to="/student/hall-tickets" className="btn btn-secondary">My Hall Tickets <ArrowRight size={16} /></Link>
      </div>
      {loading ? <LoadingState /> : <div className="table-wrapper">
        <table className="data-table">
          <thead><tr><th>Examination</th><th>Course</th><th>Date</th><th>Time</th><th>Room / Building</th><th>Status</th></tr></thead>
          <tbody>
            {visible.map(record => <tr key={record.id}>
              <td>{record.examination_name}</td>
              <td><strong>{record.course_code}</strong><small className="report-cell-note">{record.course_name}</small></td>
              <td>{record.exam_date}</td>
              <td>{record.start_time.slice(0, 5)} – {record.end_time.slice(0, 5)}</td>
              <td><strong>{record.room_code}</strong><small className="report-cell-note">{record.building}</small></td>
              <td><StatusBadge status={record.status} /></td>
            </tr>)}
            {!visible.length && <tr><td colSpan={6} className="empty-cell">{records.length ? "No schedules for this examination." : "No published examination schedules available."}</td></tr>}
          </tbody>
        </table>
      </div>}
      <p className="report-muted">Check your eligibility and issued hall ticket separately. A published timetable does not itself confirm eligibility.</p>
    </Panel>
  </>;
}
