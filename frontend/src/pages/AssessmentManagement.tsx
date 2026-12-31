import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import api, { getErrorMessage } from "../api/client";

import DataTable from "../components/DataTable";
import MarksTable from "../components/MarksTable";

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
  AssessmentComponent,
  AssessmentStudent,
  FacultyAssignment,
  StudentMark,
  MarkFormRow,
  MarksSubmission,
} from "../types/assessment";

interface CurrentUser {
  role: {
    code: string;
  };
}

interface Examination {
  id: number;
  academic_term_id: number;
  code: string;
  name: string;
  status: string;
}

interface Course {
  id: number;
  code: string;
  name: string;
}

interface Schedule {
  course_id: number;
  status: string;
}

const initialForm = {
  examination_id: "",
  course_id: "",
  code: "",
  name: "",
  component_type: "INTERNAL",
  maximum_marks: "40",
  passing_marks: "16",
  weightage: "40",
};

export default function AssessmentManagement() {
  const [role, setRole] = useState("");
  const [components, setComponents] =
    useState<AssessmentComponent[]>([]);

  const [assignments, setAssignments] =
    useState<FacultyAssignment[]>([]);

  const [exams, setExams] =
    useState<Examination[]>([]);

  const [courses, setCourses] =
    useState<Course[]>([]);

  const [schedules, setSchedules] =
    useState<Schedule[]>([]);

  const [submissions, setSubmissions] =
    useState<MarksSubmission[]>([]);

  const [selected, setSelected] =
    useState<AssessmentComponent | null>(null);

  const [rows, setRows] =
    useState<MarkFormRow[]>([]);

  const [form, setForm] = useState(initialForm);

  const [editingId, setEditingId] =
    useState<number | null>(null);

  const [loading, setLoading] = useState(true);
  const [detailLoading, setDetailLoading] =
    useState(false);

  const [busy, setBusy] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const isFaculty = role === "FACULTY";

  const isManager =
    role === "ADMIN" || role === "EXAM_CELL";

  async function refreshRecords() {
    const [c, s] = await Promise.all([
      api.get<AssessmentComponent[]>(
        "/assessment-components"
      ),
      api.get<MarksSubmission[]>(
        "/marks-submissions"
      ),
    ]);

    setComponents(c.data);
    setSubmissions(s.data);
  }

  useEffect(() => {
    async function loadData() {
      try {
        const me = await api.get<CurrentUser>(
          "/auth/me"
        );

        const currentRole = me.data.role.code;
        setRole(currentRole);

        await refreshRecords();

        if (currentRole === "FACULTY") {
          const response =
            await api.get<FacultyAssignment[]>(
              "/faculty/assignments"
            );

          setAssignments(response.data);
        } else {
          const [e, c] = await Promise.all([
            api.get<Examination[]>("/examinations"),
            api.get<Course[]>("/academic/courses"),
          ]);

          setExams(
            e.data.filter(
              (exam) => exam.status === "PUBLISHED"
            )
          );

          setCourses(c.data);
        }
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }

    void loadData();
  }, []);

  useEffect(() => {
    if (!form.examination_id || !isManager) {
      return;
    }

    let active = true;

    async function loadSchedules() {
      try {
        const response = await api.get<Schedule[]>(
          `/examinations/${form.examination_id}/schedules`
        );

        if (active) {
          setSchedules(response.data);
        }
      } catch (err) {
        if (active) {
          setError(getErrorMessage(err));
        }
      }
    }

    void loadSchedules();

    return () => {
      active = false;
    };
  }, [form.examination_id, isManager]);

  function courseName(courseId: number) {
    const course = courses.find(
      (item) => item.id === courseId
    );

    if (course) {
      return `${course.code} — ${course.name}`;
    }

    const assignment = assignments.find(
      (item) => item.course_id === courseId
    );

    return assignment
      ? `${assignment.course_code} — ${assignment.course_name}`
      : `Course #${courseId}`;
  }

  function examName(examId: number) {
    return (
      exams.find((item) => item.id === examId)?.name ||
      `Examination #${examId}`
    );
  }

  function submissionFor(componentId: number) {
    return submissions.find(
      (item) => item.component_id === componentId
    );
  }

  const selectedSubmission = selected
    ? submissionFor(selected.id)
    : undefined;

  const marksLocked =
    !isFaculty ||
    selectedSubmission?.status === "SUBMITTED" ||
    selectedSubmission?.status === "APPROVED";

  async function saveComponent(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setBusy(true);
    setError("");
    setSuccess("");

    const payload = {
      name: form.name.trim(),
      component_type: form.component_type,
      maximum_marks: Number(form.maximum_marks),
      passing_marks: Number(form.passing_marks),
      weightage: Number(form.weightage),
    };

    try {
      if (editingId !== null) {
        await api.patch(
          `/assessment-components/${editingId}`,
          payload
        );
      } else {
        await api.post("/assessment-components", {
          ...payload,
          examination_id: Number(form.examination_id),
          course_id: Number(form.course_id),
          code: form.code.trim().toUpperCase(),
        });
      }

      setSuccess("Assessment component saved.");
      setEditingId(null);
      setForm(initialForm);

      await refreshRecords();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  function editComponent(
    component: AssessmentComponent
  ) {
    setEditingId(component.id);

    setForm({
      examination_id: String(
        component.examination_id
      ),
      course_id: String(component.course_id),
      code: component.code,
      name: component.name,
      component_type: component.component_type,
      maximum_marks: String(component.maximum_marks),
      passing_marks: String(component.passing_marks),
      weightage: String(component.weightage),
    });
  }

  async function openComponent(
    component: AssessmentComponent
  ) {
    if (
      dirty &&
      !window.confirm("Discard unsaved marks?")
    ) {
      return;
    }

    setSelected(component);
    setRows([]);
    setDirty(false);
    setDetailLoading(true);
    setError("");

    try {
      const [students, marks] = await Promise.all([
        api.get<AssessmentStudent[]>(
          `/assessment-components/${component.id}/students`
        ),
        api.get<StudentMark[]>(
          `/assessment-components/${component.id}/marks`
        ),
      ]);

      setRows(
        students.data.map((student) => {
          const mark = marks.data.find(
            (item) =>
              item.student_id === student.student_id
          );

          return {
            student_id: student.student_id,
            full_name: student.full_name,
            roll_number: student.roll_number,
            marks_obtained:
              mark?.marks_obtained == null
                ? ""
                : String(mark.marks_obtained),
            status: mark?.status || "PENDING",
            remarks: mark?.remarks || "",
          };
        })
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setDetailLoading(false);
    }
  }

  async function saveMarks() {
    if (!selected || marksLocked) return;

    const maximum = Number(selected.maximum_marks);

    const invalid = rows.some((row) => {
      const marks = Number(row.marks_obtained);

      return (
        row.status === "PRESENT" &&
        (
          row.marks_obtained.trim() === "" ||
          !Number.isFinite(marks) ||
          marks < 0 ||
          marks > maximum
        )
      );
    });

    if (invalid) {
      setError(
        `Present students must have marks between 0 and ${maximum}.`
      );
      return;
    }

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await api.post(
        `/assessment-components/${selected.id}/marks`,
        {
          marks: rows.map((row) => ({
            student_id: row.student_id,
            status: row.status,
            marks_obtained:
              row.status === "PRESENT"
                ? Number(row.marks_obtained)
                : null,
            remarks: row.remarks.trim() || null,
          })),
        }
      );

      setDirty(false);
      setSuccess("Marks saved successfully.");

      await refreshRecords();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function submitMarks() {
    if (!selected || marksLocked || dirty) return;

    if (rows.some((row) => row.status === "PENDING")) {
      setError(
        "Complete all student marks before submission."
      );
      return;
    }

    if (
      !window.confirm(
        "Submit marks for review? Editing will be locked."
      )
    ) {
      return;
    }

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await api.post(
        `/assessment-components/${selected.id}/submit`
      );

      await refreshRecords();

      setSuccess("Marks submitted for review.");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const availableCourses = courses.filter(
    (course) =>
      schedules.some(
        (schedule) =>
          schedule.course_id === course.id &&
          schedule.status === "SCHEDULED"
      )
  );

  const presentCount = rows.filter(
    (row) => row.status === "PRESENT"
  ).length;

  const absentCount = rows.filter(
    (row) => row.status === "ABSENT"
  ).length;

  const pendingCount = rows.filter(
    (row) => row.status === "PENDING"
  ).length;

  return (
    <>
      <PageHeader
        title="Assessment Management"
        description="Configure assessment components and manage student marks."
      />

      {error && <ErrorMessage message={error} />}
      {success && <SuccessMessage message={success} />}

      {loading ? (
        <LoadingState />
      ) : (
        <>
          {isFaculty && (
            <Panel title="My Assigned Courses">
              <DataTable<FacultyAssignment>
                records={assignments}
                rowKey={(record) => record.assignment_id}
                columns={[
                  {
                    label: "Course Code",
                    render: (record) =>
                      record.course_code,
                  },
                  {
                    label: "Course Name",
                    render: (record) =>
                      record.course_name,
                  },
                  {
                    label: "Academic Term",
                    render: (record) =>
                      record.academic_term_id,
                  },
                ]}
              />
            </Panel>
          )}

          {isManager && (
            <Panel
              title={
                editingId === null
                  ? "Configure Assessment Component"
                  : "Edit Assessment Component"
              }
            >
              <form onSubmit={saveComponent}>
                <div className="form-grid">
                  <SelectField
                    label="Examination"
                    required
                    disabled={editingId !== null || busy}
                    value={form.examination_id}
                    options={exams.map((exam) => ({
                      value: exam.id,
                      label: `${exam.code} — ${exam.name}`,
                    }))}
                    onChange={(event) => {
                      setSchedules([]);
                      setForm({
                        ...form,
                        examination_id:
                          event.target.value,
                        course_id: "",
                      });
                    }}
                  />

                  <SelectField
                    label="Course"
                    required
                    disabled={
                      editingId !== null ||
                      !form.examination_id ||
                      busy
                    }
                    value={form.course_id}
                    options={availableCourses.map(
                      (course) => ({
                        value: course.id,
                        label: `${course.code} — ${course.name}`,
                      })
                    )}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        course_id: event.target.value,
                      })
                    }
                  />

                  <InputField
                    label="Component Code"
                    required
                    maxLength={30}
                    disabled={editingId !== null || busy}
                    value={form.code}
                    placeholder="IA or ESE"
                    onChange={(event) =>
                      setForm({
                        ...form,
                        code: event.target.value,
                      })
                    }
                  />

                  <InputField
                    label="Component Name"
                    required
                    maxLength={100}
                    value={form.name}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        name: event.target.value,
                      })
                    }
                  />

                  <SelectField
                    label="Component Type"
                    value={form.component_type}
                    required
                    options={[
                      {
                        value: "INTERNAL",
                        label: "Internal Assessment",
                      },
                      {
                        value: "EXTERNAL",
                        label: "End Semester Examination",
                      },
                      {
                        value: "PRACTICAL",
                        label: "Practical",
                      },
                      {
                        value: "PROJECT",
                        label: "Project",
                      },
                      {
                        value: "VIVA",
                        label: "Viva",
                      },
                    ]}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        component_type:
                          event.target.value,
                      })
                    }
                  />

                  <InputField
                    label="Maximum Marks"
                    type="number"
                    min="0.01"
                    step="0.01"
                    required
                    value={form.maximum_marks}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        maximum_marks:
                          event.target.value,
                      })
                    }
                  />

                  <InputField
                    label="Passing Marks"
                    type="number"
                    min={0}
                    max={Number(form.maximum_marks)}
                    step="0.01"
                    required
                    value={form.passing_marks}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        passing_marks:
                          event.target.value,
                      })
                    }
                  />

                  <InputField
                    label="Weightage (%)"
                    type="number"
                    min="0.01"
                    max={100}
                    step="0.01"
                    required
                    value={form.weightage}
                    onChange={(event) =>
                      setForm({
                        ...form,
                        weightage:
                          event.target.value,
                      })
                    }
                  />
                </div>

                <p className="form-note">
                  Total component weightage for each
                  course must equal 100% before result
                  calculation.
                </p>

                <div className="form-actions">
                  {editingId !== null && (
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => {
                        setEditingId(null);
                        setForm(initialForm);
                      }}
                    >
                      Cancel
                    </button>
                  )}

                  <button
                    className="btn btn-primary"
                    type="submit"
                    disabled={busy}
                  >
                    Save Component
                  </button>
                </div>
              </form>
            </Panel>
          )}

          <Panel title="Assessment Components">
            <DataTable<AssessmentComponent>
              records={components}
              rowKey={(record) => record.id}
              columns={[
                {
                  label: "Examination",
                  render: (record) =>
                    examName(record.examination_id),
                },
                {
                  label: "Course",
                  render: (record) =>
                    courseName(record.course_id),
                },
                {
                  label: "Component",
                  render: (record) =>
                    `${record.code} — ${record.name}`,
                },
                {
                  label: "Maximum",
                  render: (record) =>
                    record.maximum_marks,
                },
                {
                  label: "Passing",
                  render: (record) =>
                    record.passing_marks,
                },
                {
                  label: "Weightage",
                  render: (record) =>
                    `${record.weightage}%`,
                },
                {
                  label: "Submission",
                  render: (record) => (
                    <StatusBadge
                      status={
                        submissionFor(record.id)?.status ||
                        "PENDING"
                      }
                    />
                  ),
                },
                {
                  label: "Actions",
                  render: (record) => (
                    <div className="button-group">
                      <button
                        className="btn btn-secondary btn-small"
                        disabled={busy || detailLoading}
                        onClick={() =>
                          void openComponent(record)
                        }
                      >
                        {isFaculty
                          ? "Manage Marks"
                          : "View Marks"}
                      </button>

                      {isManager &&
                        !submissionFor(record.id) && (
                          <button
                            className="btn btn-secondary btn-small"
                            disabled={busy}
                            onClick={() =>
                              editComponent(record)
                            }
                          >
                            Edit
                          </button>
                        )}
                    </div>
                  ),
                },
              ]}
            />
          </Panel>

          {selected && (
            <Panel
              title={`Marks — ${selected.name}`}
            >
              <div className="selection-summary">
                <strong>
                  {courseName(selected.course_id)}
                </strong>

                <StatusBadge
                  status={
                    selectedSubmission?.status ||
                    "PENDING"
                  }
                />
              </div>

              {selectedSubmission?.status ===
                "RETURNED" && (
                <ErrorMessage
                  message={
                    selectedSubmission.review_remarks ||
                    "Marks returned for correction."
                  }
                />
              )}

              {detailLoading ? (
                <LoadingState />
              ) : (
                <>
                  <div className="assessment-summary">
                    <div>
                      <span>Maximum Marks</span>
                      <strong>
                        {selected.maximum_marks}
                      </strong>
                    </div>

                    <div>
                      <span>Passing Marks</span>
                      <strong>
                        {selected.passing_marks}
                      </strong>
                    </div>

                    <div>
                      <span>Present</span>
                      <strong>{presentCount}</strong>
                    </div>

                    <div>
                      <span>Absent</span>
                      <strong>{absentCount}</strong>
                    </div>

                    <div>
                      <span>Pending</span>
                      <strong>{pendingCount}</strong>
                    </div>
                  </div>

                  <MarksTable
                    rows={rows}
                    maximumMarks={Number(
                      selected.maximum_marks
                    )}
                    passingMarks={Number(
                      selected.passing_marks
                    )}
                    readOnly={marksLocked || busy}
                    onChange={(updatedRows) => {
                      setRows(updatedRows);
                      setDirty(true);
                    }}
                  />

                  {isFaculty && !marksLocked && (
                    <div className="form-actions">
                      <button
                        className="btn btn-secondary"
                        disabled={busy || rows.length === 0}
                        onClick={() => void saveMarks()}
                      >
                        Save Draft
                      </button>

                      <button
                        className="btn btn-primary"
                        disabled={
                          busy ||
                          dirty ||
                          pendingCount > 0 ||
                          rows.length === 0 ||
                          selectedSubmission?.status !==
                            "DRAFT"
                        }
                        onClick={() => void submitMarks()}
                      >
                        Submit for Review
                      </button>
                    </div>
                  )}

                  {dirty && (
                    <p className="form-note">
                      Unsaved changes. Save the draft
                      before submitting.
                    </p>
                  )}

                  {marksLocked && (
                    <p className="form-note">
                      Marks are currently read-only.
                    </p>
                  )}
                </>
              )}
            </Panel>
          )}
        </>
      )}
    </>
  );
}