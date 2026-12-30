// The pixels of a shared picture, fetched by the reader's own code (web/library/src/reader/pixels.ts, rust/picture/src/video.rs) in a real browser from made-up frames of every format that it can hand over. Whatever way
// it chooses, and when the browser makes the colours of a copy too, LeafPeek must read the very colours of a plain canvas.
// Frames made here lie in ordinary memory, where a browser gives each block of 2 x 2 pixels one colour. How the graphics chip smooths it is tested against the standard in video.rs: not every browser here can make such frames.
import assert from "node:assert/strict";
import { test } from "node:test";
import { filesOf, folderFor, noBrowser, noLibrary, noReader, pageWith, played, reader, scripts } from "./page.mjs";

const PAGE = `const worker = new Worker("/pixels-worker.js", { type: "module" });
worker.onmessage = ({ data }) => fetch(data.failed ? "/failed" : "/told", { method: "POST", body: JSON.stringify(data.failed ?? data.told) });
worker.onerror = ({ message }) => fetch("/failed", { method: "POST", body: JSON.stringify(message ?? "the worker could not be loaded") });
worker.postMessage("go");`;

test("LeafPeek gets a plain canvas's colours from every format, range and matrix, and from cut-off, padded and scaled frames", { skip: noBrowser() || noLibrary() || noReader() }, async (t) => {
  const { formats, shapes, every } = await played(t, { "index.html": pageWith("/page.js", '<script src="/tells.js"></script>'), "page.js": PAGE, ...scripts("pixels-worker.js"), "leafpeek.wasm": reader().files["leafpeek.wasm"], ...filesOf("lib/") }, folderFor(t));
  assert.equal(Object.keys(formats).length, 5 * 2 * 2 + 4 * 2);
  for (const [name, [chosen, copied]] of Object.entries(formats)) {
    assert.deepEqual([name, chosen.off, copied.off], [name, 0, 0]);
    // The program makes the colours of the formats that it knows. Among the other ways the time decides, which is told below and is no fault
    assert.equal(chosen.way === "own", /^(NV12|I420|BGR[AX]|RGB[AX]) /.test(name) && !name.includes("p3"), `${name}: ${chosen.way}`);
  }
  assert.deepEqual(Object.entries(shapes).map(([name, { off, size }]) => [name, off, ...size]), [["cut off", 0, 200, 100], ["cut off by an odd number", 0, 201, 101], ["in rows with padding", 0, 322, 182], ["shown larger", 0, 644, 364]]);
  assert.equal(shapes["shown larger"].way, "plain"); // the copy does not scale
  assert.deepEqual(every, Object.fromEntries(["bt709 limited", "bt709 full", "bt601 limited", "bt601 full"].map((name) => [name, { ways: ["own", "own"], off: 0 }])));
  t.diagnostic(`chosen: ${JSON.stringify(Object.fromEntries(Object.entries(formats).map(([name, [{ way }]]) => [name, way])))}`);
});
