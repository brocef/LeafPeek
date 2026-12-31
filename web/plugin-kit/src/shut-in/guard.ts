// The guard: a worker of LeafPeek's that makes the plugin's worker, and stands between it and the reader. What it refuses never reaches the reader's process (docs/browser-reader.md, "How a plugin is shut in").
//
// It trusts nothing that comes from the plugin's worker. What arrives there is the browser's own copy of what was sent: without the plugin's prototypes, and with values in the place of its getters. So looking at it runs
// none of the plugin's code. Nothing is passed on but texts, and the guard's own words to the reader are objects, so a plugin cannot speak for it.
import { Allowed, GUARD_COUNTS_OVER, type Why } from "../../../library/src/reader/plugins/allowed.js";
import { type Handed, type OfGuard, type Question, tablesOf } from "../../../library/src/reader/plugins/handed.js";
import { type Browser, type Heard, type MadeWorker, type Port, workerFrom } from "./browser.js";

/** @param worker the plugin's, or null for a guard alone, which only answers questions */
export function guard(reader: Port, worker: MadeWorker | null, now: () => number): void {
  const allowed = new Allowed(GUARD_COUNTS_OVER, now);
  const tell = (said: OfGuard): void => reader.postMessage(said);
  let over = false;
  const stop = (): void => {
    over = true;
    worker?.terminate();
  };
  const end = (why: Why): void => {
    if (over) return;
    stop();
    tell({ ended: why });
  };
  if (worker) {
    worker.onmessage = ({ data, ports }) => {
      if (over) return; // what was on its way when it was ended
      const why = allowed.refuses(data, ports.length);
      if (why !== null) return end(why);
      reader.postMessage(data);
      if (allowed.ready === "failed") stop();
    };
    worker.onmessageerror = () => end("it sent something that is no text");
    // The kit catches every error of a plugin. So here one comes only where the kit itself does not run, or was gone around
    worker.onerror = (event) => {
      event.preventDefault(); // else it goes on to the frame and into the browser's console, with the plugin's words
      end("its worker broke");
    };
  }
  reader.onmessage = ({ data }) => {
    if (typeof data !== "string") tell({ answer: (data as Question).ask });
    else if (!over) worker?.postMessage(data);
  };
}

/** Waits for what the frame hands over, once. */
export function guardIn(scope: Browser & { onmessage: ((event: Heard) => void) | null }): void {
  scope.onmessage = ({ data, ports }) => {
    scope.onmessage = null;
    const plugin = data as Handed["plugin"], worker = plugin && workerFrom(scope, plugin.kit, "LeafPeek plugin");
    guard(ports[0] as Port, worker, () => scope.performance.now());
    worker?.postMessage(plugin!.given, tablesOf(plugin!.given));
  };
}
