// Asking the Python host for the look (/look.json) each second until it answers, so a page opened before LeafPeek starts
// recovers by itself. After 3 failures in a row the page is drawn with no marks (readLook({})), since words carry every state,
// and asking goes on: the first good answer replaces it. A look.json that is JSON but cannot be read gives no marks, never an
// error.
import { readLook, type Look } from "@leafpeek/web";

export const EVERY = 1000; // milliseconds between two tries
export const FAILURES_BEFORE_NONE = 3;

export interface LookClock {
  setTimeout(run: () => void, ms: number): unknown;
  clearTimeout(timer: unknown): void;
}

/** Calls `found` with each look worth drawing with; gives back a function that stops asking. */
export function fetchLook(found: (look: Look) => void, fetcher: typeof fetch, clock: LookClock, address = "/look.json"): () => void {
  let failures = 0;
  let timer: unknown = null;
  let stopped = false;
  const ask = async () => {
    if (stopped) return;
    let json: unknown;
    let ok = false;
    try {
      const answer = await fetcher(address, { cache: "no-store" });
      if (answer.status === 200) {
        json = JSON.parse(await answer.text());
        ok = true;
      }
    } catch {
      ok = false; // no answer, or text that is not JSON
    }
    if (stopped) return;
    if (ok) {
      found(readLook(json));
      return;
    }
    failures += 1;
    if (failures === FAILURES_BEFORE_NONE) found(readLook({}));
    timer = clock.setTimeout(() => void ask(), EVERY);
  };
  void ask();
  return () => {
    stopped = true;
    clock.clearTimeout(timer);
  };
}
