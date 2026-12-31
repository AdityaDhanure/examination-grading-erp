import type { ReactNode } from "react";

import {
  AlertCircle,
  CheckCircle2,
  LoaderCircle,
  Inbox,
} from "lucide-react";

export function PageHeader({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="page-header">
      <div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>

      {action && <div>{action}</div>}
    </div>
  );
}

export function Panel({
  title,
  children,
}: {
  title?: string;
  children: ReactNode;
}) {
  return (
    <section className="panel">
      {title && (
        <div className="panel-header">
          <h2>{title}</h2>
        </div>
      )}

      <div className="panel-body">
        {children}
      </div>
    </section>
  );
}

export function LoadingState({
  message = "Loading...",
}: {
  message?: string;
}) {
  return (
    <div className="loading-state">
      <LoaderCircle
        size={25}
        className="spinner"
      />

      <span>{message}</span>
    </div>
  );
}

export function ErrorMessage({
  message,
}: {
  message: string;
}) {
  return (
    <div className="alert alert-error" role="alert">
      <AlertCircle size={19} />
      <span>{message}</span>
    </div>
  );
}

export function SuccessMessage({
  message,
}: {
  message: string;
}) {
  return (
    <div className="alert alert-success" role="status">
      <CheckCircle2 size={19} />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({
  message = "No records found.",
}: {
  message?: string;
}) {
  return (
    <div className="empty-state">
      <Inbox size={34} />
      <p>{message}</p>
    </div>
  );
}

export function StatusBadge({
  status,
}: {
  status: string;
}) {
  const positive = [
    "ACTIVE",
    "APPROVED",
    "PUBLISHED",
    "ELIGIBLE",
    "ISSUED",
    "PASS",
    "COMPLETED",
  ];

  const negative = [
    "INACTIVE",
    "REVOKED",
    "INELIGIBLE",
    "FAIL",
    "ABSENT",
    "CANCELLED",
  ];

  const pending = [
    "PENDING",
    "DRAFT",
    "RETURNED",
    "UNDER_REVIEW",
  ];

  let variant = "neutral";

  if (positive.includes(status)) {
    variant = "positive";
  } else if (negative.includes(status)) {
    variant = "negative";
  } else if (pending.includes(status)) {
    variant = "pending";
  }

  return (
    <span className={`status-badge status-${variant}`}>
      {status.replaceAll("_", " ")}
    </span>
  );
}