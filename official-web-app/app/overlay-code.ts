// The one-time code with which LeafPeek's overlay has this browser open the site, or that the player pasted on the page about the overlay. It lies here, in the page's memory alone, until the overlay has taken it or the page drops it.
import { takeCodes } from "@leafpeek/web/overlay";
import { HANDED_OVER } from "./early.ts";

let code: string | null = null;
const listeners = new Set<() => void>();

function set(next: string | null): void {
  code = next;
  for (const listener of [...listeners]) listener();
}

export const codes = {
  current: (): string | null => code,
  /** The player has pasted it. It takes the place of the one before. */
  put: (pasted: string): void => set(pasted),
  drop: (): void => { if (code !== null) set(null); },
  /** Calls the listener after each change; gives back what stops it. */
  subscribe: (listener: () => void): (() => void) => {
    listeners.add(listener);
    return () => void listeners.delete(listener);
  },
};

if (typeof window !== "undefined") { // the server loads this file too
  const early = window as { [HANDED_OVER]?: string };
  code = early[HANDED_OVER] ?? null;
  delete early[HANDED_OVER];
  takeCodes(set); // before the listeners of the pages, which are added as they are drawn
}
