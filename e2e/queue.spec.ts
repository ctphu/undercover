import { expect, test } from "@playwright/test";

test("the queue lists the claims in order with where each stands", async ({
  page,
}) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Claims queue" }),
  ).toBeVisible();
  const rows = page.getByRole("row");
  await expect(rows).toHaveCount(26);
  await expect(rows.nth(1)).toContainText("CLM-1001");
  await expect(rows.nth(25)).toContainText("CLM-1025");
  const last = page.getByRole("row", { name: /CLM-1025/ });
  await expect(last).toContainText("Waiting");
  await expect(last).toContainText("$71.00");
});

test("the tiles count the claims in each state", async ({ page, request }) => {
  const claims = (await (await request.get("/api/claims")).json()) as {
    status: string;
  }[];
  const waiting = claims.filter((claim) => claim.status === "waiting").length;
  await page.goto("/");
  const tile = page.getByRole("group", { name: "Waiting", exact: true });
  await expect(tile).toContainText(String(waiting));
});

test("a claim opens from the queue", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("link", { name: "CLM-1002" }).click();
  await expect(page).toHaveURL(/#\/claims\/CLM-1002$/);
  await expect(page.getByRole("heading", { name: "CLM-1002" })).toBeVisible();
});
