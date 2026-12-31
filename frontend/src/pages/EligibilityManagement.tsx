import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import api, { getErrorMessage } from "../api/client";
import DataTable from "../components/DataTable";

import {
  InputField,
  SelectField,
} from "../components/FormFields";

import {
  PageHeader,
  Panel,
  LoadingState,
  ErrorMessage,
  SuccessMessage,
  StatusBadge,
} from "../components/UI";

import type {
  Examination,
  Programme,
  Student,
  Course,
  Schedule,
  EligibilityRule,
  EligibilityRecord,
} from "../types/eligibility";

const initialRule = {
  programme_id: "",
  minimum_attendance: "75",
  require_fee_clearance: true,
  require_registration: true,
  is_active: true,
};

const initialEvaluation = {
  student_id: "",
  schedule_id: "",
  attendance_percentage: "",
  fee_cleared: true,
  registration_completed: true,
};

export default function EligibilityManagement() {
  const [exams, setExams] = useState<Examination[]>([]);
  const [programmes, setProgrammes] =
    useState<Programme[]>([]);
  const [students, setStudents] = useState<Student[]>([]);
  const [courses, setCourses] = useState<Course[]>([]);
  const [schedules, setSchedules] =
    useState<Schedule[]>([]);
  const [rules, setRules] = useState<EligibilityRule[]>([]);
  const [records, setRecords] =
    useState<EligibilityRecord[]>([]);

  const [examId, setExamId] = useState("");
  const [tab, setTab] = useState("rules");

  const [ruleForm, setRuleForm] = useState(initialRule);
  const [evaluation, setEvaluation] =
    useState(initialEvaluation);

  const [editingRule, setEditingRule] =
    useState<number | null>(null);

  const [loading, setLoading] = useState(true);
  const [detailsLoading, setDetailsLoading] =
    useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  const selectedExam = exams.find(
    (exam) => exam.id === Number(examId)
  );

  useEffect(() => {
    let active = true;

    async function loadMasterData() {
      try {
        const [e, p, s, c] = await Promise.all([
          api.get<Examination[]>("/examinations"),
          api.get<Programme[]>("/academic/programmes"),
          api.get<Student[]>("/academic/students"),
          api.get<Course[]>("/academic/courses"),
        ]);

        if (active) {
          setExams(e.data);
          setProgrammes(p.data);
          setStudents(s.data);
          setCourses(c.data);
        }
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadMasterData();

    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!examId) return;

    let active = true;

    async function loadDetails() {
      setDetailsLoading(true);

      try {
        const [r, s, e] = await Promise.all([
          api.get<EligibilityRule[]>("/eligibility-rules", {
            params: { examination_id: Number(examId) },
          }),
          api.get<Schedule[]>(
            `/examinations/${examId}/schedules`
          ),
          api.get<EligibilityRecord[]>(
            `/examinations/${examId}/eligibility`
          ),
        ]);

        if (active) {
          setRules(r.data);
          setSchedules(s.data);
          setRecords(e.data);
        }
      } catch (err) {
        if (active) {
          setError(getErrorMessage(err));
          setRules([]);
          setSchedules([]);
          setRecords([]);
        }
      } finally {
        if (active) setDetailsLoading(false);
      }
    }

    void loadDetails();

    return () => {
      active = false;
    };
  }, [examId, refreshKey]);

  function changeExam(value: string) {
    setExamId(value);
    setRules([]);
    setSchedules([]);
    setRecords([]);
    setRuleForm(initialRule);
    setEvaluation(initialEvaluation);
    setEditingRule(null);
    setError("");
    setSuccess("");
  }

  function studentName(id: number) {
    return students.find((s) => s.id === id)?.full_name
      || String(id);
  }

  function scheduleName(id: number) {
    const schedule = schedules.find((s) => s.id === id);

    if (!schedule) return String(id);

    const course = courses.find(
      (c) => c.id === schedule.course_id
    );

    return course
      ? `${course.code} — ${course.name}`
      : String(id);
  }

  async function saveRule(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setBusy(true);
    setError("");
    setSuccess("");

    const payload = {
      minimum_attendance: Number(
        ruleForm.minimum_attendance
      ),
      require_fee_clearance:
        ruleForm.require_fee_clearance,
      require_registration:
        ruleForm.require_registration,
      is_active: ruleForm.is_active,
    };

    try {
      if (editingRule !== null) {
        await api.patch(
          `/eligibility-rules/${editingRule}`,
          payload
        );
      } else {
        await api.post("/eligibility-rules", {
          ...payload,
          examination_id: Number(examId),
          programme_id: Number(ruleForm.programme_id),
        });
      }

      setSuccess("Eligibility rule saved successfully.");
      setEditingRule(null);
      setRuleForm(initialRule);
      setRefreshKey((value) => value + 1);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function editRule(rule: EligibilityRule) {
    setEditingRule(rule.id);

    setRuleForm({
      programme_id: String(rule.programme_id),
      minimum_attendance: String(rule.minimum_attendance),
      require_fee_clearance: rule.require_fee_clearance,
      require_registration: rule.require_registration,
      is_active: rule.is_active,
    });
  }

  async function evaluateStudent(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      const response = await api.post<EligibilityRecord>(
        "/eligibility/evaluate",
        {
          student_id: Number(evaluation.student_id),
          schedule_id: Number(evaluation.schedule_id),
          attendance_percentage:
            evaluation.attendance_percentage === ""
              ? null
              : Number(evaluation.attendance_percentage),
          fee_cleared: evaluation.fee_cleared,
          registration_completed:
            evaluation.registration_completed,
        }
      );

      setSuccess(
        `Evaluation completed: ${response.data.status}. ${
          response.data.reason || ""
        }`
      );

      setRefreshKey((value) => value + 1);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const eligibleCount = records.filter(
    (record) => record.status === "ELIGIBLE"
  ).length;

  const ineligibleCount = records.filter(
    (record) => record.status === "INELIGIBLE"
  ).length;

  return (
    <>
      <PageHeader
        title="Eligibility Management"
        description="Configure examination eligibility criteria and evaluate students."
      />

      {error && <ErrorMessage message={error} />}
      {success && <SuccessMessage message={success} />}

      {loading ? (
        <LoadingState />
      ) : (
        <>
          <Panel title="Select Examination">
            <SelectField
              label="Examination"
              value={examId}
              disabled={busy}
              options={exams.map((exam) => ({
                value: exam.id,
                label: `${exam.code} — ${exam.name}`,
              }))}
              onChange={(event) =>
                changeExam(event.target.value)
              }
            />
          </Panel>

          {selectedExam && (
            <>
              <div className="selection-summary">
                <strong>{selectedExam.name}</strong>
                <StatusBadge status={selectedExam.status} />
              </div>

              <div className="module-tabs">
                <button
                  className={tab === "rules" ? "active" : ""}
                  onClick={() => setTab("rules")}
                  disabled={busy}
                >
                  Eligibility Rules
                </button>

                <button
                  className={
                    tab === "evaluation" ? "active" : ""
                  }
                  onClick={() => setTab("evaluation")}
                  disabled={busy}
                >
                  Student Evaluation
                </button>

                <button
                  className={
                    tab === "records" ? "active" : ""
                  }
                  onClick={() => setTab("records")}
                  disabled={busy}
                >
                  Eligibility Records
                </button>
              </div>

              {detailsLoading ? (
                <LoadingState />
              ) : (
                <>
                  {tab === "rules" && (
                    <>
                      <Panel
                        title={
                          editingRule !== null
                            ? "Edit Eligibility Rule"
                            : "Configure Eligibility Rule"
                        }
                      >
                        <form onSubmit={saveRule}>
                          <div className="form-grid">
                            <SelectField
                              label="Programme"
                              required
                              disabled={editingRule !== null}
                              value={ruleForm.programme_id}
                              options={programmes
                                .filter((p) => p.is_active)
                                .map((p) => ({
                                  value: p.id,
                                  label: `${p.code} — ${p.name}`,
                                }))}
                              onChange={(event) =>
                                setRuleForm({
                                  ...ruleForm,
                                  programme_id:
                                    event.target.value,
                                })
                              }
                            />

                            <InputField
                              label="Minimum attendance (%)"
                              type="number"
                              min={0}
                              max={100}
                              step="0.01"
                              required
                              value={
                                ruleForm.minimum_attendance
                              }
                              onChange={(event) =>
                                setRuleForm({
                                  ...ruleForm,
                                  minimum_attendance:
                                    event.target.value,
                                })
                              }
                            />
                          </div>

                          <div className="checkbox-group">
                            <label className="checkbox-field">
                              <input
                                type="checkbox"
                                checked={
                                  ruleForm.require_fee_clearance
                                }
                                onChange={(event) =>
                                  setRuleForm({
                                    ...ruleForm,
                                    require_fee_clearance:
                                      event.target.checked,
                                  })
                                }
                              />
                              Require fee clearance
                            </label>

                            <label className="checkbox-field">
                              <input
                                type="checkbox"
                                checked={
                                  ruleForm.require_registration
                                }
                                onChange={(event) =>
                                  setRuleForm({
                                    ...ruleForm,
                                    require_registration:
                                      event.target.checked,
                                  })
                                }
                              />
                              Require examination registration
                            </label>

                            <label className="checkbox-field">
                              <input
                                type="checkbox"
                                checked={ruleForm.is_active}
                                onChange={(event) =>
                                  setRuleForm({
                                    ...ruleForm,
                                    is_active:
                                      event.target.checked,
                                  })
                                }
                              />
                              Active rule
                            </label>
                          </div>

                          <div className="form-actions">
                            {editingRule !== null && (
                              <button
                                type="button"
                                className="btn btn-secondary"
                                onClick={() => {
                                  setEditingRule(null);
                                  setRuleForm(initialRule);
                                }}
                              >
                                Cancel
                              </button>
                            )}

                            <button
                              className="btn btn-primary"
                              disabled={busy}
                              type="submit"
                            >
                              Save Eligibility Rule
                            </button>
                          </div>
                        </form>
                      </Panel>

                      <Panel title="Configured Rules">
                        <DataTable<EligibilityRule>
                          records={rules}
                          rowKey={(record) => record.id}
                          columns={[
                            {
                              label: "Programme",
                              render: (record) =>
                                programmes.find(
                                  (p) =>
                                    p.id === record.programme_id
                                )?.name || record.programme_id,
                            },
                            {
                              label: "Attendance",
                              render: (record) =>
                                `${record.minimum_attendance}%`,
                            },
                            {
                              label: "Fee Clearance",
                              render: (record) =>
                                record.require_fee_clearance
                                  ? "Required"
                                  : "Not required",
                            },
                            {
                              label: "Registration",
                              render: (record) =>
                                record.require_registration
                                  ? "Required"
                                  : "Not required",
                            },
                            {
                              label: "Status",
                              render: (record) => (
                                <StatusBadge
                                  status={
                                    record.is_active
                                      ? "ACTIVE"
                                      : "INACTIVE"
                                  }
                                />
                              ),
                            },
                            {
                              label: "Action",
                              render: (record) => (
                                <button
                                  className="btn btn-secondary btn-small"
                                  disabled={busy}
                                  onClick={() => editRule(record)}
                                >
                                  Edit
                                </button>
                              ),
                            },
                          ]}
                        />
                      </Panel>
                    </>
                  )}

                  {tab === "evaluation" && (
                    <Panel title="Evaluate Student Eligibility">
                      {selectedExam.status !== "PUBLISHED" ? (
                        <p className="form-note">
                          Publish the examination before
                          evaluating students.
                        </p>
                      ) : (
                        <form onSubmit={evaluateStudent}>
                          <div className="form-grid">
                            <SelectField
                              label="Student"
                              required
                              value={evaluation.student_id}
                              options={students
                                .filter((s) => s.is_active)
                                .map((s) => ({
                                  value: s.id,
                                  label: `${s.roll_number} — ${s.full_name}`,
                                }))}
                              onChange={(event) =>
                                setEvaluation({
                                  ...evaluation,
                                  student_id: event.target.value,
                                })
                              }
                            />

                            <SelectField
                              label="Course examination"
                              required
                              value={evaluation.schedule_id}
                              options={schedules
                                .filter(
                                  (s) => s.status === "SCHEDULED"
                                )
                                .map((s) => ({
                                  value: s.id,
                                  label: scheduleName(s.id),
                                }))}
                              onChange={(event) =>
                                setEvaluation({
                                  ...evaluation,
                                  schedule_id: event.target.value,
                                })
                              }
                            />

                            <InputField
                              label="Attendance percentage"
                              type="number"
                              min={0}
                              max={100}
                              step="0.01"
                              value={
                                evaluation.attendance_percentage
                              }
                              onChange={(event) =>
                                setEvaluation({
                                  ...evaluation,
                                  attendance_percentage:
                                    event.target.value,
                                })
                              }
                            />
                          </div>

                          <div className="checkbox-group">
                            <label className="checkbox-field">
                              <input
                                type="checkbox"
                                checked={evaluation.fee_cleared}
                                onChange={(event) =>
                                  setEvaluation({
                                    ...evaluation,
                                    fee_cleared:
                                      event.target.checked,
                                  })
                                }
                              />
                              Fees cleared
                            </label>

                            <label className="checkbox-field">
                              <input
                                type="checkbox"
                                checked={
                                  evaluation.registration_completed
                                }
                                onChange={(event) =>
                                  setEvaluation({
                                    ...evaluation,
                                    registration_completed:
                                      event.target.checked,
                                  })
                                }
                              />
                              Registration completed
                            </label>
                          </div>

                          <p className="form-note">
                            Attendance, fee clearance and
                            registration are manually entered
                            demonstration inputs. Eligibility
                            is determined by the backend.
                          </p>

                          <div className="form-actions">
                            <button
                              type="submit"
                              className="btn btn-primary"
                              disabled={busy}
                            >
                              {busy
                                ? "Evaluating..."
                                : "Evaluate Eligibility"}
                            </button>
                          </div>
                        </form>
                      )}
                    </Panel>
                  )}

                  {tab === "records" && (
                    <>
                      <div className="eligibility-stats">
                        <div className="eligibility-stat">
                          <span>Evaluated Records</span>
                          <strong>{records.length}</strong>
                        </div>

                        <div className="eligibility-stat eligible">
                          <span>Eligible</span>
                          <strong>{eligibleCount}</strong>
                        </div>

                        <div className="eligibility-stat ineligible">
                          <span>Ineligible</span>
                          <strong>{ineligibleCount}</strong>
                        </div>
                      </div>

                      <Panel title="Student Eligibility Records">
                        <DataTable<EligibilityRecord>
                          records={records}
                          rowKey={(record) => record.id}
                          columns={[
                            {
                              label: "Student",
                              render: (record) =>
                                studentName(record.student_id),
                            },
                            {
                              label: "Course",
                              render: (record) =>
                                scheduleName(record.schedule_id),
                            },
                            {
                              label: "Attendance",
                              render: (record) =>
                                record.attendance_percentage === null
                                  ? "Not provided"
                                  : `${record.attendance_percentage}%`,
                            },
                            {
                              label: "Fees",
                              render: (record) =>
                                record.fee_cleared === null
                                  ? "Unknown"
                                  : record.fee_cleared
                                    ? "Cleared"
                                    : "Pending",
                            },
                            {
                              label: "Status",
                              render: (record) => (
                                <StatusBadge status={record.status} />
                              ),
                            },
                            {
                              label: "Reason",
                              render: (record) =>
                                record.reason || "—",
                            },
                          ]}
                        />
                      </Panel>
                    </>
                  )}
                </>
              )}
            </>
          )}
        </>
      )}
    </>
  );
}