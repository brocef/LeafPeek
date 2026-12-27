// Works out a book line by line in WebAssembly, by Node alone: node rust/web/measure/book.mjs <leafpeek_web.wasm> <book.jsonl[.gz]>
// The program has to be built with the feature `proof`. It prints how many answers were equal, for each function, and the lines of the others,
// with SHOW=1 in the environment also what Rust said there.
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";

import { Reader } from "../reader.js";

const [program, book] = process.argv.slice(2);
const reader = new Reader(new WebAssembly.Module(readFileSync(program)));
const { memory, leafpeek_room: room, leafpeek_compare: compare, leafpeek_answer: answer } = reader.exports;
const text = book.endsWith(".gz") ? gunzipSync(readFileSync(book)) : readFileSync(book);
const told = new Map();
for (let from = 0, number = 1; from < text.length; number += 1) {
  const to = text.indexOf(10, from);
  const line = text.subarray(from, to);
  const at = room(line.length) >>> 0;
  new Uint8Array(memory.buffer, at, line.length).set(line);
  const length = compare() >>> 0;
  const found = JSON.parse(new TextDecoder().decode(new Uint8Array(memory.buffer, answer() >>> 0, length)));
  const verdict = `${found.function ?? "failed"}: ${found.verdict ?? found.failed}`;
  told.set(verdict, [...(told.get(verdict) ?? []), number]);
  if (process.env.SHOW && found.verdict === "different") console.log(number, found.answer);
  from = to + 1;
}
let good = told.size > 0;
for (const [verdict, lines] of [...told].sort()) {
  const equal = verdict.endsWith(": equal");
  good &&= equal || verdict.endsWith(": not asked");
  console.log(`${verdict}, ${lines.length}${equal ? "" : ` (lines ${lines.slice(0, 8).join(", ")})`}`);
}
process.exitCode = good ? 0 : 1;
