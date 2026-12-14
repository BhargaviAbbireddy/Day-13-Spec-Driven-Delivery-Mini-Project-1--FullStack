import { useState, type FormEvent } from "react";
import { apiClient, ApiError } from "../api/client";
import type { PriorityType, Ticket } from "../types/ticket";
import { SLA_POLICY_LABELS } from "../utils/sla";

interface CreateTicketFormProps {
  token: string;
  onCreated: (ticket: Ticket) => void;
}

export function CreateTicketForm({ token, onCreated }: CreateTicketFormProps) {
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("Infrastructure");
  const [priority, setPriority] = useState<PriorityType>("medium");
  const [description, setDescription] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    if (title.trim().length < 3) {
      setError("Title must be at least 3 characters.");
      return;
    }
    if (description.trim().length < 5) {
      setError("Description must be at least 5 characters.");
      return;
    }

    setSubmitting(true);
    try {
      const created = await apiClient.createTicket(token, {
        title: title.trim(),
        description: description.trim(),
        category,
        priority,
      });
      setTitle("");
      setDescription("");
      setPriority("medium");
      onCreated(created);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to create ticket.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="card" aria-labelledby="new-ticket-heading">
      <h2 id="new-ticket-heading">Submit Support Ticket</h2>
      <form onSubmit={handleSubmit} className="stack-form">
        <div className="field">
          <label htmlFor="ticket-title">Title</label>
          <input
            id="ticket-title"
            type="text"
            required
            minLength={3}
            maxLength={200}
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., Production SSO callback returns 502"
          />
        </div>

        <div className="two-col">
          <div className="field">
            <label htmlFor="ticket-category">Category</label>
            <select
              id="ticket-category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              <option value="Infrastructure">Infrastructure</option>
              <option value="Network">Network</option>
              <option value="Access">Access</option>
              <option value="Software">Software</option>
              <option value="Hardware">Hardware</option>
            </select>
          </div>

          <div className="field">
            <label htmlFor="ticket-priority">Priority</label>
            <select
              id="ticket-priority"
              value={priority}
              onChange={(e) => setPriority(e.target.value as PriorityType)}
            >
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="medium">Medium</option>
              <option value="low">Low</option>
            </select>
          </div>
        </div>

        <div className="sla-preview" aria-live="polite">
          <strong>SLA Policy Target:</strong> {SLA_POLICY_LABELS[priority]}
        </div>

        <div className="field">
          <label htmlFor="ticket-description">Description</label>
          <textarea
            id="ticket-description"
            required
            minLength={5}
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Describe impact, error symptoms, and affected system..."
          />
        </div>

        {error && (
          <div className="alert alert-error" role="alert">
            {error}
          </div>
        )}

        <button type="submit" className="btn btn-primary" disabled={submitting}>
          {submitting ? "Submitting..." : "Create Ticket"}
        </button>
      </form>
    </section>
  );
}
