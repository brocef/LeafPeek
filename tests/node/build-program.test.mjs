// tools/build-program.mjs: what is given out of LeafPeek. The whole build takes several minutes, so it is not run here; what it makes, it checks itself with the functions tested here. One small program is built for real, to see
// that rustc leaves no folder in it.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { chmodSync, copyFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join, sep } from "node:path";
import { test } from "node:test";
import { inflateRawSync } from "node:zlib";
import { NEEDED, OVERLAY, WHOLE, copyOf, flagsFor, flagsOf, folderOf, licences, madeFolder, missing, missingAt, needsNothing, overlay, put, saysItsSite, saysItsVersion, shownByWindows, siteOf, zipped } from "../../tools/build-program.mjs";
import { Stop, TREE, askedWith, check, namedIn, telling, userName, withoutFolders } from "../../tools/program-parts.mjs";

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
  const mac = "aarch64-apple-darwin", windows = "x86_64-pc-windows-msvc", icon = readFileSync(join(TREE, "docs/brand/leafpeek-icon-256.png"));
  assert.deepEqual([flagsFor(copy, mac), flagsOf(copy, mac, OVERLAY)], [withoutFolders(copy), []]);
  assert.deepEqual(flagsFor(copy, windows).slice(-3), ["-Ctarget-feature=+crt-static", "-Clink-arg=/PDBALTPATH:%_PDB%", "-Clink-arg=/Brepro"]);
  for (const which of [WHOLE, OVERLAY]) {
    const shown = join(copy, "rust", "target", `shown-${which.name}.res`);
    assert.deepEqual(flagsOf(copy, windows, which), [`-Clink-arg=${shown}`]);
    assert.ok(readFileSync(shown).equals(shownByWindows(icon, "1.2.3", which)));
  }
  const holds = (text) => shownByWindows(icon, "1.2.3", OVERLAY).includes(Buffer.from(`${text}\0`, "utf16le"));
  assert.ok(holds("LeafPeek overlay") && holds("leafpeek-overlay.exe") && !holds("leafpeek.exe"));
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

test("an overlay that was built for another page than was asked for stops the build", { skip: process.platform === "win32" ? "it is tried with a script of the shell" : false }, () => {
  const built = (words) => Buffer.from(`#!/bin/sh\n[ "$1" = --help ] && echo "  ${words}"\n`), none = "(needed, since this copy was built for no page)";
  saysItsSite(built("(without it: https://example.org)"), "leafpeek-overlay", "https://example.org");
  saysItsSite(built(none), "leafpeek-overlay", "");
  for (const [words, site] of [[none, "https://example.org"], ["(without it: https://example.org)", ""], ["(without it: https://example.org.other)", "https://example.org"]]) {
    assert.throws(() => saysItsSite(built(words), "leafpeek-overlay", site), says("does not say"));
  }
});

test("the whole tool gives out no overlay that holds a word of LeafPeek for development", () => {
  const made = (text) => overlay(TREE, "x86_64-pc-windows-msvc", "windows-x64", { build: () => Buffer.from(text) });
  assert.throws(() => made("Discard Last"), says('The overlay holds "Discard Last"'));
  assert.throws(() => made("Discard Lost"), (error) => !error.message.includes("Discard")); // it is no program at all, which is said by what looks next
});

test("--site takes the address of a page alone", () => {
  for (const [given, site] of [["https://example.org", "https://example.org"], ["https://Example.org:443/", "https://example.org"], ["http://localhost:3000", "http://localhost:3000"]]) assert.equal(siteOf(given), site);
  for (const given of ["", "example.org", "http://example.org", "https://example.org/play", "https://example.org/?a", "https://a@example.org", "file:///a", "https://example.org/#a"]) {
    assert.throws(() => siteOf(given), says("--site takes the address of a page"), given);
  }
});

test("a Mac's start file starts the overlay beside it, wherever that lies, and with no word", { skip: process.platform === "win32" ? "it is a script of the shell" : false }, (t) => {
  const folder = join(folderFor(t), "a folder $HOME"), start = join(folder, "Start the overlay.command");
  write(folder, "leafpeek-overlay", '#!/bin/sh\necho "started with $# words"\nexit 7\n');
  copyFileSync(join(TREE, "tools", "program-parts", "Start the overlay.command"), start);
  for (const file of ["leafpeek-overlay", "Start the overlay.command"]) chmodSync(join(folder, file), 0o755);
  const done = spawnSync(start, { cwd: "/", encoding: "utf8" });
  assert.deepEqual([done.status, done.stdout], [7, "The overlay runs while this window is open. To end it, use Close overlay in its settings, press Ctrl+C here, or close this window.\nstarted with 0 words\n"]);
});

test("the builder says why what it made is no release, and nothing when it knows of no reason", () => {
  const right = { version: "0.5.0", site: "https://example.org", changed: false, main: "origin/main", inMain: true, notes: ["docs/release-notes/v0.5.0.md", "docs/release-notes/upcoming/README.md"], reasons: "# About this file\n\n" };
  assert.deepEqual(missing(right), []);
  const wrong = [
    [{ version: "0.5.0-dev" }, "one between two versions"], [{ site: "" }, "--site"], [{ changed: true }, "not committed"], [{ inMain: false }, "not in origin/main, as this computer fetched it last."], [{ main: "main", inMain: false }, "not in main of this computer, which was asked since there is no origin/main."], [{ notes: ["docs/release-notes/v0.4.0.md"] }, "no release notes, docs/release-notes/v0.5.0.md"],
    [{ notes: [...right.notes, "docs/release-notes/upcoming/a.md", "docs/release-notes/upcoming/b.md"] }, "2 release notes still wait"], [{ reasons: "# About\r\nOne thing.\r\n" }, "One thing."],
  ];
  for (const [change, words] of wrong) {
    const said = missing({ ...right, ...change });
    assert.ok(said.length === 1 && said[0].includes(words), `${words}: ${said}`);
  }
  assert.equal(missing({ ...right, reasons: "One.\nTwo.\n" }).length, 2);
  assert.deepEqual([folderOf("build", [], "0.5.0"), folderOf("build", ["One."], "0.5.0")], [join("build", "release", "0.5.0"), join("build", "no-release", "0.5.0")]);
});

test("a commit counts as in main when others can fetch it there, and a new file is seen whatever this computer is set to", (t) => {
  const tree = folderFor(t), git = (...words) => {
    const done = spawnSync("git", ["-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false", ...words], { cwd: tree, encoding: "utf8" });
    assert.equal(done.status, 0, done.stderr);
    return done.stdout.trim();
  };
  const why = () => missingAt(tree, git("rev-parse", "HEAD"), "0.5.0", "https://example.org");
  write(tree, "docs/release-notes/v0.5.0.md", "# LeafPeek 0.5.0\n");
  write(tree, "tools/no-release-yet.txt", "# About this file\n");
  git("init", "-q", "-b", "main");
  git("add", ".");
  git("commit", "-qm", "one");
  assert.deepEqual(why(), []); // there is no origin/main
  git("update-ref", "refs/remotes/origin/main", "HEAD");
  assert.deepEqual(why(), []);
  git("commit", "-qm", "two", "--allow-empty");
  assert.deepEqual(why(), ["The commit is not in origin/main, as this computer fetched it last."]); // though it is in this computer's main
  git("update-ref", "-d", "refs/remotes/origin/main");
  git("checkout", "-q", "-b", "another");
  git("commit", "-qm", "three", "--allow-empty");
  assert.deepEqual(why(), ["The commit is not in main of this computer, which was asked since there is no origin/main."]);
  git("branch", "-f", "main");
  git("config", "status.showUntrackedFiles", "no");
  write(tree, "docs/release-notes/upcoming/a.md", "new\n");
  assert.deepEqual(why(), ["There are changes here that are not committed, and so not in what was built."]);
  git("rm", "-q", "tools/no-release-yet.txt");
  git("commit", "-qm", "four");
  assert.throws(why, says("git show failed")); // the file of reasons is gone: nothing is known, and nothing is written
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

// What is in the overlay besides LeafPeek itself: Unicode's data and Rust's own library, and these packages. The list in rust/dev/tests/repository/overlay_alone/packages.rs also has those that only help to build it
const BESIDES = ["LeafPeek", "Unicode's data on letters", "Rust's standard library"];
const BOTH = "block-buffer bytes cfg-if chacha20 const-oid cpufeatures crypto-common data-encoding digest getrandom http httparse hybrid-array itoa jiff jiff-core log memchr rand rand_core serde serde_core serde_json sha1 thiserror tungstenite typenum zmij";
const ONE = {
  "aarch64-apple-darwin": "bitflags libc objc2 objc2-app-kit objc2-core-foundation objc2-core-graphics objc2-encode objc2-foundation",
  "x86_64-pc-windows-msvc": "jiff-tzdb jiff-tzdb-platform windows windows-collections windows-core windows-future windows-link windows-numerics windows-reference windows-result windows-strings windows-threading windows-time",
};
/** What a text of licences names too much or lacks for this system. */
function differences(text, target) {
  const names = new Set(namedIn(text).map((one) => one.replace(/ [^ ]+$/, ""))), wanted = new Set([...BESIDES, ...`${BOTH} ${ONE[target]}`.split(" ")]);
  return [...[...names].filter((name) => !wanted.has(name)).map((name) => `${name} too much`), ...[...wanted].filter((name) => !names.has(name)).map((name) => `${name} is missing`)];
}

for (const target of TARGETS) {
  test(`every part of the overlay for ${target} has its licence, and nothing else is named`, { skip: noCargo }, (t) => {
    const text = licencesFor(target)?.toString("utf8");
    if (text === undefined) return t.skip(NOT_FETCHED);
    assert.deepEqual(differences(text, target), []);
    assert.ok(text.includes("UNICODE LICENSE V3") && text.includes("Permission is hereby granted"));
    assert.equal(text.includes("Mads Marquart"), target.includes("apple"));
    // One that is lost and one that is no part of it are noticed
    const part = /#{78}\nserde_json .+\n(?:.+\n)+?#{78}\n/.exec(text)[0];
    assert.deepEqual(differences(text.replace(part, ""), target), ["serde_json is missing"]);
    assert.deepEqual(differences(`${text}\n${part.replace("serde_json 1", "curl 1")}`, target), ["curl too much"]);
  });
}

// What tools/build_program.py of version 0.3 made of the same icon and versions, and Windows' linker took
const FOR_THE_LINKER = { "0.4.0-dev": "bce4e23d5e6bd137b316f5614fe8788116da3cf6f33c8e713bfbab592b8101b0", "1.2.3": "1ce8ae4a0abb35a5225d197d9a630785c43c391367504beaef06f9bbd6b5c208" };

test("what Windows shows of the program is, byte for byte, what its linker has taken before", () => {
  const icon = readFileSync(join(TREE, "docs/brand/leafpeek-icon-256.png"));
  for (const [version, sum] of Object.entries(FOR_THE_LINKER)) assert.equal(createHash("sha256").update(shownByWindows(icon, version)).digest("hex"), sum, version);
});
