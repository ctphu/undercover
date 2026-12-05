import { expect, test } from "@playwright/test";

function decision(payout: number) {
  return {
    decision: "approve",
    payout,
    reasons: "The airline canceled the flight for a crew problem.",
    policy_section: "Section 3. Trip Delay",
  };
}

test("a claim shows the agent's steps as it works, then its decision", async ({
  page,
  request,
}) => {
  await page.goto("/#/claims/CLM-1001");
  await expect(page.getByText("No decision yet")).toBeVisible();
  await expect(
    page.getByText("The agent hasn't started on this claim."),
  ).toBeVisible();

  const thread = { thread_id: "e2e-1" };
  await request.post("/api/claims/CLM-1001/start", { data: thread });
  await request.post("/api/claims/CLM-1001/steps", {
    data: {
      ...thread,
      kind: "tool_call",
      content: 'get_policy {"policy_id": "POL-2001"}',
    },
  });
  await expect(page.getByText("In progress", { exact: true })).toBeVisible();
  await expect(page.getByText("Reads the policy")).toBeVisible();

  await request.post("/api/claims/CLM-1001/decision", {
    data: decision(420),
  });
  await request.post("/api/claims/CLM-1001/payment", { data: { amount: 420 } });
  const panel = page.getByRole("region", { name: "Decision" });
  await expect(panel).toContainText("Approve");
  await expect(panel).toContainText("$420.00");
  await expect(panel).toContainText("crew problem");
  await expect(panel).toContainText("Section 3. Trip Delay");
  await expect(panel).toContainText("Paid $420.00");
  await expect(page.getByText("Decided", { exact: true })).toBeVisible();
});

test("an approval over $1,000 waits for a handler's sign-off", async ({
  page,
  request,
}) => {
  await request.post("/api/claims/CLM-1003/start", {
    data: { thread_id: "e2e-2" },
  });
  await request.post("/api/claims/CLM-1003/decision", {
    data: decision(3800),
  });
  const payment = await request.post("/api/claims/CLM-1003/payment", {
    data: { amount: 3800 },
  });
  expect(payment.status()).toBe(403);

  await page.goto("/#/claims/CLM-1003");
  await expect(
    page.getByText("Waiting for sign-off", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByText("Payment held for a handler's sign-off"),
  ).toBeVisible();

  await page.goto("/");
  await expect(page.getByRole("row", { name: /CLM-1003/ })).toContainText(
    "Waiting for sign-off",
  );
});
