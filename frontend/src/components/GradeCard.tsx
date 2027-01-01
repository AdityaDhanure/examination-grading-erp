import { useState } from "react";
import { Download, GraduationCap, Printer } from "lucide-react";
import { getErrorMessage } from "../api/client";
import { downloadFile } from "../api/download";
import type { StudentResultDetail } from "../types/results";

interface GradeCardProps {
  result: StudentResultDetail;
  printable?: boolean;
}

export default function GradeCard({
  result,
  printable = false,
}: GradeCardProps) {
  const [downloading, setDownloading] = useState(false);
  const [downloadError, setDownloadError] = useState("");

  async function downloadGradeCard() {
    if (result.status !== "PUBLISHED") return;
    setDownloading(true);
    setDownloadError("");
    try {
      await downloadFile("/results/" + result.id + "/pdf", "grade-card-" + result.id + ".pdf");
    } catch (err) {
      setDownloadError(getErrorMessage(err));
    } finally {
      setDownloading(false);
    }
  }

  function printGradeCard() {
    document.body.classList.add("printing-grade-card");

    try {
      window.print();
    } finally {
      document.body.classList.remove("printing-grade-card");
    }
  }

  return (
    <section className="result-panel grade-card">
      <div className="grade-card-heading">
        <GraduationCap size={38} />

        <h2>Academic ERP System</h2>
        <h3>Examination Grade Card</h3>

        <p>{result.examination_name}</p>
      </div>

      {result.status !== "PUBLISHED" && (
        <div className="result-error">
          Provisional result — not published.
        </div>
      )}

      <div className="grade-card-information">
        <div>
          <span>Student Name</span>
          <strong>{result.student_name}</strong>
        </div>

        <div>
          <span>Registration Number</span>
          <strong>{result.registration_number}</strong>
        </div>

        <div>
          <span>Examination</span>
          <strong>{result.examination_name}</strong>
        </div>

        <div>
          <span>Result Status</span>
          <strong>{result.status.replaceAll("_", " ")}</strong>
        </div>
      </div>

      <div className="result-table-wrap">
        <table className="result-table">
          <thead>
            <tr>
              <th>Course Code</th>
              <th>Course Name</th>
              <th>Credits</th>
              <th>Percentage</th>
              <th>Grade</th>
              <th>Grade Point</th>
              <th>Outcome</th>
            </tr>
          </thead>

          <tbody>
            {result.courses.map((course) => (
              <tr key={course.id}>
                <td>{course.course_code}</td>
                <td>{course.course_name}</td>
                <td>{Number(course.credits).toFixed(2)}</td>
                <td>{Number(course.percentage).toFixed(2)}%</td>
                <td><strong>{course.letter_grade}</strong></td>
                <td>{Number(course.grade_point).toFixed(2)}</td>
                <td>
                  <span className={`result-status ${course.outcome.toLowerCase()}`}>
                    {course.outcome}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grade-card-summary">
        <div>
          <span>Total Credits</span>
          <strong>{Number(result.total_credits).toFixed(2)}</strong>
        </div>

        <div>
          <span>Earned Credits</span>
          <strong>{Number(result.earned_credits).toFixed(2)}</strong>
        </div>

        <div>
          <span>SGPA</span>
          <strong>
            {result.sgpa === null ? "—" : Number(result.sgpa).toFixed(2)}
          </strong>
        </div>

        <div>
          <span>Overall Outcome</span>
          <strong className={`result-status ${result.outcome.toLowerCase()}`}>
            {result.outcome}
          </strong>
        </div>
      </div>

      {result.remarks && (
        <p className="result-muted">Remarks: {result.remarks}</p>
      )}

      {result.published_at && (
        <p className="result-muted">
          Published on: {new Date(result.published_at).toLocaleDateString()}
        </p>
      )}

      <p className="grade-card-footer">
        Computer-generated academic result for the listed examination courses.
      </p>

      {printable && result.status === "PUBLISHED" && (
        <div className="result-actions no-print">
          <button className="result-button" onClick={printGradeCard}>
            <Printer size={16} /> Print Grade Card
          </button>
          <button className="result-button" disabled={downloading} onClick={() => void downloadGradeCard()}>
            <Download size={16} /> {downloading ? "Downloading..." : "Download PDF"}
          </button>
          {downloadError && <p className="result-error" role="alert">{downloadError}</p>}
        </div>
      )}
    </section>
  );
}