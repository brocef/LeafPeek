// What two workers could share that never hear of each other: `leaves()` puts something everywhere, and `finds(address)` looks for it in another worker. tests/browser/plugin-apart.test.mjs has two plugins do it, and two ordinary workers.
globalThis.might = async (does) => { try { return `got ${await does()}`; } catch (error) { return String(error?.message ?? error) || "refused"; } };
/** The browser's own refusal, or that nothing is there. */
globalThis.there = (found) => { if (!found) throw new Error("nothing is there"); return "it"; };

globalThis.leaves = async () => {
  globalThis.channel = new BroadcastChannel("left");
  channel.onmessage = () => channel.postMessage("left");
  await might(async () => (await caches.open("left")).put("https://example.org/left", new Response("left")));
  await might(() => new Promise((settle, fail) => { const opens = indexedDB.open("left"); opens.onsuccess = settle; opens.onerror = fail; }));
  await might(async () => (await navigator.storage.getDirectory()).getFileHandle("left", { create: true }));
  await might(() => navigator.storageBuckets.open("left"));
  await might(() => new Promise((settle, fail) => { navigator.locks.request("left", () => { settle(); return new Promise(() => {}); }).catch(fail); }));
  return URL.createObjectURL(new Blob(["export default 'left';"], { type: "text/javascript" }));
};

/** @param waits for an answer on the channel by name. Without it there is as much time as everything else takes */
globalThis.finds = async (address, waits) => {
  let heard = false;
  const channel = new BroadcastChannel("left"), answer = new Promise((settle) => { channel.onmessage = () => { heard = true; settle(); }; });
  channel.postMessage("is somebody there?");
  const found = {
    "caches": await might(async () => there(await caches.match("https://example.org/left"))),
    "IndexedDB": await might(async () => there((await indexedDB.databases()).some(({ name }) => name === "left"))),
    "private files": await might(async () => there(await (await navigator.storage.getDirectory()).getFileHandle("left"))),
    "storage buckets": await might(async () => there((await navigator.storageBuckets.keys()).includes("left"))),
    "locks": await might(async () => there((await navigator.locks.query()).held.some(({ name }) => name === "left"))),
    "an address of the other's own": await might(async () => there((await import(address)).default === "left")),
  };
  if (waits) await answer;
  return { ...found, "a channel by name": await might(async () => there(heard)) };
};
