// LeafPeek's reader for database.mjs, with a clock around what it does for a plugin's database: each message about a file, from its coming until the browser can give the worker something else. Nothing of the reader is changed.
import "./shut-in-worker.js";

const now = () => performance.timeOrigin + performance.now(), channel = new BroadcastChannel("steps");
const hears = Object.getOwnPropertyDescriptor(MessagePort.prototype, "onmessage"), over = new MessageChannel();
let steps = [], from = null;
hears.set.call(over.port1, () => {
  if (from !== null) steps.push([from, now() - from]);
  from = null;
});
const isOfFile = (data) => (typeof data === "string" ? data.startsWith('{"type":"file"') : data instanceof ArrayBuffer || (typeof data === "object" && data !== null && ("holds" in data || "held" in data)));
Object.defineProperty(MessagePort.prototype, "onmessage", { ...hears, set(does) {
  hears.set.call(this, does && function (event) {
    if (from === null && isOfFile(event.data)) {
      from = now();
      over.port2.postMessage(null);
    }
    return does.call(this, event);
  });
} });
/** Gives all steps since it was last asked. */
channel.onmessage = () => {
  channel.postMessage(steps);
  steps = [];
};
