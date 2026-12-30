// The page's side of the tests of plugins that run shut in. `BrowserReader` makes and removes the frames as on any page.
import { BrowserReader } from "/lib/reader/reader.js";

/** A reader whose worker is plugins-worker.js. */
export function readerForPlugins() {
  let worker;
  const told = [], waiting = new Set();
  const reader = new BrowserReader("/reader/1-0/worker.js", {}, (address) => {
    worker = new Worker(address, { type: "module" });
    worker.addEventListener("message", ({ data }) => { if (data.type === "told") { told.push(data); for (const look of [...waiting]) look(); } });
    return worker;
  });
  /** The next thing of this kind that is told of a plugin, or fails once it broke or ended otherwise. */
  const next = (name, ...kinds) => new Promise((settle, fail) => {
    const look = () => {
      const at = told.findIndex((one) => one.name === name && [...kinds, "broke", "ended", "failed"].includes(one.what));
      if (at < 0) return;
      waiting.delete(look);
      const [one] = told.splice(at, 1);
      if (kinds.includes(one.what)) settle(one.how);
      else fail(new Error(`${name} ${one.what}: ${JSON.stringify(one.how)}`));
    };
    waiting.add(look);
    look();
  });
  return { reader, told, next, does: (what, how = {}) => worker.postMessage({ do: what, ...how }) };
}
export const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
export const text = async (address) => (await fetch(address)).text();
