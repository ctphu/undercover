import { useCallback } from "react";
import { api } from "./api";
import { formatDate, formatMoney, formatName } from "./format";
import { usePolling } from "./usePolling";

export function PolicyPanel({ policyId }: Readonly<{ policyId: string }>) {
  const { data: policy } = usePolling(
    useCallback(() => api.policy(policyId), [policyId]),
  );

  return (
    <section className="panel" aria-label="Policy">
      <h2>
        Policy <span className="mono quiet">{policyId}</span>
      </h2>
      {policy && (
        <dl className="facts">
          <dt>Plan</dt>
          <dd>{policy.plan_limits.name}</dd>
          <dt>Add-ons</dt>
          <dd>
            {policy.add_ons.length
              ? policy.add_ons.map(formatName).join(", ")
              : "None"}
          </dd>
          <dt>Trip</dt>
          <dd>
            {policy.trip.destination}, {formatDate(policy.trip.departs_on)} to{" "}
            {formatDate(policy.trip.returns_on)}
          </dd>
          <dt>Trip cost</dt>
          <dd className="mono">{formatMoney(policy.trip.trip_cost)}</dd>
          <dt>Travelers</dt>
          <dd>{policy.travelers.join(", ")}</dd>
          <dt>Bought</dt>
          <dd>
            {formatDate(policy.purchased_on)}, through {policy.sold_through}
          </dd>
        </dl>
      )}
    </section>
  );
}

export function HistoryPanel({ customerId }: Readonly<{ customerId: string }>) {
  const { data: customer } = usePolling(
    useCallback(() => api.customer(customerId), [customerId]),
  );

  return (
    <section className="panel" aria-label="Claim history">
      <h2>Claim history</h2>
      {customer && (
        <>
          <p className="quiet">
            {customer.name}, a customer since{" "}
            {formatDate(customer.customer_since)}
          </p>
          {customer.previous_claims.length === 0 && <p>No earlier claims</p>}
          <ul className="history">
            {customer.previous_claims.map((earlier) => (
              <li key={earlier.claim_id}>
                <span className="mono">{earlier.claim_id}</span>{" "}
                {formatDate(earlier.filed_on)}, {formatName(earlier.claim_type)}
                : {earlier.summary}.{" "}
                <span className="quiet">
                  {formatName(earlier.outcome)}, paid{" "}
                  {formatMoney(earlier.amount_paid)}
                </span>
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}
