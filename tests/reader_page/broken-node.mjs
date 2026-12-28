// broken.mjs in Node:
//     node broken-node.mjs <what to do, as JSON> <where the answer goes>
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { played } from "./broken.mjs";

const { wasm, library, pictures, ...what } = JSON.parse(readFileSync(process.argv[2], "utf-8"));
const { programOf } = await import(pathToFileURL(`${library}/reader/rust.js`));
const shown = Object.fromEntries(Object.entries(pictures).map(([name, { file, width, height }]) => [name, { data: new Uint8ClampedArray(readFileSync(file)), width, height }]));
writeFileSync(process.argv[3], JSON.stringify(played(programOf, await WebAssembly.compile(readFileSync(wasm)), shown, what)));
