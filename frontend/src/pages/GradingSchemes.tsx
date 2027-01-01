import { useCallback, useEffect, useRef, useState } from "react";
import { Plus, RefreshCw, Trash2 } from "lucide-react";

import api, { getErrorMessage } from "../api/client";

import type {
  GradeBandCreate,
  GradingScheme,
  GradingSchemeDetail,
  ProgrammeOption,
} from "../types/results";

const defaultBands: GradeBandCreate[] = [
  { letter_grade: "F", minimum_percentage: 0, maximum_percentage: 40, grade_point: 0, is_passing: false },
  { letter_grade: "P", minimum_percentage: 40, maximum_percentage: 45, grade_point: 4, is_passing: true },
  { letter_grade: "C", minimum_percentage: 45, maximum_percentage: 50, grade_point: 5, is_passing: true },
  { letter_grade: "B", minimum_percentage: 50, maximum_percentage: 60, grade_point: 6, is_passing: true },
  { letter_grade: "B+", minimum_percentage: 60, maximum_percentage: 70, grade_point: 7, is_passing: true },
  { letter_grade: "A", minimum_percentage: 70, maximum_percentage: 80, grade_point: 8, is_passing: true },
  { letter_grade: "A+", minimum_percentage: 80, maximum_percentage: 90, grade_point: 9, is_passing: true },
  { letter_grade: "O", minimum_percentage: 90, maximum_percentage: 100, grade_point: 10, is_passing: true },
];

export default function GradingSchemes() {
  const [programmes, setProgrammes] = useState<ProgrammeOption[]>([]);
  const [schemes, setSchemes] = useState<GradingScheme[]>([]);
  const [selected, setSelected] = useState<GradingSchemeDetail | null>(null);

  const [programmeId, setProgrammeId] = useState("");
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [maximumPoint, setMaximumPoint] = useState(10);

  const [bands, setBands] = useState<GradeBandCreate[]>(
    defaultBands.map((band) => ({ ...band }))
  );

  const [showForm, setShowForm] = useState(false);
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
      api.get<ProgrammeOption[]>("/academic/programmes", { signal }),
      api.get<GradingScheme[]>("/grading-schemes", { signal }),
    ])
      .then(([programmeResponse, schemeResponse]) => {
        if (signal.aborted) return;

        setProgrammes(programmeResponse.data);
        setSchemes(schemeResponse.data);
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

  function updateBand<K extends keyof GradeBandCreate>(
    index: number,
    field: K,
    value: GradeBandCreate[K]
  ) {
    setBands((previous) =>
      previous.map((band, i) =>
        i === index ? { ...band, [field]: value } : band
      )
    );
  }

  async function viewScheme(id: number) {
    setError("");

    try {
      const response = await api.get<GradingSchemeDetail>(
        `/grading-schemes/${id}`
      );

      setSelected(response.data);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function createScheme(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      const response = await api.post<GradingSchemeDetail>(
        "/grading-schemes",
        {
          programme_id: Number(programmeId),
          code: code.trim(),
          name: name.trim(),
          maximum_grade_point: maximumPoint,
          bands,
        }
      );

      setSelected(response.data);
      setShowForm(false);
      setCode("");
      setName("");

      await loadData();

      setSuccess("Grading scheme created successfully.");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="result-page">
      <div className="result-page-header">
        <div>
          <h1>Grading Schemes</h1>
          <p>Configure grade boundaries and academic grade points.</p>
        </div>

        <div className="result-actions">
          <button className="result-button secondary" onClick={loadData}>
            <RefreshCw size={16} /> Refresh
          </button>

          <button
            className="result-button"
            onClick={() => setShowForm(!showForm)}
          >
            <Plus size={16} /> New Grading Scheme
          </button>
        </div>
      </div>

      {error && <div className="result-error">{error}</div>}
      {success && <div className="result-success">{success}</div>}

      {showForm && (
        <form className="result-panel" onSubmit={createScheme}>
          <h2>Create Grading Scheme</h2>

          <div className="result-form-grid">
            <label>
              Programme
              <select
                required
                value={programmeId}
                onChange={(e) => setProgrammeId(e.target.value)}
              >
                <option value="">Select programme</option>
                {programmes.map((programme) => (
                  <option key={programme.id} value={programme.id}>
                    {programme.code} — {programme.name}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Scheme Code
              <input
                required
                maxLength={30}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="MTECH-10PT"
              />
            </label>

            <label>
              Scheme Name
              <input
                required
                maxLength={100}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="M.Tech Demonstration Grading Scheme"
              />
            </label>

            <label>
              Maximum Grade Point
              <input
                required
                type="number"
                min="0.01"
                max="999.99"
                step="0.01"
                value={maximumPoint}
                onChange={(e) => setMaximumPoint(Number(e.target.value))}
              />
            </label>
          </div>

          <h3>Grade Bands</h3>

          <p className="result-muted">
            Minimum boundaries are inclusive. Maximum boundaries are
            exclusive, except 100%. Bands must cover 0–100% without gaps.
          </p>

          <div className="result-table-wrap">
            <table className="result-table">
              <thead>
                <tr>
                  <th>Grade</th>
                  <th>Minimum %</th>
                  <th>Maximum %</th>
                  <th>Grade Point</th>
                  <th>Passing</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {bands.map((band, index) => (
                  <tr key={index}>
                    <td>
                      <input
                        aria-label={`Grade ${index + 1}`}
                        required
                        maxLength={5}
                        value={band.letter_grade}
                        onChange={(e) =>
                          updateBand(index, "letter_grade", e.target.value)
                        }
                      />
                    </td>

                    <td>
                      <input
                        aria-label={`Minimum percentage ${index + 1}`}
                        type="number"
                        min="0"
                        max="100"
                        step="0.01"
                        required
                        value={band.minimum_percentage}
                        onChange={(e) =>
                          updateBand(index, "minimum_percentage", Number(e.target.value))
                        }
                      />
                    </td>

                    <td>
                      <input
                        aria-label={`Maximum percentage ${index + 1}`}
                        type="number"
                        min="0"
                        max="100"
                        step="0.01"
                        required
                        value={band.maximum_percentage}
                        onChange={(e) =>
                          updateBand(index, "maximum_percentage", Number(e.target.value))
                        }
                      />
                    </td>

                    <td>
                      <input
                        aria-label={`Grade point ${index + 1}`}
                        type="number"
                        min="0"
                        max={maximumPoint}
                        step="0.01"
                        required
                        value={band.grade_point}
                        onChange={(e) =>
                          updateBand(index, "grade_point", Number(e.target.value))
                        }
                      />
                    </td>

                    <td>
                      <input
                        aria-label={`Passing grade ${index + 1}`}
                        type="checkbox"
                        checked={band.is_passing}
                        onChange={(e) =>
                          updateBand(index, "is_passing", e.target.checked)
                        }
                      />
                    </td>

                    <td>
                      <button
                        type="button"
                        className="result-button danger"
                        disabled={bands.length <= 2}
                        onClick={() =>
                          setBands((previous) =>
                            previous.filter((_, i) => i !== index)
                          )
                        }
                      >
                        <Trash2 size={14} />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="result-actions">
            <button
              type="button"
              className="result-button secondary"
              disabled={bands.length >= 30}
              onClick={() =>
                setBands((previous) => [
                  ...previous,
                  {
                    letter_grade: "",
                    minimum_percentage: 0,
                    maximum_percentage: 100,
                    grade_point: 0,
                    is_passing: false,
                  },
                ])
              }
            >
              Add Band
            </button>

            <button
              type="button"
              className="result-button secondary"
              onClick={() =>
                setBands(defaultBands.map((band) => ({ ...band })))
              }
            >
              Restore Defaults
            </button>

            <button type="submit" className="result-button" disabled={busy}>
              {busy ? "Saving..." : "Create Scheme"}
            </button>
          </div>
        </form>
      )}

      <section className="result-panel">
        <h2>Available Grading Schemes</h2>

        {loading ? (
          <p>Loading grading schemes...</p>
        ) : schemes.length === 0 ? (
          <p className="result-muted">No grading schemes available.</p>
        ) : (
          <div className="result-table-wrap">
            <table className="result-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Scheme Name</th>
                  <th>Programme</th>
                  <th>Maximum Point</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>
                {schemes.map((scheme) => (
                  <tr key={scheme.id}>
                    <td>{scheme.code}</td>
                    <td>{scheme.name}</td>
                    <td>
                      {programmes.find((p) => p.id === scheme.programme_id)?.code
                        ?? scheme.programme_id}
                    </td>
                    <td>{Number(scheme.maximum_grade_point).toFixed(2)}</td>
                    <td>{scheme.is_active ? "Active" : "Inactive"}</td>
                    <td>
                      <button
                        className="result-button secondary"
                        onClick={() => viewScheme(scheme.id)}
                      >
                        View Bands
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
        <section className="result-panel">
          <h2>{selected.name}</h2>
          <p className="result-muted">{selected.code}</p>

          <div className="result-table-wrap">
            <table className="result-table">
              <thead>
                <tr>
                  <th>Letter Grade</th>
                  <th>Minimum %</th>
                  <th>Maximum %</th>
                  <th>Grade Point</th>
                  <th>Outcome</th>
                </tr>
              </thead>

              <tbody>
                {[...selected.bands]
                  .sort(
                    (a, b) =>
                      Number(b.minimum_percentage) -
                      Number(a.minimum_percentage)
                  )
                  .map((band) => (
                    <tr key={band.id}>
                      <td><strong>{band.letter_grade}</strong></td>
                      <td>{band.minimum_percentage}</td>
                      <td>{band.maximum_percentage}</td>
                      <td>{band.grade_point}</td>
                      <td>
                        <span className={`result-status ${band.is_passing ? "pass" : "fail"}`}>
                          {band.is_passing ? "PASS" : "FAIL"}
                        </span>
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}