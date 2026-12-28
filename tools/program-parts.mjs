// What is in a program that cargo builds and we give out: its packages from outside, each with the text of its licence, and that nothing in it tells of the computer that built it.
// For tools/build-reader.mjs, and for what builds the programs of a release. Follows tools/rust_reader.py and gives the same bytes. It needs nothing but Node.
import { spawnSync } from "node:child_process";
import { existsSync, readFileSync, readdirSync, realpathSync, statSync } from "node:fs";
import { homedir, userInfo } from "node:os";
import { delimiter, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

/** Why nothing is made, in words for whoever ran the command. */
export class Stop extends Error {}

export const TREE = fileURLToPath(new URL("..", import.meta.url)).replace(/[\\/]$/, "");
export const LIST = "tools/reader-packages.json";
const LICENCES = "tools/reader-licences"; // the texts that no package holds. The first line of each file names the part and its version, as the list does
export const PARTS = "tools/program-parts"; // what goes out with LeafPeek besides what cargo builds
const CARGO_S = "https://crates.io/crates/";
const NONE = "In the public domain, so there is no licence.";
const NO_TEXT = { blessing: NONE, "LicenseRef-public-domain": NONE, "Nexon's; not under a free licence": "No licence covers them." };
// In the program besides cargo's packages. LeafPeek's data and the game's stand in reader-packages.json.
const SQLITE = { name: "SQLite", licence: "blessing", source: "https://sqlite.org" };
// What SQLite needs of a C library, which that package brings too, without saying of which versions.
const MUSL = { name: "musl", version: "", licence: "MIT", source: "https://musl.libc.org", note: "Small functions of this C library, inside sqlite-wasm-rs, for SQLite." };
const PRINTF = { name: "printf by Marco Paland", version: "", licence: "MIT", source: "https://github.com/mpaland/printf", note: "Inside sqlite-wasm-rs, for SQLite." };
const PYYAML = { name: "PyYAML", version: "6.0.4", licence: "MIT", source: "https://github.com/yaml/pyyaml", note: "LeafPeek's reader of settings follows its rules." };
const UNICODE = { name: "Unicode's data on letters", licence: "Unicode-3.0", source: "https://www.unicode.org/ucd/", note: "As Python has them, in rust/python/src/unicode.rs." };
// Packages that hold no text themselves: by where they come from, the file in PARTS with that source's own text (its LICENSE-MIT.txt, read on 2026-12-27).
const FROM_THE_SOURCE = new Map([["https://github.com/madsmtm/objc2", "licence-objc2.txt"]]);
// These would add flags of this computer's own, or take another compiler than rust/rust-toolchain.toml names.
const NOT_HANDED_ON = ["RUSTFLAGS", "CARGO_ENCODED_RUSTFLAGS", "CARGO_BUILD_RUSTFLAGS", "RUSTUP_TOOLCHAIN"];
const MUSL_S = ["emscripten.txt", "----- system/lib/libc/musl/COPYRIGHT"]; // the file in LICENCES and the line in it with which musl's own text begins
const LINE = "#".repeat(78);

const isFile = (path) => statSync(path, { throwIfNoEntry: false })?.isFile() ?? false;
const utf8 = (data) => new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(data);
const trimmed = (text) => text.replace(/^\n+|\n+$/g, "");
export const textOf = (path) => trimmed(utf8(readFileSync(path)).replaceAll("\r\n", "\n"));
const inOrder = (one, other) => (one < other ? -1 : one > other ? 1 : 0);

function tool(name) {
  const file = process.platform === "win32" ? `${name}.exe` : name;
  const found = [...(process.env.PATH ?? "").split(delimiter).filter(Boolean), join(homedir(), ".cargo", "bin")].map((folder) => join(folder, file)).find(isFile);
  if (!found) throw new Stop(`The program in Rust is built here, which needs ${name}. docs/browser-reader.md says how to get Rust.`);
  return found;
}

/** What a program of Rust's says, run where the options of rust/.cargo/config.toml count. */
export const asked = (tree, name, ...words) => askedWith(tree, {}, name, ...words);

/** The same, with `more` in the environment. */
export function askedWith(tree, more, name, ...words) {
  const env = { ...Object.fromEntries(Object.entries(process.env).filter(([one]) => !NOT_HANDED_ON.includes(one.toUpperCase()))), ...more };
  const done = spawnSync(tool(name), words, { cwd: join(tree, "rust"), env, encoding: "utf8", maxBuffer: 2 ** 30, stdio: ["ignore", "pipe", "pipe"] });
  if (done.status !== 0) throw new Stop(`${name} ${words[0]} failed:\n${(done.stderr || String(done.error ?? "")).trim()}`);
  return done.stdout;
}

/** What rustc is told so that no folder of this computer gets into a program. LeafPeek's own files are named from `rust/` on in any case, since cargo hands them over so: a panic still says
 * `host/src/core.rs`. A later line goes before an earlier one. */
export function withoutFolders(tree) {
  const packages = join(process.env.CARGO_HOME || join(homedir(), ".cargo"), "registry", "src");
  const real = (folder) => (existsSync(folder) ? realpathSync(folder) : folder);
  const folders = [[homedir(), "home"], [tree, "leafpeek"], [real(tree), "leafpeek"], [packages, "packages"], [real(packages), "packages"], [asked(tree, "rustc", "--print", "sysroot").trim(), "rust"]];
  return folders.map(([folder, name]) => `--remap-path-prefix=${folder}=${name}`);
}

export const userName = () => ["LOGNAME", "USER", "LNAME", "USERNAME"].map((name) => process.env[name]).find(Boolean) ?? userInfo().username;

/** What would tell somebody of this computer, each with how it looks in a file: with either slash, once or twice, in UTF-8 and in Windows' UTF-16. The file is searched as Latin-1, one letter for each byte. */
export function telling(home, user, folders) {
  const bytes = (text, coding) => RegExp.escape(Buffer.from(text, coding).toString("latin1"));
  const found = [], real = (folder) => (existsSync(folder) ? realpathSync(folder) : folder);
  for (const folder of new Set([home, real(home), ...folders, ...folders.map(real)])) {
    const parts = folder.split(/[\\/]+/).filter(Boolean);
    for (const [coding, slash] of [["utf8", String.raw`[\\/]{1,2}`], ["utf16le", String.raw`(?:[\\/]\0){1,2}`]]) found.push([`the folder ${folder}`, new RegExp(parts.map((part) => bytes(part, coding)).join(slash), "i")]);
  }
  // Alone, as in a folder's name, and not within another word
  found.push([`the user name ${user}`, new RegExp(`(?<![A-Za-z0-9])${bytes(user, "utf8")}(?![A-Za-z0-9])`)]);
  found.push([`the user name ${user}`, new RegExp(String.raw`(?<![A-Za-z0-9]\0)${bytes(user, "utf16le")}(?![A-Za-z0-9]\0)`)]);
  return found;
}

export function check(name, data, tells) {
  const text = data.toString("latin1");
  for (const [what, looks] of tells) {
    const found = looks.exec(text);
    if (found) throw new Stop(`${name} would tell everybody of ${what} on this computer: ${JSON.stringify(text.slice(Math.max(0, found.index - 40), found.index + found[0].length + 80))}`);
  }
}

/** The names under [packages] in rust/approved.toml, which has one on each line. */
export function approvedIn(text) {
  const names = new Set();
  let inside = false;
  for (const line of text.split(/\r?\n/)) {
    const head = /^\s*\[(.+)\]\s*(?:#.*)?$/.exec(line);
    if (head) inside = head[1].trim() === "packages";
    const name = inside && !head && /^\s*(?:"([^"]+)"|([A-Za-z0-9_-]+))\s*=/.exec(line);
    if (name) names.add(name[1] ?? name[2]);
  }
  return names;
}

/** The packages from outside that are in the program, as cargo describes them. One that only runs while building is not in it. `program`: cargo's words for it, such as its name.
 * `ask`: another way to ask cargo, for the tests. */
export function crates(tree, program, target, ask = asked) {
  const lines = ask(tree, "cargo", "tree", "--locked", "-p", ...program, "--target", target, "-e", "normal,no-proc-macro", "--prefix", "none", "-f", "{p}").split("\n").filter((line) => line.trim());
  const inside = new Set(lines.map((line) => /^(\S+) v(\S+)/.exec(line).slice(1).join(" ")));
  const known = JSON.parse(ask(tree, "cargo", "metadata", "--locked", "--format-version", "1", "--filter-platform", target)).packages;
  const approved = approvedIn(readFileSync(join(tree, "rust", "approved.toml"), "utf8"));
  const found = known.filter((crate) => crate.source && inside.has(`${crate.name} ${crate.version}`));
  const lost = found.map((crate) => crate.name).filter((name) => !approved.has(name)).sort();
  if (lost.length) throw new Stop(`rust/approved.toml does not name ${lost.join(", ")}, which would be in what is built.`);
  return found.sort((one, other) => inOrder(one.name, other.name) || inOrder(one.version, other.version));
}

function ownTexts(crate) {
  const folder = dirname(crate.manifest_path);
  const names = readdirSync(folder).filter((name) => /^(licen[cs]e|copying|notice|unlicense)/i.test(name) && isFile(join(folder, name))).sort();
  return names.map((name) => `----- ${name} -----\n\n${textOf(join(folder, name))}`).join("\n\n");
}

/** The licence of each package, in their order. One that has no text of its own takes that of another from the same source and under the same licence, or the one that we took from its source. */
export function textsOf(found, tree = TREE) {
  const own = found.map(ownTexts);
  return found.map((crate, at) => {
    if (own[at]) return own[at];
    const file = FROM_THE_SOURCE.get(crate.repository);
    if (file && crate.license.split(/ OR |\//).includes("MIT")) return `Its package holds no text. This is that of its source, under the MIT licence.\n\n${textOf(join(tree, PARTS, file))}`;
    const same = found.findIndex((other, n) => crate.repository && other.repository === crate.repository && other.license === crate.license && own[n]);
    if (same < 0) throw new Stop(`There is no licence text in ${crate.name} ${crate.version}.`);
    return `Its package holds no text. This is that of ${found[same].name}, from the same source and under the same licence.\n\n${own[same]}`;
  });
}

const ENTITIES = { amp: "&", lt: "<", gt: ">", quot: '"' };

/** The letters for which HTML writes others. One that it does not know stops the command, since the text of a licence has to be whole. */
export const unescaped = (text) => text.replace(/&(?:#(\d+)|#[xX]([0-9a-fA-F]+)|([A-Za-z][A-Za-z0-9]*));/g, (whole, number, hex, name) => {
  if (name) {
    if (Object.hasOwn(ENTITIES, name)) return ENTITIES[name];
  } else {
    const code = number ? parseInt(number, 10) : parseInt(hex, 16);
    if (code >= 0xa0 ? code <= 0x10ffff && !(code >= 0xd800 && code < 0xe000) : code >= 32 && code < 127) return String.fromCodePoint(code);
  }
  throw new Stop(`The licences of Rust's own library hold ${whole}, which tools/program-parts.mjs does not know.`);
});

/** Rust's own library, which is in every program: the notice that comes with the compiler. */
function ofRustItself(tree) {
  const version = /^release: (\S+)/m.exec(asked(tree, "rustc", "-vV")), notice = join(asked(tree, "rustc", "--print", "sysroot").trim(), "share", "doc", "rust", "COPYRIGHT-library.html");
  if (!version || !isFile(notice)) throw new Stop(`The compiler does not bring the licences of Rust's own library: ${notice} is missing.`);
  const page = utf8(readFileSync(notice)).replaceAll("\r\n", "\n").replace(/<(style|script|head)\b.*?<\/\1>/gs, "");
  const text = unescaped(page.replace(/<[^>]+>/g, "")).replace(/\n\s*\n\s*(\n\s*)+/g, "\n\n").trim();
  return [{ name: "Rust's standard library", version: version[1], licence: "MIT OR Apache-2.0, and others for parts of it", source: "https://github.com/rust-lang/rust" }, text];
}

/** The texts in the folder LICENCES, by the part's name. One for another version than the list has may be out of date, and stops the command. */
export function textsBeside(tree, packages) {
  const parts = new Map(packages.map((one) => [`${one.name} ${one.version}`.trim(), one.name])), found = new Map();
  for (const file of readdirSync(join(tree, LICENCES)).filter((name) => name.endsWith(".txt")).sort()) {
    const [title, ...rest] = textOf(join(tree, LICENCES, file)).split("\n");
    if (!parts.has(title)) throw new Stop(`${LICENCES}/${file} is for ${JSON.stringify(title)}, which reader-packages.json does not name. Bring the text of the version that it names.`);
    found.set(parts.get(title), trimmed(rest.join("\n")));
  }
  return found;
}

/** The version of Unicode whose tables LeafPeek holds. */
function unicodeS(tree) {
  const found = /^pub const VERSION: &str = "([^"]+)"/m.exec(readFileSync(join(tree, "rust/python/src/unicode.rs"), "utf8"));
  if (!found) throw new Stop("rust/python/src/unicode.rs does not say its version of Unicode any more.");
  return found[1];
}

/** The version of SQLite in this package, from SQLite's own source there. */
function sqliteS(crate) {
  const folder = dirname(crate.manifest_path);
  // In the order of the folders' names, part by part
  const headers = readdirSync(folder, { recursive: true }).filter((name) => /(^|[\\/])sqlite3\.h$/.test(name)).map((name) => name.split(/[\\/]/)).sort((one, other) => inOrder(one.join("\0"), other.join("\0")));
  for (const header of headers) {
    const found = /^#define SQLITE_VERSION\s+"([^"]+)"/m.exec(readFileSync(join(folder, ...header), "utf8"));
    if (found) return found[1];
  }
  throw new Stop(`${crate.name} does not say which SQLite it holds.`);
}

/** musl's own text, which sqlite-wasm-rs leaves out. It stands among the licences in LICENCES, in the file of a part whose C library is musl too. */
export function muslS(tree) {
  const [file, begins] = MUSL_S, text = textOf(join(tree, LICENCES, file)), at = text.indexOf(begins);
  if (at < 0) throw new Stop(`${LICENCES}/${file} does not hold musl's text any more.`);
  const after = text.slice(at + begins.length);
  return trimmed(after.slice(after.indexOf("\n") + 1).split(/^----- /m)[0]);
}

/** The licence of the small printf, which stands at the top of its source. */
export function printfS(crate) {
  const file = join(dirname(crate.manifest_path), "shim", "printf", "printf.c");
  const head = isFile(file) && /^(?:[ \t]*\/\/[^\n]*\n)+/.exec(utf8(readFileSync(file)).replaceAll("\r\n", "\n"));
  if (!head || !head[0].includes("Permission is hereby granted")) throw new Stop("sqlite-wasm-rs does not hold the licence of its printf where it was.");
  return trimmed(head[0].replace(/^[ \t]*\/\/ ?\/*/gm, ""));
}

/** All that is in a program with these packages of cargo's, each with the text of its licence. `listed`: what reader-packages.json holds. */
export function partsOf(tree, listed, found) {
  const ours = listed.packages.filter((one) => one.in.includes("leafpeek.zip")).map(({ in: _, ...one }) => one);
  const beside = textsBeside(tree, listed.packages);
  const parts = ours.map((one) => [one, beside.get(one.name) || (one.name === "LeafPeek" ? textOf(join(tree, "LICENSE")) : (NO_TEXT[one.licence] ?? ""))]);
  parts.push([{ ...PYYAML }, textOf(join(tree, "rust/yaml/LICENSE-PyYAML"))]);
  parts.push([{ ...UNICODE, version: unicodeS(tree) }, textOf(join(tree, PARTS, "licence-unicode.txt"))]);
  parts.push(ofRustItself(tree));
  const its = textsOf(found, tree);
  found.forEach((crate, at) => {
    const { name, version } = crate;
    parts.push([{ name, version, licence: crate.license, source: crate.repository || CARGO_S + name }, its[at]]);
    if (name === "sqlite-wasm-rs" || name === "libsqlite3-sys") parts.push([{ ...SQLITE, version: sqliteS(crate), note: `Inside ${name}.` }, NO_TEXT.blessing]);
    if (name === "sqlite-wasm-rs") parts.push([{ ...MUSL }, muslS(tree)], [{ ...PRINTF }, printfS(crate)]);
  });
  return parts;
}

/** One text file with every part and the text of its licence. A part without one stops the command. */
export function written(head, parts) {
  const out = [head];
  for (const [part, text] of parts) {
    if (!text.trim()) throw new Stop(`There is no licence text for ${part.name}.`);
    const facts = [["Licence", "licence"], ["Source", "source"], ["Note", "note"]].filter(([, key]) => key in part).map(([what, key]) => `${what}: ${part[key]}`);
    out.push([LINE, `${part.name} ${part.version}`.trim(), ...facts, LINE, "", `${text}\n`].join("\n"));
  }
  return Buffer.from(out.join("\n"));
}
