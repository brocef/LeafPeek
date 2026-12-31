// The real program's files, `Keeping` and `Pair` with both storages of a real browser: after each of 200 saves each copy holds what the program has, and only what has changed was put (tests/reader_page/chain-worker.js).
import assert from "node:assert/strict";
import { test } from "node:test";
import { filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, played, reader, script, triedReader } from "./page.mjs";

const skip = noBrowser() || noLibrary() || noReader(), LIMIT = 300; // seconds for all of it
const MOST = 1_048_576; // bytes that may be handed over at once
const PAGE = `const worker = new Worker("/reader/1-0/chain-worker.js", { type: "module" });
worker.onmessage = ({ data: { step: next, told, failed } }) => (next ? step(next) : fetch(told ? "/told" : "/failed", { method: "POST", body: JSON.stringify(told ?? failed) }));
worker.onerror = ({ message }) => fetch("/failed", { method: "POST", body: JSON.stringify(message) });`;

test("the program that is given out has no function for this test", { skip }, async () => {
  const names = async ({ files }) => WebAssembly.Module.exports(await WebAssembly.compile(files["leafpeek.wasm"])).map(({ name }) => name).filter((name) => name.startsWith("page_"));
  const given = await names(reader());
  assert.ok(given.length > 5 && !given.includes("page_tried"));
  assert.deepEqual((await names(triedReader())).filter((name) => !given.includes(name)), ["page_tried"]);
});

test("after each of 200 saves both copies hold what the program has, and only what has changed was put", { skip }, async (t) => {
  const inside = { "leafpeek.wasm": triedReader().files["leafpeek.wasm"], "chain-worker.js": script("chain-worker.js"), "whole-files.mjs": script("whole-files.mjs"), ...filesOf("lib/") };
  const files = Object.fromEntries(Object.entries(inside).map(([name, data]) => [`reader/1-0/${name}`, data]));
  const { saves, partial, wrong, boundary, most, again } = await played(t, { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), "page.js": PAGE, ...files }, folderFor(t), LIMIT);
  assert.deepEqual(wrong, []); // each with its save, what was done before it, and what is wrong with it
  assert.equal(saves, 200);
  assert.ok(partial > 100, `${partial} saves had a file of which only some parts were put`);
  assert.deepEqual(boundary, [[2, 5], [2]]);
  for (const [where, bytes] of Object.entries(most)) assert.ok(bytes > 0 && bytes <= MOST, `${where}: ${bytes}`);
  assert.deepEqual(again, { state: "on", same: true, puts: 0 }); // the next visit has the same files, and saves nothing of them anew
});
