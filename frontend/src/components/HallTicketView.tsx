import { useRef, useState } from "react";
import { Download, GraduationCap, Printer, X } from "lucide-react";
import { getErrorMessage } from "../api/client";
import { downloadFile } from "../api/download";
import { openHallTicketPrintView } from "./hallTicketPrint";

import type {
  HallTicketDetail,
} from "../types/eligibility";

interface Props {
  ticket: HallTicketDetail;
  onClose: () => void;
}

export default function HallTicketView({
  ticket,
  onClose,
}: Props) {
  const printableRef = useRef<HTMLElement>(null);
  const [error, setError] = useState("");
  const [downloading, setDownloading] = useState(false);

  function printTicket() {
    setError("");
    if (ticket.status !== "ISSUED") return;
    try {
      if (!printableRef.current) throw new Error("Hall ticket is not ready.");
      openHallTicketPrintView(printableRef.current);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  }

  async function downloadTicket() {
    setError("");
    if (ticket.status !== "ISSUED") return;
    setDownloading(true);
    try {
      const filename = ticket.ticket_number.replace(/[^A-Za-z0-9_-]/g, "_");
      await downloadFile(`/hall-tickets/${ticket.id}/pdf`, `hall-ticket-${filename}.pdf`);
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setDownloading(false);
    }
  }

  return (
    <div className="hall-ticket-container">
      <div className="hall-ticket-actions">
        <button
          className="btn btn-secondary"
          onClick={onClose}
        >
          <X size={16} />
          Close
        </button>

        <button
          className="btn btn-primary"
          disabled={ticket.status !== "ISSUED"}
          onClick={printTicket}
        >
          <Printer size={16} />
          Print / Save PDF
        </button>

        <button
          className="btn btn-primary"
          disabled={ticket.status !== "ISSUED" || downloading}
          onClick={() => void downloadTicket()}
        >
          <Download size={16} />
          {downloading ? "Downloading..." : "Download PDF"}
        </button>
      </div>

      {error && <p className="result-error" role="alert">{error}</p>}

      <article
        ref={printableRef}
        id="printable-hall-ticket"
        className="hall-ticket-document"
      >
        <header className="ticket-header">
          <GraduationCap size={42} />

          <h2>Academic ERP System</h2>
          <p>Examination Department</p>
          <h3>EXAMINATION HALL TICKET</h3>
          <p>{ticket.examination_name}</p>
        </header>

        {ticket.status !== "ISSUED" && (
          <div className="revoked-ticket">
            REVOKED — NOT VALID FOR EXAMINATION
          </div>
        )}

        <div className="ticket-details">
          <div>
            <span>Student Name</span>
            <strong>{ticket.student_name}</strong>
          </div>

          <div>
            <span>Roll Number</span>
            <strong>{ticket.roll_number}</strong>
          </div>

          <div>
            <span>Registration Number</span>
            <strong>{ticket.registration_number}</strong>
          </div>

          <div>
            <span>Hall Ticket Number</span>
            <strong>{ticket.ticket_number}</strong>
          </div>

          <div>
            <span>Issued On</span>
            <strong>
              {new Date(ticket.issued_at).toLocaleDateString(
                "en-IN"
              )}
            </strong>
          </div>

          <div>
            <span>Status</span>
            <strong>{ticket.status}</strong>
          </div>
        </div>

        <h4>Eligible Course Examinations</h4>

        <div className="table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                <th>Course Code</th>
                <th>Course Name</th>
                <th>Date</th>
                <th>Time</th>
                <th>Room</th>
              </tr>
            </thead>

            <tbody>
              {ticket.items.map((item) => (
                <tr key={item.schedule_id}>
                  <td>{item.course_code}</td>
                  <td>{item.course_name}</td>
                  <td>{item.exam_date}</td>
                  <td>
                    {item.start_time.slice(0, 5)} –{" "}
                    {item.end_time.slice(0, 5)}
                  </td>
                  <td>
                    {item.room_code}
                    <small className="ticket-building">
                      {item.building}
                    </small>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <section className="ticket-instructions">
          <h4>General Instructions</h4>

          <ol>
            <li>
              Carry the hall ticket and a valid student
              identity card.
            </li>
            <li>
              Verify the examination date, time and room
              before attending.
            </li>
            <li>
              Follow the instructions issued by the
              examination authority.
            </li>
            <li>
              This ticket lists only eligible course
              examinations.
            </li>
          </ol>
        </section>

        <footer className="ticket-footer">
          <div>
            <strong>Examination Department</strong>
            <p>Computer-generated hall ticket</p>
          </div>

          <div>
            <strong>Student Signature</strong>
            <p>_____________________</p>
          </div>
        </footer>

        <p className="ticket-disclaimer">
          Academic ERP demonstration document — not an
          official institutional hall ticket.
        </p>
      </article>
    </div>
  );
}