import type { PriorityType, SlaStatusType } from "../types/ticket";

export const SLA_POLICY_LABELS: Record<PriorityType, string> = {
  critical: "4 weekday hours (clock pauses Sat/Sun)",
  high: "24 weekday hours / 1 business day (clock pauses Sat/Sun)",
  medium: "72 weekday hours / 3 business days (clock pauses Sat/Sun)",
  low: "120 weekday hours / 5 business days (clock pauses Sat/Sun)",
};

export function formatUtcTimestamp(iso: string): string {
  const dt = new Date(iso);
  if (Number.isNaN(dt.getTime())) {
    return iso;
  }
  return dt.toLocaleString(undefined, {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatRemainingDuration(minutes: number, slaStatus: SlaStatusType): string {
  const abs = Math.abs(minutes);
  const hours = Math.floor(abs / 60);
  const mins = abs % 60;
  const formatted = hours > 0 ? `${hours}h ${mins}m` : `${mins}m`;

  if (slaStatus === "overdue") {
    return `Overdue by ${formatted}`;
  }
  if (slaStatus === "met") {
    return `Met (${formatted} early)`;
  }
  if (slaStatus === "missed") {
    return `Missed by ${formatted}`;
  }
  return `${formatted} left`;
}
