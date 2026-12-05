import { DECISION_LABELS, STATUS_LABELS } from "./format";
import type { Decision, Status } from "./types";

export function StatusBadge({ status }: Readonly<{ status: Status }>) {
  return (
    <span className={`badge status-${status}`}>{STATUS_LABELS[status]}</span>
  );
}

export function DecisionBadge({ decision }: Readonly<{ decision: Decision }>) {
  return (
    <span className={`badge decision-${decision}`}>
      {DECISION_LABELS[decision]}
    </span>
  );
}
