import type { ReactNode } from "react";

import {
  BrowserRouter,
  Routes,
  Route,
  Navigate,
  Outlet,
  Link,
} from "react-router-dom";

import {
  Construction,
  ShieldAlert,
  UserRound,
} from "lucide-react";

import {
  AuthProvider,
  useAuth,
} from "./auth/AuthContext";

import ERPLayout from "./components/ERPLayout";

import {
  LoadingState,
  PageHeader,
  Panel,
  StatusBadge,
} from "./components/UI";

import Login from "./pages/Login";
import Dashboard from "./pages/Dashboard";
import AcademicData from "./pages/AcademicData";
import UserManagement from "./pages/UserManagement";
import ExaminationPlanning from "./pages/ExaminationPlanning";
import EligibilityManagement from "./pages/EligibilityManagement";
import HallTicketManagement from "./pages/HallTicketManagement";
import StudentEligibility from "./pages/StudentEligibility";
import StudentHallTickets from "./pages/StudentHallTickets";
import AssessmentManagement from "./pages/AssessmentManagement";
import MarksReview from "./pages/MarksReview";
import GradingSchemes from "./pages/GradingSchemes";
import ResultManagement from "./pages/ResultManagement";
import StudentResults from "./pages/StudentResults";
import { FacultyCourses, FacultySubmissions, StudentTimetable } from "./pages/RoleWorkspaces";
import Reports from "./pages/Reports";
import AuditLogs from "./pages/AuditLogs";

import {
  ROLE_LABELS,
  type RoleCode,
} from "./types/auth";

const managers: RoleCode[] = [
  "ADMIN",
  "EXAM_CELL",
];

function ProtectedRoute() {
  const { loading, isAuthenticated } = useAuth();

  if (loading) {
    return (
      <div className="full-page-loading">
        <LoadingState message="Restoring session..." />
      </div>
    );
  }

  return isAuthenticated
    ? <Outlet />
    : <Navigate to="/login" replace />;
}

function RoleRoute({
  roles,
  children,
}: {
  roles: RoleCode[];
  children: ReactNode;
}) {
  const { user } = useAuth();

  if (!user || !roles.includes(user.role.code)) {
    return (
      <div className="placeholder-page">
        <ShieldAlert size={48} />

        <h2>Access denied</h2>

        <p>
          Your account does not have permission
          to access this module.
        </p>

        <Link
          to="/dashboard"
          className="btn btn-primary"
        >
          Return to dashboard
        </Link>
      </div>
    );
  }

  return children;
}

function ModulePlaceholder({
  title,
}: {
  title: string;
}) {
  return (
    <>
      <PageHeader
        title={title}
        description="Examinations and Grading ERP"
      />

      <Panel>
        <div className="placeholder-page">
          <Construction size={48} />

          <h2>{title}</h2>

          <p>
            The backend service is available.
            Frontend integration is in progress.
          </p>

          <Link
            to="/dashboard"
            className="btn btn-secondary"
          >
            Return to dashboard
          </Link>
        </div>
      </Panel>
    </>
  );
}

function Profile() {
  const { user } = useAuth();

  if (!user) return null;

  return (
    <>
      <PageHeader
        title="My Profile"
        description="View your account information."
      />

      <Panel title="Personal Information">
        <div className="profile-page-icon">
          <UserRound size={38} />
        </div>

        <div className="account-details">
          <div>
            <span>User ID</span>
            <strong>{user.id}</strong>
          </div>

          <div>
            <span>Full name</span>
            <strong>{user.full_name}</strong>
          </div>

          <div>
            <span>Email</span>
            <strong>{user.email}</strong>
          </div>

          <div>
            <span>Assigned role</span>
            <strong>
              {ROLE_LABELS[user.role.code]}
            </strong>
          </div>

          <div>
            <span>Status</span>
            <StatusBadge
              status={
                user.is_active ? "ACTIVE" : "INACTIVE"
              }
            />
          </div>

          <div>
            <span>Last login</span>
            <strong>
              {user.last_login_at
                ? new Date(
                    user.last_login_at
                  ).toLocaleString()
                : "Not available"}
            </strong>
          </div>
        </div>
      </Panel>
    </>
  );
}

const modules: {
  path: string;
  title: string;
  roles: RoleCode[];
}[] = [
  {
    path: "/academic",
    title: "Academic Data",
    roles: managers,
  },
  {
    path: "/examinations",
    title: "Examination Planning",
    roles: managers,
  },
  {
    path: "/eligibility",
    title: "Eligibility Management",
    roles: managers,
  },
  {
    path: "/hall-tickets",
    title: "Hall Ticket Management",
    roles: managers,
  },
  {
    path: "/assessment",
    title: "Assessment and Marks",
    roles: ["ADMIN", "EXAM_CELL", "FACULTY"],
  },
  {
    path: "/marks-review",
    title: "Marks Review",
    roles: managers,
  },
  {
    path: "/grading-schemes",
    title: "Grading Schemes",
    roles: managers,
  },
  {
    path: "/results",
    title: "Result Processing",
    roles: managers,
  },
  {
    path: "/reports",
    title: "Reports and Analytics",
    roles: managers,
  },
  {
    path: "/audit-logs",
    title: "Audit Logs",
    roles: ["ADMIN"],
  },
  {
    path: "/users",
    title: "User Management",
    roles: ["ADMIN"],
  },
  {
    path: "/faculty/courses",
    title: "Assigned Courses",
    roles: ["FACULTY"],
  },
  {
    path: "/faculty/submissions",
    title: "My Submissions",
    roles: ["FACULTY"],
  },
  {
    path: "/student/timetable",
    title: "My Examination Timetable",
    roles: ["STUDENT"],
  },
  {
    path: "/student/eligibility",
    title: "My Eligibility",
    roles: ["STUDENT"],
  },
  {
    path: "/student/hall-tickets",
    title: "My Hall Tickets",
    roles: ["STUDENT"],
  },
  {
    path: "/student/results",
    title: "My Results",
    roles: ["STUDENT"],
  },
];

function AppRoutes() {
  const { loading } = useAuth();

  if (loading) {
    return (
      <div className="full-page-loading">
        <LoadingState message="Initializing ERP..." />
      </div>
    );
  }

  return (
    <Routes>
      <Route path="/login" element={<Login />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<ERPLayout />}>
          <Route
            path="/dashboard"
            element={<Dashboard />}
          />

          <Route
            path="/profile"
            element={<Profile />}
          />

          {modules.map((module) => (
            <Route
              key={module.path}
              path={module.path}
              element={
                <RoleRoute roles={module.roles}>
                  {module.path === "/academic" ? (
                    <AcademicData />
                  ) : module.path === "/users" ? (
                    <UserManagement />
                  ) : module.path === "/examinations" ? (
                    <ExaminationPlanning />
                  ) : module.path === "/eligibility" ? (
                    <EligibilityManagement />
                  ) : module.path === "/hall-tickets" ? (
                    <HallTicketManagement />
                  ) : module.path === "/student/eligibility" ? (
                    <StudentEligibility />
                  ) : module.path === "/student/hall-tickets" ? (
                    <StudentHallTickets />
                  ) : module.path === "/assessment" ? (
                    <AssessmentManagement />
                  ) : module.path === "/marks-review" ? (
                    <MarksReview />
                  ) : module.path === "/grading-schemes" ? (
                    <GradingSchemes />
                  ) : module.path === "/results" ? (
                    <ResultManagement />
                  ) : module.path === "/reports" ? (
                    <Reports />
                  ) : module.path === "/audit-logs" ? (
                    <AuditLogs />
                  ) : module.path === "/faculty/courses" ? (
                    <FacultyCourses />
                  ) : module.path === "/faculty/submissions" ? (
                    <FacultySubmissions />
                  ) : module.path === "/student/timetable" ? (
                    <StudentTimetable />
                  ) : module.path === "/student/results" ? (
                    <StudentResults />
                  ) : (
                    <ModulePlaceholder title={module.title} />
                  )}
                </RoleRoute>
              }
            />
          ))}
        </Route>
      </Route>

      <Route
        path="/"
        element={
          <Navigate to="/dashboard" replace />
        }
      />

      <Route
        path="*"
        element={
          <Navigate to="/dashboard" replace />
        }
      />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}