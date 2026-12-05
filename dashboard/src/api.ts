import type { Claim, ClaimSummary, Customer, Policy, Step } from "./types";

async function get<T>(path: string): Promise<T> {
  const response = await fetch(path);
  if (!response.ok) {
    throw new Error(`${path} answered ${String(response.status)}`);
  }
  return (await response.json()) as T;
}

export const api = {
  health: () => get<{ status: string }>("/api/health"),
  claims: () => get<ClaimSummary[]>("/api/claims"),
  claim: (claimId: string) => get<Claim>(`/api/claims/${claimId}`),
  steps: (claimId: string) => get<Step[]>(`/api/claims/${claimId}/steps`),
  policy: (policyId: string) => get<Policy>(`/api/policies/${policyId}`),
  customer: (customerId: string) =>
    get<Customer>(`/api/customers/${customerId}`),
  instructions: () => get<{ text: string }>("/api/instructions"),
};
