// LeafPeek's reader, which the page can have broken (breaking-worker.js). It also tells the page when a save's list is put, and the most bytes of a file that were handed over at once.
import { most } from "./counted.js"; // before the program is made
import "./breaking-worker.js";

const channel = new BroadcastChannel("puts"), { put } = IDBObjectStore.prototype;
IDBObjectStore.prototype.put = function (value, key) {
  const request = put.call(this, value, key);
  if (key === "/list") channel.postMessage({ ...most });
  return request;
};
