// tools/build-reader.mjs and tools/program-parts.mjs: the files of the reader for web pages, without building them, and once built, beside those of the Python form. Follows
// tests/test_rust_reader_files.py. And tools/wasm-archive.mjs, which packs SQLite for them.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, utimesSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { bare, put, versionOf } from "../../tools/build-reader.mjs";
import { Stop, TREE, approvedIn, check, crates, muslS, printfS, telling, textsOf, unescaped, written } from "../../tools/program-parts.mjs";

process.env.CARGO_NET_OFFLINE = "true"; // no test asks the internet, and cargo would for a package that is not here

const HEAD = Buffer.from("\0asm\x01\0\0\0", "latin1");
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
  assert.ok(names.has("sqlite-wasm-rs") && names.has("windows-time") && !names.has("mac/src/web.rs"));
  assert.equal(names.size, text.split("[network]")[0].split("\n").filter((line) => line.includes(' = "')).length);
});

test("what SQLite brings with it has its licence", (t) => {
  const musl = muslS(TREE);
  assert.ok(musl.startsWith("musl as a whole is licensed under the following standard MIT license") && musl.includes("Rich Felker") && musl.includes("Valentin Ochs") && !musl.includes("-----  "));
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

test("an option that it does not know ends the command", () => {
  const done = spawnSync(process.execPath, [join(TREE, "tools", "build-reader.mjs"), "--rust"], { encoding: "utf8" });
  assert.equal(done.status, 1);
  assert.match(done.stderr, /Unknown option '--rust'/);
});

const PYTHONS = [join(TREE, ".venv", "bin", "python"), "python3.14", "python3.13", "python3"];
const python = PYTHONS.find((one) => spawnSync(one, ["-c", "import sys; sys.exit(sys.version_info < (3, 13))"], { stdio: "ignore" }).status === 0);
const OLD = { archive: join(TREE, "tools", "wasm_archive.py"), build: join(TREE, "tools", "build_reader.py") }; // they go with LeafPeek's Python, and with them what compares with them here

test("the archiver packs as the Python one does, and refuses what is no WebAssembly", (t) => {
  const folder = folderFor(t), [one, two, no] = [["one.o", "\0asm1"], ["two.o", "\0asm22"], ["no.o", "an ELF"]].map(([name, text]) => (writeFileSync(join(folder, name), text), join(folder, name)));
  const pack = (program, archive, how, ...objects) => spawnSync(program[0], [...program.slice(1), how, join(folder, archive), ...objects], { encoding: "utf8" });
  const ours = [process.execPath, join(TREE, "tools", "wasm-archive.mjs")], theirs = python && existsSync(OLD.archive) ? [python, OLD.archive] : null;
  for (const [program, archive] of [[ours, "ours.a"], ...(theirs ? [[theirs, "theirs.a"]] : [])]) {
    for (const [how, ...objects] of [["cq", one], ["cq", two, one], ["sD"]]) assert.equal(pack(program, archive, how, ...objects).status, 0);
  }
  const packed = readFileSync(join(folder, "ours.a"));
  assert.equal(packed.length, 8 + 3 * 60 + 6 + 6 + 6); // each file has an even length
  if (theirs) assert.deepEqual(packed, readFileSync(join(folder, "theirs.a")));
  for (const [how, ...objects] of [["cq", no], ["cq"], ["t"], ["sD", one]]) assert.equal(pack(ours, "ours.a", how, ...objects).status, 1);
  assert.deepEqual(readFileSync(join(folder, "ours.a")), packed);
  writeFileSync(join(folder, "cut.a"), packed.subarray(0, 40));
  assert.match(pack(ours, "cut.a", "sD").stderr, /cut off, or damaged/);
  assert.match(pack(ours, "one.o", "sD").stderr, /no archive/);
});

const cargo = [join(homedir(), ".cargo", "bin", "cargo"), "cargo"].find((one) => spawnSync(one, ["--version"], { stdio: "ignore" }).status === 0);
const why = !cargo ? "there is no cargo on this computer (docs/browser-reader.md)" : !python || !existsSync(OLD.build) ? "there is no Python form to compare with" : false;

test("both forms make the same files, byte for byte", { skip: why, timeout: 900_000 }, (t) => {
  const folder = folderFor(t);
  for (const [program, words, to] of [[process.execPath, [join(TREE, "tools", "build-reader.mjs")], "node"], [python, [OLD.build, "--rust"], "python"]]) {
    const done = spawnSync(program, [...words, "--to", join(folder, to)], { encoding: "utf8" });
    if (done.status !== 0 && /offline mode|offline was specified/.test(done.stderr)) return t.skip("cargo has not fetched every package on this computer: cargo fetch, in rust/");
    if (done.stderr.includes('failed to find tool "clang"')) return t.skip("there is no clang on this computer, which builds SQLite for the reader in Rust");
    assert.equal(done.status, 0, done.stderr);
  }
  const [version, ...others] = readdirSync(join(folder, "node"));
  assert.deepEqual([[version], others], [readdirSync(join(folder, "python")), []]);
  const names = readdirSync(join(folder, "node", version)).sort();
  assert.deepEqual(names, ["leafpeek.wasm", "licences.txt", "packages.json", "worker.js"]);
  assert.deepEqual(readdirSync(join(folder, "python", version)).sort(), names);
  for (const name of names) assert.ok(readFileSync(join(folder, "node", version, name)).equals(readFileSync(join(folder, "python", version, name))), name);
});
