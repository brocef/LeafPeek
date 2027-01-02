// The one script of a plugin's frame. What it does, it does once: it takes the one message that it waits for from the page that holds the frame, and makes the guard. It listens to nothing that comes from the guard or the plugin, since more
// is possible in a document than in a worker: WebRTC gets past the policy from here, and a document can lead itself to another address.
import { type Handed, bytesOf } from "../../../library/src/reader/plugins/handed.js";
import { type Browser, type Heard, type Port, workerFrom } from "./browser.js";

/** Whether this is what the frame waits for: the scripts, and one channel. Something else in the page, such as an extension of the browser, may send its windows other messages. */
function isHanded(data: unknown, ports: readonly unknown[]): data is Handed {
  const { guard, plugin } = (data ?? {}) as Partial<Handed>, { tables, store }: { tables?: unknown; store?: unknown } = plugin?.given ?? {};
  return ports.length === 1 && typeof guard === "string" && (plugin === null || (plugin?.kit instanceof ArrayBuffer && typeof tables === "object" && tables !== null && [...Object.values(tables), ...(store === undefined ? [] : [store])].every((one) => one instanceof ArrayBuffer)));
}

type FromAWindow = Heard & { source: unknown };

export interface Frame extends Browser {
  /** "null" where the browser gave the frame an origin that belongs to no site. */
  origin: string;
  parent: { postMessage(message: string, to: string): void };
  addEventListener(kind: "message", hears: (event: FromAWindow) => void): void;
  removeEventListener(kind: "message", hears: (event: FromAWindow) => void): void;
}

export function frame(window: Frame): void {
  // With the site's own origin a plugin would have all that the site has. That can only be where a page made the frame without `sandbox` and the server sent the file without its policy
  if (window.origin !== "null") return;
  const { parent } = window;
  const hear = ({ source, data, ports }: FromAWindow): void => {
    if (source !== parent || !isHanded(data, ports)) return;
    window.removeEventListener("message", hear);
    workerFrom(window, data.guard, "LeafPeek's guard").postMessage(data.plugin, [ports[0] as Port, ...bytesOf(data.plugin)]);
  };
  window.addEventListener("message", hear);
  parent.postMessage("ready", "*"); // it holds nothing, so whoever holds the frame may know it
}
