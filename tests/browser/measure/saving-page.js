// The page of saving.mjs. It is loaded anew for each visit, and visit.json says what is to be done.
import { BrowserReader } from "/lib/reader/index.js";
import { Pair } from "/lib/reader/pair.js";
import { copiesOf, cut } from "/lib/reader/store.js";
import { begun, PART, until } from "/reader-that-breaks.js";

const tell = (address, what) => fetch(address, { method: "POST", body: JSON.stringify(what) });
const channel = new BroadcastChannel("saving");
/** Asks the worker, and waits for its answer. */
const asks = (what) => new Promise((done, fail) => {
  channel.onmessage = ({ data }) => (data.failed ? fail(new Error(data.failed)) : done(data));
  channel.postMessage(what);
});

try {
  const { what, path, parts, saves } = await (await fetch("/visit.json")).json();
  if (what === "fill") {
    const bytes = new Uint8Array(await (await fetch("/reader/1-0/database")).arrayBuffer()), store = await new Pair(copiesOf(PART)).open();
    await store.save(new Map([[path, cut(bytes)]]), [], { format: 2, savedAt: 1, files: new Map([[path, bytes.length]]) });
    store.close();
    await tell("/told", { bytes: bytes.length });
  } else {
    let reader;
    if (what === "open") {
      reader = new BrowserReader("/reader/1-0/saving-worker.js", { keep: PART });
      await until(reader, ({ stage, why }) => { if (stage === "failed") throw new Error(why); return stage === "ready"; });
    } else {
      ({ reader } = await begun("saving-worker.js"));
      await reader.connection.send({ type: "setting", owner: "core", name: "pictures_per_second", value: 4 });
    }
    const told = await asks({ asks: "opening" });
    if (what === "save") Object.assign(told, await asks({ asks: "saves", path, parts, saves }));
    const { state, why, bytes } = reader.current().keeping;
    // An orderly end, so that both copies have the last save. A browser that ends between the two leaves one behind, and the next visit would write that one whole in the middle of what is measured
    const refused = await reader.finish(), counts = await Promise.all(copiesOf(PART).map(async (copy) => {
      const store = await copy.find(), { count } = await store.list();
      store.close();
      return count;
    }));
    if (refused !== null || counts[0] !== counts[1]) throw new Error(`the visit left the two copies at the saves ${counts.join(" and ")}: ${refused}`);
    await tell("/told", { ...told, keeping: { state, why, bytes } });
  }
} catch (error) {
  await tell("/failed", String(error?.stack ?? error));
}
