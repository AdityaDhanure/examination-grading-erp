import { useEffect, useState } from "react";

import { RefreshCw } from "lucide-react";

import api, { getErrorMessage } from "../api/client";

import DataTable from "../components/DataTable";

import {
  PageHeader,
  Panel,
  LoadingState,
  ErrorMessage,
  StatusBadge,
} from "../components/UI";

type AcademicRecord = {
  id: number;
  [key: string]: string | number | boolean | null;
};

const sections = [
  {
    label: "Departments",
    endpoint: "departments",
    fields: ["id", "code", "name", "is_active"],
  },
  {
    label: "Programmes",
    endpoint: "programmes",
    fields: [
      "id",
      "code",
      "name",
      "department_id",
      "duration_semesters",
      "is_active",
    ],
  },
  {
    label: "Academic Terms",
    endpoint: "terms",
    fields: [
      "id",
      "academic_year",
      "term_number",
      "start_date",
      "end_date",
      "is_active",
    ],
  },
  {
    label: "Courses",
    endpoint: "courses",
    fields: [
      "id",
      "code",
      "name",
      "credits",
      "semester_number",
      "course_type",
      "is_active",
    ],
  },
  {
    label: "Students",
    endpoint: "students",
    fields: [
      "id",
      "full_name",
      "registration_number",
      "roll_number",
      "programme_id",
      "current_semester",
      "is_active",
    ],
  },
  {
    label: "Faculty",
    endpoint: "faculty",
    fields: [
      "id",
      "full_name",
      "employee_code",
      "department_id",
      "designation",
      "is_active",
    ],
  },
  {
    label: "Enrollments",
    endpoint: "enrollments",
    fields: [
      "id",
      "student_id",
      "course_id",
      "academic_term_id",
      "status",
    ],
  },
  {
    label: "Faculty Assignments",
    endpoint: "faculty-assignments",
    fields: [
      "id",
      "faculty_id",
      "course_id",
      "academic_term_id",
      "is_active",
    ],
  },
];

function formatLabel(field: string) {
  return field
    .replaceAll("_", " ")
    .replace(/\b\w/g, (letter) =>
      letter.toUpperCase()
    );
}

export default function AcademicData() {
  const [selected, setSelected] = useState(0);

  const [records, setRecords] =
    useState<AcademicRecord[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  const section = sections[selected];

  useEffect(() => {
    const controller = new AbortController();

    let active = true;

    async function loadRecords() {
      setLoading(true);
      setError("");

      try {
        const response = await api.get<AcademicRecord[]>(
          `/academic/${section.endpoint}`,
          { signal: controller.signal }
        );

        if (active) {
          setRecords(response.data);
        }
      } catch (err) {
        if (active) {
          setError(getErrorMessage(err));
          setRecords([]);
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadRecords();

    return () => {
      active = false;
      controller.abort();
    };
  }, [section.endpoint, refreshKey]);

  return (
    <>
      <PageHeader
        title="Academic Data"
        description="View academic master records used by the examination services."
        action={
          <button
            className="btn btn-secondary"
            disabled={loading}
            onClick={() =>
              setRefreshKey((value) => value + 1)
            }
          >
            <RefreshCw size={17} />
            Refresh
          </button>
        }
      />

      <div className="module-tabs">
        {sections.map((item, index) => (
          <button
            key={item.endpoint}
            className={
              selected === index ? "active" : ""
            }
            onClick={() => setSelected(index)}
          >
            {item.label}
          </button>
        ))}
      </div>

      {error && <ErrorMessage message={error} />}

      <Panel title={section.label}>
        {loading ? (
          <LoadingState />
        ) : (
          <DataTable<AcademicRecord>
            key={section.endpoint}
            records={records}
            rowKey={(record) => record.id}
            columns={section.fields.map((field) => ({
              label:
                field === "is_active"
                  ? "Status"
                  : formatLabel(field),

              render: (record: AcademicRecord) => {
                const value = record[field];

                if (field === "is_active") {
                  return (
                    <StatusBadge
                      status={
                        value ? "ACTIVE" : "INACTIVE"
                      }
                    />
                  );
                }

                if (field === "status") {
                  return (
                    <StatusBadge status={String(value)} />
                  );
                }

                return value == null
                  ? "—"
                  : String(value);
              },
            }))}
          />
        )}
      </Panel>
    </>
  );
}