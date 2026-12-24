// What the site's first version kept, which knew one copy only, and what the reader of today makes of it. The databases are written by hand here, as that version did: it was online from 2026-12-23.
import { Pair } from "/lib/pair.js";
import { copiesOf } from "/lib/store.js";

const PART = "of the first version", text = (bytes) => new TextDecoder().decode(bytes), bytes = (text) => new TextEncoder().encode(text);

/** One save of that version, with all files. */
async function saves(savedAt, files) {
  const opening = indexedDB.open(`leafpeek:${PART}`, 1);
  opening.onupgradeneeded = () => opening.result.createObjectStore("files");
  await new Promise((done, fail) => Object.assign(opening, { onsuccess: done, onerror: fail }));
  const change = opening.result.transaction("files", "readwrite", { durability: "strict" }), there = change.objectStore("files");
  for (const [path, what] of Object.entries(files)) there.put(bytes(what), path);
  there.put({ format: 1, savedAt, files: new Map(Object.entries(files).map(([path, what]) => [path, what.length])) }, "/list");
  await new Promise((done, fail) => Object.assign(change, { oncomplete: done, onabort: fail }));
  opening.result.close();
}
const all = async (store) => store && { count: (await store.list()).count ?? null, files: Object.fromEntries(await Promise.all((await store.paths()).sort().map(async (path) => [path, text(await store.read(path))]))) };
/** Each copy by itself. */
const copies = () => Promise.all(copiesOf(PART).map(async (copy) => {
  const store = await copy.find(), what = await all(store);
  store?.close();
  return what;
}));

/** A visit in which no file changes, as the reader makes it: the first save comes because a copy is behind. */
async function visit() {
  const store = await new Pair(copiesOf(PART)).open(), taken = await all(store), behind = store.behind(), list = await store.list();
  await store.save(new Map(), [], { ...list, savedAt: list.savedAt + 1 });
  store.close();
  return { taken, behind, copies: await copies() };
}

try {
  await saves(100, { "settings/core.yaml": "font: auto", "plugin-data/scans.sqlite3": "rows" });
  const before = await copies(), update = await visit(), quiet = await visit();
  await saves(200, { "settings/core.yaml": "font: mac", "plugin-data/scans.sqlite3": "more rows" }); // a tab that still has the old version
  await fetch("/told", { method: "POST", body: JSON.stringify({ before, update, quiet, back: await visit() }) });
} catch (error) {
  await fetch("/failed", { method: "POST", body: JSON.stringify(String(error?.stack ?? error)) });
}
