import { render, screen, within } from "@testing-library/react";
import { expect, it } from "vitest";
import { QueuePage } from "./QueuePage";
import { serve, summary } from "./test/fakes";

const claims = [
  summary({
    status: "decided",
    decision: "approve",
    payout: 420,
  }),
  summary({
    claim_id: "CLM-1002",
    customer_name: "Tom Okafor",
    claim_type: "baggage",
    amount_claimed: 1150,
    status: "awaiting_signoff",
    decision: "approve",
    payout: 1100,
  }),
  summary({
    claim_id: "CLM-1003",
    status: "decided",
    decision: "decline",
    payout: 0,
  }),
  summary({ claim_id: "CLM-1004", status: "in_progress" }),
  summary({ claim_id: "CLM-1005" }),
];

it("counts the claims in each state", async () => {
  serve({ "/api/claims": claims });
  render(<QueuePage />);
  const tiles = await screen.findByRole("region", { name: "Claims by status" });
  const count = (name: string) =>
    within(within(tiles).getByRole("group", { name })).getByText(/^\d+$/)
      .textContent;
  expect(count("Waiting")).toBe("1");
  expect(count("In progress")).toBe("1");
  expect(count("Waiting for sign-off")).toBe("1");
  expect(count("Decided")).toBe("2");
});

it("lists the claims in queue order with their decisions", async () => {
  serve({ "/api/claims": claims });
  render(<QueuePage />);
  const rows = await screen.findAllByRole("row");
  expect(rows).toHaveLength(6);
  const [first, second, third] = rows.slice(1);
  expect(within(first).getByRole("link", { name: "CLM-1001" })).toHaveProperty(
    "hash",
    "#/claims/CLM-1001",
  );
  expect(first.textContent).toContain("Trip delay");
  expect(first.textContent).toContain("Jun 24, 2026");
  expect(first.textContent).toContain("Approve");
  expect(first.textContent).toContain("$420.00");
  expect(second.textContent).toContain("Tom Okafor");
  expect(second.textContent).toContain("$1,150.00");
  expect(second.textContent).toContain("Waiting for sign-off");
  expect(third.textContent).toContain("Decline");
  expect(third.textContent).not.toContain("$0.00");
});

it("says when the queue is loading", () => {
  serve({});
  render(<QueuePage />);
  expect(screen.getByText("Loading the queue…")).toBeDefined();
});
