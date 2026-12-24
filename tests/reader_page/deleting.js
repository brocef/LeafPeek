// Deletes what is kept in a real browser while workers use it, and tells the test's server what was there before and after.
import { deleteKept, keptParts, openStore } from "/lib/store.js";

function worker(what) {
  const one = new Worker("/deleting-worker.js", { type: "module" }), said = [], waiting = [];
  one.onmessage = ({ data }) => { said.push(data); waiting.splice(0).forEach((go) => go()); };
  one.postMessage(what);
  return { end: () => one.terminate(), hears: async (count) => { while (said.length < count) await new Promise((go) => waiting.push(go)); return said[count - 1]; } };
}
const parts = async () => (await keptParts()).sort((one, two) => (one.part < two.part ? -1 : 1));

async function whileItSaves() {
  const one = worker({ part: "saves", hangs: false });
  await one.hears(1);
  await deleteKept("saves");
  const lost = await one.hears(2); // after 5 more saves that it tried
  one.end();
  return { lost, after: (await parts()).filter(({ part }) => part === "saves") };
}

async function whileOneHangs() {
  const one = worker({ part: "hangs", hangs: true });
  await one.hears(1);
  let gone = false;
  const deleted = deleteKept("hangs").then(() => (gone = true));
  await deleteKept("another"); // of which there is none: the browser had time to answer
  const before = gone;
  one.end();
  await deleted;
  return { before, after: (await parts()).filter(({ part }) => part === "hangs") };
}

/** Two parts, one of them without a save, beside a database of somebody else's. */
async function whatThereIs() {
  const [none, store, empty] = [await parts(), await openStore("two files"), await openStore("empty")];
  await new Promise((done, fail) => Object.assign(indexedDB.open("other"), { onsuccess: ({ target }) => { target.result.close(); done(); }, onerror: fail }));
  await store.save(new Map([["a", new Uint8Array(3)], ["b", new Uint8Array(4)]]), [], { format: 1, savedAt: 1, files: new Map([["a", 3], ["b", 4]]) });
  const both = await parts();
  await Promise.all([deleteKept("two files"), deleteKept("empty")]);
  return { none, both, after: await parts(), lost: [store.lost(), empty.lost()], others: (await indexedDB.databases()).map(({ name }) => name) };
}

try {
  const there = await whatThereIs();
  const [saves, hangs] = await Promise.all([whileItSaves(), whileOneHangs()]);
  await fetch("/told", { method: "POST", body: JSON.stringify({ there, saves, hangs }) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error)) });
}
