import { useCallback } from "react";
import { StatusBadge } from "./Badges";
import { ClaimDetails } from "./ClaimDetails";
import { DecisionPanel } from "./DecisionPanel";
import { HistoryPanel, PolicyPanel } from "./RecordPanels";
import { StepsPanel } from "./StepsPanel";
import { api } from "./api";
import { formatDate, formatName } from "./format";
import { usePolling } from "./usePolling";

export function ClaimPage({ claimId }: Readonly<{ claimId: string }>) {
  const { data: claim, failed } = usePolling(
    useCallback(() => api.claim(claimId), [claimId]),
  );

  if (!claim) {
    return (
      <p className="quiet">
        {failed ? `There is no claim ${claimId}.` : "Loading the claim…"}
      </p>
    );
  }

  return (
    <>
      <p>
        <a href="#/">Back to the queue</a>
      </p>
      <div className="claim-title">
        <h1 className="mono">{claim.claim_id}</h1>
        <StatusBadge status={claim.status} />
      </div>
      <p className="summary">{claim.summary}</p>
      <p className="claim-meta">
        <span>{claim.customer_name}</span>
        <span>{formatName(claim.claim_type)}</span>
        <span>
          {claim.incident_location}, {formatDate(claim.incident_date)}
        </span>
        <span>Submitted {formatDate(claim.submitted_on)}</span>
      </p>
      <div className="claim-layout">
        <div className="stack">
          <ClaimDetails claim={claim} />
        </div>
        <div className="stack">
          <DecisionPanel claim={claim} />
          <StepsPanel claimId={claim.claim_id} />
          <PolicyPanel policyId={claim.policy_id} />
          <HistoryPanel customerId={claim.customer_id} />
        </div>
      </div>
    </>
  );
}
