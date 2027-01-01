import { useState } from "react";

import {
  GraduationCap,
  LayoutDashboard,
  Database,
  CalendarDays,
  ShieldCheck,
  Ticket,
  ClipboardList,
  ClipboardCheck,
  ChartNoAxesCombined,
  FileText,
  Users,
  LogOut,
  Menu,
  X,
  ChevronDown,
  BookOpen,
  UserRound,
  Settings,
} from "lucide-react";

import type { LucideIcon } from "lucide-react";

import {
  NavLink,
  Outlet,
  useLocation,
  useNavigate,
} from "react-router-dom";

import { useAuth } from "../auth/AuthContext";

import {
  ROLE_LABELS,
  type RoleCode,
} from "../types/auth";

interface MenuItem {
  label: string;
  path: string;
  icon: LucideIcon;
  roles: RoleCode[];
}

const managers: RoleCode[] = [
  "ADMIN",
  "EXAM_CELL",
];

const menuItems: MenuItem[] = [
  {
    label: "Dashboard",
    path: "/dashboard",
    icon: LayoutDashboard,
    roles: ["ADMIN", "EXAM_CELL", "FACULTY", "STUDENT"],
  },
  {
    label: "Academic Data",
    path: "/academic",
    icon: Database,
    roles: managers,
  },
  {
    label: "Examinations",
    path: "/examinations",
    icon: CalendarDays,
    roles: managers,
  },
  {
    label: "Eligibility",
    path: "/eligibility",
    icon: ShieldCheck,
    roles: managers,
  },
  {
    label: "Hall Tickets",
    path: "/hall-tickets",
    icon: Ticket,
    roles: managers,
  },
  {
    label: "Assessment",
    path: "/assessment",
    icon: ClipboardList,
    roles: ["ADMIN", "EXAM_CELL", "FACULTY"],
  },
  {
    label: "Marks Review",
    path: "/marks-review",
    icon: ClipboardCheck,
    roles: managers,
  },
  {
    label: "Grading Schemes",
    path: "/grading-schemes",
    icon: ChartNoAxesCombined,
    roles: managers,
  },
  {
    label: "Results",
    path: "/results",
    icon: FileText,
    roles: managers,
  },
  {
    label: "Reports and Analytics",
    path: "/reports",
    icon: ChartNoAxesCombined,
    roles: managers,
  },
  {
    label: "Audit Logs",
    path: "/audit-logs",
    icon: ClipboardList,
    roles: ["ADMIN"],
  },
  {
    label: "User Management",
    path: "/users",
    icon: Users,
    roles: ["ADMIN"],
  },
  {
    label: "Assigned Courses",
    path: "/faculty/courses",
    icon: BookOpen,
    roles: ["FACULTY"],
  },
  {
    label: "My Submissions",
    path: "/faculty/submissions",
    icon: ClipboardCheck,
    roles: ["FACULTY"],
  },
  {
    label: "My Timetable",
    path: "/student/timetable",
    icon: CalendarDays,
    roles: ["STUDENT"],
  },
  {
    label: "My Eligibility",
    path: "/student/eligibility",
    icon: ShieldCheck,
    roles: ["STUDENT"],
  },
  {
    label: "My Hall Tickets",
    path: "/student/hall-tickets",
    icon: Ticket,
    roles: ["STUDENT"],
  },
  {
    label: "My Results",
    path: "/student/results",
    icon: FileText,
    roles: ["STUDENT"],
  },
  {
    label: "My Profile",
    path: "/profile",
    icon: Settings,
    roles: ["ADMIN", "EXAM_CELL", "FACULTY", "STUDENT"],
  },
];

export default function ERPLayout() {
  const { user, logout } = useAuth();

  const navigate = useNavigate();
  const location = useLocation();

  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);

  if (!user) return null;

  const visibleItems = menuItems.filter((item) =>
    item.roles.includes(user.role.code)
  );

  const currentPage =
    visibleItems.find(
      (item) => item.path === location.pathname
    )?.label || "Workspace";

  const initials = user.full_name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word[0]?.toUpperCase())
    .join("");

  function handleLogout() {
    logout();

    navigate("/login", {
      replace: true,
    });
  }

  return (
    <div
      className={`erp-layout ${
        collapsed ? "sidebar-collapsed" : ""
      }`}
    >
      {sidebarOpen && (
        <button
          className="sidebar-overlay"
          aria-label="Close navigation"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`sidebar ${
          sidebarOpen ? "sidebar-open" : ""
        }`}
      >
        <div className="sidebar-brand">
          <div className="sidebar-logo">
            <GraduationCap size={26} />
          </div>

          <div className="sidebar-brand-text">
            <strong>Exam ERP</strong>
            <span>Academic Management</span>
          </div>

          <button
            className="mobile-close icon-button"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={20} />
          </button>
        </div>

        <div className="sidebar-role">
          <span>WORKSPACE</span>

          <strong>
            {ROLE_LABELS[user.role.code]}
          </strong>
        </div>

        <nav className="sidebar-nav">
          <div className="sidebar-label">
            MAIN MENU
          </div>

          {visibleItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              title={item.label}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `nav-item ${isActive ? "active" : ""}`
              }
            >
              <item.icon size={20} />
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-footer">
          <button
            className="nav-item logout-button"
            onClick={handleLogout}
            title="Sign out"
          >
            <LogOut size={20} />
            <span>Sign out</span>
          </button>

          <div className="sidebar-version">
            Academic ERP · v0.2.0
          </div>
        </div>
      </aside>

      <div className="erp-main">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="icon-button desktop-menu"
              aria-label="Toggle sidebar"
              onClick={() => setCollapsed(!collapsed)}
            >
              <Menu size={23} />
            </button>

            <button
              className="icon-button mobile-menu"
              aria-label="Open sidebar"
              onClick={() => setSidebarOpen(true)}
            >
              <Menu size={23} />
            </button>

            <div className="breadcrumb">
              <span>ERP</span>
              <span>/</span>
              <strong>{currentPage}</strong>
            </div>
          </div>

          <div className="topbar-right">
            <div className="profile-container">
              <button
                className="profile-button"
                onClick={() =>
                  setProfileOpen(!profileOpen)
                }
                aria-expanded={profileOpen}
              >
                <div className="avatar">
                  {initials}
                </div>

                <div className="profile-text">
                  <strong>{user.full_name}</strong>

                  <span>
                    {ROLE_LABELS[user.role.code]}
                  </span>
                </div>

                <ChevronDown size={16} />
              </button>

              {profileOpen && (
                <div className="profile-dropdown">
                  <div className="dropdown-email">
                    {user.email}
                  </div>

                  <button
                    onClick={() => {
                      navigate("/profile");
                      setProfileOpen(false);
                    }}
                  >
                    <UserRound size={17} />
                    My Profile
                  </button>

                  <button onClick={handleLogout}>
                    <LogOut size={17} />
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>

        <footer className="erp-footer">
          <span>Examinations and Grading ERP</span>
          <span>Software Engineering Academic Project</span>
        </footer>
      </div>
    </div>
  );
}