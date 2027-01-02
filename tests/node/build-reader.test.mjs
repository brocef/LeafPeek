// tools/build-reader.mjs and tools/program-parts.mjs: the files of the reader for web pages, without building them, and once built. And tools/wasm-archive.mjs, which packs SQLite for them.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { delimiter, join } from "node:path";
import { test } from "node:test";
import { FILE, archiver, bare, forPlayers, lacksClang, make, makeForDevelopment, put, versionOf } from "../../tools/build-reader.mjs";
import { ADDRESS, HANDS_OUT, KIND, WORDS } from "../../tools/development-words.mjs";
import { pluginFiles } from "../../tools/plugin-files.mjs";
import { Stop, TREE, approvedIn, check, crates, partsOf, printfS, telling, textsOf, unescaped, written } from "../../tools/program-parts.mjs";

process.env.CARGO_NET_OFFLINE = "true"; // no test asks the internet, and cargo would for a package that is not here

const cargo = [join(homedir(), ".cargo", "bin", "cargo"), "cargo"].find((one) => spawnSync(one, ["--version"], { stdio: "ignore" }).status === 0);
const HEAD = Buffer.from("\0asm\x01\0\0\0", "latin1"), none = () => HEAD; // where a program is made, and no test looks at it
const says = (words) => (error) => error instanceof Stop && error.message.includes(words);

function folderFor(t) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-tools-"));
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  return folder;
}

function section(kind, content) {
  const size = [];
  let left = content.length;
  for (; left > 127; left >>= 7) size.push((left & 127) | 128);
  return Buffer.from([kind, ...size, left, ...content]);
}

test("only what tells developers of the program is left out", () => {
  const kept = Buffer.concat([section(1, Buffer.from("types")), section(10, Buffer.alloc(300, "x"))]);
  assert.deepEqual(bare(Buffer.concat([HEAD, section(0, Buffer.alloc(200, "y")), kept, section(0, Buffer.from("end"))])), Buffer.concat([HEAD, kept]));
  assert.throws(() => bare(Buffer.from("something else")), says("no WebAssembly"));
  assert.throws(() => bare(Buffer.concat([HEAD, Buffer.from([1, 200])])), says("cut off"));
});

function aPackage(folder, name, text, { licence = "MIT", source = "https://example.invalid/one" } = {}) {
  mkdirSync(join(folder, name));
  if (text !== undefined) writeFileSync(join(folder, name, "LICENSE-MIT"), text);
  return { name, version: "1.2.3", license: licence, repository: source, source: "registry", manifest_path: join(folder, name, "Cargo.toml") };
}

test("a package without a text takes that of one from the same source and licence alone", (t) => {
  const folder = folderFor(t), whole = aPackage(folder, "whole", "the text"), without = aPackage(folder, "bare");
  const [its, taken] = textsOf([whole, without]);
  assert.ok(its.includes("the text") && taken.includes("holds no text") && taken.includes("the text"));
  for (const [name, more] of [["of-another-licence", { licence: "Zlib" }], ["from-elsewhere", { source: "https://example.invalid/two" }], ["from-nowhere", { source: null }]]) {
    assert.throws(() => textsOf([whole, aPackage(folder, name, undefined, more)]), says(`no licence text in ${name} 1.2.3`));
  }
});

test("a package that nobody approved stops the build", (t) => {
  const folder = folderFor(t);
  mkdirSync(join(folder, "rust"));
  const packages = [["known", "registry"], ["new", "registry"], ["only-for-building", "registry"], ["leafpeek-web", null]].map(([name, source]) => ({ name, version: "1.0.0", source }));
  const ask = (tree, program, word) => (word === "metadata" ? JSON.stringify({ packages }) : "leafpeek-web v1.0.0 (/a/folder)\nknown v1.0.0\nnew v1.0.0 (*)\n");
  const found = (more) => {
    writeFileSync(join(folder, "rust", "approved.toml"), `[packages]\nknown = "why"\n${more}[network]\nnew = "no package"\n`);
    return crates(folder, ["leafpeek-web"], "wasm32-unknown-unknown", ask).map(({ name }) => name);
  };
  assert.deepEqual(found('new = "why"\n'), ["known", "new"]);
  assert.throws(() => found(""), says("does not name new"));
});

test("every package that rust/approved.toml names is read", () => {
  const text = readFileSync(join(TREE, "rust", "approved.toml"), "utf8"), names = approvedIn(text);
  assert.ok(names.has("sqlite-wasm-rs") && names.has("windows-time") && !names.has("mac-dev/src/web.rs"));
  assert.equal(names.size, text.split("[network]")[0].split("\n").filter((line) => line.includes(' = "')).length);
});

test("what SQLite brings with it has its licence", (t) => {
  const musl = readFileSync(join(TREE, "tools", "program-parts", "licence-musl.txt"), "utf8");
  assert.ok(musl.startsWith("musl as a whole is licensed under the following standard MIT license") && musl.includes("Rich Felker") && musl.includes("Valentin Ochs"));
  assert.throws(() => printfS({ manifest_path: join(folderFor(t), "Cargo.toml") }), says("printf"));
  const packages = join(homedir(), ".cargo", "registry", "src");
  const found = existsSync(packages) && readdirSync(packages).flatMap((from) => readdirSync(join(packages, from)).filter((name) => name.startsWith("sqlite-wasm-rs-")).map((name) => join(packages, from, name, "Cargo.toml")))[0];
  if (!found) return t.skip("cargo has not fetched sqlite-wasm-rs on this computer");
  const printf = printfS({ manifest_path: found });
  assert.ok(printf.includes("Marco Paland") && printf.split("\n")[0].trim() && printf.includes("THE SOFTWARE IS PROVIDED") && !printf.includes("//"));
});

test("a folder or the user's name in a program stops the build, however it is written", (t) => {
  const folder = folderFor(t), tells = telling(join(folder, "Home", "ann"), "ann", [join(folder, "a+b")]);
  const path = join(folder, "a+b").split(/[\\/]/);
  for (const text of [path.join("/"), path.join("\\").toUpperCase(), path.join("\\\\"), "x/ann/y", "by ann."]) {
    for (const coding of ["utf8", "utf16le"]) assert.throws(() => check("one.wasm", Buffer.concat([Buffer.from([255, 0]), Buffer.from(text, coding), Buffer.from("\0\0")]), tells), says("one.wasm would tell everybody of"), `${text} in ${coding}`);
  }
  check("one.wasm", Buffer.from("anna, channel, a+bc and Ann"), tells);
});

test("a letter of HTML that is not known, and a part without a licence, stop the build", () => {
  assert.equal(unescaped("&#60;a&#x3e; &amp;amp; &quot;"), '<a> &amp; "');
  for (const wrong of ["&copy;", "&constructor;", "&#150;", "&#xd800;"]) assert.throws(() => unescaped(wrong), says(wrong));
  assert.throws(() => written("", [[{ name: "one", version: "1" }, " \n"]]), says("no licence text for one"));
});

test("a version's folder is made whole, and only the versions made here before go", (t) => {
  const folder = folderFor(t), files = { "worker.js": Buffer.from("work"), "packages.json": Buffer.from("[]") }, version = versionOf(TREE, files);
  assert.match(version, /^\d+\.\d+\.\d+(-dev)?-[0-9a-f]{12}$/);
  const inRust = readFileSync(join(TREE, "rust", "Cargo.toml"), "utf8").split("[workspace.package]")[1].split('version = "')[1].split('"')[0];
  assert.equal(version.slice(0, -13), inRust, "the reader is given out under another version than LeafPeek's in Rust");
  const [old, notOurs, left, busy] = ["0.1.0-0123456789ab", "0.1.0-ba9876543210", ".0.1.0-0123456789ab.x.new", ".0.1.0-0123456789ab.y.new"].map((name) => join(folder, name));
  for (const other of [old, notOurs, left, busy]) mkdirSync(other);
  writeFileSync(join(old, "packages.json"), "[]");
  utimesSync(left, 1, 1); // its run was ended long ago
  mkdirSync(join(folder, version));
  writeFileSync(join(folder, version, "worker.js"), "damaged");
  for (let run = 0; run < 2; run += 1) {
    const target = put(files, version, folder);
    assert.deepEqual(Object.fromEntries(readdirSync(target).map((name) => [name, readFileSync(join(target, name))])), files);
    assert.deepEqual(readdirSync(folder).sort(), [".0.1.0-0123456789ab.y.new", "0.1.0-ba9876543210", version].sort());
  }
});

test("a reader for development says so in its version, and making one kind leaves the other's folder alone", (t) => {
  const folder = folderFor(t), of = (text) => ({ "worker.js": Buffer.from(text), "packages.json": Buffer.from("[]") });
  const make = (text, kind) => { const version = versionOf(TREE, of(text), kind); put(of(text), version, folder); return version; };
  const [players, development] = [make("one"), make("one", KIND)];
  assert.match(development, /^\d+\.\d+\.\d+(-dev)?-development-[0-9a-f]{12}$/);
  assert.equal(development.replace(`-${KIND}`, ""), players);
  assert.deepEqual(readdirSync(folder).sort(), [players, development].sort());
  const newer = make("two");
  assert.deepEqual(readdirSync(folder).sort(), [newer, development].sort());
  const newest = make("two", KIND);
  assert.deepEqual(readdirSync(folder).sort(), [newer, newest].sort());
});

test("a reader for players that holds a word of LeafPeek for development is not finished, whichever file it stands in", () => {
  const files = { "leafpeek.wasm": HEAD, "worker.js": Buffer.from("work") };
  assert.equal(forPlayers(files), files);
  for (const name of Object.keys(files)) {
    for (const word of WORDS) assert.throws(() => forPlayers({ ...files, [name]: Buffer.concat([files[name], Buffer.from(`a${word}b`)]) }), says(`${name} holds "${word}"`));
  }
});

test("the whole tool finishes no reader whose program holds a word of LeafPeek for development", { skip: cargo ? false : "there is no cargo here" }, () => {
  const program = (text) => () => Buffer.concat([HEAD, Buffer.from(text)]);
  assert.deepEqual(make(TREE, [], program("Discard Lost"), none).files[FILE], program("Discard Lost")());
  assert.throws(() => make(TREE, [], program("Discard Last"), none), says(`${FILE} holds "Discard Last"`));
});

test("a reader for development has the worker that knows where its requests go, and is refused for players over that alone", { skip: cargo ? false : "there is no cargo here" }, () => {
  const program = () => Buffer.concat([HEAD, Buffer.from(HANDS_OUT)]), asked = [];
  const { version, files } = makeForDevelopment(TREE, (_, more) => (asked.push(more), program()), none), players = make(TREE, [], program, none).files;
  assert.deepEqual([asked, version.includes(`-${KIND}-`)], [[[KIND]], true]);
  assert.deepEqual(Object.keys(files).sort(), Object.keys(players).sort());
  assert.deepEqual(Object.keys(files).filter((name) => !files[name].equals(players[name])), ["worker.js"]);
  assert.throws(() => forPlayers(files), says(`worker.js holds "${ADDRESS}"`));
  assert.throws(() => makeForDevelopment(TREE, () => HEAD, none), says("was built without LeafPeek for development"));
});

test("an option that it does not know ends the command", () => {
  const done = spawnSync(process.execPath, [join(TREE, "tools", "build-reader.mjs"), "--rust"], { encoding: "utf8" });
  assert.equal(done.status, 1);
  assert.match(done.stderr, /Unknown option '--rust'/);
});

test("LeafPeek itself, its data and the game's pictures are among the parts, each with its licence", () => {
  const parts = partsOf(TREE, []), found = Object.fromEntries(parts.map(([{ name }, text]) => [name, text]));
  assert.ok(found.LeafPeek.includes("MIT License") && found["Item, map and equipment data of OSMS Data Explorer"].includes("osmsdataexplorer.com") && found["Names and pictures from the game"] === "No licence covers them.");
  assert.ok(written("", parts).length > 1000); // each has a text
});

test("the archiver packs as before, and refuses what is no WebAssembly", (t) => {
  const folder = folderFor(t), [one, two, no] = [["one.o", "\0asm1"], ["two.o", "\0asm22"], ["no.o", "an ELF"]].map(([name, text]) => (writeFileSync(join(folder, name), text), join(folder, name)));
  const pack = (archive, how, ...objects) => spawnSync(process.execPath, [join(TREE, "tools", "wasm-archive.mjs"), how, join(folder, archive), ...objects], { encoding: "utf8" });
  for (const [how, ...objects] of [["cq", one], ["cq", two, one], ["sD"]]) assert.equal(pack("ours.a", how, ...objects).status, 0);
  const packed = readFileSync(join(folder, "ours.a"));
  assert.equal(packed.length, 8 + 3 * 60 + 6 + 6 + 6); // each file has an even length
  assert.equal(createHash("sha256").update(packed).digest("hex"), "a387e1d74ef74af6cd55dbd1dc4ec27acbb8747f3ab1eb7cbdabbcf9f7609beb"); // as tools/wasm_archive.py of version 0.3 packed the same
  for (const [how, ...objects] of [["cq", no], ["cq"], ["t"], ["sD", one]]) assert.equal(pack("ours.a", how, ...objects).status, 1);
  assert.deepEqual(readFileSync(join(folder, "ours.a")), packed);
  writeFileSync(join(folder, "cut.a"), packed.subarray(0, 40));
  assert.match(pack("cut.a", "sD").stderr, /cut off, or damaged/);
  assert.match(pack("one.o", "sD").stderr, /no archive/);
});

test("on Windows SQLite is packed by the llvm-ar beside the clang that is used, unless one is named", (t) => {
  const folder = folderFor(t), [whole, bare, none] = ["whole", "bare", "none"].map((name) => { mkdirSync(join(folder, name)); return join(folder, name); });
  for (const path of [join(whole, "clang.exe"), join(whole, "llvm-ar.exe"), join(bare, "clang.exe")]) writeFileSync(path, "");
  const path = (...folders) => folders.join(delimiter), its = { AR_wasm32_unknown_unknown: join(whole, "llvm-ar.exe") };
  assert.deepEqual(archiver({ PATH: path(none, whole, bare) }, true), its); // the first clang counts, as for whoever starts it
  assert.deepEqual(archiver({ PATH: bare, CC_wasm32_unknown_unknown: join(whole, "clang.exe") }, true), its);
  assert.throws(() => archiver({ PATH: path(none, bare, whole) }, true), (error) => error instanceof Stop && error.message.startsWith(`${join(bare, "llvm-ar.exe")} is missing.`));
  for (const [env, windows] of [[{ PATH: none }, true], [{}, true], [{ PATH: bare, AR_wasm32_unknown_unknown: "mine" }, true], [{ PATH: whole }, false]]) assert.deepEqual(archiver(env, windows), {});
});

test("a build gives every file, with every part and its licence", { skip: cargo ? false : "there is no cargo on this computer (docs/browser-reader.md)", timeout: 900_000 }, (t) => {
  const folder = folderFor(t), done = spawnSync(process.execPath, [join(TREE, "tools", "build-reader.mjs"), "--to", folder], { encoding: "utf8" });
  if (done.status !== 0 && /offline mode|offline was specified/.test(done.stderr)) return t.skip("cargo has not fetched every package on this computer: cargo fetch, in rust/");
  if (lacksClang(done.stderr)) return t.skip("there is no clang on this computer, which builds SQLite for the reader");
  assert.equal(done.status, 0, done.stderr);
  const [version, ...others] = readdirSync(folder), files = Object.fromEntries(readdirSync(join(folder, version)).map((name) => [name, readFileSync(join(folder, version, name))]));
  assert.deepEqual([others, Object.keys(files).sort()], [[], ["leafpeek.wasm", "licences.txt", "packages.json", "plugin-store.wasm", ...Object.keys(pluginFiles()), "worker.js"].sort()]);
  assert.equal(version, versionOf(TREE, files));
  const parts = JSON.parse(files["packages.json"]), texts = files["licences.txt"].toString("utf8");
  assert.deepEqual(parts.filter((one) => one.in.includes("worker.js")).map(({ name }) => name), ["LeafPeek"]);
  const stores = parts.filter((one) => one.in.includes("plugin-store.wasm")).map(({ name }) => name);
  for (const name of ["LeafPeek", "Rust's standard library", "sqlite-wasm-rs", "SQLite", "musl", "printf by Marco Paland"]) assert.ok(stores.includes(name), name);
  assert.ok(!stores.includes("PyYAML") && parts.every((one) => one.in.length > 0));
  const tables = Object.keys(pluginFiles()).filter((name) => name.startsWith("table-"));
  assert.deepEqual(parts.filter((one) => tables.some((name) => one.in.includes(name))).map(({ name }) => name), ["LeafPeek", "Item, map and equipment data of OSMS Data Explorer", "Names and pictures from the game"]);
  for (const name of ["Item, map and equipment data of OSMS Data Explorer", "PyYAML", "Rust's standard library", "sqlite-wasm-rs", "SQLite", "musl", "printf by Marco Paland"]) assert.ok(parts.some((one) => one.name === name), name);
  for (const { name, version: its } of parts) assert.ok(texts.includes(`\n${`${name} ${its}`.trim()}\n`), name);
});
