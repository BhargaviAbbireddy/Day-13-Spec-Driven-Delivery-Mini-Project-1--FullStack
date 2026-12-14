import type { SlaStatusType } from "../types/ticket";

interface SlaBadgeProps {
  status: SlaStatusType;
}

const BADGE_META: Record<SlaStatusType, { label: string; symbol: string; className: string }> = {
  overdue: { label: "OVERDUE", symbol: "!", className: "sla-badge sla-overdue" },
  at_risk: { label: "AT RISK", symbol: "~", className: "sla-badge sla-at-risk" },
  on_track: { label: "ON TRACK", symbol: ">", className: "sla-badge sla-on-track" },
  met: { label: "MET SLA", symbol: "OK", className: "sla-badge sla-met" },
  missed: { label: "MISSED SLA", symbol: "X", className: "sla-badge sla-missed" },
};

export function SlaBadge({ status }: SlaBadgeProps) {
  const meta = BADGE_META[status];
  return (
    <span className={meta.className} aria-label={`SLA status: ${meta.label}`}>
      <span aria-hidden="true" className="sla-symbol">
        {meta.symbol}
      </span>
      {meta.label}
    </span>
  );
}
