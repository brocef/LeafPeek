// The reader's log for its page: what the worker writes into the browser's console, by whatever part of it, also goes to the page.
import type { FromReader } from "./messages.js";

const HOWS = ["log", "warn", "error"] as const;

/** An error's stack begins with its message in Chrome and Edge, the browsers that can share a window. */
const written = (said: unknown): string => (said instanceof Error ? (said.stack ?? String(said)) : String(said));

/** Puts a function around each of the console's three, which calls the real one and then tells the page. */
export function tellLines(to: Pick<Console, (typeof HOWS)[number]>, tell: (message: FromReader) => void): void {
  for (const how of HOWS) {
    const real = to[how].bind(to);
    to[how] = (...said: unknown[]) => {
      real(...said);
      tell({ type: "line", how, text: said.map(written).join(" ") });
    };
  }
}
