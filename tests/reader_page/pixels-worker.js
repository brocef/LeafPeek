// Has the library's own `Pixels` and the real program take made-up frames of every format, and tells whether what LeafPeek read has the colours of a plain canvas, for tests/browser/pixels.test.mjs.
import { Pixels } from "/lib/reader/pixels.js";
import { programOf } from "/lib/reader/rust.js";

const WIDTH = 322, HEIGHT = 182;
/** The bytes of a format for so many pixels, and whether it holds brightness and colour apart. */
const FORMATS = { NV12: [1.5, true], I420: [1.5, true], I420A: [2.5, true], I422: [2, true], I444: [3, true], BGRA: [4, false], BGRX: [4, false], RGBA: [4, false], RGBX: [4, false] };
let seed = 7;
const random = (most) => (seed = (seed * 1_103_515_245 + 12_345) % 2_147_483_648, Math.floor((seed / 2_147_483_648) * most));

/** Every byte by chance, within what the range allows, but nothing see-through. */
function bytesOf(format, fullRange, width) {
  const [each, apart] = FORMATS[format], out = new Uint8Array(width * HEIGHT * each), [least, most] = apart && !fullRange ? [16, 235] : [0, 255];
  for (let at = 0; at < out.length; at += 1) out[at] = least + random(most - least + 1);
  if (!apart) for (let at = 3; at < out.length; at += 4) out[at] = 255;
  if (format === "I420A") out.fill(255, width * HEIGHT * 1.5);
  return out;
}

const WIDE = 4096, HIGH = 2048; // half of the pixels that show every brightness with every colour once: LeafPeek takes no picture with all of them
let program;
/** LeafPeek itself, new for each share. What it has read is asked of it (`last_picture`). */
async function reader() {
  program ??= WebAssembly.compileStreaming(fetch("/leafpeek.wasm"));
  const made = programOf(await program).make(false);
  made.shared_from("Google Chrome 159 on MacIntel", "window");
  return made;
}
const plainOf = (frame) => {
  const pen = new OffscreenCanvas(frame.displayWidth, frame.displayHeight).getContext("2d", { willReadFrequently: true, colorSpace: "srgb" });
  pen.drawImage(frame, 0, 0);
  return pen.getImageData(0, 0, frame.displayWidth, frame.displayHeight).data;
};
/** Has the picture read, and stops when LeafPeek did not take it. */
function taken(read) {
  const step = JSON.parse(read());
  if (step.refused || step.error) throw new Error(step.refused ?? step.error);
}
function offBy(plain, last) {
  if (last.length !== plain.length) throw new Error(`${last.length} bytes in place of ${plain.length}`);
  let off = 0;
  for (let at = 0; at < plain.length; at += 1) if (last[at] !== plain[at]) off += 1;
  return off;
}

/** Fetches by this way from here on. Frames made here have their colour in blocks. */
function by(pixels, way) {
  pixels.way = way;
  if (way === "own") pixels.smooths = [false];
}

/** Reads one frame made of `init` so often that the choice is made, and twice more, and then twice by `fetchedBy`. Each picture is another one. `fits`: LeafPeek found that its own colours are the canvas's. */
async function read(format, colorSpace, { stride = WIDTH, ...init } = {}, fetchedBy = null) {
  const leafpeek = await reader(), pixels = new Pixels(leafpeek);
  let off = 0, fits = false, way, size;
  for (let n = 0; n < 11; n += 1) {
    const frame = new VideoFrame(bytesOf(format, colorSpace.fullRange, stride), { format, codedWidth: WIDTH, codedHeight: HEIGHT, timestamp: n, colorSpace, ...init });
    size = [frame.displayWidth, frame.displayHeight];
    if (n >= 9 && fetchedBy) by(pixels, fetchedBy);
    taken(await pixels.of(frame));
    off += offBy(plainOf(frame), leafpeek.last_picture());
    frame.close();
    way ??= pixels.way;
    fits ||= pixels.inBlocks || pixels.way === "own";
  }
  pixels.end();
  return { way, fits, off, size };
}

/** Every brightness with every colour, made by the program alone. The lower half of the brightnesses, then the upper one. */
async function every(colorSpace) {
  const fits = [];
  let off = 0;
  for (const least of [0, 128]) {
    const leafpeek = await reader(), pixels = new Pixels(leafpeek), bytes = new Uint8Array(WIDE * HIGH * 1.5);
    for (let y = 0, n = 0; y < HIGH; y += 2) {
      for (let x = 0; x < WIDE; x += 2, n += 1) {
        const light = least + (n >> 16) * 4, colour = WIDE * HIGH + (y / 2) * WIDE + x;
        for (const [down, right] of [[0, 0], [0, 1], [1, 0], [1, 1]]) bytes[(y + down) * WIDE + x + right] = light + 2 * down + right;
        [bytes[colour], bytes[colour + 1]] = [n & 255, (n >> 8) & 255];
      }
    }
    const frame = new VideoFrame(bytes, { format: "NV12", codedWidth: WIDE, codedHeight: HIGH, timestamp: 0, colorSpace });
    for (let n = 0; n < 3; n += 1) taken(await pixels.of(frame));
    fits.push(pixels.inBlocks);
    by(pixels, "own");
    taken(await pixels.of(frame));
    off += offBy(plainOf(frame), leafpeek.last_picture());
    frame.close();
    pixels.end();
  }
  return { fits, off };
}

const VIDEO = { bt709: { primaries: "bt709", transfer: "bt709", matrix: "bt709" }, bt601: { primaries: "smpte170m", transfer: "smpte170m", matrix: "smpte170m" } };
const PICTURE = { srgb: { primaries: "bt709", transfer: "iec61966-2-1", matrix: "rgb" }, p3: { primaries: "smpte432", transfer: "iec61966-2-1", matrix: "rgb" } };

onmessage = async () => {
  try {
    const told = { formats: {}, shapes: {}, every: {} };
    for (const [format, [, apart]] of Object.entries(FORMATS)) {
      for (const [name, space] of Object.entries(apart ? VIDEO : PICTURE)) {
        // Each by whatever it chooses, and then by the browser's copy and by LeafPeek's own colours where it knows the format
        for (const fullRange of apart ? [false, true] : [true]) told.formats[`${format} ${name} ${fullRange ? "full" : "limited"}`] = [await read(format, { ...space, fullRange }, {}, "copy"), await read(format, { ...space, fullRange }, {}, /^(NV12|I420)$/.test(format) || name === "srgb" ? "own" : null)];
      }
    }
    const usual = { ...VIDEO.bt709, fullRange: false };
    told.shapes = {
      "cut off": await read("NV12", usual, { visibleRect: { x: 10, y: 20, width: 200, height: 100 } }, "own"),
      "cut off by an odd number": await read("NV12", usual, { visibleRect: { x: 0, y: 0, width: 201, height: 101 } }, "own"),
      "in rows with padding": await read("NV12", usual, { stride: 384, layout: [{ offset: 0, stride: 384 }, { offset: 384 * HEIGHT, stride: 384 }] }, "own"),
      "shown larger": await read("NV12", usual, { displayWidth: 2 * WIDTH, displayHeight: 2 * HEIGHT }),
    };
    for (const [name, space] of Object.entries(VIDEO)) for (const fullRange of [false, true]) told.every[`${name} ${fullRange ? "full" : "limited"}`] = await every({ ...space, fullRange });
    postMessage({ told });
  } catch (error) {
    postMessage({ failed: String(error?.stack ?? error) });
  }
};
