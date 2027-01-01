// Makes SQLite as a small program for the plugin kit's database, from rust/kit-store:
//
//     node tools/build-store.mjs                     into web/plugin-kit/built/plugin-store.wasm (`npm run build:store`)
//     node tools/build-store.mjs --where-possible    the same for `npm test`: a computer that cannot make it only says why, and the tests that need it are left out, also where an older one is still there
//
// The file is not committed, since another Clang gives other bytes. This needs Node, Rust and a Clang that can make WebAssembly, and no package of npm's.
import { randomUUID } from "node:crypto";
import { existsSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { brotliCompressSync } from "node:zlib";
import { lacksClang, wasmOf } from "./build-reader.mjs";
import { Stop, TREE } from "./program-parts.mjs";

export const STORE = "web/plugin-kit/built/plugin-store.wasm";

/** What the program is made from, as far as it is LeafPeek's own. */
const SOURCES = ["rust/kit-store/src", "rust/kit-store/build.rs", "rust/kit-store/Cargo.toml", "rust/kit-store/sqlite-asks.txt", "rust/Cargo.toml", "rust/Cargo.lock", "rust/rust-toolchain.toml", "rust/.cargo/config.toml", "tools/build-store.mjs", "tools/build-reader.mjs", "tools/program-parts.mjs", "tools/wasm-archive.mjs"];

/** Why no test may use the built program, or null where it may: it is missing, or older than what it is made from. Each build writes it anew, so after one it is never older. */
export function notForTests(tree = TREE) {
  const built = join(tree, STORE), again = "npm run build:store";
  if (!existsSync(built)) return `SQLite's program is not there: ${again}`;
  const files = SOURCES.flatMap((name) => (statSync(join(tree, name)).isDirectory() ? readdirSync(join(tree, name), { recursive: true }).map((file) => join(name, file)) : [name]));
  const made = statSync(built).mtimeMs, newer = files.find((name) => statSync(join(tree, name)).mtimeMs > made);
  return newer === undefined ? null : `SQLite's program is older than ${newer.replaceAll("\\", "/")}, so it would show nothing: ${again}`;
}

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
    process.stderr.write(why === null ? `${error.message}\n` : `SQLite for the plugin kit was not built: ${why}.\n${notForTests() === null ? "The one that is there was made from the same sources, and the tests use it" : `The tests of a plugin's database are LEFT OUT. ${notForTests()}`}.\n`);
    process.exitCode = why === null ? 1 : 0;
  }
}
