import { useState } from "react";
import type { FormEvent } from "react";

import {
  GraduationCap,
  Mail,
  LockKeyhole,
  Eye,
  EyeOff,
  ArrowRight,
  ShieldCheck,
  CalendarDays,
  ClipboardCheck,
  ChartNoAxesCombined,
  LoaderCircle,
} from "lucide-react";

import { Navigate, useNavigate } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";
import { getErrorMessage } from "../api/client";
import { ErrorMessage } from "../components/UI";

const features = [
  {
    icon: CalendarDays,
    title: "Examination Planning",
    description: "Scheduling and conflict management",
  },
  {
    icon: ShieldCheck,
    title: "Eligibility and Hall Tickets",
    description: "Eligibility verification and admission",
  },
  {
    icon: ClipboardCheck,
    title: "Assessment Management",
    description: "Marks entry, review and approval",
  },
  {
    icon: ChartNoAxesCombined,
    title: "Grading and Results",
    description: "Grade calculation and result publication",
  },
];

export default function Login() {
  const { login, isAuthenticated } = useAuth();

  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] =
    useState(false);

  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (isAuthenticated) {
    return <Navigate to="/dashboard" replace />;
  }

  async function handleSubmit(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setError("");
    setSubmitting(true);

    try {
      await login({
        email: email.trim(),
        password,
      });

      navigate("/dashboard", {
        replace: true,
      });
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="login-layout">
      <section className="login-brand">
        <div className="login-brand-heading">
          <div className="brand-icon">
            <GraduationCap size={34} />
          </div>

          <span>Academic ERP System</span>
        </div>

        <div className="login-intro">
          <div className="eyebrow">
            EXAMINATION MANAGEMENT
          </div>

          <h1>
            Examinations
            <br />
            and Grading ERP
          </h1>

          <p>
            An integrated platform for managing the
            complete academic examination lifecycle.
          </p>
        </div>

        <div className="login-features">
          {features.map((feature) => (
            <div
              className="login-feature"
              key={feature.title}
            >
              <div className="feature-icon">
                <feature.icon size={22} />
              </div>

              <div>
                <h3>{feature.title}</h3>
                <p>{feature.description}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="login-brand-footer">
          Software Engineering Academic Project
          <br />
          M.Tech Computer Engineering
        </div>
      </section>

      <section className="login-form-section">
        <div className="login-form-container">
          <div className="login-form-icon">
            <LockKeyhole size={27} />
          </div>

          <h2>Welcome back</h2>

          <p className="login-subtitle">
            Sign in to access your ERP workspace.
          </p>

          {error && <ErrorMessage message={error} />}

          <form
            className="login-form"
            onSubmit={handleSubmit}
          >
            <div className="form-group">
              <label htmlFor="email">
                Email address
              </label>

              <div className="input-with-icon">
                <Mail size={19} />

                <input
                  id="email"
                  type="email"
                  placeholder="Enter your email"
                  value={email}
                  onChange={(event) =>
                    setEmail(event.target.value)
                  }
                  autoComplete="username"
                  required
                  disabled={submitting}
                />
              </div>
            </div>

            <div className="form-group">
              <label htmlFor="password">
                Password
              </label>

              <div className="input-with-icon">
                <LockKeyhole size={19} />

                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter your password"
                  value={password}
                  onChange={(event) =>
                    setPassword(event.target.value)
                  }
                  autoComplete="current-password"
                  required
                  disabled={submitting}
                />

                <button
                  type="button"
                  className="icon-button"
                  aria-label={
                    showPassword
                      ? "Hide password"
                      : "Show password"
                  }
                  onClick={() =>
                    setShowPassword(!showPassword)
                  }
                >
                  {showPassword ? (
                    <EyeOff size={19} />
                  ) : (
                    <Eye size={19} />
                  )}
                </button>
              </div>
            </div>

            <button
              type="submit"
              className="btn btn-primary login-button"
              disabled={submitting}
            >
              {submitting ? (
                <>
                  <LoaderCircle
                    size={19}
                    className="spinner"
                  />
                  Signing in...
                </>
              ) : (
                <>
                  Sign in
                  <ArrowRight size={19} />
                </>
              )}
            </button>
          </form>

          <div className="login-security">
            <ShieldCheck size={19} />

            <span>
              Secure access with role-based authorization
            </span>
          </div>

          <p className="login-help">
            Contact your system administrator if you
            require account assistance.
          </p>
        </div>

        <div className="login-footer">
          Examinations and Grading ERP · Academic Project
        </div>
      </section>
    </main>
  );
}