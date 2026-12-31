import type {
  MarkFormRow,
  MarkStatus,
} from "../types/assessment";

interface Props {
  rows: MarkFormRow[];
  maximumMarks: number;
  passingMarks: number;
  readOnly?: boolean;
  onChange: (rows: MarkFormRow[]) => void;
}

export default function MarksTable({
  rows,
  maximumMarks,
  passingMarks,
  readOnly = false,
  onChange,
}: Props) {
  function updateRow(
    studentId: number,
    changes: Partial<MarkFormRow>
  ) {
    onChange(
      rows.map((row) =>
        row.student_id === studentId
          ? { ...row, ...changes }
          : row
      )
    );
  }

  return (
    <div className="table-wrapper">
      <table className="data-table marks-entry-table">
        <thead>
          <tr>
            <th>Roll No.</th>
            <th>Student Name</th>
            <th>Status</th>
            <th>Marks / {maximumMarks}</th>
            <th>Remarks</th>
            <th>Component Outcome</th>
          </tr>
        </thead>

        <tbody>
          {rows.map((row) => {
            const marks = Number(row.marks_obtained);

            const invalid =
              row.status === "PRESENT" &&
              (
                row.marks_obtained === "" ||
                !Number.isFinite(marks) ||
                marks < 0 ||
                marks > maximumMarks
              );

            let outcome = "Pending";

            if (row.status === "ABSENT") {
              outcome = "Absent";
            } else if (
              row.status === "PRESENT" &&
              !invalid
            ) {
              outcome =
                marks >= passingMarks
                  ? "Pass"
                  : "Fail";
            }

            return (
              <tr key={row.student_id}>
                <td>{row.roll_number}</td>
                <td>{row.full_name}</td>

                <td>
                  <select
                    className="marks-input"
                    value={row.status}
                    disabled={readOnly}
                    onChange={(event) => {
                      const status =
                        event.target.value as MarkStatus;

                      updateRow(row.student_id, {
                        status,
                        marks_obtained:
                          status === "PRESENT"
                            ? row.marks_obtained
                            : "",
                      });
                    }}
                  >
                    <option value="PENDING">Pending</option>
                    <option value="PRESENT">Present</option>
                    <option value="ABSENT">Absent</option>
                  </select>
                </td>

                <td>
                  <input
                    className={
                      invalid
                        ? "marks-input invalid"
                        : "marks-input"
                    }
                    type="number"
                    min={0}
                    max={maximumMarks}
                    step="0.01"
                    value={row.marks_obtained}
                    disabled={
                      readOnly ||
                      row.status !== "PRESENT"
                    }
                    onChange={(event) =>
                      updateRow(row.student_id, {
                        marks_obtained:
                          event.target.value,
                      })
                    }
                  />
                </td>

                <td>
                  <input
                    className="marks-input"
                    value={row.remarks}
                    maxLength={500}
                    placeholder="Optional"
                    disabled={readOnly}
                    onChange={(event) =>
                      updateRow(row.student_id, {
                        remarks: event.target.value,
                      })
                    }
                  />
                </td>

                <td>
                  <span
                    className={`mark-outcome ${outcome.toLowerCase()}`}
                  >
                    {outcome}
                  </span>
                </td>
              </tr>
            );
          })}

          {rows.length === 0 && (
            <tr>
              <td colSpan={6}>
                No enrolled students found.
              </td>
            </tr>
          )}
        </tbody>
      </table>
    </div>
  );
}