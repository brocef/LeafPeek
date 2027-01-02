// Makes the files with which a web page runs LeafPeek's reader:
//
//     node tools/build-reader.mjs                  into build/reader/<version>/
//     node tools/build-reader.mjs --to FOLDER      into FOLDER/<version>/
//     node tools/build-reader.mjs --development    LeafPeek for development, with the Development plugin: its version says so, and it is never given out
//
// Every player's browser loads leafpeek.wasm, which cargo builds here, worker.js, and those of tools/plugin-files.mjs: LeafPeek's own plugins that have a file, and what shuts them in. Beside them lie packages.json and licences.txt.
// docs/browser-reader.md says what is in them and how to give them out. What the program is made of is asked of cargo, and each package must stand in rust/approved.toml. Nothing is fetched but what cargo itself has to fetch once.
// This needs Node and Rust, and no package of npm's.
import { createHash, randomUUID } from "node:crypto";
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, rmSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, dirname, join, resolve } from "node:path";
import { parseArgs } from "node:util";
import { HANDS_OUT, KIND, heldBy } from "./development-words.mjs";
import { pluginFiles } from "./plugin-files.mjs";
import { Stop, TREE, askedWith, check, crates, inOrder, partsOf, telling, userName, withoutFolders, written } from "./program-parts.mjs";

const WORKER = "web/library/reader/worker.js", DEVELOPS = "web/library/reader-development/worker.js"; // built and committed (`npm run build:reader`)
const PROGRAM = "leafpeek-web", TARGET = "wasm32-unknown-unknown", FEATURE = "page";
export const FILE = "leafpeek.wasm";
/** SQLite for the plugins that keep a database. No other plugin loads it. */
export const STORE_FILE = "plugin-store.wasm";
const STORE_PROGRAM = "leafpeek-kit-store";
const VERSION = "[0-9A-Za-z][0-9A-Za-z._-]*-[0-9a-f]{12}";
/** Whether a version is one for development. Only the word right before the checksum says so. */
const develops = (version) => new RegExp(`-${KIND}-[0-9a-f]{12}$`).test(version);
const DAY = 86_400_000; // milliseconds; no run takes as long
const HEAD = "The parts of LeafPeek's reader for a browser, each with its licence. packages.json, beside this file, says in which file each part is.\n";

const sha256 = (data) => createHash("sha256").update(data).digest("hex");
const at = (tree, name) => readFileSync(join(tree, name), "utf8");

/** Without what only tells developers about the program, such as the names of its functions: the sections of kind 0. */
export function bare(wasm, name = FILE) {
  if (!wasm.subarray(0, 8).equals(Buffer.from("\0asm\x01\0\0\0", "latin1"))) throw new Stop(`cargo built no WebAssembly for ${name}.`);
  const kept = [wasm.subarray(0, 8)];
  for (let begin = 8; begin < wasm.length;) {
    let end = begin + 1, size = 0, factor = 1, byte;
    do { // a whole number as WebAssembly writes it
      byte = wasm[end++];
      if (byte === undefined) throw new Stop(`${name} is cut off.`);
      size += (byte & 127) * factor;
      factor *= 128;
    } while (byte > 127);
    end += size;
    if (wasm[begin]) kept.push(wasm.subarray(begin, end));
    begin = end;
  }
  return Buffer.concat(kept);
}

const ARCHIVER = "AR_wasm32_unknown_unknown", COMPILER = "CC_wasm32_unknown_unknown"; // as the package `cc` reads them

/** What has to be set besides, so that SQLite's pieces can be packed. rust/.cargo/config.toml names a script for that, which Windows cannot start as a program. There LLVM's own does it, which lies beside its clang. Whoever
 * named one is asked nothing, and without a clang the build itself says so. */
export function archiver(env = process.env, windows = process.platform === "win32") {
  if (!windows || env[ARCHIVER]) return {};
  const named = env[COMPILER], folders = (env.PATH ?? "").split(delimiter).filter(Boolean);
  const clang = named && /[\\/]/.test(named) ? named : folders.map((folder) => join(folder, "clang.exe")).find((path) => existsSync(path));
  if (!clang) return {};
  const beside = join(dirname(clang), "llvm-ar.exe");
  if (!existsSync(beside)) throw new Stop(`${beside} is missing. It packs SQLite for the reader, and comes with LLVM (https://llvm.org). Or name another llvm-ar in ${ARCHIVER}.`);
  return { [ARCHIVER]: beside };
}

/** A program of LeafPeek's in WebAssembly. Places in this computer's folders are not in it: the same source gives the same bytes in any folder.
 * @param name of the file that it becomes, for what is said of it
 * @param words more for cargo */
export function wasmOf(tree, program, name, ...words) {
  const said = askedWith(tree, archiver(), "cargo", "build", "--release", "--locked", "--quiet", "--message-format=json", "-p", program, "--target", TARGET, ...words, "--config", `target.${TARGET}.rustflags=${JSON.stringify(withoutFolders(tree))}`);
  const made = said.split("\n").filter((line) => line.startsWith("{")).flatMap((line) => JSON.parse(line).filenames ?? []).filter((file) => file.endsWith(`${program.replaceAll("-", "_")}.wasm`));
  if (!made.length) throw new Stop("cargo did not say where it put the program.");
  const wasm = bare(readFileSync(made.at(-1)), name);
  check(name, wasm, telling(homedir(), userName(), [tree]));
  return wasm;
}

/** The reader's program.
 * @param more features beside the page's. Such a program is built in a folder of its own, since cargo gives both the same name, and another run may be reading the page's */
const built = (tree, more) => wasmOf(tree, PROGRAM, FILE, "--features", [FEATURE, ...more].join(), ...(more.length ? ["--target-dir", join("target", more.join("-"))] : []));

/** SQLite's program for the plugins' databases. */
export const builtStore = (tree) => wasmOf(tree, STORE_PROGRAM, STORE_FILE);

/** JSON in letters of ASCII alone, one space deep. */
const json = (what) => Buffer.from(`${JSON.stringify(what, null, 1).replace(/[\u0080-\uffff]/g, (one) => `\\u${one.charCodeAt(0).toString(16).padStart(4, "0")}`)}\n`);

/** LeafPeek's version with a checksum of the files, so that an address never changes what it holds.
 * @param kind stands before the checksum, for a reader that is not for players */
export function versionOf(tree, files, kind) {
  const own = /^\[workspace\.package\][^[]*?^version = "([^"]+)"/ms.exec(at(tree, "rust/Cargo.toml"));
  if (!own) throw new Stop("rust/Cargo.toml does not say LeafPeek's version.");
  const version = `${own[1]}-${kind ? `${kind}-` : ""}${sha256(Object.keys(files).sort().map((name) => `${sha256(files[name])} ${name}\n`).join("")).slice(0, 12)}`;
  if (!new RegExp(`^${VERSION}$`).test(version)) throw new Stop(`${JSON.stringify(version)} cannot be part of an address: LeafPeek's version may hold only letters, digits, '.', '_' and '-'.`);
  return version;
}

/** The files for players again, unless one holds something of LeafPeek for development. */
export function forPlayers(files) {
  const held = Object.entries(files).flatMap(([name, data]) => heldBy(name, data));
  if (held.length) throw new Stop(`This reader may not be given out: ${held.join(", ")}. That belongs to LeafPeek for development.`);
  return files;
}

/** The version, and every file of it by name, for players. Nothing is written but what cargo writes.
 * @param more features that only a test asks for (`tried` in rust/web/Cargo.toml). They are never in what is given out
 * @param build what gives the program, and `store` SQLite's for the plugins. Only a test hands in others */
export function make(tree = TREE, more = [], build = built, store = builtStore) {
  const files = filesOf(tree, more, build, store, WORKER);
  return { version: versionOf(tree, forPlayers(files)), files };
}

/** The same with the Development plugin and the worker that sends its requests to the local site. */
export function makeForDevelopment(tree = TREE, build = built, store = builtStore) {
  const files = filesOf(tree, [KIND], build, store, DEVELOPS);
  if (!files[FILE].includes(HANDS_OUT)) throw new Stop(`${FILE} was built without LeafPeek for development: it has no ${HANDS_OUT}.`);
  return { version: versionOf(tree, files, KIND), files };
}

function filesOf(tree, more, build, store, worker) {
  const forPlugins = pluginFiles(tree), tables = Object.keys(forPlugins).filter((name) => name.startsWith("table-"));
  const files = { [FILE]: build(tree, more), "worker.js": Buffer.from(at(tree, worker).replaceAll("\r\n", "\n")), [STORE_FILE]: store(tree), ...forPlugins };
  const its = crates(tree, [PROGRAM, "--features", FEATURE], TARGET), stores = crates(tree, [STORE_PROGRAM], TARGET), said = ({ name, version }) => `${name} ${version}`;
  const parts = partsOf(tree, [...its, ...stores.filter((crate) => !its.some((one) => said(one) === said(crate)))].sort((one, other) => inOrder(one.name, other.name) || inOrder(one.version, other.version)));
  const inProgram = new Set(partsOf(tree, its).map(([part]) => said(part))), inStore = new Set(partsOf(tree, stores, ["LeafPeek", "Rust's standard library"]).map(([part]) => said(part)));
  const programs = (part) => [...(inProgram.has(said(part)) ? [FILE] : []), ...(inStore.has(said(part)) ? [STORE_FILE] : [])];
  /** The packages of cargo's are in the programs alone. */
  const others = (name) => (name === "LeafPeek" ? ["worker.js", ...Object.keys(forPlugins)] : / data of |^Names and pictures from the game$/.test(name) ? tables : []);
  files["packages.json"] = json(parts.map(([part]) => ({ ...part, in: [...programs(part), ...others(part.name)] })));
  files["licences.txt"] = written(HEAD, parts);
  return files;
}

/** Whether this is what the build says on a computer without clang, which builds SQLite for the reader. The tests that need the reader are skipped then, and for no other fault of the build. */
export const lacksClang = (said) => said.includes('failed to find tool "clang"');

const isThere = (target, files) => {
  try {
    const names = readdirSync(target);
    return names.length === Object.keys(files).length && names.every((name) => Object.hasOwn(files, name) && readFileSync(join(target, name)).equals(files[name]));
  } catch (error) {
    if (error.code === "ENOENT" || error.code === "ENOTDIR") return false;
    throw error;
  }
};

/** Does it, where another run may have removed the file meanwhile. */
const unlessGone = (what) => {
  try {
    what();
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
  }
};

/** Makes the folder of this version whole in one step, and then removes the versions of the same kind, for players or for development, that were made here before. Anything else there stays. Several runs may do this at once: each works in a
 * folder of its own. */
export function put(files, version, folder) {
  const target = join(folder, version);
  mkdirSync(folder, { recursive: true });
  if (!isThere(target, files)) {
    const own = join(folder, `.${version}.${randomUUID()}.new`), fresh = join(own, "new");
    mkdirSync(fresh, { recursive: true });
    try {
      for (const [name, data] of Object.entries(files)) writeFileSync(join(fresh, name), data);
      unlessGone(() => renameSync(target, join(own, "damaged")));
      try {
        renameSync(fresh, target);
      } catch (error) { // another run was quicker
        if (!isThere(target, files)) throw error;
      }
    } finally {
      rmSync(own, { recursive: true, force: true });
    }
  }
  for (const name of readdirSync(folder)) {
    const other = join(folder, name);
    unlessGone(() => {
      const madeHere = name !== version && develops(name) === develops(version) && new RegExp(`^${VERSION}$`).test(name) && statSync(join(other, "packages.json"), { throwIfNoEntry: false })?.isFile();
      if (madeHere || (new RegExp(`^\\.${VERSION}\\..+\\.new$`).test(name) && Date.now() - statSync(other).mtimeMs > DAY)) rmSync(other, { recursive: true, force: true }); // the second: its run was ended
    });
  }
  return target;
}

function main() {
  const { values } = parseArgs({ options: { development: { type: "boolean", default: false }, to: { type: "string", default: join(TREE, "build", "reader") } } });
  const { version, files } = values.development ? makeForDevelopment() : make();
  const target = put(files, version, resolve(values.to));
  const sizes = Object.values(files).map((data) => data.length);
  process.stdout.write(`${target}: ${sizes.length} files, ${(sizes.reduce((sum, size) => sum + size, 0) / 1e6).toFixed(1)} MB. ${values.development ? "For development alone: never give them out" : "How to give them out: docs/browser-reader.md"}.\n`);
}

if (import.meta.main) {
  try {
    main();
  } catch (error) {
    if (!(error instanceof Stop) && !error.code?.startsWith("ERR_PARSE_ARGS")) throw error;
    process.stderr.write(`${error.message}\n`);
    process.exitCode = 1;
  }
}
