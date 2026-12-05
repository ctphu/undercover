import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";
import { InstructionsPage } from "./InstructionsPage";
import { serve } from "./test/fakes";

it("shows the agent's instructions, read only", async () => {
  serve({
    "/api/instructions": { text: "# The UnderCover Agent\n\n# Policy Wording" },
  });
  render(<InstructionsPage />);
  expect(screen.getByText("Loading the instructions…")).toBeDefined();
  const text = await screen.findByText(/# The UnderCover Agent/);
  expect(text.tagName).toBe("PRE");
  expect(text.textContent).toContain("# Policy Wording");
  expect(screen.getByText(/Read only/)).toBeDefined();
  expect(screen.queryByRole("textbox")).toBeNull();
});
