import { useCallback, useEffect, useRef, useState } from "react";
import { GraduationCap, RefreshCw } from "lucide-react";

import api, { getErrorMessage } from "../api/client";
import GradeCard from "../components/GradeCard";

import type { StudentResultDetail } from "../types/results";

export default function StudentResults() {
  const [results, setResults] = useState<StudentResultDetail[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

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

    return api.get<StudentResultDetail[]>("/student/results", { signal })
      .then((response) => {
        if (signal.aborted) return;

        setResults(response.data);
        setSelectedId((previous) =>
          response.data.some((result) => result.id === previous)
            ? previous
            : response.data[0]?.id ?? null
        );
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

  async function loadResults() {
    setLoading(true);
    setError("");
    await requestData();
  }

  useEffect(() => {
    void requestData();
    return cancelRequest;
  }, [requestData, cancelRequest]);

  const selected = results.find((result) => result.id === selectedId);

  return (
    <div className="result-page">
      <div className="result-page-header">
        <div>
          <h1>My Results</h1>
          <p>View published examination results and academic grade cards.</p>
        </div>

        <button className="result-button secondary" onClick={loadResults}>
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {error && <div className="result-error">{error}</div>}

      {loading ? (
        <section className="result-panel">
          <p>Loading your results...</p>
        </section>
      ) : results.length === 0 ? (
        <section className="result-panel result-empty">
          <GraduationCap size={48} />
          <h2>No Published Results</h2>
          <p>
            Your examination results will appear here after publication
            by the Examination Cell.
          </p>
        </section>
      ) : (
        <>
          <section className="result-panel">
            <h2>Published Examinations</h2>

            <div className="result-table-wrap">
              <table className="result-table">
                <thead>
                  <tr>
                    <th>Examination</th>
                    <th>SGPA</th>
                    <th>Outcome</th>
                    <th>Published On</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {results.map((result) => (
                    <tr key={result.id}>
                      <td>{result.examination_name}</td>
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
                        {result.published_at
                          ? new Date(result.published_at).toLocaleDateString()
                          : "—"}
                      </td>
                      <td>
                        <button
                          className="result-button secondary"
                          onClick={() => setSelectedId(result.id)}
                        >
                          View Grade Card
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          {selected && <GradeCard result={selected} printable />}
        </>
      )}
    </div>
  );
}