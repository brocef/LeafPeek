// The guard: a worker of LeafPeek's that makes the plugin's worker, and stands between it and the reader. What it refuses never reaches the reader's process (docs/browser-reader.md, "How a plugin is shut in").
//
// It trusts nothing that comes from the plugin's worker. What arrives there is the browser's own copy of what was sent: without the plugin's prototypes, and with values in the place of its getters. So looking at it runs
// none of the plugin's code. Nothing is passed on but texts and the bytes of a file that a text has announced, and the guard's own words to the reader are other objects, so a plugin cannot speak for it.
import { Allowed, GUARD_COUNTS_OVER, type Why } from "../../../library/src/reader/plugins/allowed.js";
import { type FileAnswer, type HandOver, type Handed, type OfGuard, type Question, tablesOf } from "../../../library/src/reader/plugins/handed.js";
import { type Browser, type Heard, type MadeWorker, type Port, workerFrom } from "./browser.js";

/** @param worker the plugin's, or null for a guard alone, which only answers questions
 * @param room bytes that the plugin's files may have
 * @param most bytes with which its first write may have room. It asks the reader before it hands over more, so what has no room never leaves the plugins' process */
export function guard(reader: Port, worker: MadeWorker | null, now: () => number, room?: number, most = Infinity): void {
  const allowed = new Allowed(GUARD_COUNTS_OVER, now, room);
  const tell = (said: OfGuard, handedOver: ArrayBuffer[] = []): void => reader.postMessage(said, handedOver);
  /** A write for which there may be no room: its text, and its bytes once they have come. */
  let doubtful: { text: string; bytes: ArrayBuffer | null } | null = null;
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
      if (typeof data === "string" && allowed.awaits !== null && allowed.awaits > most) doubtful = { text: data, bytes: null };
      else if (typeof data !== "string" && doubtful) {
        doubtful.bytes = data as ArrayBuffer;
        tell({ holds: doubtful.text });
      } else reader.postMessage(data, typeof data === "string" ? [] : [data]);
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
    if (typeof data === "string") {
      if (!over) worker?.postMessage(data);
    } else if ("ask" in (data as object)) tell({ answer: (data as Question).ask });
    else if (over) return;
    else if ((data as HandOver).hand_over) {
      const bytes = doubtful?.bytes;
      doubtful = null;
      if (bytes) tell({ held: bytes }, [bytes]);
    } else {
      const { bytes } = data as FileAnswer;
      doubtful = null;
      most = (data as FileAnswer).most ?? most;
      allowed.answered();
      worker?.postMessage(data, bytes ? [bytes] : []);
    }
  };
}

/** Waits for what the frame hands over, once. */
export function guardIn(scope: Browser & { onmessage: ((event: Heard) => void) | null }): void {
  scope.onmessage = ({ data, ports }) => {
    scope.onmessage = null;
    const plugin = data as Handed["plugin"], worker = plugin && workerFrom(scope, plugin.kit, "LeafPeek plugin");
    guard(ports[0] as Port, worker, () => scope.performance.now(), plugin?.given.room, plugin?.given.most);
    worker?.postMessage(plugin!.given, tablesOf(plugin!.given));
  };
}
