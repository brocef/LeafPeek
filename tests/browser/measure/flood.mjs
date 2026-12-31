// By hand, on a computer with nothing else to do: how long LeafPeek is held up by as many texts as a plugin gets through at once before its guard ends it. The numbers stand in docs/browser-reader.md, "How a plugin is shut in".
//
//     npm run build
//     node tests/browser/measure/flood.mjs
//
// Each kind is given 15 times to LeafPeek's program in a worker in Chromium, all texts of one time right after each other, in the way in which the reader hands them over.
import { test } from "node:test";
import { CHROMIUM, without } from "../other-browsers.mjs";
import { filesOf, folderFor, noLibrary, noReader, pageWith, played, reader } from "../page.mjs";

const PAGE = `const worker = new Worker("/reader/flood-worker.js", { type: "module" });
const tell = (where, what) => fetch(where, { method: "POST", body: JSON.stringify(what) });
worker.onmessage = ({ data }) => tell("/told", data);
worker.onerror = ({ message }) => tell("/uncaught", { message });`;
const WORKER = `import { programOf } from "./lib/reader/rust.js";
import { BetweenSteps } from "./lib/reader/plugins/between-steps.js";
const module = await WebAssembly.compileStreaming(fetch("./leafpeek.wasm"));
const PLUGIN = "/* leafpeek-plugin\\nname: one\\ntitle: One\\nversion: 1.0.0\\nkit: 1\\nreads: []\\n*/\\n";
const drawing = (panel, data = "null") => '{"type":"draw","shapes":[],"panel":[' + panel + '],"data":' + data + "}";
const notice = (text) => drawing('{"type":"notice","text":"' + text + '"}');
const line = (text) => '{"type":"log","line":"' + text + '"}';
const KINDS = {
  "2,000 lines of 12,000 letters": [2000, line("x".repeat(12_000))],
  "2,000 lines of 2,000 letters as \\\\u0061": [2000, line("\\\\u0061".repeat(2000))],
  "2,000 lines of 20,000 Korean letters": [2000, line("\\ud55c".repeat(20_000))],
  "2,000 drawings of 20,000 letters": [2000, notice("x".repeat(20_000))],
  "2,000 drawings of 20,000 Korean letters": [2000, notice("\\ud55c".repeat(20_000))],
  "40 drawings of 990,000 Korean letters": [40, notice("\\ud55c".repeat(990_000))],
  "40 drawings with 490,000 numbers": [40, drawing("", "[" + "0,".repeat(490_000) + "0]")],
  "40 drawings of lists in lists": [40, drawing("", "[" + ("[".repeat(800) + "]".repeat(800) + ",").repeat(600) + "0]")],
};
const told = {};
for (const [kind, [times, text]] of Object.entries(KINDS)) {
  const took = [];
  for (let n = 0; n < 15; n += 1) {
    const program = programOf(module, [PLUGIN]).make(false);
    program.step();
    program.heard(1, '{"type":"ready"}');
    program.step();
    const from = performance.now();
    const its = new BetweenSteps();
    for (let k = 0; k < times; k += 1) {
      const now = its.takes(text);
      if (now !== null) program.heard(1, now);
    }
    const last = its.next();
    if (last !== null) program.heard(1, last);
    took.push(performance.now() - from);
  }
  took.sort((a, b) => a - b);
  told[kind] = { median: took[7], longest: took[14] };
}
postMessage(told);`;

test("how long a flood holds LeafPeek up", { skip: noLibrary() || noReader() || without(CHROMIUM) }, async (t) => {
  const made = await reader();
  const files = { "index.html": pageWith("/flood.js"), "flood.js": PAGE, "reader/flood-worker.js": WORKER, "reader/leafpeek.wasm": made.files["leafpeek.wasm"], ...filesOf("reader/lib/") };
  const told = await played(t, files, folderFor(t), 300, { start: CHROMIUM.start(CHROMIUM.program) });
  for (const [kind, { median, longest }] of Object.entries(told)) t.diagnostic(`${kind}: median ${median.toFixed(0)} ms, longest ${longest.toFixed(0)} ms`);
});
