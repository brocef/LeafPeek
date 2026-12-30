// The pixels of a shared picture, fetched by the reader's own code (web/library/src/reader/pixels.ts) in a real browser from made-up frames of every format that it can hand over. Whatever way it chooses, and with the
// straight copy too, LeafPeek must get the very colours of a plain canvas.
import assert from "node:assert/strict";
import { test } from "node:test";
import { filesOf, folderFor, noBrowser, noLibrary, pageWith, played, scripts } from "./page.mjs";

const PAGE = `const worker = new Worker("/pixels-worker.js", { type: "module" });
worker.onmessage = ({ data }) => fetch(data.failed ? "/failed" : "/told", { method: "POST", body: JSON.stringify(data.failed ?? data.told) });
worker.onerror = ({ message }) => fetch("/failed", { method: "POST", body: JSON.stringify(message ?? "the worker could not be loaded") });
worker.postMessage("go");`;

test("LeafPeek gets a plain canvas's colours from every format, range and matrix, and from cut-off, padded and scaled frames", { skip: noBrowser() || noLibrary() }, async (t) => {
  const { formats, shapes } = await played(t, { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), "page.js": PAGE, ...scripts("pixels-worker.js"), ...filesOf("lib/") }, folderFor(t));
  assert.equal(Object.keys(formats).length, 5 * 2 * 2 + 4 * 2);
  for (const [name, [chosen, copied]] of Object.entries(formats)) {
    assert.deepEqual([name, chosen.off, copied.off], [name, 0, 0]);
    assert.ok(["copy", "graphics", "plain"].includes(chosen.way), `${name}: ${chosen.way}`);
  }
  assert.deepEqual(Object.entries(shapes).map(([name, { off, size }]) => [name, off, ...size]), [["cut off", 0, 200, 100], ["cut off by an odd number", 0, 201, 101], ["in rows with padding", 0, 322, 182], ["shown larger", 0, 644, 364]]);
  assert.equal(shapes["shown larger"].way, "plain"); // the copy does not scale
  // Frames in ordinary memory, as these are: a browser that copies them only slowly would make the plain canvas right too, so this is told and no fault
  t.diagnostic(`chosen: ${JSON.stringify(Object.fromEntries(Object.entries(formats).map(([name, [{ way }]]) => [name, way])))}`);
});
