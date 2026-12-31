import { useEffect, useState } from "react";

import {
  Users,
  BookOpen,
  CalendarDays,
  ClipboardCheck,
  ClipboardList,
  Ticket,
  ShieldCheck,
  FileText,
  ArrowRight,
  RefreshCw,
  UserRound,
} from "lucide-react";

import type { LucideIcon } from "lucide-react";

import { Link } from "react-router-dom";

import api, { getErrorMessage } from "../api/client";

import { useAuth } from "../auth/AuthContext";

import {
  PageHeader,
  Panel,
  LoadingState,
  ErrorMessage,
  StatusBadge,
} from "../components/UI";

import {
  ROLE_LABELS,
  type RoleCode,
} from "../types/auth";

interface StatDefinition {
  label: string;
  endpoint: string;
  icon: LucideIcon;
  color: string;
  path: string;
  filterStatus?: string;
}

interface Stat extends StatDefinition {
  value: number | null;
}

interface RecordItem {
  id: number;
  status?: string;
}

interface Examination {
  id: number;
  code: string;
  name: string;
  exam_type: string;
  status: string;
  start_date: string;
  end_date: string;
}

const dashboardDefinitions: Record<
  RoleCode,
  StatDefinition[]
> = {
  ADMIN: [
    {
      label: "Students",
      endpoint: "/academic/students",
      icon: Users,
      color: "blue",
      path: "/academic",
    },
    {
      label: "Courses",
      endpoint: "/academic/courses",
      icon: BookOpen,
      color: "purple",
      path: "/academic",
    },
    {
      label: "Examinations",
      endpoint: "/examinations",
      icon: CalendarDays,
      color: "cyan",
      path: "/examinations",
    },
    {
      label: "System Users",
      endpoint: "/users",
      icon: UserRound,
      color: "green",
      path: "/users",
    },
  ],

  EXAM_CELL: [
    {
      label: "Students",
      endpoint: "/academic/students",
      icon: Users,
      color: "blue",
      path: "/academic",
    },
    {
      label: "Examinations",
      endpoint: "/examinations",
      icon: CalendarDays,
      color: "purple",
      path: "/examinations",
    },
    {
      label: "Pending Marks Reviews",
      endpoint: "/marks-submissions?status=SUBMITTED",
      icon: ClipboardCheck,
      color: "amber",
      path: "/marks-review",
    },
    {
      label: "Published Results",
      endpoint: "/results?status=PUBLISHED",
      icon: FileText,
      color: "green",
      path: "/results",
    },
  ],

  FACULTY: [
    {
      label: "Assigned Courses",
      endpoint: "/faculty/assignments",
      icon: BookOpen,
      color: "blue",
      path: "/faculty/courses",
    },
    {
      label: "Assessment Components",
      endpoint: "/assessment-components",
      icon: ClipboardList,
      color: "purple",
      path: "/assessment",
    },
    {
      label: "Draft Submissions",
      endpoint: "/marks-submissions?status=DRAFT",
      icon: FileText,
      color: "cyan",
      path: "/faculty/submissions",
    },
    {
      label: "Returned Submissions",
      endpoint: "/marks-submissions?status=RETURNED",
      icon: ClipboardCheck,
      color: "amber",
      path: "/faculty/submissions",
    },
  ],

  STUDENT: [
    {
      label: "Scheduled Examinations",
      endpoint: "/student/examination-schedules",
      icon: CalendarDays,
      color: "blue",
      path: "/student/timetable",
    },
    {
      label: "Eligible Courses",
      endpoint: "/student/eligibility",
      filterStatus: "ELIGIBLE",
      icon: ShieldCheck,
      color: "green",
      path: "/student/eligibility",
    },
    {
      label: "Issued Hall Tickets",
      endpoint: "/student/hall-tickets",
      filterStatus: "ISSUED",
      icon: Ticket,
      color: "purple",
      path: "/student/hall-tickets",
    },
    {
      label: "Published Results",
      endpoint: "/student/results",
      icon: FileText,
      color: "cyan",
      path: "/student/results",
    },
  ],
};

export default function Dashboard() {
  const { user } = useAuth();

  const role = user?.role.code;

  const [stats, setStats] = useState<Stat[]>([]);

  const [examinations, setExaminations] =
    useState<Examination[]>([]);

  const [loading, setLoading] = useState(true);
  const [errors, setErrors] = useState<string[]>([]);
  const [refreshKey, setRefreshKey] = useState(0);

  const isManager =
    role === "ADMIN" || role === "EXAM_CELL";

  useEffect(() => {
    if (!role) return;

    let active = true;

    const controller = new AbortController();

    async function loadDashboard(currentRole: RoleCode) {
      setLoading(true);
      setErrors([]);

      const definitions =
        dashboardDefinitions[currentRole];

      const responses = await Promise.allSettled(
        definitions.map((definition) =>
          api.get<RecordItem[]>(definition.endpoint, {
            signal: controller.signal,
          })
        )
      );

      if (!active) return;

      const messages: string[] = [];

      const loadedStats = definitions.map(
        (definition, index) => {
          const response = responses[index];

          if (response.status === "fulfilled") {
            const records = response.value.data;

            const filtered = definition.filterStatus
              ? records.filter(
                  (record) =>
                    record.status === definition.filterStatus
                )
              : records;

            return {
              ...definition,
              value: filtered.length,
            };
          }

          messages.push(
            `${definition.label}: ${getErrorMessage(
              response.reason
            )}`
          );

          return {
            ...definition,
            value: null,
          };
        }
      );

      setStats(loadedStats);

      if (
        currentRole === "ADMIN" ||
        currentRole === "EXAM_CELL"
      ) {
        try {
          const response = await api.get<Examination[]>(
            "/examinations",
            { signal: controller.signal }
          );

          if (active) {
            setExaminations(response.data.slice(0, 5));
          }
        } catch (error) {
          messages.push(getErrorMessage(error));
        }
      }

      if (active) {
        setErrors(messages);
        setLoading(false);
      }
    }

    void loadDashboard(role);

    return () => {
      active = false;
      controller.abort();
    };
  }, [role, refreshKey]);

  if (!user) return null;

  return (
    <>
      <PageHeader
        title="Dashboard"
        description={`Welcome, ${user.full_name}. Here is your academic workspace overview.`}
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

      <div className="welcome-banner">
        <div>
          <span className="eyebrow">
            {ROLE_LABELS[user.role.code]} WORKSPACE
          </span>

          <h2>Examinations and Grading ERP</h2>

          <p>
            Manage academic examinations, assessment
            records and results from a unified platform.
          </p>
        </div>

        <ShieldCheck size={70} strokeWidth={1.2} />
      </div>

      {errors.length > 0 && (
        <ErrorMessage message={errors.join(" | ")} />
      )}

      {loading ? (
        <LoadingState message="Loading dashboard..." />
      ) : (
        <div className="stats-grid">
          {stats.map((stat) => (
            <Link
              key={stat.label}
              to={stat.path}
              className="stat-card"
            >
              <div className="stat-card-top">
                <div
                  className={`stat-icon color-${stat.color}`}
                >
                  <stat.icon size={23} />
                </div>

                <ArrowRight size={17} />
              </div>

              <div className="stat-value">
                {stat.value ?? "—"}
              </div>

              <div className="stat-label">
                {stat.label}
              </div>
            </Link>
          ))}
        </div>
      )}

      <div className="dashboard-grid">
        <Panel title="Quick Actions">
          <div className="quick-actions">
            {dashboardDefinitions[user.role.code].map(
              (item) => (
                <Link
                  key={item.label}
                  to={item.path}
                  className="quick-action"
                >
                  <item.icon size={20} />
                  <span>{item.label}</span>
                  <ArrowRight size={16} />
                </Link>
              )
            )}
          </div>
        </Panel>

        <Panel title="Account Information">
          <div className="account-details">
            <div>
              <span>Full name</span>
              <strong>{user.full_name}</strong>
            </div>

            <div>
              <span>Email address</span>
              <strong>{user.email}</strong>
            </div>

            <div>
              <span>Role</span>
              <strong>
                {ROLE_LABELS[user.role.code]}
              </strong>
            </div>

            <div>
              <span>Account status</span>

              <StatusBadge
                status={
                  user.is_active ? "ACTIVE" : "INACTIVE"
                }
              />
            </div>
          </div>
        </Panel>
      </div>

      {isManager && (
        <Panel title="Recent Examinations">
          <div className="table-wrapper">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Examination</th>
                  <th>Type</th>
                  <th>Start Date</th>
                  <th>Status</th>
                </tr>
              </thead>

              <tbody>
                {examinations.map((exam) => (
                  <tr key={exam.id}>
                    <td>{exam.code}</td>
                    <td>{exam.name}</td>
                    <td>
                      {exam.exam_type.replaceAll("_", " ")}
                    </td>
                    <td>{exam.start_date}</td>
                    <td>
                      <StatusBadge status={exam.status} />
                    </td>
                  </tr>
                ))}

                {examinations.length === 0 && (
                  <tr>
                    <td colSpan={5} className="empty-cell">
                      {loading
                        ? "Loading..."
                        : "No examinations available."}
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Panel>
      )}
    </>
  );
}