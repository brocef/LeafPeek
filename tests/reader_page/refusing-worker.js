// LeafPeek's reader, whose saves the test's page can have refused, as when the disk is full. It says each time that a file is handed to the browser.
import "./worker.js";

const channel = new BroadcastChannel("saves"), put = IDBObjectStore.prototype.put;
let refuses = false;
channel.onmessage = ({ data }) => {
  refuses = data;
  channel.postMessage("heard");
};
IDBObjectStore.prototype.put = function (...given) {
  if (refuses) throw new DOMException("a made-up full disk", "DataError");
  channel.postMessage("put");
  return put.apply(this, given);
};
