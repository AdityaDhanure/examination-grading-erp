import { useEffect, useState } from "react";

import api, { getErrorMessage } from "../api/client";
import DataTable from "../components/DataTable";

import {
  PageHeader,
  Panel,
  LoadingState,
  ErrorMessage,
  StatusBadge,
} from "../components/UI";

import type {
  EligibilityRecord,
} from "../types/eligibility";

interface StudentSchedule {
  id: number;
  examination_name: string;
  course_code: string;
  course_name: string;
}

export default function StudentEligibility() {
  const [records, setRecords] =
    useState<EligibilityRecord[]>([]);

  const [schedules, setSchedules] =
    useState<StudentSchedule[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadData() {
      try {
        const [e, s] = await Promise.all([
          api.get<EligibilityRecord[]>("/student/eligibility"),
          api.get<StudentSchedule[]>(
            "/student/examination-schedules"
          ),
        ]);

        if (active) {
          setRecords(e.data);
          setSchedules(s.data);
        }
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadData();

    return () => {
      active = false;
    };
  }, []);

  return (
    <>
      <PageHeader
        title="My Eligibility"
        description="View your examination eligibility status and evaluation details."
      />

      {error && <ErrorMessage message={error} />}

      <Panel title="My Eligibility Records">
        {loading ? (
          <LoadingState />
        ) : (
          <DataTable<EligibilityRecord>
            records={records}
            rowKey={(record) => record.id}
            columns={[
              {
                label: "Examination",
                render: (record) =>
                  schedules.find(
                    (s) => s.id === record.schedule_id
                  )?.examination_name || "—",
              },
              {
                label: "Course",
                render: (record) =>
                  schedules.find(
                    (s) => s.id === record.schedule_id
                  )?.course_name || record.schedule_id,
              },
              {
                label: "Attendance",
                render: (record) =>
                  record.attendance_percentage === null
                    ? "Not provided"
                    : `${record.attendance_percentage}%`,
              },
              {
                label: "Fee Clearance",
                render: (record) =>
                  record.fee_cleared === null
                    ? "Unknown"
                    : record.fee_cleared
                      ? "Cleared"
                      : "Pending",
              },
              {
                label: "Registration",
                render: (record) =>
                  record.registration_completed === null
                    ? "Unknown"
                    : record.registration_completed
                      ? "Completed"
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
                render: (record) => record.reason || "—",
              },
            ]}
          />
        )}
      </Panel>
    </>
  );
}