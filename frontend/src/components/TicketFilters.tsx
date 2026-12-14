import type { TicketFilterState } from "../types/ticket";

interface TicketFiltersProps {
  filters: TicketFilterState;
  onChange: (next: TicketFilterState) => void;
  totalCount: number;
}

export function TicketFilters({ filters, onChange, totalCount }: TicketFiltersProps) {
  const hasFilters = Boolean(filters.status || filters.priority || filters.overdueOnly);

  return (
    <div className="filter-bar" role="region" aria-label="Filter tickets">
      <div className="filter-controls">
        <div className="filter-item">
          <label htmlFor="filter-status">Status</label>
          <select
            id="filter-status"
            value={filters.status}
            onChange={(e) => onChange({ ...filters, status: e.target.value })}
          >
            <option value="">All statuses</option>
            <option value="open">Open</option>
            <option value="in_progress">In Progress</option>
            <option value="resolved">Resolved</option>
            <option value="closed">Closed</option>
          </select>
        </div>

        <div className="filter-item">
          <label htmlFor="filter-priority">Priority</label>
          <select
            id="filter-priority"
            value={filters.priority}
            onChange={(e) => onChange({ ...filters, priority: e.target.value })}
          >
            <option value="">All priorities</option>
            <option value="critical">Critical (4h)</option>
            <option value="high">High (24h)</option>
            <option value="medium">Medium (72h)</option>
            <option value="low">Low (120h)</option>
          </select>
        </div>

        <div className="filter-item filter-toggle">
          <button
            type="button"
            className={`btn btn-toggle ${filters.overdueOnly ? "active" : ""}`}
            aria-pressed={filters.overdueOnly}
            onClick={() => onChange({ ...filters, overdueOnly: !filters.overdueOnly })}
          >
            {filters.overdueOnly ? "Showing Overdue Only" : "Overdue Only"}
          </button>
        </div>

        {hasFilters && (
          <button
            type="button"
            className="btn btn-ghost"
            onClick={() => onChange({ status: "", priority: "", overdueOnly: false })}
          >
            Reset Filters
          </button>
        )}
      </div>

      <span className="muted small" aria-live="polite">
        Showing {totalCount} ticket{totalCount === 1 ? "" : "s"}
      </span>
    </div>
  );
}
