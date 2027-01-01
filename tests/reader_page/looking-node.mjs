// LeafPeek's own program looks at what version 0.4.0 had kept, for tests/browser/looking.test.mjs. Only in this program do the Market Analyzer's records lie in memory, as in a browser.
//     node looking-node.mjs <what to do, as JSON> <where the answer goes>
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { readWhole, writeWhole } from "./whole-files.mjs";

const { wasm, library, kept, plugins, types } = JSON.parse(readFileSync(process.argv[2], "utf-8"));
const { programOf } = await import(pathToFileURL(`${library}/reader/rust.js`));
for (const how of ["log", "warn", "error"]) console[how] = () => undefined;
let now = 1000;
performance.now = () => now;
Date.now = () => 1_800_000_000_000 + now; // as the clocks of those files (tests/from_0_4_0/README.md)
const module = await WebAssembly.compile(readFileSync(wasm)), texts = plugins.map((path) => readFileSync(path, "utf-8"));

/** One visit to the page: LeafPeek with these files, which is told to look or to begin. What it shows each time that `types` have been typed or clicked, which plugins it had the page start, and its files at the end. */
function visit(files, how, types = []) {
  const program = programOf(module, texts, texts.map((_, number) => number)), started = [];
  for (const [path, content] of Object.entries(files)) writeWhole(program.folder, path, new Uint8Array(Buffer.from(content, "base64")));
  const reader = program.make(true);
  let view = null;
  const step = (text) => {
    const told = JSON.parse(text);
    if (told.view !== null) view = JSON.parse(told.view);
    for (const one of told.plugins ?? []) if ("start" in one) started.push(one.name);
    if (told.waits) step(reader.view());
  };
  const steps = (count) => { for (let n = 0; n < count; n += 1) { now += 1000; step(reader.step()); } };
  step(reader[how]());
  steps(3);
  const views = [view];
  for (const message of types) {
    if (reader.send(JSON.stringify(message)) !== "null") throw new Error(`${JSON.stringify(message)} was refused`);
    step(reader.handle());
    steps(1);
    views.push(view);
  }
  steps(5);
  reader.close();
  const after = Object.fromEntries(program.folder.walk().files.filter(({ path }) => !path.startsWith("logs/")).map(({ path, size }) => [path, Buffer.from(readWhole(program.folder, path, size)).toString("base64")]));
  return { views, started, after };
}

const first = visit(kept, "look"), second = visit(first.after, "look");
writeFileSync(process.argv[3], JSON.stringify({ first, second, typed: visit(first.after, "look", types), begun: visit(first.after, "begin") }));
