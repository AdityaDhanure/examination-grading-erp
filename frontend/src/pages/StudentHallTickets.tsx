import { useEffect, useState } from "react";

import api, { getErrorMessage } from "../api/client";
import DataTable from "../components/DataTable";
import HallTicketView from "../components/HallTicketView";

import {
  PageHeader,
  Panel,
  LoadingState,
  ErrorMessage,
  StatusBadge,
} from "../components/UI";

import type {
  HallTicketDetail,
} from "../types/eligibility";

export default function StudentHallTickets() {
  const [tickets, setTickets] =
    useState<HallTicketDetail[]>([]);

  const [selectedTicket, setSelectedTicket] =
    useState<HallTicketDetail | null>(null);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    async function loadTickets() {
      try {
        const response = await api.get<HallTicketDetail[]>(
          "/student/hall-tickets"
        );

        if (active) setTickets(response.data);
      } catch (err) {
        if (active) setError(getErrorMessage(err));
      } finally {
        if (active) setLoading(false);
      }
    }

    void loadTickets();

    return () => {
      active = false;
    };
  }, []);

  return (
    <>
      <PageHeader
        title="My Hall Tickets"
        description="View and print your issued examination hall tickets."
      />

      {error && <ErrorMessage message={error} />}

      <Panel title="My Examination Hall Tickets">
        {loading ? (
          <LoadingState />
        ) : (
          <DataTable<HallTicketDetail>
            records={tickets}
            rowKey={(record) => record.id}
            columns={[
              {
                label: "Ticket Number",
                render: (record) => record.ticket_number,
              },
              {
                label: "Examination",
                render: (record) => record.examination_name,
              },
              {
                label: "Eligible Courses",
                render: (record) => record.items.length,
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
                label: "Action",
                render: (record) => (
                  <button
                    className="btn btn-secondary btn-small"
                    onClick={() => setSelectedTicket(record)}
                  >
                    View Hall Ticket
                  </button>
                ),
              },
            ]}
          />
        )}
      </Panel>

      {selectedTicket && (
        <HallTicketView
          ticket={selectedTicket}
          onClose={() => setSelectedTicket(null)}
        />
      )}
    </>
  );
}