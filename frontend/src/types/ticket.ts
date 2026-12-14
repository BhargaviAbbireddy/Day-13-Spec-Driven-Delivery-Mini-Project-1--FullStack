export type RoleType = "employee" | "agent";
export type PriorityType = "critical" | "high" | "medium" | "low";
export type StatusType = "open" | "in_progress" | "resolved" | "closed";
export type SlaStatusType = "on_track" | "at_risk" | "overdue" | "met" | "missed";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: RoleType;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface CommentItem {
  id: number;
  ticket_id: number;
  author_id: number;
  author_name: string;
  author_role: string;
  body: string;
  created_at: string;
}

export interface Ticket {
  id: number;
  title: string;
  description: string;
  category: string;
  priority: PriorityType;
  status: StatusType;
  created_by_id: number;
  created_by_name: string;
  assigned_to_id: number | null;
  sla_hours: number;
  sla_due_at: string;
  resolved_at: string | null;
  is_overdue: boolean;
  sla_status: SlaStatusType;
  remaining_minutes: number;
  created_at: string;
  updated_at: string;
  comments: CommentItem[];
}

export interface TicketListResponse {
  items: Ticket[];
  total: number;
  page: number;
  page_size: number;
}

export interface PrioritySlaCount {
  priority: PriorityType;
  sla_hours: number;
  total: number;
  active: number;
  overdue: number;
}

export interface SlaSummary {
  total_tickets: number;
  active_tickets: number;
  overdue_count: number;
  at_risk_count: number;
  on_track_count: number;
  met_count: number;
  missed_count: number;
  compliance_rate_pct: number;
  by_priority: PrioritySlaCount[];
}

export interface TicketFilterState {
  status: string;
  priority: string;
  overdueOnly: boolean;
}
