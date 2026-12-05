import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { ClaimPage } from "./ClaimPage";
import { claim, serve } from "./test/fakes";

it("shows the claim's id, state and summary", async () => {
  serve({ "/api/claims/CLM-1001": claim() });
  render(<ClaimPage claimId="CLM-1001" />);
  expect(screen.getByText("Loading the claim…")).toBeDefined();
  expect(
    await screen.findByRole("heading", { name: "CLM-1001" }),
  ).toBeDefined();
  expect(screen.getByText("Waiting")).toBeDefined();
  expect(screen.getByText("Flight home canceled by the airline")).toBeDefined();
});

it("says when there is no such claim", async () => {
  serve({});
  render(<ClaimPage claimId="CLM-9999" />);
  expect(await screen.findByText("There is no claim CLM-9999.")).toBeDefined();
});
