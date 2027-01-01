import { useCallback, useEffect, useRef, useState } from "react";
import { Calculator, RefreshCw } from "lucide-react";

import api, { getErrorMessage } from "../api/client";
import GradeCard from "../components/GradeCard";

import type {
  ExaminationOption,
  GradingScheme,
  StudentOption,
  StudentResult,
  StudentResultDetail,
} from "../types/results";

type ResultAction = "submit" | "approve" | "return" | "publish";

export default function ResultManagement() {
  const [examinations, setExaminations] = useState<ExaminationOption[]>([]);
  const [students, setStudents] = useState<StudentOption[]>([]);
  const [schemes, setSchemes] = useState<GradingScheme[]>([]);
  const [results, setResults] = useState<StudentResult[]>([]);

  const [examinationId, setExaminationId] = useState("");
  const [studentId, setStudentId] = useState("");
  const [schemeId, setSchemeId] = useState("");

  const [statusFilter, setStatusFilter] = useState("");
  const [selected, setSelected] = useState<StudentResultDetail | null>(null);
  const [remarks, setRemarks] = useState("");

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const pendingRequest = useRef<AbortController | null>(null);

  const cancelRequest = useCallback(() => {
    pendingRequest.current?.abort();
    pendingRequest.current = null;
  }, []);

  // Initial loading is already true. Only asynchronous responses update
  // React state here; the manual refresh handler starts the loading state.
  const requestData = useCallback(() => {
    cancelRequest();

    const controller = new AbortController();
    pendingRequest.current = controller;
    const { signal } = controller;

    return Promise.all([
      api.get<ExaminationOption[]>("/examinations", { signal }),
      api.get<StudentOption[]>("/academic/students", { signal }),
      api.get<GradingScheme[]>("/grading-schemes", { signal }),
      api.get<StudentResult[]>("/results", { signal }),
    ])
      .then(([examResponse, studentResponse, schemeResponse, resultResponse]) => {
        if (signal.aborted) return;

        setExaminations(examResponse.data);
        setStudents(studentResponse.data);
        setSchemes(schemeResponse.data);
        setResults(resultResponse.data);
      })
      .catch((err: unknown) => {
        if (!signal.aborted) setError(getErrorMessage(err));
      })
      .finally(() => {
        if (!signal.aborted) setLoading(false);
        if (pendingRequest.current === controller) {
          pendingRequest.current = null;
        }
      });
  }, [cancelRequest]);

  async function loadData() {
    setLoading(true);
    setError("");
    await requestData();
  }

  useEffect(() => {
    void requestData();
    return cancelRequest;
  }, [requestData, cancelRequest]);

  async function refreshResults() {
    const response = await api.get<StudentResult[]>("/results");
    setResults(response.data);
  }

  async function viewResult(id: number) {
    setError("");
    setRemarks("");

    try {
      const response = await api.get<StudentResultDetail>(`/results/${id}`);
      setSelected(response.data);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  const selectedScheme = schemes.find(
    (scheme) => scheme.id === Number(schemeId)
  );

  const eligibleStudents = students.filter(
    (student) =>
      selectedScheme &&
      student.programme_id === selectedScheme.programme_id
  );

  async function calculateResults(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setError("");
    setSuccess("");

    const targets =
      studentId === "ALL"
        ? eligibleStudents
        : eligibleStudents.filter((student) => student.id === Number(studentId));

    if (!examinationId || !schemeId || targets.length === 0) {
      setError("Select an examination, grading scheme and student.");
      return;
    }

    setBusy(true);

    let completed = 0;
    const failures: string[] = [];

    try {
      for (const student of targets) {
        try {
          const response = await api.post<StudentResultDetail>(
            "/results/calculate",
            {
              student_id: student.id,
              examination_id: Number(examinationId),
              grading_scheme_id: Number(schemeId),
            }
          );

          completed += 1;
          setSelected(response.data);
        } catch (err) {
          failures.push(`${student.full_name}: ${getErrorMessage(err)}`);
        }
      }

      await refreshResults();

      if (completed > 0) {
        setSuccess(`${completed} result(s) calculated successfully.`);
      }

      if (failures.length > 0) {
        setError(failures.join("\n"));
      }
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function transitionResult(action: ResultAction) {
    if (!selected) return;

    if (action === "return" && !remarks.trim()) {
      setError("Enter review remarks before returning the result.");
      return;
    }

    if (
      action === "publish" &&
      !window.confirm("Publish this result? It will become visible to the student.")
    ) {
      return;
    }

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await api.post(
        `/results/${selected.id}/${action}`,
        action === "approve" || action === "return"
          ? { remarks: remarks.trim() || null }
          : undefined
      );

      await refreshResults();

      const response = await api.get<StudentResultDetail>(
        `/results/${selected.id}`
      );

      setSelected(response.data);
      setRemarks("");

      const messages: Record<ResultAction, string> = {
        submit: "Result submitted for review.",
        approve: "Result approved successfully.",
        return: "Result returned for correction.",
        publish: "Result published successfully.",
      };

      setSuccess(messages[action]);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const filteredResults = results.filter(
    (result) =>
      (!statusFilter || result.status === statusFilter) &&
      (!examinationId || result.examination_id === Number(examinationId))
  );

  return (
    <div className="result-page">
      <div className="result-page-header">
        <div>
          <h1>Result Management</h1>
          <p>Calculate, review, approve and publish examination results.</p>
        </div>

        <button className="result-button secondary" onClick={loadData}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {error && <div className="result-error">{error}</div>}
      {success && <div className="result-success">{success}</div>}

      <form className="result-panel" onSubmit={calculateResults}>
        <h2>Calculate Examination Results</h2>

        <p className="result-muted">
          All required assessment components must have approved marks and
          a combined weightage of 100% for each examination course.
        </p>

        <div className="result-form-grid">
          <label>
            Examination
            <select
              required
              value={examinationId}
              onChange={(e) => setExaminationId(e.target.value)}
            >
              <option value="">Select examination</option>
              {examinations
                .filter((exam) => exam.status === "PUBLISHED")
                .map((exam) => (
                  <option key={exam.id} value={exam.id}>
                    {exam.name}
                  </option>
                ))}
            </select>
          </label>

          <label>
            Grading Scheme
            <select
              required
              value={schemeId}
              onChange={(e) => {
                setSchemeId(e.target.value);
                setStudentId("");
              }}
            >
              <option value="">Select grading scheme</option>
              {schemes
                .filter((scheme) => scheme.is_active)
                .map((scheme) => (
                  <option key={scheme.id} value={scheme.id}>
                    {scheme.code} — {scheme.name}
                  </option>
                ))}
            </select>
          </label>

          <label>
            Student
            <select
              required
              disabled={!schemeId}
              value={studentId}
              onChange={(e) => setStudentId(e.target.value)}
            >
              <option value="">Select student</option>
              <option value="ALL">All students in selected programme</option>

              {eligibleStudents.map((student) => (
                <option key={student.id} value={student.id}>
                  {student.registration_number} — {student.full_name}
                </option>
              ))}
            </select>
          </label>
        </div>

        <button type="submit" className="result-button" disabled={busy}>
          <Calculator size={16} />
          {busy ? "Processing..." : "Calculate Results"}
        </button>
      </form>

      <section className="result-panel">
        <h2>Result Records</h2>

        <div className="result-form-grid">
          <label>
            Filter by Status
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>
              {["DRAFT", "UNDER_REVIEW", "APPROVED", "RETURNED", "PUBLISHED"]
                .map((status) => (
                  <option key={status} value={status}>
                    {status.replaceAll("_", " ")}
                  </option>
                ))}
            </select>
          </label>
        </div>

        {loading ? (
          <p>Loading results...</p>
        ) : filteredResults.length === 0 ? (
          <p className="result-muted">No result records found.</p>
        ) : (
          <div className="result-table-wrap">
            <table className="result-table">
              <thead>
                <tr>
                  <th>Student</th>
                  <th>Examination</th>
                  <th>Credits</th>
                  <th>Earned Credits</th>
                  <th>SGPA</th>
                  <th>Outcome</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {filteredResults.map((result) => (
                  <tr key={result.id}>
                    <td>
                      {students.find((s) => s.id === result.student_id)?.full_name
                        ?? result.student_id}
                    </td>
                    <td>
                      {examinations.find((e) => e.id === result.examination_id)?.name
                        ?? result.examination_id}
                    </td>
                    <td>{result.total_credits}</td>
                    <td>{result.earned_credits}</td>
                    <td>
                      {result.sgpa === null
                        ? "—"
                        : Number(result.sgpa).toFixed(2)}
                    </td>
                    <td>
                      <span className={`result-status ${result.outcome.toLowerCase()}`}>
                        {result.outcome}
                      </span>
                    </td>
                    <td>
                      <span className={`result-status ${result.status.toLowerCase()}`}>
                        {result.status.replaceAll("_", " ")}
                      </span>
                    </td>
                    <td>
                      <button
                        className="result-button secondary"
                        onClick={() => viewResult(result.id)}
                      >
                        View Result
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selected && (
        <>
          <GradeCard result={selected} printable />

          <section className="result-panel">
            <h2>Result Workflow</h2>

            <p>
              Current status:{" "}
              <span className={`result-status ${selected.status.toLowerCase()}`}>
                {selected.status.replaceAll("_", " ")}
              </span>
            </p>

            {selected.status === "UNDER_REVIEW" && (
              <label className="result-review-label">
                Review Remarks
                <textarea
                  rows={3}
                  maxLength={1000}
                  value={remarks}
                  onChange={(e) => setRemarks(e.target.value)}
                  placeholder="Enter verification or correction remarks"
                />
              </label>
            )}

            <div className="result-actions">
              {selected.status === "DRAFT" && (
                <button
                  className="result-button"
                  disabled={busy}
                  onClick={() => transitionResult("submit")}
                >
                  Submit for Review
                </button>
              )}

              {selected.status === "UNDER_REVIEW" && (
                <>
                  <button
                    className="result-button success"
                    disabled={busy}
                    onClick={() => transitionResult("approve")}
                  >
                    Approve Result
                  </button>

                  <button
                    className="result-button danger"
                    disabled={busy}
                    onClick={() => transitionResult("return")}
                  >
                    Return for Correction
                  </button>
                </>
              )}

              {selected.status === "APPROVED" && (
                <button
                  className="result-button success"
                  disabled={busy}
                  onClick={() => transitionResult("publish")}
                >
                  Publish Result
                </button>
              )}

              {selected.status === "RETURNED" && (
                <p className="result-muted">
                  Recalculate the result using the calculation form above.
                </p>
              )}

              {selected.status === "PUBLISHED" && (
                <p className="result-success">
                  This result is published and available to the student.
                </p>
              )}
            </div>
          </section>
        </>
      )}
    </div>
  );
}