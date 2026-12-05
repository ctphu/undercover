import { DecisionBadge } from "./Badges";
import { formatMoney } from "./format";
import type { Claim } from "./types";

interface Payment {
  state: "paid" | "held" | "unpaid";
  text: string;
}

function payment(claim: Claim): Payment | null {
  if (claim.paid_amount !== null) {
    return { state: "paid", text: `Paid ${formatMoney(claim.paid_amount)}` };
  }
  if (claim.status === "awaiting_signoff") {
    return { state: "held", text: "Payment held for a handler's sign-off" };
  }
  return claim.decision === "approve"
    ? { state: "unpaid", text: "Not paid yet" }
    : null;
}

export function DecisionPanel({ claim }: Readonly<{ claim: Claim }>) {
  const paid = payment(claim);

  return (
    <section className="panel" aria-label="Decision">
      <h2>Decision</h2>
      {claim.decision === null ? (
        <p className="quiet">No decision yet</p>
      ) : (
        <>
          <div className="decision-line">
            <DecisionBadge decision={claim.decision} />
            {claim.decision === "approve" && claim.payout !== null && (
              <span className="payout">{formatMoney(claim.payout)}</span>
            )}
          </div>
          <p>{claim.reasons}</p>
          <p className="quiet">{claim.policy_section}</p>
          {paid && (
            <p className={`payment payment-${paid.state}`}>{paid.text}</p>
          )}
        </>
      )}
    </section>
  );
}
