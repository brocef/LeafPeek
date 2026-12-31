// The real program breaks when half of a file has come that is to replace an old one, for tests/browser/after-a-fault.test.mjs. In Node:
//     node between-pieces.mjs <what to do, as JSON> <where the answer goes>
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { breaks } from "./breaks.mjs";
import { readWhole, writeWhole } from "./whole-files.mjs";

const { wasm, library } = JSON.parse(readFileSync(process.argv[2], "utf-8"));
const { programOf } = await import(pathToFileURL(`${library}/reader/rust.js`));
const { folder, anew } = programOf(await WebAssembly.compile(readFileSync(wasm)));
const PATH = "plugin-data/a_plugin/large.bin", [old, next] = [1, 2].map((byte) => new Uint8Array(1_500_000).fill(byte));

/** Which of the two the folder has: it must be there alone and whole. */
function held() {
  const files = folder.walk().files.map(({ path, size }) => [path, size]), bytes = Buffer.from(readWhole(folder, PATH, files[0][1]));
  return { files, is: bytes.equals(old) ? "old" : bytes.equals(next) ? "new" : "neither" };
}
/** What `work` throws, or null. */
const thrown = (work) => {
  try {
    work();
  } catch (error) {
    return error.constructor.name;
  }
  return null;
};

writeWhole(folder, PATH, old);
let pieces = 0;
breaks(({ inside, name }) => inside === "page_take" && name === "called" && (pieces += 1) === 2, { how: "stack" });
const fault = thrown(() => writeWhole(folder, PATH, next)), broken = held();
breaks(null);
anew();
const after = held(), goesOn = thrown(() => folder.take(PATH, next.length, next.length - 1, next.subarray(0, 1))); // nothing of the unfinished one came along
writeWhole(folder, PATH, next);
writeFileSync(process.argv[3], JSON.stringify({ fault, broken, after, goesOn, again: held() }));
