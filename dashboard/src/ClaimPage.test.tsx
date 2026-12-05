import { render, screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { ClaimPage } from "./ClaimPage";
import { claim, customer, policy, serve, step } from "./test/fakes";
import type { Claim, Step } from "./types";
import { POLL_MS } from "./usePolling";

function backend(current: Claim, steps: Step[] = []) {
  return {
    "/api/claims/CLM-1001": current,
    "/api/claims/CLM-1001/steps": steps,
    "/api/policies/POL-2001": policy,
    "/api/customers/CUS-3001": customer,
  };
}

async function region(name: string) {
  return screen.findByRole("region", { name });
}

it("shows a waiting claim in full", async () => {
  serve(backend(claim()));
  render(<ClaimPage claimId="CLM-1001" />);
  expect(screen.getByText("Loading the claim…")).toBeDefined();
  expect(
    await screen.findByRole("heading", { name: "CLM-1001" }),
  ).toBeDefined();
  expect(screen.getByText("Waiting")).toBeDefined();
  expect(screen.getByText("Flight home canceled by the airline")).toBeDefined();
  expect(screen.getByText("Rome, Italy, Jun 18, 2026")).toBeDefined();

  expect((await region("Story")).textContent).toContain("My flight home");
  const items = await region("Items claimed");
  expect(items.textContent).toContain("Airport hotel, one night");
  expect(items.textContent).toContain("$245.00");
  expect(items.textContent).toContain("Total claimed$420.00");
  const documents = await region("Documents");
  expect(documents.textContent).toContain("Meridian Air cancellation notice");
  expect(documents.textContent).toContain("Carrier report");
  expect(documents.textContent).toContain("crew availability");

  expect((await region("Decision")).textContent).toContain("No decision yet");
  expect(
    await within(await region("The agent's work")).findByText(
      "The agent hasn't started on this claim.",
    ),
  ).toBeDefined();
});

it("shows the policy and the claim history beside the claim", async () => {
  serve(backend(claim()));
  render(<ClaimPage claimId="CLM-1001" />);
  const policyPanel = await region("Policy");
  expect(
    await within(policyPanel).findByText("UnderCover Premium"),
  ).toBeDefined();
  expect(policyPanel.textContent).toContain("Electronics plus");
  expect(policyPanel.textContent).toContain(
    "Rome, Italy, Jun 10, 2026 to Jun 18, 2026",
  );
  expect(policyPanel.textContent).toContain("$3,100.00");
  expect(policyPanel.textContent).toContain("Meridian Air checkout");
  const history = await region("Claim history");
  expect(await within(history).findByText("CLM-0412")).toBeDefined();
  expect(history.textContent).toContain("a customer since Apr 11, 2023");
  expect(history.textContent).toContain("Approved, paid $140.00");
});

it("says when a customer has no earlier claims and a policy has no add-ons", async () => {
  serve({
    ...backend(claim()),
    "/api/policies/POL-2001": { ...policy, add_ons: [] },
    "/api/customers/CUS-3001": { ...customer, previous_claims: [] },
  });
  render(<ClaimPage claimId="CLM-1001" />);
  expect(await screen.findByText("No earlier claims")).toBeDefined();
  expect(await screen.findByText("None")).toBeDefined();
});

it("shows the agent's steps and keeps them up to date", async () => {
  vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
  const steps = [
    step("started", "Started CLM-1001", 1),
    step("tool_call", "get_claim {}", 2),
    step("tool_result", '{"claim_id": "CLM-1001"}', 3),
    step("thinking", "The delay is covered.", 4),
    step("tool_call", 'get_policy {"policy_id": "POL-2001"}', 5),
  ];
  const routes = backend(claim({ status: "in_progress" }), steps);
  serve(routes);
  render(<ClaimPage claimId="CLM-1001" />);
  const work = await region("The agent's work");
  expect(await within(work).findByText("Reads the policy")).toBeDefined();
  expect(within(work).getByText("Started work")).toBeDefined();
  expect(within(work).getByText("thread-1")).toBeDefined();
  expect(within(work).getByText("Reads the claim")).toBeDefined();
  expect(within(work).queryByText("{}")).toBeNull();
  expect(within(work).getByText('{"policy_id": "POL-2001"}')).toBeDefined();
  expect(within(work).getByText("Thinks")).toBeDefined();
  expect(within(work).getAllByText("Show")).toHaveLength(2);
  expect(screen.getByText("In progress")).toBeDefined();

  routes["/api/claims/CLM-1001/steps"] = [
    ...steps,
    step("tool_call", "check_weather {}", 6),
    step("reply", "Approved CLM-1001 for $420.00.", 7),
  ];
  vi.advanceTimersByTime(POLL_MS);
  expect(
    await within(work).findByText("Approved CLM-1001 for $420.00."),
  ).toBeDefined();
  expect(within(work).getByText("check_weather")).toBeDefined();
  expect(within(work).getByText("Final reply")).toBeDefined();
});

it("shows a decided and paid claim", async () => {
  serve(
    backend(
      claim({
        status: "decided",
        decision: "approve",
        payout: 420,
        reasons: "The delay was covered.",
        policy_section: "Section 3. Trip Delay",
        paid_amount: 420,
      }),
    ),
  );
  render(<ClaimPage claimId="CLM-1001" />);
  const decision = await region("Decision");
  expect(within(decision).getByText("Approve")).toBeDefined();
  expect(within(decision).getByText("$420.00")).toBeDefined();
  expect(within(decision).getByText("The delay was covered.")).toBeDefined();
  expect(within(decision).getByText("Section 3. Trip Delay")).toBeDefined();
  expect(within(decision).getByText("Paid $420.00")).toBeDefined();
  expect(screen.getByText("Decided")).toBeDefined();
});

it("shows an approval that waits for sign-off, and its refused payment", async () => {
  serve(
    backend(
      claim({
        status: "awaiting_signoff",
        decision: "approve",
        payout: 3800,
        reasons: "Covered.",
        policy_section: "Section 2",
      }),
      [
        step(
          "tool_result",
          "Refused (403): A payout over $1,000.00 needs a handler's sign-off",
        ),
      ],
    ),
  );
  render(<ClaimPage claimId="CLM-1001" />);
  const decision = await region("Decision");
  expect(within(decision).getByText("$3,800.00")).toBeDefined();
  expect(
    within(decision).getByText("Payment held for a handler's sign-off"),
  ).toBeDefined();
  expect(screen.getByText("Waiting for sign-off")).toBeDefined();
  expect(
    await screen.findByText(
      "Refused (403): A payout over $1,000.00 needs a handler's sign-off",
    ),
  ).toBeDefined();
});

it("shows an approval not paid yet, and a decline with no payment", async () => {
  const approved = {
    decision: "approve",
    payout: 420,
    reasons: "Covered.",
  } as const;
  serve(backend(claim({ status: "decided", ...approved })));
  const { unmount } = render(<ClaimPage claimId="CLM-1001" />);
  expect(await screen.findByText("Not paid yet")).toBeDefined();
  unmount();

  serve(
    backend(
      claim({
        status: "decided",
        decision: "decline",
        payout: 0,
        reasons: "No.",
      }),
    ),
  );
  render(<ClaimPage claimId="CLM-1001" />);
  const decision = await region("Decision");
  expect(within(decision).getByText("Decline")).toBeDefined();
  expect(decision.textContent).not.toContain("$0.00");
  expect(decision.textContent).not.toContain("Paid");
});

it("says when there is no such claim", async () => {
  serve({});
  render(<ClaimPage claimId="CLM-9999" />);
  expect(await screen.findByText("There is no claim CLM-9999.")).toBeDefined();
});
