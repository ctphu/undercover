import { DecisionBadge, StatusBadge } from "./Badges";
import { api } from "./api";
import {
  STATUSES,
  STATUS_LABELS,
  formatDate,
  formatMoney,
  formatName,
} from "./format";
import { usePolling } from "./usePolling";

export function QueuePage() {
  const { data: claims } = usePolling(api.claims);
  if (!claims) return <p className="quiet">Loading the queue…</p>;

  return (
    <>
      <h1>Claims queue</h1>
      <section className="tiles" aria-label="Claims by status">
        {STATUSES.map((status) => (
          <div
            key={status}
            className={`panel tile tile-${status}`}
            role="group"
            aria-label={STATUS_LABELS[status]}
          >
            <span className="tile-label">{STATUS_LABELS[status]}</span>
            <span className="tile-count">
              {claims.filter((claim) => claim.status === status).length}
            </span>
          </div>
        ))}
      </section>
      <section className="panel">
        <table>
          <thead>
            <tr>
              <th scope="col">Claim</th>
              <th scope="col">Customer</th>
              <th scope="col">Type</th>
              <th scope="col">Submitted</th>
              <th scope="col" className="number">
                Claimed
              </th>
              <th scope="col">Status</th>
              <th scope="col">Decision</th>
              <th scope="col" className="number">
                Payout
              </th>
            </tr>
          </thead>
          <tbody>
            {claims.map((claim) => (
              <tr key={claim.claim_id}>
                <td className="mono">
                  <a href={`#/claims/${claim.claim_id}`}>{claim.claim_id}</a>
                </td>
                <td>{claim.customer_name}</td>
                <td>{formatName(claim.claim_type)}</td>
                <td>{formatDate(claim.submitted_on)}</td>
                <td className="number">{formatMoney(claim.amount_claimed)}</td>
                <td>
                  <StatusBadge status={claim.status} />
                </td>
                <td>
                  {claim.decision && (
                    <DecisionBadge decision={claim.decision} />
                  )}
                </td>
                <td className="number">
                  {claim.decision === "approve" &&
                    claim.payout !== null &&
                    formatMoney(claim.payout)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  );
}
