import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";

function subscribe(listener: () => void) {
  window.addEventListener("hashchange", listener);
  return () => window.removeEventListener("hashchange", listener);
}

/** The path after `#/`, split on slashes. Enough routing for four pages. */
export function useRoute(): string[] {
  const hash = useSyncExternalStore(subscribe, () => window.location.hash);
  return hash.replace(/^#\/?/, "").split("/").filter(Boolean);
}

type Task<T> = { data: T | null; error: string | null; busy: boolean };

/** Runs one request at a time and ignores the answer to any request that was replaced. */
export function useTask<T>() {
  const [task, setTask] = useState<Task<T>>({ data: null, error: null, busy: false });
  const latest = useRef(0);

  const run = useCallback(async (work: () => Promise<T>): Promise<T | null> => {
    const mine = ++latest.current;
    setTask((t) => ({ ...t, error: null, busy: true }));
    try {
      const data = await work();
      if (mine !== latest.current) return null;
      setTask({ data, error: null, busy: false });
      return data;
    } catch (error) {
      if (mine === latest.current) {
        const message = error instanceof Error ? error.message : "Something went wrong.";
        setTask({ data: null, error: message, busy: false });
      }
      return null;
    }
  }, []);

  const clear = useCallback(() => {
    latest.current++;
    setTask({ data: null, error: null, busy: false });
  }, []);

  return { ...task, run, clear };
}

/** Loads once when the page opens, and again when `key` changes. */
export function useLoad<T>(load: () => Promise<T>, key = "") {
  const { run, ...task } = useTask<T>();
  const loader = useRef(load);
  loader.current = load;
  useEffect(() => {
    void run(() => loader.current());
  }, [run, key]);
  return task;
}
