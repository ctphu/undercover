import { act, renderHook } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { POLL_MS, usePolling } from "./usePolling";

it("loads at once, then again on each interval, and stops when gone", async () => {
  vi.useFakeTimers();
  const load = vi
    .fn<() => Promise<number>>()
    .mockResolvedValueOnce(1)
    .mockRejectedValueOnce(new Error("offline"))
    .mockResolvedValue(3);
  const { result, unmount } = renderHook(() => usePolling(load));

  await act(() => vi.advanceTimersByTimeAsync(0));
  expect(result.current).toEqual({ data: 1, failed: false });

  await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
  expect(result.current).toEqual({ data: 1, failed: true });

  await act(() => vi.advanceTimersByTimeAsync(POLL_MS));
  expect(result.current).toEqual({ data: 3, failed: false });

  unmount();
  await vi.advanceTimersByTimeAsync(POLL_MS * 3);
  expect(load).toHaveBeenCalledTimes(3);
});
