// Deletes what is kept in a real browser while workers use it, and tells the test's server what was there before and after.
import { Pair } from "/lib/pair.js";
import { copiesOf, cut, deleteKept, keptParts } from "/lib/store.js";

function worker(what) {
  const one = new Worker("/deleting-worker.js", { type: "module" }), said = [], waiting = [];
  one.onmessage = ({ data }) => { said.push(data); waiting.splice(0).forEach((go) => go()); };
  one.postMessage(what);
  return { end: () => one.terminate(), hears: async (count) => { while (said.length < count) await new Promise((go) => waiting.push(go)); return said[count - 1]; } };
}
/** The names of the databases in the usual storage and in the bucket, asked of the browser itself. */
async function names() {
  const usual = await indexedDB.databases(), bucket = (await navigator.storageBuckets.keys()).includes("leafpeek-second") ? await navigator.storageBuckets.open("leafpeek-second") : null;
  return [usual, bucket ? await bucket.indexedDB.databases() : []].map((all) => all.map(({ name }) => name).sort());
}
const parts = async () => (await keptParts()).sort((one, two) => (one.part < two.part ? -1 : 1));

async function whileItSaves() {
  const one = worker({ part: "saves", hangs: false });
  await one.hears(1);
  await deleteKept("saves");
  const lost = await one.hears(2); // after 5 more saves that it tried
  one.end();
  return { lost, after: (await names()).flat().filter((name) => name === "leafpeek:saves") };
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
  return { before, after: (await names()).flat().filter((name) => name === "leafpeek:hangs") };
}

/** One part in both copies, one in each of them alone, and one without a save, beside a database of somebody else's. */
async function whatThereIs() {
  const none = await parts(), all = copiesOf("both"), stores = [await all[0].open(), await all[1].open(), await copiesOf("first only")[0].open(), await copiesOf("second only")[1].open()];
  const empty = await copiesOf("empty")[0].open();
  await new Promise((done, fail) => Object.assign(indexedDB.open("other"), { onsuccess: ({ target }) => { target.result.close(); done(); }, onerror: fail }));
  for (const store of stores) await store.save(new Map([["a", cut(new Uint8Array(3))], ["b", cut(new Uint8Array(4))]]), [], { format: 1, savedAt: 1, files: new Map([["a", 3], ["b", 4]]) });
  await all[0].remember(); // as a reader does after its first save; it is no part by itself
  const before = await parts();
  await Promise.all(before.map(({ part }) => deleteKept(part)));
  return { none, before, after: await parts(), lost: [...stores, empty].map((store) => store.lost()), names: await names() };
}

/** What is left when the browser is killed at the end of a deletion, before a copy or before the small database that says that the first one held something; and what the next start makes of that. */
async function whatIsLeftOver() {
  const ours = async () => (await names()).map((all) => all.filter((name) => name.endsWith(":cut off")));
  const store = await new Pair(copiesOf("cut off")).open();
  await store.save(new Map([["a", cut(new Uint8Array(3))]]), [], { format: 1, savedAt: 1, files: new Map([["a", 3]]) });
  store.close();
  const saved = await ours();
  await deleteKept("cut off", copiesOf("cut off").map((copy) => ({ ...copy, remove: async () => undefined })));
  const emptied = await ours(), lists = await Promise.all(copiesOf("cut off").map(async (copy) => {
    const store = await copy.find(), list = await store.list(), paths = await store.paths();
    store.close();
    return [list.files.size, paths.length];
  }));
  await deleteKept("cut off");
  await copiesOf("cut off")[0].remember();
  const only = await ours(), next = await new Pair(copiesOf("cut off")).open(), begins = await next.list();
  next.close();
  return { saved, emptied, lists, only, begins, after: await ours() };
}

try {
  const left = await whatIsLeftOver();
  await deleteKept("cut off");
  const there = await whatThereIs();
  const [saves, hangs] = await Promise.all([whileItSaves(), whileOneHangs()]);
  await fetch("/told", { method: "POST", body: JSON.stringify({ left, there, saves, hangs }) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error)) });
}
