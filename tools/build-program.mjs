// Builds what is given out of LeafPeek for the computer that this runs on, and says what it built:
//
//     node tools/build-program.mjs --site https://example.org        into build/release/<version>/, or build/no-release/<version>/
//
// That is the overlay, `leafpeek-overlay`, for the page at --site: the one program for a player's computer (docs/design.md, section 2). It is searched for what it may not hold (tools/what-it-holds.mjs). `leafpeek` itself is for
// developers and not given out; tests/program/ builds it to see that this search finds something.
//
// It builds from a fresh copy of the commit that is checked out, so nothing gets in that Git does not hold. In the zip lie the program, LICENCES.txt and, for a Mac, a file to double-click. As long as anything is
// missing for a release that it knows of (`missing`), it says so at the end, and the zip goes into the folder `no-release`: what lies in `release` had no such reason. The files for web pages are made by
// tools/build-reader.mjs. No built file may tell who built it or where: each is searched for this computer's folders and the user's name. Nothing is published here.
// docs/work/2026-12-27-build-and-give-out-leafpeek-as-single-programs/spec/spec.md says why it is so. This needs Node, Rust and Git, and no package of npm's.
import { spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { parseArgs } from "node:util";
import { crc32, deflateRawSync } from "node:zlib";
import { holdsNoCapture, holdsNoDevelopment, isSmall, licencesFit } from "./what-it-holds.mjs";
import { IN_THE_OVERLAY, PARTS, Stop, TREE, asked, askedWith, check, crates, partsOf, telling, userName, withoutFolders, written } from "./program-parts.mjs";

/** Of the repository. Its longest paths, which Windows refuses, are elsewhere. */
export const NEEDED = ["LICENSE", "docs/brand", "leafpeek", "rust", "tools"];
/** The two programs: cargo's name for the package, the program's own, and what Windows calls it where it lists programs. */
export const WHOLE = { crate: "leafpeek", name: "leafpeek", title: "LeafPeek" }, OVERLAY = { crate: "leafpeek-overlay-program", name: "leafpeek-overlay", title: "LeafPeek overlay" };
export const SYSTEMS = { "darwin arm64": "mac-arm64", "win32 x64": "windows-x64" }; // what is given out, by the names that Node has for a computer
// What the programs are built for, and written in them. `leafpeek`, which tests/program/ builds in the same way, needs it: 14 is the first with SCScreenshotManager, by which rust/mac-dev takes its pictures. The overlay takes
// none, and may start on an older one, which nobody has tried. A start is not enough: it finds the game's window from macOS 27 on, and says so on an older one (rust/overlay-program/src/names.rs).
const OLDEST_MAC = "14.0";
const SUMS = "SHA256SUMS.txt", LICENCES = "LICENCES.txt", START = "Start the overlay.command";
const REASONS = "tools/no-release-yet.txt", NOTES = "docs/release-notes"; // of the commit

function git(tree, words, { input, env = {} } = {}) {
  // A Windows computer may be set to other line ends, which would get into the copy too
  const done = spawnSync("git", ["-c", "core.autocrlf=false", "-c", "core.eol=lf", ...words], { cwd: tree, input, env: { ...process.env, ...env }, maxBuffer: 2 ** 30 });
  if (done.status !== 0) throw new Stop(`git ${words[0]} failed:\n${(done.stderr?.toString() || String(done.error ?? "")).trim()}`);
  return done.stdout;
}

/** The files of this commit that the build needs, in a new folder. Git writes them itself, by a list of its own beside the folder, so what is checked out in `tree` stays as it is. */
export function copyOf(tree, commit, folder) {
  mkdirSync(folder, { recursive: true });
  const env = { GIT_INDEX_FILE: `${folder}.index` };
  git(tree, ["read-tree", commit], { env });
  const names = git(tree, ["ls-files", "-z", "--error-unmatch", "--", ...NEEDED], { env });
  git(tree, ["checkout-index", "-z", "--stdin", `--prefix=${folder.replaceAll("\\", "/")}/`], { env, input: names });
  return folder;
}

/** Whole numbers one after the other, the lowest byte first: each with how many bytes it takes. */
function packed(...numbers) {
  const out = Buffer.alloc(numbers.reduce((all, [, bytes]) => all + bytes, 0));
  let at = 0;
  for (const [value, bytes] of numbers) at = out.writeUIntLE(value, at, bytes);
  return out;
}
const short = (...values) => packed(...values.map((value) => [value, 2])), long = (...values) => packed(...values.map((value) => [value, 4]));
/** What is missing to a whole 4 bytes. */
const upTo4 = (length) => Buffer.alloc((4 - (length % 4)) % 4);
const wide = (text) => Buffer.from(`${text}\0`, "utf16le");

/** One entry of a .res file, which Microsoft's linker takes: https://learn.microsoft.com/en-us/windows/win32/menurc/resourceheader. */
const resource = (kind, number, data) => Buffer.concat([long(data.length, 32), short(0xffff, kind, 0xffff, number), long(0), short(0x30, kind ? 0x409 : 0), long(0, 0), data, upTo4(data.length)]);

/** A block of a version's information: https://learn.microsoft.com/en-us/windows/win32/menurc/versioninfo. Each part begins at a whole 4 bytes. */
function named(key, value, words, text, inside = Buffer.alloc(0)) {
  const name = wide(key), head = Buffer.concat([name, upTo4(6 + name.length)]), its = inside.length ? Buffer.concat([value, upTo4(value.length)]) : value;
  return Buffer.concat([short(6 + head.length + its.length + inside.length, words, text ? 1 : 0), head, its, inside]);
}

/** What Windows shows of the program: its icon, name and version. Virus scanners look at them too. */
export function shownByWindows(icon, version, { name, title } = WHOLE) {
  const [major, minor, patch, build] = [...(version.split("-")[0].match(/\d+/g) ?? []).map(Number), 0, 0, 0, 0], numbers = [((major << 16) | minor) >>> 0, ((patch << 16) | build) >>> 0];
  const fixed = long(0xfeef04bd, 0x10000, ...numbers, ...numbers, 0x3f, 0, 0x40004, 1, 0, 0, 0), none = Buffer.alloc(0);
  const texts = { FileDescription: title, FileVersion: version, InternalName: name, LegalCopyright: "MIT licence, see LICENCES.txt", OriginalFilename: `${name}.exe`, ProductName: "LeafPeek", ProductVersion: version };
  const lines = Object.entries(texts).flatMap(([key, text]) => {
    const line = named(key, wide(text), text.length + 1, true);
    return [line, upTo4(line.length)];
  });
  const strings = named("StringFileInfo", none, 0, true, named("040904B0", none, 0, true, Buffer.concat(lines)));
  const languages = named("VarFileInfo", none, 0, true, named("Translation", short(0x409, 0x4b0), 4, false));
  const information = named("VS_VERSION_INFO", fixed, fixed.length, false, Buffer.concat([strings, upTo4(strings.length), languages]));
  const sizes = Buffer.concat([short(0, 1, 1), Buffer.from([0, 0, 0, 0]), short(1, 32), long(icon.length), short(1)]); // 0 means 256 pixels
  return Buffer.concat([resource(0, 0, none), resource(3, 1, icon), resource(14, 1, sizes), resource(16, 1, information)]);
}

/** What rustc is told besides, for this computer's kind. */
export function flagsFor(copy, target) {
  const flags = withoutFolders(copy);
  // Microsoft's C library goes into the program, since not every computer has it. The file for debuggers is named without its folder. And with /Brepro the linker writes no
  // time and no number made by chance, so that the same commit gives the same program and anybody can check a download
  return target.includes("windows") ? [...flags, "-Ctarget-feature=+crt-static", "-Clink-arg=/PDBALTPATH:%_PDB%", "-Clink-arg=/Brepro"] : flags;
}

/** What rustc is told for this one program alone, so that the packages below both are built once. */
export function flagsOf(copy, target, which) {
  if (!target.includes("windows")) return [];
  const folder = join(copy, "rust", "target"), shown = join(folder, `shown-${which.name}.res`);
  mkdirSync(folder, { recursive: true });
  writeFileSync(shown, shownByWindows(readFileSync(join(copy, "docs", "brand", "leafpeek-icon-256.png")), versionOf(copy), which));
  return [`-Clink-arg=${shown}`];
}

/** One of the two programs, built with the profile `release`, without the names of its functions. `site`: the page that the overlay draws for when it is told of none. */
export function program(copy, target, which, { jobs, site = "" } = {}) {
  const said = askedWith(copy, { MACOSX_DEPLOYMENT_TARGET: OLDEST_MAC, CARGO_TARGET_DIR: join(copy, "rust", "target"), LEAFPEEK_SITE: site }, "cargo", "rustc", "--release", "--locked", "--quiet", "--message-format=json",
    "-p", which.crate, "--bin", which.name, ...(jobs ? ["--jobs", String(jobs)] : []), "--config", `target.${target}.rustflags=${JSON.stringify(flagsFor(copy, target))}`, "--config", 'profile.release.strip="symbols"',
    "--", ...flagsOf(copy, target, which));
  const made = said.split("\n").filter((line) => line.startsWith("{")).map((line) => JSON.parse(line)).filter(({ executable, target: its }) => executable && its.name === which.name);
  if (!made.length) throw new Stop("cargo did not say where it put the program.");
  return needsNothing(readFileSync(made.at(-1).executable));
}

/** The address as the overlay takes it: a page's, without anything behind the name and the port. */
export function siteOf(given) {
  const address = URL.parse(given), here = ["localhost", "127.0.0.1"].includes(address?.hostname);
  if (!address || !(address.protocol === "https:" || (address.protocol === "http:" && here)) || address.href !== `${address.origin}/`) {
    throw new Stop(`--site takes the address of a page, such as https://example.org, and not ${JSON.stringify(given)}.`);
  }
  return address.origin;
}

/** Gives the program back when it runs on a computer that has nothing but its system. */
export function needsNothing(data) {
  if (data.toString("latin1").toLowerCase().includes("vcruntime140")) throw new Stop("The program needs VCRUNTIME140.dll, which not every computer has.");
  return data;
}

export function licences(copy, target) {
  const parts = partsOf(copy, crates(copy, [OVERLAY.crate], target), IN_THE_OVERLAY);
  parts[0][0].version = versionOf(copy);
  return written("The parts of LeafPeek's overlay, each with its licence.\n", parts);
}

function versionOf(copy) {
  return JSON.parse(asked(copy, "cargo", "metadata", "--locked", "--no-deps", "--format-version", "1")).packages.find(({ name }) => name === "leafpeek").version;
}

/** A zip with one folder in it. Each file is given with whether it can be started. The same files give the same bytes on one computer. How a zip is made up: https://pkware.cachefly.net/webdocs/casestudies/APPNOTE.TXT. */
export function zipped(folder, files, commit, when) {
  const time = (when.getUTCHours() << 11) | (when.getUTCMinutes() << 5) | (when.getUTCSeconds() >> 1), day = ((when.getUTCFullYear() - 1980) << 9) | ((when.getUTCMonth() + 1) << 5) | when.getUTCDate();
  const parts = [], list = [];
  let at = 0;
  for (const [name, [data, starts]] of Object.entries(files)) {
    const path = Buffer.from(`${folder}/${name}`), small = deflateRawSync(data, { level: 9 });
    const facts = Buffer.concat([short(20, 0, 8, time, day), long(crc32(data), small.length, data.length), short(path.length, 0)]); // it takes version 2.0 to unpack, and nothing special is about it
    parts.push(long(0x04034b50), facts, path, small);
    const mode = (0o100000 | (starts ? 0o755 : 0o644)) * 2 ** 16;
    list.push(long(0x02014b50), Buffer.from([20, 3]), facts, short(0, 0, 0), long(mode, at), path); // 3: the way of Unix, for what may be started
    at += 4 + facts.length + path.length + small.length;
  }
  const central = Buffer.concat(list), count = Object.keys(files).length, comment = Buffer.from(commit, "ascii"); // `unzip -z` shows it: the files of one release come from one commit
  return Buffer.concat([...parts, central, long(0x06054b50), short(0, 0, count, count), long(central.length, at), short(comment.length), comment]);
}

/** What the program prints when it is started once with this word, alone in an empty folder. With the two words that it is tried with, it reads and writes nothing else. */
function said(data, name, word) {
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-try-")), file = join(folder, name);
  try {
    writeFileSync(file, data);
    chmodSync(file, 0o755);
    const kept = Object.fromEntries(Object.entries(process.env).filter(([one]) => one.toUpperCase() === "SYSTEMROOT")); // without which Windows starts little
    const done = spawnSync(file, [word], { cwd: folder, env: { ...kept, HOME: folder, USERPROFILE: folder }, encoding: "utf8", timeout: 60_000, killSignal: "SIGKILL" });
    return [done.status === 0, `${done.stdout ?? ""}${done.stderr ?? ""}${done.error ?? ""}`.trim()];
  } finally {
    rmSync(folder, { recursive: true, force: true, maxRetries: 10 }); // Windows may hold the program for a moment
  }
}

export function saysItsVersion(data, name, version) {
  const [well, text] = said(data, name, "--version");
  if (!well || !text.split(/\s+/).includes(version)) throw new Stop(`The program was built, but \`${name} --version\` says ${JSON.stringify(text)} and not ${version}.`);
}

/** Whether the overlay was built for this page, or for none with "". Its help says so. */
export function saysItsSite(data, name, site) {
  const [well, text] = said(data, name, "--help"), wanted = site ? `(without it: ${site})` : "(needed, since this copy was built for no page)";
  if (!well || !text.includes(wanted)) throw new Stop(`The overlay was built, but \`${name} --help\` does not say ${JSON.stringify(wanted)}: ${JSON.stringify(text)}`);
}

/** The overlay as it may be given out, or the reason why not.
 * @param build what gives the program. Only a test hands in another */
export function overlay(copy, target, system, { jobs, site = "", build = program } = {}) {
  const data = isSmall(holdsNoCapture(holdsNoDevelopment(build(copy, target, OVERLAY, { jobs, site })), system)), name = fileOf(system);
  saysItsVersion(data, name, versionOf(copy));
  saysItsSite(data, name, site);
  return data;
}

const fileOf = (system) => (system.startsWith("windows") ? `${OVERLAY.name}.exe` : OVERLAY.name);

/** What a player finds in the folder after unpacking: each file by its name, with whether it can be started. */
export function filesFor(copy, target, system, data) {
  const files = { [fileOf(system)]: [data, true], [LICENCES]: [licencesFit(data, licences(copy, target)), false] };
  if (!system.startsWith("windows")) files[START] = [Buffer.from(readFileSync(join(copy, PARTS, START), "utf8").replaceAll("\r\n", "\n")), true]; // on Windows the program itself is double-clicked
  return files;
}

/** Why what is built is no release, each in a sentence. None: the command knows of nothing, and the owner still decides. `main`: the branch that was asked; `inMain`: what it answered. */
export function missing({ version, site, changed, main, inMain, notes, reasons }) {
  const waiting = notes.filter((name) => name.startsWith(`${NOTES}/upcoming/`) && !name.endsWith("/README.md")).length;
  return [
    version.includes("-") && `The number ${version} is one between two versions.`,
    !site && "The overlay was built for no page, so a double click ends with an error: name the page with --site.",
    changed && "There are changes here that are not committed, and so not in what was built.",
    !inMain && `The commit is not in ${main}${main === "main" ? " of this computer, which was asked since there is no origin/main" : ", as this computer fetched it last"}.`,
    !version.includes("-") && !notes.includes(`${NOTES}/v${version}.md`) && `There are no release notes, ${NOTES}/v${version}.md.`,
    waiting && `${waiting} release notes still wait in ${NOTES}/upcoming/.`,
    ...reasons.split(/\r?\n/).filter((line) => line.trim() && !line.startsWith("#")),
  ].filter(Boolean);
}

/** The same for a commit. What others can fetch counts, and so `origin/main` where there is one: a commit can be in this computer's `main` alone. */
export function missingAt(tree, commit, version, site) {
  const well = (...words) => spawnSync("git", words, { cwd: tree, stdio: "ignore" }).status === 0;
  const main = well("rev-parse", "--verify", "--quiet", "refs/remotes/origin/main") ? "origin/main" : "main", inMain = well("merge-base", "--is-ancestor", commit, `refs/${main === "main" ? "heads" : "remotes"}/${main}`);
  const notes = git(tree, ["ls-tree", "-r", "-z", "--name-only", "--full-tree", commit, "--", `${NOTES}/`]).toString().split("\0").filter(Boolean);
  const changed = git(tree, ["status", "--porcelain", "--untracked-files=normal"]).length > 0; // said here, since a person's own setting can leave new files out
  return missing({ version, site, changed, main, inMain, notes, reasons: git(tree, ["show", `${commit}:${REASONS}`]).toString() });
}

/** The folder for a version's zip: one that says so, when there is any reason against a release. */
export const folderOf = (to, why, version) => join(to, why.length ? "no-release" : "release", version);

/** Writes the zip and its checksum, in the form that `shasum -c` reads, and says what they are. */
export function put(folder, name, data, files, say = (line) => process.stdout.write(`${line}\n`)) {
  mkdirSync(folder, { recursive: true });
  const checksum = createHash("sha256").update(data).digest("hex");
  writeFileSync(join(folder, name), data);
  writeFileSync(join(folder, SUMS), `${checksum}  ${name}\n`);
  say(`${name}  ${(data.length / 1e6).toFixed(1)} MB  sha256 ${checksum}`);
  for (const [file, [its]] of Object.entries(files)) say(`    ${name.replace(/\.zip$/, "")}/${file}  ${its.length.toLocaleString("en-US")} bytes`);
  say(`It is in ${folder}, with ${SUMS}. Nothing was published.`);
}

/** Makes the folder where it is not there yet. */
export function madeFolder(folder) {
  try {
    mkdirSync(folder, { recursive: true });
  } catch (error) {
    throw new Stop(`The folder ${folder}, in which the copy is to be built, cannot be made: ${error.message}`);
  }
  return folder;
}

function build(tree, to, workIn, jobs, site) {
  const system = SYSTEMS[`${process.platform} ${process.arch}`];
  if (!system) throw new Stop(`The overlay is given out for ${Object.values(SYSTEMS).join(" and ")}, and this computer is ${process.platform} ${process.arch}.`);
  const commit = git(tree, ["rev-parse", "HEAD"]).toString().trim(), when = new Date(Number(git(tree, ["show", "-s", "--format=%ct", commit]).toString()) * 1000);
  // On a Mac the linker's mark in the program (LC_UUID) depends on how long this folder's name is, so its length never changes
  const work = mkdtempSync(join(madeFolder(workIn), "leafpeek-js"));
  try {
    const copy = copyOf(tree, commit, join(work, "copy")), compiler = asked(copy, "rustc", "-vV"), target = /^host: (\S+)/m.exec(compiler)[1], version = versionOf(copy);
    const why = missingAt(tree, commit, version, site); // before anything is written: a zip has to lie where it says what it is
    process.stdout.write(`LeafPeek's overlay ${version} for ${system}, from commit ${commit}, with ${compiler.split("\n")[0]}. This takes about a minute.\n`);
    const files = filesFor(copy, target, system, overlay(copy, target, system, { jobs, site })), tells = telling(homedir(), userName(), [tree, work]);
    // Licences name their authors, one of whom may be called as this computer's user
    for (const [file, [data]] of Object.entries(files)) check(file, data, tells.filter(([what]) => !(file === LICENCES && what.startsWith("the user name"))));
    const whole = `${OVERLAY.name}-${version}-${system}`;
    put(folderOf(to, why, version), `${whole}.zip`, zipped(whole, files, commit, when), files);
    process.stdout.write(why.length ? `This is no release:\n${why.map((one) => `- ${one}\n`).join("")}` : "This command knows of nothing that keeps it from being a release. The owner decides (CONTRIBUTING.md, \"Making a version\").\n");
  } finally {
    rmSync(work, { recursive: true, force: true, maxRetries: 10 });
  }
}

function main() {
  // --to: where the folder `release` or `no-release` is put, with the version's in it. --work: where the copy is built, about 2 GB; on Windows a short path. --jobs: how many things cargo does at once. --site: the page
  // that the overlay draws for when it is started without --page. Without it the overlay asks for --page
  const { values } = parseArgs({ options: { to: { type: "string", default: join(TREE, "build") }, work: { type: "string", default: tmpdir() }, jobs: { type: "string" }, site: { type: "string" } } });
  if (values.jobs !== undefined && !/^[1-9]\d*$/.test(values.jobs)) throw new Stop(`--jobs takes a whole number, and not ${JSON.stringify(values.jobs)}.`);
  build(TREE, resolve(values.to), resolve(values.work), values.jobs, values.site === undefined ? "" : siteOf(values.site));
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
