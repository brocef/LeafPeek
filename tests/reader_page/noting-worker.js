// LeafPeek's reader, which notes for the test's page when it gets its part and lets it go, and when each save begins and ends.
import "./worker.js";

const channel = new BroadcastChannel("notes"), who = crypto.randomUUID();
/** The clock is the same for all workers of a browser. */
const note = (what) => channel.postMessage({ who, what, at: performance.timeOrigin + performance.now() });

const { request } = LockManager.prototype, { transaction } = IDBDatabase.prototype;
LockManager.prototype.request = function (name, ...given) {
  const then = given.pop();
  return request.call(this, name, ...given, !name.startsWith("leafpeek:") ? then : async (lock) => {
    note("got");
    await then(lock);
    note("frees");
  });
};
IDBDatabase.prototype.transaction = function (stores, mode, ...given) {
  const change = transaction.call(this, stores, mode, ...given);
  if (mode === "readwrite") {
    note("saves");
    for (const end of ["complete", "abort"]) change.addEventListener(end, () => note("saved"));
  }
  return change;
};
