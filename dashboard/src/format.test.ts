import { expect, it } from "vitest";
import { formatDate, formatMoney, formatName, formatTime } from "./format";

it("formats money in US dollars", () => {
  expect(formatMoney(1250)).toBe("$1,250.00");
  expect(formatMoney(0)).toBe("$0.00");
});

it("formats a date as it was given", () => {
  expect(formatDate("2026-06-24")).toBe("Jun 24, 2026");
});

it("formats a time to the second", () => {
  expect(formatTime("2026-12-05T15:02:30+00:00")).toMatch(/\d{1,2}:\d{2}:30/);
});

it("turns a code into a name", () => {
  expect(formatName("trip_delay")).toBe("Trip delay");
  expect(formatName("baggage")).toBe("Baggage");
});
