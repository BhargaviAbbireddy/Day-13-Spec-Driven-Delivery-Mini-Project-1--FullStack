import type { RoleType, SlaSummary } from "../types/ticket";

interface SlaDashboardProps {
  summary: SlaSummary | null;
  loading: boolean;
  userRole: RoleType;
  overdueOnly: boolean;
  onToggleOverdueFilter: () => void;
}

export function SlaDashboard({
  summary,
  loading,
  userRole,
  overdueOnly,
  onToggleOverdueFilter,
}: SlaDashboardProps) {
  if (loading && !summary) {
    return (
      <section className="dashboard-grid" aria-label="SLA summary loading">
        <div className="metric-card skeleton">Loading SLA metrics...</div>
      </section>
    );
  }

  if (!summary) {
    return null;
  }

  return (
    <section className="sla-dashboard" aria-labelledby="sla-dashboard-heading">
      <div className="section-header">
        <div>
          <h2 id="sla-dashboard-heading">SLA Tracking Dashboard</h2>
          <p className="muted small">
            Scope:{" "}
            {userRole === "agent"
              ? "All organization tickets (Agent view)"
              : "Your submitted tickets (Employee view)"}{" "}
            · Weekend-aware UTC clock (Sat/Sun paused)
          </p>
        </div>
        <span className="compliance-pill" aria-label="Overall SLA compliance rate">
          SLA Compliance: <strong>{summary.compliance_rate_pct}%</strong>
        </span>
      </div>

      <div className="dashboard-grid">
        <article className="metric-card">
          <span className="metric-label">Active Queue</span>
          <strong className="metric-value" data-testid="metric-active">
            {summary.active_tickets}
          </strong>
          <span className="metric-sub">of {summary.total_tickets} total tickets</span>
        </article>

        <button
          type="button"
          className={`metric-card metric-card-interactive metric-overdue ${
            overdueOnly ? "is-selected" : ""
          }`}
          onClick={onToggleOverdueFilter}
          aria-pressed={overdueOnly}
          aria-label={`Filter overdue tickets: ${summary.overdue_count} overdue`}
        >
          <span className="metric-label">Overdue Now</span>
          <strong className="metric-value" data-testid="metric-overdue">
            {summary.overdue_count}
          </strong>
          <span className="metric-sub">
            {overdueOnly ? "Click to show all tickets" : "Click to filter overdue"}
          </span>
        </button>

        <article className="metric-card metric-at-risk">
          <span className="metric-label">At Risk (&le;25% left)</span>
          <strong className="metric-value" data-testid="metric-at-risk">
            {summary.at_risk_count}
          </strong>
          <span className="metric-sub">Approaching SLA deadline</span>
        </article>

        <article className="metric-card metric-on-track">
          <span className="metric-label">On Track</span>
          <strong className="metric-value" data-testid="metric-on-track">
            {summary.on_track_count}
          </strong>
          <span className="metric-sub">Within SLA target window</span>
        </article>

        <article className="metric-card metric-resolved">
          <span className="metric-label">Closed / Resolved SLA</span>
          <strong className="metric-value" data-testid="metric-resolved-sla">
            {summary.met_count} met / {summary.missed_count} missed
          </strong>
          <span className="metric-sub">Historical SLA outcomes</span>
        </article>
      </div>

      <div className="priority-strip" aria-label="SLA counts by priority">
        {summary.by_priority.map((item) => (
          <div key={item.priority} className="priority-chip">
            <span className={`prio-dot prio-${item.priority}`} aria-hidden="true" />
            <span className="prio-name">{item.priority.toUpperCase()}</span>
            <span className="prio-policy">({item.sla_hours}h)</span>
            <span className="prio-counts">
              {item.active} active ·{" "}
              <strong className={item.overdue > 0 ? "text-danger" : ""}>
                {item.overdue} overdue
              </strong>
            </span>
          </div>
        ))}
      </div>
    </section>
  );
}
