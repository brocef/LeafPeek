// The browser gives the real program no more memory, for tests/browser/after-a-fault.test.mjs: at each of many limits it works on until it breaks, and then its files are asked for.
//     node full.mjs <what to do, as JSON> <where the answer goes>
// Nothing in the program is made for it: only the number in the file that says how much memory it may have at most is another one.
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { readWhole, writeWhole } from "./whole-files.mjs";

const { wasm, library, picture, files, rooms, windows, steps, plugin } = JSON.parse(readFileSync(process.argv[2], "utf-8"));
const { programOf } = await import(pathToFileURL(`${library}/reader/rust.js`));
for (const how of ["log", "warn", "error"]) console[how] = () => undefined;
const SESSION = new Uint8Array(20_000).fill(65).buffer;
let now;
performance.now = () => now;
Date.now = () => 1_798_400_000_000 + now;

/** A whole number as WebAssembly writes it: what it is and where it ends, and the other way. */
function read(bytes, at) {
  for (let value = 0, unit = 1; ; unit *= 128) {
    const byte = bytes[at++];
    value += (byte & 127) * unit;
    if (byte < 128) return [value, at];
  }
}
const written = (value) => (value < 128 ? [value] : [(value & 127) | 128, ...written(Math.floor(value / 128))]);

/** Gives the program with so many pages of 64 KB more than it begins with, and not one above that. */
function limited(bytes) {
  for (let at = 8; at < bytes.length;) {
    const [size, inside] = read(bytes, at + 1);
    if (bytes[at] === 5) { // the section on memory: how many there are, whether a most is named, the least, and the most
      const [least] = read(bytes, inside + 2);
      return (more) => {
        const said = [1, 1, ...written(least), ...written(least + more)];
        return WebAssembly.compile(Buffer.concat([bytes.subarray(0, at), Buffer.from([5, ...written(said.length), ...said]), bytes.subarray(inside + size)]));
      };
    }
    at = inside + size;
  }
  throw new Error("the program has no memory");
}
const withPages = limited(readFileSync(wasm)), frame = new Uint8ClampedArray(readFileSync(picture.file));

function begun(module) {
  now = 1000;
  const program = programOf(module, [plugin], [0]);
  for (const [path, size] of files) writeWhole(program.folder, path, new Uint8Array(size).fill(65));
  const reader = program.make(false);
  reader.step();
  reader.shared_from("Google Chrome 159 on MacIntel", "window");
  return { program, reader };
}
/** What `work` throws: "" for nothing. */
const thrown = (work) => {
  try {
    work();
  } catch (error) {
    return `${error.constructor.name}: ${error.message}`;
  }
  return "";
};
const settings = (days) => JSON.stringify({ type: "setting", owner: "market_analyzer", name: "lookback_days", value: days });
const STEPS = {
  picture: (reader) => reader.picture(frame, picture.width, picture.height),
  setting: (reader) => { reader.send(settings(21)); reader.handle(); },
  /** A plugin that runs shut in hands over a file. Its worker would do it; no such worker runs here. */
  file: (reader) => reader.file_heard(1, JSON.stringify({ type: "file", does: "write", name: "current.json", bytes: SESSION.byteLength }), SESSION),
  walk: (_, program) => program.folder.walk(),
};
/** What became of the files after a fault: all are read, and a new program goes on with them. */
function after(program) {
  let count = 0;
  return { lost: thrown(() => { for (const { path, size } of program.folder.walk().files) { readWhole(program.folder, path, size); count += 1; } }), count, anew: thrown(() => { program.anew(); program.make(false).step(); }) };
}

const told = { windows: [], full: [] };
// The window grows, and each larger picture needs more.
for (const pages of windows) {
  const module = await withPages(pages);
  let made;
  if (thrown(() => { made = begun(module); })) continue; // too little to begin with
  const { program, reader } = made;
  let fault = "", at = "";
  for (const [width, height] of [[1280, 720], [1600, 900], [2560, 1440], [3840, 2160]]) {
    at = `${width}x${height}`;
    if ((fault = thrown(() => reader.picture(new Uint8ClampedArray(4 * width * height).fill(90), width, height)))) break;
  }
  told.windows.push({ pages, at, fault, ...(fault && after(program)) });
}
// Files fill the memory, all but a little, and then something is done. The larger ones come first. The others are smaller than a piece of 64 KB: a file above that takes up whole pieces, so its size would not say how much is left.
const FILLS = [1_000_000, 20_000, 2000, 200, 20];
for (const pages of rooms) {
  const module = await withPages(pages);
  /** LeafPeek with so many more files of each size, or null when it broke over them. */
  function filled(counts) {
    const made = begun(module);
    const broke = thrown(() => counts.forEach((count, n) => { for (let one = 0; one < count; one += 1) writeWhole(made.program.folder, `logs/${n}-${one}`, new Uint8Array(FILLS[n])); }));
    return broke ? null : made;
  }
  const most = [];
  for (const _ of FILLS) {
    let count = 0;
    for (let step = 64; step >= 1; step /= 2) if (filled([...most, count + step])) count += step;
    most.push(count);
  }
  for (const step of steps) {
    for (const [n, size] of FILLS.entries()) {
      for (let fewer = n === FILLS.length - 1 ? 0 : 1; fewer <= Math.min(most[n], 12); fewer += 1) {
        const made = filled([...most.slice(0, n), most[n] - fewer]);
        const fault = thrown(() => { for (let time = 0; time < 3; time += 1) { now += 1000; STEPS[step](made.reader, made.program); } });
        told.full.push({ pages, step, spare: fewer * size, fault, ...(fault && after(made.program)) });
      }
    }
  }
}
writeFileSync(process.argv[3], JSON.stringify(told));
