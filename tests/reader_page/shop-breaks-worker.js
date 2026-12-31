// LeafPeek's reader, which the page can have broken (breaking-worker.js). It also tells the page when a save's list is put, whether into the first copy, and the most bytes of a file that were handed over at once.
import { most } from "./counted.js"; // before the program is made
import "./breaking-worker.js";

const channel = new BroadcastChannel("puts"), { put } = IDBObjectStore.prototype, { open } = IDBFactory.prototype;
const usual = new WeakSet(); // the databases in the site's usual storage, where the first copy lies. The second one has the same name in a bucket
IDBFactory.prototype.open = function (...given) {
  const opening = open.apply(this, given);
  if (this === indexedDB) opening.addEventListener("success", () => usual.add(opening.result));
  return opening;
};
IDBObjectStore.prototype.put = function (value, key) {
  const request = put.call(this, value, key);
  if (key === "/list") channel.postMessage({ first: usual.has(this.transaction.db), most: { ...most } });
  return request;
};
