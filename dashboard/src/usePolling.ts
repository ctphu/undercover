import { useEffect, useState } from "react";

export const POLL_MS = 2000;

export interface Polled<T> {
  data: T | undefined;
  failed: boolean;
}

export function usePolling<T>(load: () => Promise<T>): Polled<T> {
  const [polled, setPolled] = useState<Polled<T>>({
    data: undefined,
    failed: false,
  });

  useEffect(() => {
    let active = true;
    const refresh = () => {
      load().then(
        (data) => {
          if (active) setPolled({ data, failed: false });
        },
        () => {
          if (active) setPolled((last) => ({ ...last, failed: true }));
        },
      );
    };
    refresh();
    const timer = setInterval(refresh, POLL_MS);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [load]);

  return polled;
}
