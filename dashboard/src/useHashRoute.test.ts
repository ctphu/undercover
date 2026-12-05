import { renderHook, waitFor } from "@testing-library/react";
import { expect, it } from "vitest";
import { parseRoute, useHashRoute } from "./useHashRoute";

it("reads each page from the hash", () => {
  expect(parseRoute("")).toEqual({ page: "queue" });
  expect(parseRoute("#/")).toEqual({ page: "queue" });
  expect(parseRoute("#/claims/CLM-1001")).toEqual({
    page: "claim",
    claimId: "CLM-1001",
  });
  expect(parseRoute("#/instructions")).toEqual({ page: "instructions" });
  expect(parseRoute("#/claims/")).toEqual({ page: "queue" });
});

it("follows the hash as it changes", async () => {
  const { result } = renderHook(() => useHashRoute());
  expect(result.current).toEqual({ page: "queue" });
  window.location.hash = "#/instructions";
  await waitFor(() => {
    expect(result.current).toEqual({ page: "instructions" });
  });
});
