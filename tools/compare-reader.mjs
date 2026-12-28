// Compares what LeafPeek reads in a browser with what it reads on the desktop:
//
//     node tools/compare-reader.mjs                                             the books in rust/books that the reader for web pages can answer
//     node tools/compare-reader.mjs --book BOOK.jsonl --pictures FOLDER         another book, such as that of the data folder's pictures (`tools/answers.py kept`)
//
// A book holds what the reader has to answer for each picture, or for each case of a single function; `cargo dev test` asks the same of the program for the desktop. Here the program is built for WebAssembly, and runs in Node,
// which has the same V8 as Chrome and Edge. Whether a page in a browser hands it the pictures right is tested in tests/browser/. It needs Node and Rust.
// The pictures can show other players' names, so nothing that was read is printed: only counts, numbers of lines, and the names of functions and panels. It ends with an error when anything differs, and when nothing was compared.
// It takes the place of tools/compare_reader.py, which compared two programs: Python's in the browser had other versions of OpenCV and NumPy than the desktop's.
import { readFileSync } from "node:fs";
import { basename, join, resolve } from "node:path";
import { isDeepStrictEqual, parseArgs } from "node:util";
import { gunzipSync } from "node:zlib";
import { pixelsOf } from "./pixels.mjs";
import { Stop, TREE, asked } from "./program-parts.mjs";

const BOOKS = ["made.jsonl", "panels.jsonl", "functions.jsonl", "descriptions.jsonl", "inventory.jsonl", "messages.jsonl", "before-play.jsonl", "player-shop.jsonl", "helpers.jsonl", "ground.jsonl", "tracker.jsonl", "engine.jsonl.gz",
  "overlay.jsonl.gz"];
/** Functions that no page has. The samples for learning letters are written by a second thread, which a page has none of; it keeps no samples. */
const NOT_THERE = new Set(["engine_samples"]);
const RGBA = 4; // as a canvas has a picture's bytes

/** The program for a web page with the functions for comparing in it, which the one that is given out does not have. */
export function built() {
  const target = "wasm32-unknown-unknown";
  const said = asked(TREE, "cargo", "build", "--release", "--locked", "--quiet", "--message-format=json", "-p", "leafpeek-web", "--features", "proof", "--target", target);
  const made = said.split("\n").filter((line) => line.startsWith("{")).flatMap((line) => JSON.parse(line).filenames ?? []).filter((file) => file.endsWith("leafpeek_web.wasm"));
  if (!made.length) throw new Stop("cargo did not say where it put the program.");
  return readFileSync(made.at(-1));
}

/** The program as one that can be asked for a picture and for a line of a book. */
export async function asking(wasm) {
  const { Reader } = await import("../rust/web/reader.js"), reader = new Reader(new WebAssembly.Module(wasm));
  const told = (call, bytes) => {
    const { memory, leafpeek_room: room, leafpeek_answer: answer } = reader.exports, at = room(bytes.length) >>> 0;
    new Uint8Array(memory.buffer, at, bytes.length).set(bytes);
    const length = reader.exports[call]() >>> 0;
    return JSON.parse(new TextDecoder().decode(new Uint8Array(memory.buffer, answer() >>> 0, length)));
  };
  return {
    /** From now on it looks for these panels. */
    lookFor(panels) {
      const { failed } = told("leafpeek_panels", Buffer.from(JSON.stringify(panels)));
      if (failed !== undefined) throw new Stop(failed);
    },
    line: (bytes) => told("leafpeek_compare", bytes),
    picture({ data, width, height }, how) {
      return JSON.parse(reader.read(data, height, width, RGBA, how));
    },
  };
}

/** What differs between two answers for a picture: "readings hp", "areas hp_text", "unread". The interface's size stands in the areas. */
export function differences(one, other) {
  const parts = ["readings", "areas"].flatMap((part) => [...new Set([...Object.keys(one[part]), ...Object.keys(other[part])])].filter((name) => !isDeepStrictEqual(one[part][name], other[part][name])).map((name) => `${part} ${name}`));
  return isDeepStrictEqual(one.unread, other.unread) ? parts : [...parts, "unread"];
}

/** Compares a whole book. Gives how much was the same, and for each kind of difference the numbers of its lines, from 1.
 * @param pictures the folder below which the book's pictures lie */
export function compared(program, book, pictures) {
  const counts = { pictures: 0, values: 0, cases: 0 }, wrong = new Map(), note = (what, number) => wrong.set(what, [...(wrong.get(what) ?? []), number]);
  for (let from = 0, number = 1; from < book.length; number += 1) {
    const end = book.indexOf(10, from), to = end < 0 ? book.length : end, bytes = book.subarray(from, to);
    from = to + 1;
    if (number === 1) {
      const { panels } = JSON.parse(bytes);
      if (panels) program.lookFor(panels);
      continue;
    }
    if (bytes.subarray(0, 11).toString() === '{"picture":') {
      const line = JSON.parse(bytes);
      if (!line.readings) { // a book on something else in the pictures, such as the screens before play, which only `cargo dev test` can ask for
        note("a line that it does not know", number);
        continue;
      }
      const answer = program.picture(pixelsOf(readFileSync(join(pictures, line.picture))), line);
      counts.pictures += 1;
      counts.values += Object.values(line.readings).filter(({ value }) => value !== null).length;
      for (const what of differences(line, answer)) note(what, number);
    } else {
      const { function: name, verdict, failed } = program.line(bytes);
      if (NOT_THERE.has(name)) continue;
      counts.cases += 1;
      if (verdict !== "equal" && verdict !== "allowed") note(failed === undefined ? `${name}, ${verdict}` : "a line that it does not know", number);
    }
  }
  return { ...counts, wrong };
}

/** What is told of a book. */
export function* lines(name, { pictures, values, cases, wrong }) {
  yield `${name}: ${[...(pictures ? [`${pictures} pictures, ${values} values read`] : []), ...(cases ? [`${cases} cases of single functions`] : [])].join(", ") || "nothing to compare"}`;
  for (const [what, numbers] of [...wrong].sort()) yield `  different, ${what}: ${numbers.length} (line ${numbers.slice(0, 10).join(", ")}${numbers.length > 10 ? ", …" : ""})`;
}

export const isGood = ({ values, cases, wrong }) => values + cases > 0 && !wrong.size;

async function main() {
  const { values } = parseArgs({ options: { book: { type: "string" }, pictures: { type: "string", default: TREE } } });
  const books = values.book === undefined ? BOOKS.map((name) => join(TREE, "rust", "books", name)) : [resolve(values.book)], wasm = built();
  let good = true;
  for (const path of books) {
    const data = readFileSync(path), found = compared(await asking(wasm), path.endsWith(".gz") ? gunzipSync(data) : data, resolve(values.pictures)); // each book with a program of its own, so that no panels stay from the one before
    process.stdout.write(`${[...lines(basename(path), found)].join("\n")}\n`);
    good &&= isGood(found);
  }
  if (!good) throw new Stop("Browser and desktop are not shown to read the same.");
}

if (import.meta.main) {
  try {
    await main();
  } catch (error) {
    if (!(error instanceof Stop) && !error.code?.startsWith("ERR_PARSE_ARGS")) throw error;
    process.stderr.write(`${error.message}\n`);
    process.exitCode = 1;
  }
}
