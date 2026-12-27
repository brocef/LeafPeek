// Reads the same pictures with LeafPeek's Python and with the reader in Rust, for the comparison only. A real page has a worker of its own.
import { BGR, RGBA, Reader } from "./rust-reader.js";

const here = new URL(".", self.location).href;
let python, rust;

async function start(code) {
  rust = new Reader(await WebAssembly.compileStreaming(fetch(here + "rust.wasm")));
  const { loadPyodide } = await import(here + "pyodide.mjs");
  const pyodide = await loadPyodide({ indexURL: here, packageBaseUrl: here });
  await pyodide.loadPackage(["numpy", "opencv-python", "pyyaml"], { messageCallback() {}, errorCallback(text) { throw new Error(text); } });
  const leafpeek = await fetch(here + "leafpeek.zip");
  pyodide.unpackArchive(await leafpeek.arrayBuffer(), "zip", { extractDir: "/leafpeek" });
  pyodide.runPython("import sys; sys.path.insert(0, '/leafpeek')");
  pyodide.FS.writeFile("/leafpeek/reading.py", code);
  python = pyodide.runPython("import reading; lambda pixels, png, height, width, how: reading.from_canvas(pixels.to_bytes(), png.to_bytes(), height, width, how)");
  return pyodide.runPython("import json, reading; json.dumps([reading.versions(), {}])");
}

/** The pixels as a page gets them from a shared window: red, green, blue, opacity. */
async function pixelsOf(png) {
  const picture = await createImageBitmap(new Blob([png], { type: "image/png" }), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const context = new OffscreenCanvas(picture.width, picture.height).getContext("2d", { willReadFrequently: true });
  context.drawImage(picture, 0, 0);
  return context.getImageData(0, 0, picture.width, picture.height);
}

function withoutOpacity(rgba) {
  const bgr = new Uint8Array((rgba.length / 4) * 3);
  for (let from = 0, to = 0; from < rgba.length; from += 4, to += 3) {
    bgr[to] = rgba[from + 2];
    bgr[to + 1] = rgba[from + 1];
    bgr[to + 2] = rgba[from];
  }
  return bgr;
}

function byRust({ data, height, width }, how) {
  if (how.new) rust.forget();
  const start = performance.now();
  const answer = JSON.parse(rust.read(data, height, width, RGBA, how));
  const all = performance.now() - start;
  if (answer.failed !== undefined) throw new Error(answer.failed);
  const { took, ...found } = answer;
  if (how.answer) {
    // The other order of the bytes gives the same.
    const { took: _, ...other } = JSON.parse(rust.read(withoutOpacity(data), height, width, BGR, { ...how, remember: false }));
    if (JSON.stringify(other) !== JSON.stringify(found)) throw new Error("the two orders of the bytes give different answers");
  }
  // What is not the reader's own work: the copy into its memory, the order of the bytes, and the answer's way through text.
  const { pixels: _, ...steps } = took;
  const milliseconds = Object.values(steps).reduce((sum, one) => sum + one, 0);
  return { milliseconds, around: all - milliseconds, steps, ...(how.answer ? { answer: found } : {}) };
}

/** A line of a book of single functions, which only a program built with the feature `proof` knows. */
function compared(line) {
  const { memory, leafpeek_room: room, leafpeek_compare: compare, leafpeek_answer: answer } = rust.exports;
  const at = room(line.length) >>> 0;
  new Uint8Array(memory.buffer, at, line.length).set(line);
  const length = compare() >>> 0;
  return new TextDecoder().decode(new Uint8Array(memory.buffer, answer() >>> 0, length));
}

/** Tells the reader which panels to look for, by their names. Only a program built with the feature `proof` can be told. */
function lookFor(panels) {
  const names = new TextEncoder().encode(JSON.stringify(panels));
  const { memory, leafpeek_room: room, leafpeek_panels: look, leafpeek_answer: answer } = rust.exports;
  const at = room(names.length) >>> 0;
  new Uint8Array(memory.buffer, at, names.length).set(names);
  const length = look() >>> 0;
  const { failed } = JSON.parse(new TextDecoder().decode(new Uint8Array(memory.buffer, answer() >>> 0, length)));
  if (failed !== undefined) throw new Error(failed);
}

async function read(png, told) {
  const how = JSON.parse(told);
  if (how.compare) return compared(new Uint8Array(png));
  if (how.panels) lookFor(how.panels); // each time, since a program that broke is started anew
  const pixels = await pixelsOf(png);
  const found = {};
  for (const who of how.order) {
    found[who] = who === "rust" ? byRust(pixels, how) : JSON.parse(python(pixels.data, new Uint8Array(png), pixels.height, pixels.width, told));
  }
  return JSON.stringify(found);
}

onmessage = async ({ data: { code, png, how } }) => {
  try {
    postMessage({ told: code === undefined ? await read(png, how) : await start(code) });
  } catch (error) {
    postMessage({ failed: String(error?.message ?? error) });
  }
};
