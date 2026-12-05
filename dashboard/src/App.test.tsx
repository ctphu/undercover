import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { App } from "./App";
import { claim, serve, summary } from "./test/fakes";

const backend = {
  "/api/health": { status: "ok" },
  "/api/claims": [summary()],
  "/api/claims/CLM-1001": claim(),
  "/api/claims/CLM-1001/steps": [],
  "/api/instructions": { text: "# The UnderCover Agent" },
};

it("opens on the queue", async () => {
  serve(backend);
  render(<App />);
  expect(
    await screen.findByRole("heading", { name: "Claims queue" }),
  ).toBeDefined();
  expect(
    screen.getByRole("link", { name: "Queue" }).getAttribute("aria-current"),
  ).toBe("page");
});

it("shows the agent's instructions", async () => {
  serve(backend);
  window.location.hash = "#/instructions";
  render(<App />);
  expect(
    await screen.findByRole("heading", { name: "Agent instructions" }),
  ).toBeDefined();
  expect(
    screen
      .getByRole("link", { name: "Agent instructions" })
      .getAttribute("aria-current"),
  ).toBe("page");
});

it("shows a claim", async () => {
  serve(backend);
  window.location.hash = "#/claims/CLM-1001";
  render(<App />);
  expect(
    await screen.findByRole("heading", { name: "CLM-1001" }),
  ).toBeDefined();
});

it("says when the backend isn't responding", async () => {
  serve({});
  render(<App />);
  expect((await screen.findByRole("alert")).textContent).toContain(
    "The backend isn't responding",
  );
});

it("has no notice while the backend is up", async () => {
  serve(backend);
  render(<App />);
  await screen.findByRole("heading", { name: "Claims queue" });
  expect(screen.queryByRole("alert")).toBeNull();
});
