// LeafPeek's reader for development, for report.mjs, with a clock around what it does in one go. Nothing of the reader is changed.
import "./worker.js";

const now = () => performance.now(), channel = new BroadcastChannel("report"), PICTURE = 1_000_000; // bytes that only a request with a picture has
let steps = [], step = null, sent = [];

/** What the worker does without a pause is one step, which ends where the browser can give it something else. */
const over = new MessageChannel();
const closes = () => {
  if (step) steps.push({ ...step, took: now() - step.from });
  step = null;
};
over.port1.onmessage = closes;
function within(name, real) {
  return (...given) => {
    if (!step) {
      step = { from: now(), reads: false, takes: false };
      over.port2.postMessage(null);
    }
    const answer = real(...given);
    step.reads ||= /^page_picture(_copied|_as_it_is)?$/.test(name);
    step.takes ||= name === "page_handed_out" && answer > PICTURE;
    return answer;
  };
}

const { Instance } = WebAssembly;
WebAssembly.Instance = class {
  constructor(...given) {
    this.exports = Object.fromEntries(Object.entries(new Instance(...given).exports).map(([name, its]) => [name, typeof its === "function" ? within(name, its) : its]));
  }
};

/** A picture goes off in a later step, in which LeafPeek's program does nothing. The browser copies it before it gives the worker back. */
const { fetch } = globalThis;
globalThis.fetch = (address, how) => {
  const from = now(), answer = fetch(address, how);
  if (how?.body?.byteLength > PICTURE) sent.push(now() - from);
  return answer;
};

/** Gives what was done since it was last asked. */
channel.onmessage = () => {
  closes(); // the browser can give it this question before the step's own message
  channel.postMessage({ steps, sent });
  [steps, sent] = [[], []];
};
