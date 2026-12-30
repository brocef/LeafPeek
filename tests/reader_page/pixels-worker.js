// Has the library's own `Pixels` fetch made-up frames of every format, and tells whether LeafPeek gets the colours of a plain canvas, for tests/browser/pixels.test.mjs. A made-up program stands for LeafPeek: only
// what it is given counts here.
import { Pixels } from "/lib/reader/pixels.js";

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

/** Reads one frame made of `init` so often that the choice is made, and once more. Each picture is another one. */
async function read(format, colorSpace, { stride = WIDTH, ...init } = {}, fetchedBy = null) {
  let memory = new ArrayBuffer(0);
  const given = [], pixels = new Pixels({
    picture: (rgba) => (given.push(rgba.slice()), "{}"),
    room: (bytes) => { if (memory.byteLength !== bytes) memory = new ArrayBuffer(bytes); return new Uint8Array(memory); },
    copied: () => { const bgrx = new Uint8ClampedArray(memory); given.push(bgrx.map((_, at) => ((at & 3) === 3 ? 255 : bgrx[(at & ~3) + 2 - (at & 3)]))); return "{}"; },
    forget_room: () => { memory = new ArrayBuffer(0); },
  });
  let off = 0, way, size;
  for (let n = 0; n < 5; n += 1) {
    const frame = new VideoFrame(bytesOf(format, colorSpace.fullRange, stride), { format, codedWidth: WIDTH, codedHeight: HEIGHT, timestamp: n, colorSpace, ...init });
    size = [frame.displayWidth, frame.displayHeight];
    const pen = new OffscreenCanvas(...size).getContext("2d", { willReadFrequently: true, colorSpace: "srgb" });
    pen.drawImage(frame, 0, 0);
    if (n === 3) way = pixels.way;
    if (n >= 3 && fetchedBy) pixels.way = fetchedBy;
    (await pixels.of(frame))();
    frame.close();
    const plain = pen.getImageData(0, 0, ...size).data, last = given.at(-1);
    if (last.length !== plain.length) throw new Error(`${last.length} bytes in place of ${plain.length}`);
    for (let at = 0; at < plain.length; at += 1) if (last[at] !== plain[at]) off += 1;
  }
  pixels.end();
  return { way, off, size };
}

const VIDEO = { bt709: { primaries: "bt709", transfer: "bt709", matrix: "bt709" }, bt601: { primaries: "smpte170m", transfer: "smpte170m", matrix: "smpte170m" } };
const PICTURE = { srgb: { primaries: "bt709", transfer: "iec61966-2-1", matrix: "rgb" }, p3: { primaries: "smpte432", transfer: "iec61966-2-1", matrix: "rgb" } };

onmessage = async () => {
  try {
    const told = { formats: {}, shapes: {} };
    for (const [format, [, apart]] of Object.entries(FORMATS)) {
      for (const [name, space] of Object.entries(apart ? VIDEO : PICTURE)) {
        // Each by whatever it chooses, and by the copy
        for (const fullRange of apart ? [false, true] : [true]) told.formats[`${format} ${name} ${fullRange ? "full" : "limited"}`] = [await read(format, { ...space, fullRange }), await read(format, { ...space, fullRange }, {}, "copy")];
      }
    }
    const usual = { ...VIDEO.bt709, fullRange: false };
    told.shapes = {
      "cut off": await read("NV12", usual, { visibleRect: { x: 10, y: 20, width: 200, height: 100 } }),
      "cut off by an odd number": await read("NV12", usual, { visibleRect: { x: 0, y: 0, width: 201, height: 101 } }),
      "in rows with padding": await read("NV12", usual, { stride: 384, layout: [{ offset: 0, stride: 384 }, { offset: 384 * HEIGHT, stride: 384 }] }),
      "shown larger": await read("NV12", usual, { displayWidth: 2 * WIDTH, displayHeight: 2 * HEIGHT }),
    };
    postMessage({ told });
  } catch (error) {
    postMessage({ failed: String(error?.stack ?? error) });
  }
};
