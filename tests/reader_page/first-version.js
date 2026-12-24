// Writes as the site's first version did, which knew one copy only and was online from 2026-12-23: by hand, since the library of today no longer does.

/** One save with all these files, in the browser's usual storage. */
export async function savesInOneCopy(part, savedAt, files) {
  const opening = indexedDB.open(`leafpeek:${part}`, 1);
  opening.onupgradeneeded = () => opening.result.createObjectStore("files");
  await new Promise((done, fail) => Object.assign(opening, { onsuccess: done, onerror: fail }));
  const change = opening.result.transaction("files", "readwrite", { durability: "strict" }), there = change.objectStore("files");
  for (const [path, bytes] of Object.entries(files)) there.put(bytes, path);
  there.put({ format: 1, savedAt, files: new Map(Object.entries(files).map(([path, { length }]) => [path, length])) }, "/list");
  await new Promise((done, fail) => Object.assign(change, { oncomplete: done, onabort: fail }));
  opening.result.close();
}

/** What its button did: this one database, and the mark in the page's `localStorage`, which a worker does not see. */
export const deletesInOneCopy = (part) => new Promise((done, fail) => Object.assign(indexedDB.deleteDatabase(`leafpeek:${part}`), { onsuccess: done, onerror: fail }));
