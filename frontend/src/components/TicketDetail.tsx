import { useState, type FormEvent } from "react";
import { apiClient, ApiError } from "../api/client";
import type { RoleType, StatusType, Ticket } from "../types/ticket";
import { formatRemainingDuration, formatUtcTimestamp } from "../utils/sla";
import { SlaBadge } from "./SlaBadge";

interface TicketDetailProps {
  ticket: Ticket | null;
  loading: boolean;
  token: string;
  userRole: RoleType;
  onUpdated: (ticket: Ticket) => void;
  onClose: () => void;
}

const ALLOWED_STATUS_OPTIONS: Record<StatusType, StatusType[]> = {
  open: ["in_progress", "resolved", "closed"],
  in_progress: ["open", "resolved", "closed"],
  resolved: ["closed", "in_progress"],
  closed: ["open"],
};

export function TicketDetail({
  ticket,
  loading,
  token,
  userRole,
  onUpdated,
  onClose,
}: TicketDetailProps) {
  const [commentBody, setCommentBody] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  if (loading) {
    return (
      <section className="card detail-card" aria-live="polite">
        Loading ticket details...
      </section>
    );
  }

  if (!ticket) {
    return (
      <section className="card detail-card muted">
        Select a ticket from the queue to inspect its SLA timeline, update status, or comment.
      </section>
    );
  }

  async function handleTransition(nextStatus: StatusType) {
    if (!ticket) return;
    setError(null);
    setBusy(true);
    try {
      const updated = await apiClient.updateStatus(token, ticket.id, nextStatus);
      onUpdated(updated);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Status update failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleCommentSubmit(e: FormEvent) {
    e.preventDefault();
    if (!ticket || commentBody.trim().length < 2) {
      setError("Comment must be at least 2 characters.");
      return;
    }
    setError(null);
    setBusy(true);
    try {
      await apiClient.addComment(token, ticket.id, commentBody.trim());
      setCommentBody("");
      const refreshed = await apiClient.getTicket(token, ticket.id);
      onUpdated(refreshed);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to add comment.");
    } finally {
      setBusy(false);
    }
  }

  const transitions = ALLOWED_STATUS_OPTIONS[ticket.status] || [];

  return (
    <section className="card detail-card" aria-labelledby="detail-heading">
      <div className="detail-header">
        <div>
          <span className="mono muted">Ticket #{ticket.id}</span>
          <h2 id="detail-heading">{ticket.title}</h2>
          <p className="muted small">
            Submitted by {ticket.created_by_name} · Category: {ticket.category} · Priority:{" "}
            <strong>{ticket.priority.toUpperCase()}</strong>
          </p>
        </div>
        <button
          type="button"
          className="btn btn-ghost btn-sm"
          onClick={onClose}
          aria-label="Close ticket detail panel"
        >
          Close
        </button>
      </div>

      <p className="detail-description">{ticket.description}</p>

      <div
        className={`sla-panel ${ticket.is_overdue ? "sla-panel-overdue" : ""}`}
        aria-label="SLA Details"
      >
        <div className="sla-panel-top">
          <strong>SLA Tracking Breakdown</strong>
          <SlaBadge status={ticket.sla_status} />
        </div>
        <dl className="sla-meta-grid">
          <div>
            <dt>Policy Target</dt>
            <dd>{ticket.sla_hours} weekday hrs</dd>
          </div>
          <div>
            <dt>Due Date (Local)</dt>
            <dd>{formatUtcTimestamp(ticket.sla_due_at)}</dd>
          </div>
          <div>
            <dt>Countdown / Outcome</dt>
            <dd className={ticket.is_overdue ? "text-danger" : ""}>
              {formatRemainingDuration(ticket.remaining_minutes, ticket.sla_status)}
            </dd>
          </div>
          <div>
            <dt>Resolved At</dt>
            <dd>{ticket.resolved_at ? formatUtcTimestamp(ticket.resolved_at) : "Active"}</dd>
          </div>
        </dl>
      </div>

      {userRole === "agent" && (
        <div className="transition-bar" role="group" aria-label="Change ticket status">
          <span className="small muted">Transition Status:</span>
          {transitions.map((nextStatus) => (
            <button
              key={nextStatus}
              type="button"
              className="btn btn-sm btn-secondary"
              disabled={busy}
              onClick={() => handleTransition(nextStatus)}
            >
              Mark {nextStatus.replace("_", " ")}
            </button>
          ))}
        </div>
      )}

      {error && (
        <div className="alert alert-error" role="alert">
          {error}
        </div>
      )}

      <div className="comments-section">
        <h3>Activity &amp; Comments ({ticket.comments.length})</h3>
        {ticket.comments.length === 0 ? (
          <p className="muted small">No comments yet.</p>
        ) : (
          <ul className="comment-list">
            {ticket.comments.map((c) => (
              <li key={c.id} className="comment-item">
                <div className="comment-meta">
                  <strong>{c.author_name}</strong>
                  <span className="role-chip">{c.author_role}</span>
                  <span className="muted small">{formatUtcTimestamp(c.created_at)}</span>
                </div>
                <p>{c.body}</p>
              </li>
            ))}
          </ul>
        )}

        <form onSubmit={handleCommentSubmit} className="comment-form">
          <label htmlFor="new-comment" className="sr-only">
            Add a comment
          </label>
          <input
            id="new-comment"
            type="text"
            minLength={2}
            required
            value={commentBody}
            onChange={(e) => setCommentBody(e.target.value)}
            placeholder="Write an update or triage note..."
          />
          <button type="submit" className="btn btn-primary btn-sm" disabled={busy}>
            Post Comment
          </button>
        </form>
      </div>
    </section>
  );
}
