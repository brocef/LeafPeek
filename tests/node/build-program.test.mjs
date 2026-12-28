// tools/build-program.mjs: what is given out of LeafPeek. The whole build takes several minutes, so it is not run here; what it makes, it checks itself with the functions tested here. One small program is built for real, to see
// that rustc leaves no folder in it. As long as there is a Python, what both forms make is compared. Follows tests/test_build_program.py.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join, sep } from "node:path";
import { test } from "node:test";
import { inflateRawSync } from "node:zlib";
import { NEEDED, copyOf, flagsFor, licences, madeFolder, needsNothing, pageS, put, saysItsVersion, shownByWindows, zipped } from "../../tools/build-program.mjs";
import { Stop, TREE, askedWith, check, telling, userName, withoutFolders } from "../../tools/program-parts.mjs";

process.env.CARGO_NET_OFFLINE = "true"; // no test asks the internet, and cargo would for a package that is not here

const says = (words) => (error) => error instanceof Stop && error.message.includes(words);
const DAY = new Date(Date.UTC(2027, 0, 2, 3, 4, 6));
const cargo = [join(homedir(), ".cargo", "bin", "cargo"), "cargo"].some((one) => spawnSync(one, ["--version"], { stdio: "ignore" }).status === 0);
const noCargo = cargo ? false : "Rust is not on this computer";

function folderFor(t) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-tools-"));
  t.after(() => rmSync(folder, { recursive: true, force: true, maxRetries: 10 }));
  return folder;
}

function write(folder, name, text) {
  mkdirSync(dirname(join(folder, name)), { recursive: true });
  writeFileSync(join(folder, name), text);
}

test("a built program names no folder, and a panic still names its place", { skip: noCargo, timeout: 300_000 }, (t) => {
  // As the packages in rust/ are built: from the folder `rust`, with a file made while building
  const folder = folderFor(t), copy = join(folder, "copy"), rust = join(copy, "rust"), target = join(rust, "target"), name = process.platform === "win32" ? "small.exe" : "small";
  mkdirSync(rust, { recursive: true });
  copyFileSync(join(TREE, "rust", "rust-toolchain.toml"), join(rust, "rust-toolchain.toml"));
  write(rust, "Cargo.toml", '[workspace]\nmembers = ["small"]\nresolver = "3"\n');
  write(rust, "small/Cargo.toml", '[package]\nname = "small"\nversion = "1.0.0"\nedition = "2024"\n');
  write(rust, "small/build.rs", 'fn main() { std::fs::write(std::path::Path::new(&std::env::var("OUT_DIR").unwrap()).join("made.rs"), "pub fn made(n: usize) -> u8 { [1, 2][n] }").unwrap(); }');
  write(rust, "small/src/main.rs", 'include!(concat!(env!("OUT_DIR"), "/made.rs"));\nfn main() {\n    let n = std::env::args().count();\n    if n > 5 { println!("{}", made(n)); }\n    panic!("on purpose");\n}\n');
  const tells = telling(homedir(), userName(), [folder]), file = join(target, "release", name);
  const built = [[], withoutFolders(copy)].map((flags) => {
    askedWith(copy, { CARGO_TARGET_DIR: target }, "cargo", "build", "--offline", "--quiet", "--release", ...(flags.length ? ["--config", `build.rustflags=${JSON.stringify(flags)}`] : []));
    return readFileSync(file);
  });
  assert.throws(() => check("small", built[0], tells), says("would tell")); // else this test would prove nothing
  check("small", built[1], tells);
  assert.ok(spawnSync(file, { encoding: "utf8" }).stderr.includes(`${["small", "src", "main.rs"].join(sep)}:5`));
});

test("the copy holds the commit alone, and what is checked out stays as it is", (t) => {
  const folder = folderFor(t), tree = join(folder, "tree"), git = (...words) => {
    const done = spawnSync("git", ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", ...words], { cwd: tree, encoding: "utf8" });
    assert.equal(done.status, 0, done.stderr);
    return done.stdout;
  };
  for (const name of NEEDED) write(tree, name.includes(".") || name === "LICENSE" ? name : `${name}/file.txt`, "committed\n");
  write(tree, "docs/other.txt", "not needed\n");
  git("init", "-q");
  git("config", "core.autocrlf", "true"); // as on many a Windows computer
  git("add", ".");
  git("commit", "-qm", "one");
  write(tree, "rust/file.txt", "changed\n");
  write(tree, "rust/private.txt", "untracked\n");
  git("add", "rust/private.txt");
  const before = git("status", "--porcelain"), copy = copyOf(tree, "HEAD", join(folder, "copy"));
  assert.equal(readFileSync(join(copy, "rust", "file.txt"), "utf8"), "committed\n");
  assert.deepEqual(readdirSync(copy, { recursive: true, withFileTypes: true }).filter((one) => one.isFile()).length, NEEDED.length);
  assert.equal(git("status", "--porcelain"), before);
  git("rm", "-rqf", "docs/brand");
  git("commit", "-qm", "two");
  assert.throws(() => copyOf(tree, "HEAD", join(folder, "another")), says("docs/brand"));
});

const FILES = { leafpeek: [Buffer.from("program"), true], "LICENCES.txt": [Buffer.from("texts".repeat(100)), false] };

/** The files of a zip, by its list at the end, each with its mode, its time and what it holds. */
function unzipped(data) {
  const end = data.lastIndexOf("PK\x05\x06", undefined, "latin1"), found = {};
  let at = data.readUInt32LE(end + 16);
  for (let n = 0; n < data.readUInt16LE(end + 10); n += 1) {
    const [size, name, from] = [data.readUInt32LE(at + 20), data.readUInt16LE(at + 28), data.readUInt32LE(at + 42)];
    const begin = from + 30 + data.readUInt16LE(from + 26) + data.readUInt16LE(from + 28);
    assert.ok(data.subarray(from + 4, from + 28).equals(data.subarray(at + 6, at + 30))); // it stands before the file as well
    found[data.toString("utf8", at + 46, at + 46 + name)] = { by: data[at + 5], mode: data.readUInt32LE(at + 38) >>> 16, time: data.readUInt32LE(at + 12), holds: inflateRawSync(data.subarray(begin, begin + size)).toString() };
    at += 46 + name;
  }
  return { files: found, comment: data.toString("latin1", end + 22) };
}

test("a zip holds one folder whose program can be started", (t) => {
  const data = zipped("leafpeek-1", FILES, "a".repeat(40), DAY), { files, comment } = unzipped(data);
  assert.ok(data.equals(zipped("leafpeek-1", FILES, "a".repeat(40), DAY)));
  assert.deepEqual(Object.entries(files).map(([name, { by, mode, holds }]) => [name, by, mode, holds]), [["leafpeek-1/leafpeek", 3, 0o100755, "program"], ["leafpeek-1/LICENCES.txt", 3, 0o100644, "texts".repeat(100)]]);
  assert.equal(comment, "a".repeat(40));
  if (process.platform === "win32") return;
  const folder = folderFor(t);
  writeFileSync(join(folder, "one.zip"), data);
  assert.equal(spawnSync("unzip", ["-tq", join(folder, "one.zip")]).status, 0); // somebody else's program finds it whole
});

test("the zip and its checksum are written and told", (t) => {
  const folder = join(folderFor(t), "new", "1"), data = Buffer.from("a zip"), said = [], checksum = createHash("sha256").update(data).digest("hex");
  put(folder, "leafpeek-1-mac.zip", data, FILES, (line) => said.push(line));
  assert.ok(readFileSync(join(folder, "leafpeek-1-mac.zip")).equals(data));
  assert.equal(readFileSync(join(folder, "SHA256SUMS.txt"), "utf8"), `${checksum}  leafpeek-1-mac.zip\n`);
  assert.ok(said[0].includes(checksum) && said[1] === "    leafpeek-1-mac/leafpeek  7 bytes" && said.at(-1).includes("Nothing was published"));
});

test("what Windows shows of the program is in the form that its linker takes", () => {
  // The linker itself is only on Windows. Here every length must lead to the next part, as Windows walks them
  const icon = Buffer.from("\x89PNG and more", "latin1"), data = shownByWindows(icon, "0.4.0-dev"), found = new Map(), full = (length) => Math.ceil(length / 4) * 4;
  let at = 0;
  while (at < data.length) {
    const size = data.readUInt32LE(at), head = data.readUInt32LE(at + 4);
    found.set(data.readUInt16LE(at + 10), data.subarray(at + head, at + head + size));
    at += head + full(size);
  }
  assert.equal(at, data.length);
  assert.deepEqual([...found.keys()], [0, 3, 14, 16]);
  assert.ok(found.get(3).equals(icon));
  const blocks = (inside) => {
    const its = {};
    for (let begin = 0; begin < inside.length;) {
      const [length, words, text] = [0, 2, 4].map((n) => inside.readUInt16LE(begin + n));
      let end = begin + 6;
      while (inside.readUInt16LE(end)) end += 2;
      const value = begin + full(end + 2 - begin), after = value + words * (text ? 2 : 1), more = inside.subarray(begin + full(after - begin), begin + length);
      its[inside.toString("utf16le", begin + 6, end)] = more.length ? blocks(more) : inside.subarray(value, after);
      begin += full(length);
    }
    return its;
  };
  const held = blocks(found.get(16)).VS_VERSION_INFO;
  assert.deepEqual([found.get(16).readUInt32LE(48), found.get(16).readUInt32LE(52)], [4, 0]); // 0.4 and 0.0
  assert.equal(held.StringFileInfo["040904B0"].ProductVersion.toString("utf16le"), "0.4.0-dev\0");
  assert.deepEqual([...held.VarFileInfo.Translation], [9, 4, 0xb0, 4]);
});

test("for Windows the C library goes into the program, and with it its icon and its version", { skip: noCargo }, (t) => {
  const copy = folderFor(t);
  for (const name of ["docs/brand/leafpeek-icon-256.png", "rust/rust-toolchain.toml"]) write(copy, name, readFileSync(join(TREE, name)));
  write(copy, "rust/Cargo.toml", '[package]\nname = "leafpeek"\nversion = "1.2.3"\nedition = "2024"\n');
  write(copy, "rust/src/lib.rs", "");
  write(copy, "rust/Cargo.lock", 'version = 4\n\n[[package]]\nname = "leafpeek"\nversion = "1.2.3"\n');
  assert.deepEqual(flagsFor(copy, "aarch64-apple-darwin"), withoutFolders(copy));
  const shown = join(copy, "shown.res");
  assert.deepEqual(flagsFor(copy, "x86_64-pc-windows-msvc").slice(-4), ["-Ctarget-feature=+crt-static", "-Clink-arg=/PDBALTPATH:%_PDB%", "-Clink-arg=/Brepro", `-Clink-arg=${shown}`]);
  assert.ok(readFileSync(shown).equals(shownByWindows(readFileSync(join(TREE, "docs/brand/leafpeek-icon-256.png")), "1.2.3")));
  assert.throws(() => needsNothing(Buffer.from("\0VCRUNTIME140.dll\0")), says("not every computer has"));
});

test("the folder for the copy is made, and one that cannot be is said", (t) => {
  const folder = folderFor(t), wanted = join(folder, "a", "b");
  assert.deepEqual([madeFolder(wanted), madeFolder(wanted), existsSync(wanted)], [wanted, wanted, true]);
  write(folder, "file", "");
  assert.throws(() => madeFolder(join(folder, "file", "c")), says("in which the copy is to be built, cannot be made"));
});

test("a program that does not say its version stops the build", { skip: process.platform === "win32" ? "it is tried with a script of the shell" : false }, () => {
  saysItsVersion(Buffer.from("#!/bin/sh\necho leafpeek 1.2.3\n"), "leafpeek", "1.2.3");
  assert.throws(() => saysItsVersion(Buffer.from("#!/bin/sh\necho leafpeek 1.2.30\n"), "leafpeek", "1.2.3"), says("and not 1.2.3."));
  assert.throws(() => saysItsVersion(Buffer.from("#!/bin/sh\necho 1.2.3; exit 1\n"), "leafpeek", "1.2.3"), says("and not 1.2.3."));
});

test("what the web page holds has its licence", (t) => {
  const parts = pageS(TREE), folder = folderFor(t);
  assert.deepEqual(parts.map(([{ name }]) => name), ["react", "react-dom", "scheduler"]);
  assert.ok(parts.every(([, text]) => text.includes("Meta Platforms")));
  for (const name of ["web/library/package.json", "web/local-app/package.json", "package-lock.json"]) {
    const what = JSON.parse(readFileSync(join(TREE, name), "utf8"));
    if (name.includes("local-app")) what.dependencies.another = "1";
    write(folder, name, JSON.stringify(what));
  }
  assert.throws(() => pageS(folder), says("another"));
});

const TARGETS = ["aarch64-apple-darwin", "x86_64-pc-windows-msvc"];

const NOT_FETCHED = "cargo has not fetched every package on this computer: cargo fetch, in rust/";

/** The licences for this system, or null where cargo has not fetched the packages of that system. */
function licencesFor(target) {
  try {
    return licences(TREE, target);
  } catch (error) {
    if (error instanceof Stop && /offline|download/.test(error.message)) return null;
    throw error;
  }
}

for (const target of TARGETS) {
  test(`every part of the program for ${target} has its licence`, { skip: noCargo }, (t) => {
    const text = licencesFor(target)?.toString("utf8");
    if (text === undefined) return t.skip(NOT_FETCHED);
    for (const part of ["LeafPeek 0.4", "PyYAML 6", "Unicode's data on letters 16", "Rust's standard library", "SQLite 3.", "react-dom 19", "serde_json 1", target.includes("windows") ? "windows 0" : "objc2-app-kit 0"]) assert.ok(text.includes(`\n${part}`), part);
    assert.ok(text.includes("Ingy döt Net") && text.includes("UNICODE LICENSE V3"));
    assert.equal(text.includes("Mads Marquart"), target.includes("apple"));
  });
}

const PYTHONS = [join(TREE, ".venv", "bin", "python"), "python3.14", "python3.13", "python3"];
const python = PYTHONS.find((one) => spawnSync(one, ["-c", "import sys; sys.exit(sys.version_info < (3, 13))"], { stdio: "ignore" }).status === 0);
const OLD = join(TREE, "tools", "build_program.py"); // it goes with LeafPeek's Python, and with it this test

test("both forms make the same for Windows' linker, the same licences and the same zip", { skip: noCargo || (python && existsSync(OLD) ? false : "there is no Python form to compare with") }, (t) => {
  const folder = folderFor(t), icon = join(TREE, "docs/brand/leafpeek-icon-256.png");
  const texts = TARGETS.map((target) => [target, licencesFor(target)]).filter(([, text]) => text);
  if (texts.length === 0) return t.skip(NOT_FETCHED);
  writeFileSync(join(folder, "ask.py"), `
import sys
from datetime import UTC, datetime
from pathlib import Path
tree, folder = Path(sys.argv[1]), Path(sys.argv[2])
sys.path[:0] = [str(tree / "tools"), str(tree)]
import build_program as old
for version in ("0.4.0-dev", "1.2.3"):
    (folder / f"{version}.res").write_bytes(old.shown_by_windows(Path(sys.argv[3]).read_bytes(), version))
for target in sys.argv[4:]:
    (folder / f"{target}.txt").write_bytes(old.licences(tree, target))
(folder / "one.zip").write_bytes(old.zipped("leafpeek-1", {"leafpeek": (b"program", True), "LICENCES.txt": (b"texts" * 100, False)}, "a" * 40, datetime(2027, 1, 2, 3, 4, 6, tzinfo=UTC)))
`);
  const done = spawnSync(python, [join(folder, "ask.py"), TREE, folder, icon, ...texts.map(([target]) => target)], { encoding: "utf8" });
  assert.equal(done.status, 0, done.stderr);
  for (const version of ["0.4.0-dev", "1.2.3"]) assert.ok(readFileSync(join(folder, `${version}.res`)).equals(shownByWindows(readFileSync(icon), version)), version);
  for (const [target, text] of texts) assert.ok(readFileSync(join(folder, `${target}.txt`)).equals(text), target);
  assert.deepEqual(unzipped(readFileSync(join(folder, "one.zip"))), unzipped(zipped("leafpeek-1", FILES, "a".repeat(40), DAY))); // how small it gets depends on the program that packs it
});
