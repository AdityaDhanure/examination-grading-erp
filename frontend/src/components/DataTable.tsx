import { useState } from "react";
import type { ReactNode } from "react";

import { Search } from "lucide-react";
import { EmptyState } from "./UI";

export interface Column<T> {
  label: string;
  render: (record: T) => ReactNode;
}

interface DataTableProps<T> {
  records: T[];
  columns: Column<T>[];
  rowKey: (record: T) => string | number;
  searchable?: boolean;
}

export default function DataTable<T>({
  records,
  columns,
  rowKey,
  searchable = true,
}: DataTableProps<T>) {
  const [search, setSearch] = useState("");

  const filtered = records.filter((record) =>
    JSON.stringify(record)
      .toLowerCase()
      .includes(search.trim().toLowerCase())
  );

  return (
    <>
      {searchable && (
        <div className="table-toolbar">
          <div className="search-box">
            <Search size={18} />

            <input
              aria-label="Search records"
              placeholder="Search records..."
              value={search}
              onChange={(event) =>
                setSearch(event.target.value)
              }
            />
          </div>

          <span className="record-count">
            {filtered.length} of {records.length} records
          </span>
        </div>
      )}

      {filtered.length === 0 ? (
        <EmptyState message="No matching records found." />
      ) : (
        <div className="table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                {columns.map((column) => (
                  <th key={column.label}>
                    {column.label}
                  </th>
                ))}
              </tr>
            </thead>

            <tbody>
              {filtered.map((record) => (
                <tr key={rowKey(record)}>
                  {columns.map((column) => (
                    <td key={column.label}>
                      {column.render(record)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}