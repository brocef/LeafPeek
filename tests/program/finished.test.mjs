// The two programs as they are given out, built from what is checked out: `leafpeek-overlay` holds nothing that it may not, and `leafpeek`, which takes pictures, is found out by the same check. Without the second, a
// check that looks in the wrong place would pass for ever. It is `npm run test:program`, apart from `npm test`, since a first build takes minutes (CONTRIBUTING.md, "Building LeafPeek as it is given out").
//
// It tries the program of the computer that it runs on alone, and fails on one that LeafPeek is not given out for. What the overlay is built from it looks at for a Mac and for Windows both. It counts before a release, so
// nothing is left out here. What the check itself cannot see is said in tools/what-it-holds.mjs.
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { SYSTEMS, WHOLE, filesFor, overlay, program } from "../../tools/build-program.mjs";
import { Stop, TREE, asked, check, telling, userName } from "../../tools/program-parts.mjs";
import { asksOf } from "../../tools/program-file.mjs";
import { holdsNoCapture, licencesFit, notNeeded } from "../../tools/what-it-holds.mjs";

process.env.CARGO_NET_OFFLINE = "true"; // no test asks the internet, and cargo would for a package that is not here

const system = SYSTEMS[`${process.platform} ${process.arch}`];
const TARGET = { "mac-arm64": "aarch64-apple-darwin", "windows-x64": "x86_64-pc-windows-msvc" }[system];
assert.ok(TARGET, `LeafPeek is not given out for this computer (${process.platform} ${process.arch}), so nothing can be said of its programs here`);
const SITE = "https://play.example.org", LONG = 1_200_000;

test("the overlay is built from the listed packages alone, on both systems", { timeout: LONG }, () => {
  // `cargo dev test` runs these too, and passes with a remark when the other system's packages were never fetched
  const done = spawnSync("cargo", ["test", "--locked", "-p", "leafpeek-dev", "--test", "repository", "overlay_alone"], { cwd: join(TREE, "rust"), encoding: "utf8" });
  const said = `${done.stdout}${done.stderr}${done.error ?? ""}`;
  assert.equal(done.status, 0, said);
  assert.match(said, /overlay_alone::packages::the_overlay_is_built_from_the_listed_packages_alone \.\.\. ok/);
  assert.doesNotMatch(said, /LOOKED AT NOTHING/, said);
});

test("the finished overlay holds nothing that takes pictures or asks another computer", { timeout: LONG }, (t) => {
  assert.match(asked(TREE, "rustc", "-vV"), new RegExp(`^host: ${TARGET}$`, "m"));
  const data = overlay(TREE, TARGET, system, { jobs: 8, site: SITE });
  const { libraries, functions } = asksOf(data, system);
  t.diagnostic(`${data.length.toLocaleString("en-US")} bytes; loads ${libraries.join(", ")}, and takes ${functions.length} functions from them`);
  assert.deepEqual(notNeeded(data, system), [], "these are not needed any more: take them out of tools/what-it-asks.txt");
  check("leafpeek-overlay", data, telling(homedir(), userName(), [TREE]));
  // What lies in the zip, and that LICENCES.txt fits what the program tells of itself
  const files = filesFor(TREE, TARGET, system, data);
  assert.deepEqual(Object.entries(files).map(([name, [, starts]]) => [name, starts]), system === "mac-arm64" ? [["leafpeek-overlay", true], ["LICENCES.txt", false], ["Start the overlay.command", true]] : [["leafpeek-overlay.exe", true], ["LICENCES.txt", false]]);
  assert.equal(Object.values(files)[0][0], data, "another program goes into the zip than the one that was checked");
  const lacks = Buffer.from(files["LICENCES.txt"][0].toString("utf8").replace(/^tungstenite /m, "another "));
  assert.throws(() => licencesFit(data, lacks), (error) => error instanceof Stop && error.message.includes("lacks tungstenite "));
  if (system !== "mac-arm64") return;
  // What macOS' own tools say of the file is what the check has read of it
  const folder = mkdtempSync(join(tmpdir(), "leafpeek-finished-")), file = join(folder, "leafpeek-overlay");
  t.after(() => rmSync(folder, { recursive: true, force: true }));
  writeFileSync(file, data);
  const lines = (tool, ...words) => {
    const done = spawnSync(tool, [...words, file], { encoding: "utf8" });
    assert.equal(done.status, 0, `${tool}: ${done.stderr || done.error}`);
    return done.stdout.split("\n").map((line) => line.trim()).filter(Boolean);
  };
  assert.deepEqual(lines("otool", "-L").slice(1).map((line) => line.split(" (")[0]).sort(), [...libraries].sort());
  // `nm` goes by the program's symbols, and the check by what macOS binds: that holds a few more, five today
  const needed = lines("nm", "-u").map((name) => name.replace(/^_/, "")), taken = new Set(functions.map(({ name }) => name));
  assert.ok(needed.length > 100, `nm names ${needed.length} functions`);
  assert.deepEqual(needed.filter((name) => !taken.has(name)), []);
});

test("the same check finds out the program that takes pictures", { timeout: LONG }, () => {
  const data = program(TREE, TARGET, WHOLE, { jobs: 8 });
  const [library, ...names] = system === "mac-arm64" ? ["ScreenCaptureKit.framework", "SCShareableContent", "CGRequestScreenCaptureAccess", "getaddrinfo", "osmsdataexplorer"] : ["d3d11.dll", "Graphics.Capture", "winhttp.dll", "osmsdataexplorer"];
  assert.throws(() => holdsNoCapture(data, system), (error) => error instanceof Stop && new RegExp(`loads [^,]*${RegExp.escape(library)}`, "i").test(error.message) && names.every((name) => error.message.includes(`names ${name}`)));
});
