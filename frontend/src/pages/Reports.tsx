import { useEffect, useState } from "react";
import { Download, RefreshCw } from "lucide-react";
import api, { getErrorMessage } from "../api/client";
import { downloadFile } from "../api/download";
import { PageHeader, Panel, LoadingState, ErrorMessage, StatusBadge } from "../components/UI";
import "./reports.css";

type Counts = Record<string, number>;
type ExamChoice = { id: number; code: string; name: string; status: string };
type ExamReport = {
  examination: ExamChoice & { academic_term_id: number };
  summary: { scheduled_courses: number; students_with_schedules: number; expected_eligibility_evaluations: number; issued_hall_tickets: number; published_results: number };
  eligibility: {
    eligible: number; ineligible: number; pending: number; students: Counts;
    courses: { course_id: number; code: string; name: string; expected: number; eligible: number; ineligible: number; pending: number }[];
  };
  hall_tickets: Counts;
  assessment: { components: number; components_without_submission: number; submissions: Counts };
  results: { statuses: Counts; published_outcomes: Counts; pass_percentage: number | null; average_sgpa: number | null; grade_distribution: { grade: string; count: number }[] };
};
type AcademicReport = { totals: Record<string, { total: number; active: number }>; programmes: { id: number; code: string; name: string; is_active: boolean; students: number; courses: number }[] };

function pretty(value: string) {
  return value.toLowerCase().replaceAll("_", " ").replace(/\b\w/g, (char) => char.toUpperCase());
}

function Metric({ label, value, note }: { label: string; value: string | number; note?: string }) {
  return <div className="report-metric"><span>{label}</span><strong>{value}</strong>{note && <small>{note}</small>}</div>;
}

function Bars({ values, unit = "records" }: { values: Counts; unit?: string }) {
  const total = Object.values(values).reduce((sum, value) => sum + value, 0);
  return <div className="report-bars">
    {Object.entries(values).map(([name, count]) => {
      const percent = total ? (count / total) * 100 : 0;
      const color = ["FAIL", "INELIGIBLE", "REVOKED", "RETURNED"].includes(name) ? "red"
        : ["PASS", "ELIGIBLE", "FULLY_ELIGIBLE", "PUBLISHED", "APPROVED", "ISSUED"].includes(name) ? "green"
        : ["PENDING", "DRAFT", "UNDER_REVIEW", "PARTIALLY_ELIGIBLE"].includes(name) ? "amber" : "blue";
      return <div className="report-bar-row" key={name}>
        <span>{pretty(name)}</span>
        <div className="report-bar-track"><div className={"report-bar-fill " + color} style={{ width: percent + "%" }} /></div>
        <strong>{count}</strong>
      </div>;
    })}
    {!total && <p className="report-muted">No {unit} available.</p>}
    {total > 0 && <small className="report-muted">Total: {total} {unit}</small>}
  </div>;
}

function ExamOverview({ report }: { report: ExamReport }) {
  const { examination, eligibility, summary, results, assessment } = report;
  return <>
    <Panel title={examination.name}>
      <div className="report-context"><span>{examination.code}</span><StatusBadge status={examination.status} /></div>
      <div className="report-metrics">
        <Metric label="Scheduled courses" value={summary.scheduled_courses} />
        <Metric label="Students with schedules" value={summary.students_with_schedules} />
        <Metric label="Issued hall tickets" value={summary.issued_hall_tickets} />
        <Metric label="Published results" value={summary.published_results} />
        <Metric label="Pass percentage" value={results.pass_percentage === null ? "—" : results.pass_percentage.toFixed(2) + "%"} note="Passed / published results" />
        <Metric label="Average SGPA" value={results.average_sgpa === null ? "—" : results.average_sgpa.toFixed(2)} note="Published results with SGPA" />
      </div>
    </Panel>
    <div className="report-grid">
      <Panel title="Eligibility by student">
        <Bars values={eligibility.students} unit="students" />
        <p className="report-muted">Pending means at least one scheduled enrolled course has not been evaluated. Partially eligible students have both eligible and ineligible courses after all evaluations.</p>
      </Panel>
      <Panel title="Eligibility evaluations">
        <Bars values={{ ELIGIBLE: eligibility.eligible, INELIGIBLE: eligibility.ineligible, PENDING: eligibility.pending }} unit="student-course evaluations" />
        <p className="report-muted">Current active students enrolled in scheduled courses. Missing evaluations count as pending.</p>
      </Panel>
    </div>
    <Panel title="Course-wise eligibility">
      <div className="table-wrapper"><table className="data-table">
        <thead><tr><th>Course</th><th>Expected</th><th>Eligible</th><th>Ineligible</th><th>Pending</th></tr></thead>
        <tbody>{eligibility.courses.map(course => <tr key={course.course_id}>
          <td><strong>{course.code}</strong><small className="report-cell-note">{course.name}</small></td>
          <td>{course.expected}</td><td>{course.eligible}</td><td>{course.ineligible}</td><td>{course.pending}</td>
        </tr>)}
        {!eligibility.courses.length && <tr><td colSpan={5} className="empty-cell">No course schedules.</td></tr>}</tbody>
      </table></div>
    </Panel>
    <div className="report-grid">
      <Panel title="Hall ticket status"><Bars values={report.hall_tickets} unit="hall tickets" /></Panel>
      <Panel title="Marks submission progress">
        <div className="report-metrics compact">
          <Metric label="Components" value={assessment.components} />
          <Metric label="Components without submissions" value={assessment.components_without_submission} />
        </div>
        <Bars values={assessment.submissions} unit="submissions" />
      </Panel>
      <Panel title="Result workflow"><Bars values={results.statuses} unit="student results" /></Panel>
      <Panel title="Published outcomes"><Bars values={results.published_outcomes} unit="published results" /></Panel>
    </div>
    <Panel title="Published grade distribution">
      <Bars values={Object.fromEntries(results.grade_distribution.map(item => [item.grade, item.count]))} unit="published course grades" />
      <p className="report-muted">Counts individual course grades from published student results only.</p>
    </Panel>
  </>;
}

function AcademicOverview({ report }: { report: AcademicReport }) {
  return <>
    <Panel title="Academic master data">
      <div className="report-metrics">
        {Object.entries(report.totals).map(([name, counts]) => <Metric key={name} label={pretty(name)} value={counts.total} note={counts.active + (name === "course_enrollments" ? " enrolled" : " active")} />)}
      </div>
    </Panel>
    <Panel title="Programme-wise summary">
      <div className="table-wrapper"><table className="data-table">
        <thead><tr><th>Code</th><th>Programme</th><th>Status</th><th>Active students</th><th>Active courses</th></tr></thead>
        <tbody>{report.programmes.map(row => <tr key={row.id}>
          <td>{row.code}</td><td>{row.name}</td><td><StatusBadge status={row.is_active ? "ACTIVE" : "INACTIVE"} /></td><td>{row.students}</td><td>{row.courses}</td>
        </tr>)}
        {!report.programmes.length && <tr><td colSpan={5} className="empty-cell">No programmes available.</td></tr>}</tbody>
      </table></div>
    </Panel>
  </>;
}

export default function Reports() {
  const [mode, setMode] = useState<"exam" | "academic">("exam");
  const [exams, setExams] = useState<ExamChoice[]>([]);
  const [examId, setExamId] = useState("");
  const [examReport, setExamReport] = useState<ExamReport | null>(null);
  const [academicReport, setAcademicReport] = useState<AcademicReport | null>(null);
  const [loadingExams, setLoadingExams] = useState(true);
  const [loading, setLoading] = useState(false);
  const [downloading, setDownloading] = useState(false);
  const [listError, setListError] = useState("");
  const [error, setError] = useState("");
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let active = true;
    const controller = new AbortController();
    async function loadExams() {
      setLoadingExams(true); setListError("");
      try {
        const { data } = await api.get<ExamChoice[]>("/examinations", { signal: controller.signal });
        if (active) {
          setExams(data);
          setExamId(current => data.some(exam => String(exam.id) === current) ? current : data.length ? String(data[0].id) : "");
        }
      } catch (err) { if (active) setListError(getErrorMessage(err)); }
      finally { if (active) setLoadingExams(false); }
    }
    void loadExams();
    return () => { active = false; controller.abort(); };
  }, [refresh]);

  useEffect(() => {
    if (mode === "exam" && !examId) return;
    let active = true;
    const controller = new AbortController();
    async function loadReport() {
      setLoading(true); setError(""); setExamReport(null); setAcademicReport(null);
      try {
        if (mode === "exam") {
          const { data } = await api.get<ExamReport>("/reports/examinations/" + examId, { signal: controller.signal });
          if (active) setExamReport(data);
        } else {
          const { data } = await api.get<AcademicReport>("/reports/academic", { signal: controller.signal });
          if (active) setAcademicReport(data);
        }
      } catch (err) { if (active) setError(getErrorMessage(err)); }
      finally { if (active) setLoading(false); }
    }
    void loadReport();
    return () => { active = false; controller.abort(); };
  }, [mode, examId, refresh]);

  async function exportReport() {
    setDownloading(true); setError("");
    try {
      if (mode === "exam") await downloadFile("/reports/examinations/" + examId + "/csv", "examination-" + examId + "-report.csv");
      else await downloadFile("/reports/academic/csv", "academic-summary.csv");
    } catch (err) { setError(getErrorMessage(err)); }
    finally { setDownloading(false); }
  }

  const reportLoading = loading && (mode !== "exam" || Boolean(examId));

  return <>
    <PageHeader title="Reports and Analytics" description="Examination performance, eligibility, assessment and academic master data." action={
      <button className="btn btn-secondary" disabled={reportLoading || loadingExams} onClick={() => setRefresh(value => value + 1)}><RefreshCw size={17} /> Refresh</button>
    } />
    <div className="module-tabs">
      <button className={mode === "exam" ? "active" : ""} onClick={() => { setError(""); setMode("exam"); }}>Examination report</button>
      <button className={mode === "academic" ? "active" : ""} onClick={() => { setError(""); setMode("academic"); }}>Academic summary</button>
    </div>
    <Panel title="Report selection">
      <div className="report-filter">
        {mode === "exam" && <label>Examination
          <select value={examId} disabled={loadingExams} onChange={e => { setExamReport(null); setExamId(e.target.value); }}>
            <option value="">Select examination</option>
            {exams.map(exam => <option key={exam.id} value={exam.id}>{exam.code} — {exam.name} ({exam.status})</option>)}
          </select>
        </label>}
        <button className="btn btn-primary" disabled={reportLoading || downloading || (mode === "exam" ? !examReport || examReport.examination.id !== Number(examId) : !academicReport)} onClick={() => void exportReport()}>
          <Download size={17} /> {downloading ? "Exporting..." : "Export CSV"}
        </button>
      </div>
    </Panel>
    {mode === "exam" && listError && <ErrorMessage message={listError} />}
    {error && <ErrorMessage message={error} />}
    {(reportLoading || (mode === "exam" && loadingExams)) ? <LoadingState /> :
      mode === "exam" ? examReport && examReport.examination.id === Number(examId) ? <ExamOverview report={examReport} /> :
        !examId && <Panel><p>Select an examination to view the report.</p></Panel>
      : academicReport && <AcademicOverview report={academicReport} />}
  </>;
}
