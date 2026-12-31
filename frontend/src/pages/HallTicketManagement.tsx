import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import api, { getErrorMessage } from "../api/client";

import DataTable from "../components/DataTable";
import HallTicketView from "../components/HallTicketView";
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
  Examination,
  Student,
  HallTicket,
  HallTicketDetail,
} from "../types/eligibility";

export default function HallTicketManagement() {
  const [exams, setExams] = useState<Examination[]>([]);
  const [students, setStudents] = useState<Student[]>([]);
  const [tickets, setTickets] = useState<HallTicket[]>([]);

  const [examId, setExamId] = useState("");
  const [studentId, setStudentId] = useState("");

  const [selectedTicket, setSelectedTicket] =
    useState<HallTicketDetail | null>(null);

  const [loading, setLoading] = useState(true);
  const [ticketsLoading, setTicketsLoading] =
    useState(false);

  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [refreshKey, setRefreshKey] = useState(0);

  useEffect(() => {
    let active = true;

    async function loadData() {
      try {
        const [e, s] = await Promise.all([
          api.get<Examination[]>("/examinations"),
          api.get<Student[]>("/academic/students"),
        ]);

        if (active) {
          setExams(
            e.data.filter(
              (exam) => exam.status === "PUBLISHED"
            )
          );

          setStudents(
            s.data.filter((student) => student.is_active)
          );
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

  useEffect(() => {
    if (!examId) return;

    let active = true;

    async function loadTickets() {
      setTicketsLoading(true);

      try {
        const response = await api.get<HallTicket[]>(
          `/examinations/${examId}/hall-tickets`
        );

        if (active) setTickets(response.data);
      } catch (err) {
        if (active) {
          setError(getErrorMessage(err));
          setTickets([]);
        }
      } finally {
        if (active) setTicketsLoading(false);
      }
    }

    void loadTickets();

    return () => {
      active = false;
    };
  }, [examId, refreshKey]);

  async function generateTicket(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      const response = await api.post<HallTicketDetail>(
        "/hall-tickets/generate",
        {
          examination_id: Number(examId),
          student_id: Number(studentId),
        }
      );

      setSelectedTicket(response.data);
      setSuccess("Hall ticket generated successfully.");
      setRefreshKey((value) => value + 1);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function viewTicket(id: number) {
    setBusy(true);
    setError("");

    try {
      const response = await api.get<HallTicketDetail>(
        `/hall-tickets/${id}`
      );

      setSelectedTicket(response.data);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function revokeTicket(ticket: HallTicket) {
    if (
      !window.confirm(
        `Revoke hall ticket ${ticket.ticket_number}?`
      )
    ) {
      return;
    }

    setBusy(true);
    setError("");
    setSuccess("");

    try {
      await api.post(`/hall-tickets/${ticket.id}/revoke`);

      setSelectedTicket(null);
      setSuccess("Hall ticket revoked successfully.");
      setRefreshKey((value) => value + 1);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader
        title="Hall Ticket Management"
        description="Issue, view, print and revoke student examination hall tickets."
      />

      {error && <ErrorMessage message={error} />}
      {success && <SuccessMessage message={success} />}

      {loading ? (
        <LoadingState />
      ) : (
        <>
          <Panel title="Generate Hall Ticket">
            <form onSubmit={generateTicket}>
              <div className="form-grid">
                <SelectField
                  label="Published examination"
                  required
                  disabled={busy}
                  value={examId}
                  options={exams.map((exam) => ({
                    value: exam.id,
                    label: `${exam.code} — ${exam.name}`,
                  }))}
                  onChange={(event) => {
                    setExamId(event.target.value);
                    setStudentId("");
                    setTickets([]);
                    setSelectedTicket(null);
                    setError("");
                    setSuccess("");
                  }}
                />

                <SelectField
                  label="Student"
                  required
                  disabled={!examId || busy}
                  value={studentId}
                  options={students.map((student) => ({
                    value: student.id,
                    label: `${student.roll_number} — ${student.full_name}`,
                  }))}
                  onChange={(event) =>
                    setStudentId(event.target.value)
                  }
                />
              </div>

              <p className="form-note">
                Complete eligibility evaluation for all
                scheduled courses before generating a ticket.
                Only eligible courses will be included.
                A revoked ticket can be reissued.
              </p>

              <div className="form-actions">
                <button
                  className="btn btn-primary"
                  type="submit"
                  disabled={busy || !examId || !studentId}
                >
                  {busy ? "Processing..." : "Generate Hall Ticket"}
                </button>
              </div>
            </form>
          </Panel>

          {examId && (
            <Panel title="Hall Ticket Records">
              {ticketsLoading ? (
                <LoadingState />
              ) : (
                <DataTable<HallTicket>
                  records={tickets}
                  rowKey={(record) => record.id}
                  columns={[
                    {
                      label: "Ticket Number",
                      render: (record) => record.ticket_number,
                    },
                    {
                      label: "Student",
                      render: (record) =>
                        students.find(
                          (s) => s.id === record.student_id
                        )?.full_name || record.student_id,
                    },
                    {
                      label: "Issued On",
                      render: (record) =>
                        new Date(
                          record.issued_at
                        ).toLocaleDateString("en-IN"),
                    },
                    {
                      label: "Status",
                      render: (record) => (
                        <StatusBadge status={record.status} />
                      ),
                    },
                    {
                      label: "Actions",
                      render: (record) => (
                        <div className="button-group">
                          <button
                            className="btn btn-secondary btn-small"
                            disabled={busy}
                            onClick={() =>
                              void viewTicket(record.id)
                            }
                          >
                            View
                          </button>

                          {record.status === "ISSUED" && (
                            <button
                              className="btn btn-danger btn-small"
                              disabled={busy}
                              onClick={() =>
                                void revokeTicket(record)
                              }
                            >
                              Revoke
                            </button>
                          )}
                        </div>
                      ),
                    },
                  ]}
                />
              )}
            </Panel>
          )}

          {selectedTicket && (
            <HallTicketView
              ticket={selectedTicket}
              onClose={() => setSelectedTicket(null)}
            />
          )}
        </>
      )}
    </>
  );
}