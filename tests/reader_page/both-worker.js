// Runs LeafPeek in this worker, one call after the other, for tests/browser/as-python.test.mjs. The clock stands still but for what a step says, so it gets the very same times as
// the one in Python got, and all that both say can be compared.
import { rust } from "./lib/reader/rust.js";
import { readWhole, writeWhole } from "./whole-files.mjs";

let now = 1000, reader, program;
const lines = [], real = performance.now.bind(performance);
for (const how of ["log", "warn", "error"]) console[how] = (...what) => lines.push([how, what.map(String).join(" ")]);

async function pixelsOf(address) {
  // The page gives them, since this worker may load only what lies beside it
  const picture = await createImageBitmap(new Blob([address], { type: "image/png" }), { colorSpaceConversion: "none", premultiplyAlpha: "none" });
  const pen = new OffscreenCanvas(picture.width, picture.height).getContext("2d", { willReadFrequently: true });
  pen.drawImage(picture, 0, 0);
  return pen.getImageData(0, 0, picture.width, picture.height);
}

const base64 = (bytes) => { let text = ""; for (const byte of bytes) text += String.fromCharCode(byte); return btoa(text); };
const files = (withBytes) => Object.fromEntries(program.folder.walk().files.map(({ path, size, changed }) => [path, { size, changed, ...(withBytes && { bytes: base64(readWhole(program.folder, path, size)) }) }]));

async function made({ kept, checking, start }) {
  const began = real();
  program = await rust(() => {});
  const loaded = real() - began;
  [performance.now, Date.now] = [() => now, () => 1_798_400_000_000 + now];
  now = start ?? now;
  for (const [path, bytes] of Object.entries(kept ?? {})) writeWhole(program.folder, path, Uint8Array.from(atob(bytes), (one) => one.charCodeAt(0)));
  reader = program.make(checking ?? false);
  return { format: program.format, loaded, started: real() - began };
}

async function step({ later = 250, call, given = [], picture, withBytes = false }) {
  now += later;
  const pixels = picture && (await pixelsOf(picture)), began = real();
  let answer;
  try {
    answer = picture ? reader.picture(pixels.data, pixels.width, pixels.height) : call === "nothing" ? null : reader[call](...given);
  } catch (error) {
    answer = { failed: String(error?.message ?? error).trim().split("\n").at(-1) };
  }
  return { answer: answer ?? null, took: real() - began, lines: lines.splice(0), files: files(withBytes) };
}

onmessage = async ({ data }) => {
  try {
    postMessage({ told: data.who ? await made(data) : await step(data) });
  } catch (error) {
    postMessage({ failed: String(error?.stack ?? error), lines });
  }
};
