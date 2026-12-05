import { useCallback } from "react";
import { StatusBadge } from "./Badges";
import { api } from "./api";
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
    </>
  );
}
