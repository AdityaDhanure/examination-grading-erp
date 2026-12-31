import { useEffect, useState } from "react";

import api, { getErrorMessage } from "../api/client";

import DataTable from "../components/DataTable";
import MarksTable from "../components/MarksTable";

import { SelectField } from "../components/FormFields";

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
  StudentMark,
  MarksSubmission,
  MarkFormRow,
} from "../types/assessment";

interface Course {
  id: number;
  code: string;
  name: string;
}

interface Faculty {
  id: number;
  full_name: string;
  employee_code: string;
}

interface Examination {
  id: number;
  name: string;
}

export default function MarksReview() {
  const [submissions, setSubmissions] =
    useState<MarksSubmission[]>([]);

  const [components, setComponents] =
    useState<AssessmentComponent[]>([]);

  const [courses, setCourses] =
    useState<Course[]>([]);

  const [faculty, setFaculty] =
    useState<Faculty[]>([]);

  const [exams, setExams] =
    useState<Examination[]>([]);

  const [selected, setSelected] =
    useState<MarksSubmission | null>(null);

  const [rows, setRows] =
    useState<MarkFormRow[]>([]);

  const [statusFilter, setStatusFilter] =
    useState("SUBMITTED");

  const [remarks, setRemarks] = useState("");
  const [loading, setLoading] = useState(true);

  const [detailLoading, setDetailLoading] =
    useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function refreshSubmissions() {
    const response =
      await api.get<MarksSubmission[]>(
        "/marks-submissions"
      );

    setSubmissions(response.data);

    return response.data;
  }

  useEffect(() => {
    async function loadData() {
      try {
        const [s, c, coursesResponse, f, e] =
          await Promise.all([
            api.get<MarksSubmission[]>(
              "/marks-submissions"
            ),
            api.get<AssessmentComponent[]>(
              "/assessment-components"
            ),
            api.get<Course[]>("/academic/courses"),
            api.get<Faculty[]>("/academic/faculty"),
            api.get<Examination[]>("/examinations"),
          ]);

        setSubmissions(s.data);
        setComponents(c.data);
        setCourses(coursesResponse.data);
        setFaculty(f.data);
        setExams(e.data);
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    }

    void loadData();
  }, []);

  function componentFor(id: number) {
    return components.find(
      (component) => component.id === id
    );
  }

  function courseName(componentId: number) {
    const component = componentFor(componentId);

    return (
      courses.find(
        (course) =>
          course.id === component?.course_id
      )?.name || "—"
    );
  }

  async function openSubmission(
    submission: MarksSubmission
  ) {
    setSelected(submission);
    setRows([]);
    setRemarks(submission.review_remarks || "");
    setError("");
    setSuccess("");
    setDetailLoading(true);

    try {
      const [students, marks] = await Promise.all([
        api.get<AssessmentStudent[]>(
          `/assessment-components/${submission.component_id}/students`
        ),
        api.get<StudentMark[]>(
          `/assessment-components/${submission.component_id}/marks`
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

  async function review(
    action: "approve" | "return"
  ) {
    if (
      !selected ||
      selected.status !== "SUBMITTED"
    ) {
      return;
    }

    if (action === "return" && !remarks.trim()) {
      setError(
        "Enter correction remarks before returning marks."
      );
      return;
    }

    if (
      !window.confirm(
        action === "approve"
          ? "Approve this marks submission?"
          : "Return marks to the faculty for correction?"
      )
    ) {
      return;
    }

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await api.post(
        `/marks-submissions/${selected.id}/${action}`,
        {
          remarks: remarks.trim() || null,
        }
      );

      const updated = await refreshSubmissions();

      setSelected(
        updated.find(
          (item) => item.id === selected.id
        ) || null
      );

      setSuccess(
        action === "approve"
          ? "Marks approved successfully."
          : "Marks returned for correction."
      );
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  const filtered = submissions.filter(
    (submission) =>
      statusFilter === "ALL" ||
      submission.status === statusFilter
  );

  const selectedComponent = selected
    ? componentFor(selected.component_id)
    : undefined;

  return (
    <>
      <PageHeader
        title="Marks Review"
        description="Review, approve or return faculty marks submissions."
      />

      {error && <ErrorMessage message={error} />}
      {success && <SuccessMessage message={success} />}

      {loading ? (
        <LoadingState />
      ) : (
        <>
          <div className="assessment-summary">
            {[
              "DRAFT",
              "SUBMITTED",
              "APPROVED",
              "RETURNED",
            ].map((status) => (
              <div key={status}>
                <span>{status}</span>

                <strong>
                  {
                    submissions.filter(
                      (item) => item.status === status
                    ).length
                  }
                </strong>
              </div>
            ))}
          </div>

          <Panel title="Marks Submissions">
            <div className="review-filter">
              <SelectField
                label="Filter by Status"
                value={statusFilter}
                options={[
                  { value: "ALL", label: "All" },
                  {
                    value: "SUBMITTED",
                    label: "Submitted",
                  },
                  {
                    value: "APPROVED",
                    label: "Approved",
                  },
                  {
                    value: "RETURNED",
                    label: "Returned",
                  },
                  {
                    value: "DRAFT",
                    label: "Draft",
                  },
                ]}
                onChange={(event) =>
                  setStatusFilter(event.target.value)
                }
              />
            </div>

            <DataTable<MarksSubmission>
              records={filtered}
              rowKey={(record) => record.id}
              columns={[
                {
                  label: "Examination",
                  render: (record) =>
                    exams.find(
                      (exam) =>
                        exam.id ===
                        componentFor(record.component_id)
                          ?.examination_id
                    )?.name || "—",
                },
                {
                  label: "Course",
                  render: (record) =>
                    courseName(record.component_id),
                },
                {
                  label: "Component",
                  render: (record) =>
                    componentFor(record.component_id)
                      ?.name || "—",
                },
                {
                  label: "Faculty",
                  render: (record) =>
                    faculty.find(
                      (item) =>
                        item.id === record.faculty_id
                    )?.full_name || record.faculty_id,
                },
                {
                  label: "Submitted On",
                  render: (record) =>
                    record.submitted_at
                      ? new Date(
                          record.submitted_at
                        ).toLocaleString("en-IN")
                      : "—",
                },
                {
                  label: "Status",
                  render: (record) => (
                    <StatusBadge status={record.status} />
                  ),
                },
                {
                  label: "Action",
                  render: (record) => (
                    <button
                      className="btn btn-secondary btn-small"
                      disabled={busy || detailLoading}
                      onClick={() =>
                        void openSubmission(record)
                      }
                    >
                      Review
                    </button>
                  ),
                },
              ]}
            />
          </Panel>

          {selected && selectedComponent && (
            <Panel
              title={`Review — ${selectedComponent.name}`}
            >
              <div className="selection-summary">
                <strong>
                  {courseName(selected.component_id)}
                </strong>

                <StatusBadge status={selected.status} />
              </div>

              {detailLoading ? (
                <LoadingState />
              ) : (
                <>
                  <MarksTable
                    rows={rows}
                    maximumMarks={Number(
                      selectedComponent.maximum_marks
                    )}
                    passingMarks={Number(
                      selectedComponent.passing_marks
                    )}
                    readOnly
                    onChange={() => undefined}
                  />

                  <div className="review-remarks">
                    <label htmlFor="review-remarks">
                      Review Remarks
                    </label>

                    <textarea
                      id="review-remarks"
                      rows={4}
                      maxLength={1000}
                      value={remarks}
                      disabled={
                        busy ||
                        selected.status !== "SUBMITTED"
                      }
                      placeholder="Enter remarks or required corrections."
                      onChange={(event) =>
                        setRemarks(event.target.value)
                      }
                    />
                  </div>

                  {selected.status === "SUBMITTED" && (
                    <div className="form-actions">
                      <button
                        className="btn btn-danger"
                        disabled={busy}
                        onClick={() => void review("return")}
                      >
                        Return for Correction
                      </button>

                      <button
                        className="btn btn-primary"
                        disabled={busy}
                        onClick={() => void review("approve")}
                      >
                        Approve Marks
                      </button>
                    </div>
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