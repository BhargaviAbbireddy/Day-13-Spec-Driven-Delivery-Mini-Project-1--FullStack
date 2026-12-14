import { useState, type FormEvent } from "react";
import { apiClient, ApiError } from "../api/client";
import type { RoleType, TokenResponse } from "../types/ticket";

interface LoginFormProps {
  onAuthenticated: (auth: TokenResponse) => void;
}

export function LoginForm({ onAuthenticated }: LoginFormProps) {
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<RoleType>("employee");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const result =
        mode === "login"
          ? await apiClient.login(email, password)
          : await apiClient.register(email, fullName, password, role);
      onAuthenticated(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleQuickLogin(demoEmail: string, demoPassword: string) {
    setError(null);
    setSubmitting(true);
    try {
      const result = await apiClient.login(demoEmail, demoPassword);
      onAuthenticated(result);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Quick demo login failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="auth-shell">
      <section className="auth-card" aria-labelledby="auth-heading">
        <div className="auth-brand">
          <span className="brand-pill">FS05 · Spec-Driven Mini-Project 1</span>
          <h1 id="auth-heading">SupportPulse SLA Portal</h1>
          <p className="muted">
            Employee support ticketing with weekend-aware SLA tracking and role-based access.
          </p>
        </div>

        <div className="auth-tabs" role="tablist" aria-label="Authentication mode">
          <button
            type="button"
            role="tab"
            aria-selected={mode === "login"}
            className={`tab-btn ${mode === "login" ? "active" : ""}`}
            onClick={() => {
              setMode("login");
              setError(null);
            }}
          >
            Sign In
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={mode === "register"}
            className={`tab-btn ${mode === "register" ? "active" : ""}`}
            onClick={() => {
              setMode("register");
              setError(null);
            }}
          >
            Create Account
          </button>
        </div>

        <form onSubmit={handleSubmit} className="stack-form">
          {mode === "register" && (
            <div className="field">
              <label htmlFor="full-name">Full Name</label>
              <input
                id="full-name"
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Alex Rivera"
              />
            </div>
          )}

          <div className="field">
            <label htmlFor="auth-email">Work Email</label>
            <input
              id="auth-email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="agent@example.com"
            />
          </div>

          <div className="field">
            <label htmlFor="auth-password">Password</label>
            <input
              id="auth-password"
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
            />
          </div>

          {mode === "register" && (
            <div className="field">
              <label htmlFor="auth-role">Role</label>
              <select
                id="auth-role"
                value={role}
                onChange={(e) => setRole(e.target.value as RoleType)}
              >
                <option value="employee">Employee (Own Tickets)</option>
                <option value="agent">Support Agent (All Tickets &amp; Status)</option>
              </select>
            </div>
          )}

          {error && (
            <div className="alert alert-error" role="alert">
              {error}
            </div>
          )}

          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting
              ? "Please wait..."
              : mode === "login"
                ? "Sign In to Dashboard"
                : "Register & Sign In"}
          </button>
        </form>

        <div className="demo-box">
          <p className="demo-title">One-Click Synthetic Demo Accounts</p>
          <div className="demo-actions">
            <button
              type="button"
              className="btn btn-secondary"
              disabled={submitting}
              onClick={() => handleQuickLogin("agent@example.com", "Agent123!")}
            >
              Demo Support Agent
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={submitting}
              onClick={() => handleQuickLogin("employee@example.com", "Employee123!")}
            >
              Demo Employee (Alex)
            </button>
          </div>
        </div>
      </section>
    </main>
  );
}
