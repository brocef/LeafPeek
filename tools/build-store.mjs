// Makes SQLite as a small program for the plugin kit's database, from rust/kit-store:
//
//     node tools/build-store.mjs                     into web/plugin-kit/built/plugin-store.wasm (`npm run build:store`)
//     node tools/build-store.mjs --where-possible    the same for `npm test`: a computer that cannot make it only says why, and the tests that need it are left out
//
// The file is not committed, since another Clang gives other bytes. This needs Node, Rust and a Clang that can make WebAssembly, and no package of npm's.
import { randomUUID } from "node:crypto";
import { renameSync, rmSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { brotliCompressSync } from "node:zlib";
import { lacksClang, wasmOf } from "./build-reader.mjs";
import { Stop, TREE } from "./program-parts.mjs";

export const STORE = "web/plugin-kit/built/plugin-store.wasm";

/** The program's bytes. Nothing is written but what cargo writes. */
export const makeStore = (tree = TREE) => wasmOf(tree, "leafpeek-kit-store", "plugin-store.wasm");

/** Why this computer cannot make the program, or null where it is the program itself that is at fault.
 * @param said by `makeStore` */
export function lacking(said) {
  if (lacksClang(said)) return "there is no clang on this computer, which builds SQLite";
  if (/offline mode|offline was specified/.test(said)) return "cargo has not fetched every package on this computer: cargo fetch, in rust/";
  return /^The program in Rust is built here, which needs|ENOENT/.test(said) ? "there is no cargo on this computer" : null;
}

/** Writes the file in one step, so that nobody ever reads a half one. */
export function putStore(wasm, tree = TREE) {
  const target = join(tree, STORE), fresh = `${target}.${randomUUID()}.new`;
  try {
    writeFileSync(fresh, wasm);
    renameSync(fresh, target);
  } finally {
    rmSync(fresh, { force: true });
  }
  return target;
}

if (import.meta.main) {
  try {
    const wasm = makeStore(), mb = (bytes) => (bytes.length / 1e6).toFixed(2);
    process.stdout.write(`${putStore(wasm)}: ${mb(wasm)} MB, ${mb(brotliCompressSync(wasm))} compressed.\n`);
  } catch (error) {
    const why = process.argv[2] === "--where-possible" ? lacking(error.message) : null;
    if (why === null && !(error instanceof Stop)) throw error;
    process.stderr.write(why === null ? `${error.message}\n` : `SQLite for the plugin kit was not built: ${why}.\n`);
    process.exitCode = why === null ? 1 : 0;
  }
}
