import type {
  CommentItem,
  PriorityType,
  RoleType,
  SlaSummary,
  StatusType,
  Ticket,
  TicketListResponse,
  TokenResponse,
} from "../types/ticket";

const API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) || "/api/v1";

export class ApiError extends Error {
  status: number;
  title: string;

  constructor(status: number, title: string, detail: string) {
    super(detail);
    this.status = status;
    this.title = title;
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let title = "Request Failed";
    let detail = `HTTP ${response.status}`;
    try {
      const problem = (await response.json()) as { title?: string; detail?: string };
      if (problem.title) title = problem.title;
      if (problem.detail) detail = problem.detail;
    } catch {
      // Ignore non-JSON error payloads
    }
    throw new ApiError(response.status, title, detail);
  }

  return (await response.json()) as T;
}

export const apiClient = {
  login(email: string, password: string): Promise<TokenResponse> {
    return request<TokenResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  register(
    email: string,
    full_name: string,
    password: string,
    role: RoleType
  ): Promise<TokenResponse> {
    return request<TokenResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ email, full_name, password, role }),
    });
  },

  getSlaSummary(token: string): Promise<SlaSummary> {
    return request<SlaSummary>("/tickets/sla-summary", {}, token);
  },

  listTickets(
    token: string,
    filters: { status?: string; priority?: string; overdue?: boolean }
  ): Promise<TicketListResponse> {
    const params = new URLSearchParams();
    if (filters.status) params.set("status", filters.status);
    if (filters.priority) params.set("priority", filters.priority);
    if (filters.overdue !== undefined) params.set("overdue", String(filters.overdue));
    params.set("page_size", "50");
    const qs = params.toString();
    return request<TicketListResponse>(`/tickets${qs ? `?${qs}` : ""}`, {}, token);
  },

  getTicket(token: string, ticketId: number): Promise<Ticket> {
    return request<Ticket>(`/tickets/${ticketId}`, {}, token);
  },

  createTicket(
    token: string,
    payload: { title: string; description: string; category: string; priority: PriorityType }
  ): Promise<Ticket> {
    return request<Ticket>(
      "/tickets",
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    );
  },

  updateStatus(token: string, ticketId: number, status: StatusType): Promise<Ticket> {
    return request<Ticket>(
      `/tickets/${ticketId}/status`,
      {
        method: "PATCH",
        body: JSON.stringify({ status }),
      },
      token
    );
  },

  addComment(token: string, ticketId: number, body: string): Promise<CommentItem> {
    return request<CommentItem>(
      `/tickets/${ticketId}/comments`,
      {
        method: "POST",
        body: JSON.stringify({ body }),
      },
      token
    );
  },
};
