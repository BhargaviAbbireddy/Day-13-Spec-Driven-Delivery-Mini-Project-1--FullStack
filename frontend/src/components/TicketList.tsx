import type { Ticket } from "../types/ticket";
import { formatRemainingDuration, formatUtcTimestamp } from "../utils/sla";
import { SlaBadge } from "./SlaBadge";

interface TicketListProps {
  tickets: Ticket[];
  selectedTicketId: number | null;
  loading: boolean;
  error: string | null;
  onSelectTicket: (ticketId: number) => void;
}

export function TicketList({
  tickets,
  selectedTicketId,
  loading,
  error,
  onSelectTicket,
}: TicketListProps) {
  if (loading && tickets.length === 0) {
    return (
      <div className="card state-card" role="status">
        Loading tickets...
      </div>
    );
  }

  if (error) {
    return (
      <div className="card alert alert-error" role="alert">
        {error}
      </div>
    );
  }

  if (tickets.length === 0) {
    return (
      <div className="card state-card" role="status">
        <p>No tickets match the current filters.</p>
      </div>
    );
  }

  return (
    <div className="card table-card">
      <div className="table-scroll">
        <table className="ticket-table">
          <thead>
            <tr>
              <th scope="col">ID</th>
              <th scope="col">Ticket</th>
              <th scope="col">Priority</th>
              <th scope="col">Status</th>
              <th scope="col">SLA Due</th>
              <th scope="col">SLA Status</th>
              <th scope="col">Action</th>
            </tr>
          </thead>
          <tbody>
            {tickets.map((ticket) => (
              <tr
                key={ticket.id}
                className={selectedTicketId === ticket.id ? "row-selected" : ""}
              >
                <td className="mono">#{ticket.id}</td>
                <td>
                  <div className="ticket-title-cell">
                    <button
                      type="button"
                      className="link-button"
                      onClick={() => onSelectTicket(ticket.id)}
                    >
                      {ticket.title}
                    </button>
                    <span className="muted small">
                      {ticket.category} · {ticket.created_by_name}
                    </span>
                  </div>
                </td>
                <td>
                  <span className={`prio-pill prio-pill-${ticket.priority}`}>
                    {ticket.priority.toUpperCase()}
                  </span>
                </td>
                <td>
                  <span className={`status-pill status-${ticket.status}`}>
                    {ticket.status.replace("_", " ")}
                  </span>
                </td>
                <td>
                  <div className="due-cell">
                    <span>{formatUtcTimestamp(ticket.sla_due_at)}</span>
                    <span
                      className={`small ${ticket.is_overdue ? "text-danger" : "muted"}`}
                    >
                      {formatRemainingDuration(ticket.remaining_minutes, ticket.sla_status)}
                    </span>
                  </div>
                </td>
                <td>
                  <SlaBadge status={ticket.sla_status} />
                </td>
                <td>
                  <button
                    type="button"
                    className="btn btn-sm btn-secondary"
                    onClick={() => onSelectTicket(ticket.id)}
                  >
                    Inspect
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
