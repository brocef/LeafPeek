// tools/what-it-holds.mjs, on made-up programs: small files in the form that a Mac's and Windows' have, with a list of libraries and some names. That the real overlay passes and the program with everything in it fails is
// tried in tests/program/, which builds both as they are given out.
import assert from "node:assert/strict";
import { test } from "node:test";
import { FORBIDDEN, MOST_BYTES, holdsNoCapture, isSmall, librariesOf, licencesFit, namesIn } from "../../tools/what-it-holds.mjs";
import { Stop, written } from "../../tools/program-parts.mjs";

const says = (words) => (error) => error instanceof Stop && error.message.includes(words);
const numbers = (...values) => Buffer.concat(values.map((value) => { const four = Buffer.alloc(4); four.writeUInt32LE(value >>> 0); return four; }));

/** A Mac's program: its head, a load command for each library, and names. */
function forMac(libraries, names, kind = 0xc) {
  const loads = libraries.map((path) => {
    const text = Buffer.alloc(Math.ceil((path.length + 1) / 8) * 8, 0);
    text.write(path);
    return Buffer.concat([numbers(kind, 24 + text.length, 24, 0, 0, 0), text]);
  });
  const other = numbers(0x1b, 24, 1, 2, 3, 4); // a command of another kind, which every program has
  return Buffer.concat([numbers(0xfeedfacf, 0, 0, 2, loads.length + 1, 0, 0, 0), other, ...loads, Buffer.from(`\0${names.map((name) => `_${name}`).join("\0")}\0`)]);
}

/** Windows' program: one section, which is found at another place in memory than in the file, with the table of libraries, that of the late ones, and names. */
function forWindows(libraries, names, late = []) {
  const FILE = 0x200, MEMORY = 0x1000, all = [...libraries, ...late], begins = 20 * (libraries.length + 1) + 32 * (late.length + 1), places = [];
  let at = begins;
  for (const one of all) {
    places.push(MEMORY + at);
    at += one.length + 1;
  }
  const usual = libraries.map((_, n) => numbers(1, 0, 0, places[n], 1)), later = late.map((_, n) => numbers(1, places[libraries.length + n], 0, 0, 0, 0, 0, 0));
  const inside = Buffer.concat([...usual, Buffer.alloc(20), ...later, Buffer.alloc(32), Buffer.from(all.map((one) => `${one}\0`).join("")), Buffer.from(`\0${names.join("\0")}\0`)]);
  const head = Buffer.alloc(FILE);
  head.write("MZ");
  head.writeUInt32LE(64, 60);
  head.write("PE", 64);
  head.writeUInt16LE(1, 64 + 6); // sections
  head.writeUInt16LE(240, 64 + 20);
  head.writeUInt16LE(0x20b, 88);
  head.writeUInt32LE(16, 88 + 108); // tables
  if (libraries.length) head.writeUInt32LE(MEMORY, 88 + 112 + 8);
  if (late.length) head.writeUInt32LE(MEMORY + 20 * (libraries.length + 1), 88 + 112 + 8 * 13);
  numbers(inside.length, MEMORY, inside.length, FILE).copy(head, 88 + 240 + 8);
  return Buffer.concat([head, inside]);
}

const APPKIT = "/System/Library/Frameworks/AppKit.framework/Versions/C/AppKit", SYSTEM = "/usr/lib/libSystem.B.dylib";
const KINDS = {
  "mac-arm64": { makes: forMac, right: [APPKIT, SYSTEM], names: ["CGWindowListCopyWindowInfo", "posix_spawnp", "CGWindowListCreateDescriptionFromArray"] },
  "windows-x64": { makes: forWindows, right: ["KERNEL32.dll", "user32.dll", "ole32.dll", "api-ms-win-core-synch-l1-2-0.dll"], names: ["EnumWindows", "GetDCBrushColor", "CreateCompatibleDC", "dbghelp.dll"] },
};
const forbidden = (system) => FORBIDDEN[system.split("-")[0]];

for (const [system, { makes, right, names }] of Object.entries(KINDS)) {
  test(`${system}: a program with nothing that it may not hold is given back`, () => {
    const data = makes(right, names);
    assert.deepEqual(librariesOf(data, system), right);
    assert.equal(holdsNoCapture(data, system), data);
  });

  test(`${system}: each forbidden name is found, in one byte for each letter and in two`, () => {
    assert.ok(forbidden(system).length >= 14);
    for (const name of forbidden(system)) {
      assert.throws(() => holdsNoCapture(makes(right, [...names, name]), system), says(`names ${name}.`), name);
      assert.throws(() => holdsNoCapture(Buffer.concat([makes(right, names), Buffer.from(`\0${name}\0`, "utf16le")]), system), says(`names ${name}.`), `${name}, in two bytes`);
      assert.deepEqual(namesIn(Buffer.from(`a${name} ${name}a ${name}_b`), [name]), [], `${name} is a part of a longer name`);
    }
  });

  test(`${system}: a file in which nothing can be found is not taken for a good one`, () => {
    for (const wrong of [Buffer.alloc(0), Buffer.from("a text that is no program at all, and longer than sixty-four letters"), makes(right, names).subarray(0, 90)]) assert.throws(() => holdsNoCapture(wrong, system), Stop);
    assert.throws(() => holdsNoCapture(makes([], names), system), says("loads 0 libraries"));
    assert.throws(() => holdsNoCapture(makes(right, []), system), says("this is not the overlay"));
    const other = Object.keys(KINDS).find((one) => one !== system);
    assert.throws(() => holdsNoCapture(makes(right, names), other), says("This is no program for"));
  });
}

test("a library that is not in the list is found, however it is loaded", () => {
  const mac = KINDS["mac-arm64"], windows = KINDS["windows-x64"];
  const kit = "/System/Library/Frameworks/ScreenCaptureKit.framework/Versions/A/ScreenCaptureKit";
  for (const kind of [0xc, 0x20, 0x80000018, 0x8000001f, 0x80000023]) assert.throws(() => holdsNoCapture(forMac([APPKIT, kit], mac.names, kind), "mac-arm64"), says(`loads ${kit}, names ScreenCaptureKit.`));
  // The right name in another folder is another library
  for (const path of ["/tmp/AppKit.framework/Versions/C/AppKit", "/usr/local/lib/libSystem.B.dylib", "/System/Library/Frameworks/AppKit.framework/Versions/C/Other"]) {
    assert.throws(() => holdsNoCapture(forMac([SYSTEM, path], mac.names), "mac-arm64"), says(`loads ${path}.`));
  }
  assert.throws(() => holdsNoCapture(forWindows([...windows.right, "wininet.dll"], windows.names), "windows-x64"), says("loads wininet.dll."));
  assert.throws(() => holdsNoCapture(forWindows(windows.right, windows.names, ["D3D11.dll"]), "windows-x64"), says("loads D3D11.dll, names d3d11.dll."));
});

test("licences that lack what the program holds, or name what it does not, are refused", () => {
  const unicode = Buffer.from(Uint32Array.of(0, 0x1f, 0x7f, 0xa0, 0xad, 0xad, 0x378, 0x379).buffer), text = (...names) => written("A head.\n", names.map((name) => [{ name, version: "1.0.0", licence: "MIT" }, "its text"]));
  const program = (...more) => Buffer.concat([Buffer.from("\0packages/index.crates.io-1949cf8c6b5b557f/jiff-1.0.0/src/a.rs\0packages\\index.crates.io-1949cf8c6b5b557f\\windows-core-1.0.0\\src\\b.rs\0"), unicode, ...more.map((one) => Buffer.from(one))]);
  const right = ["jiff", "windows-core", "Unicode's data on letters"], game = "Names and pictures from the game", row = `\0${"..#.".repeat(8)}\0`;
  licencesFit(program(), text(...right));
  licencesFit(program(), text(...right, "serde")); // of a package that the file does not tell of, nothing is said
  licencesFit(program(row), text(...right, game));
  for (const one of right) assert.throws(() => licencesFit(program(), text(...right.filter((name) => name !== one))), says(`lacks ${one}`));
  assert.throws(() => licencesFit(program(), written("", [[{ name: "jiff", version: "1.0.1", licence: "MIT" }, "a"], [{ name: "windows-core", version: "1.0.0", licence: "MIT" }, "a"], [{ name: right[2], version: "1", licence: "MIT" }, "a"]])), says("lacks jiff 1.0.0,"));
  for (const [name, bytes] of [[game, row], ["SQLite", "SQLite format 3\0"], ["Item, map and equipment data of OSMS Data Explorer", "https://osmsdataexplorer.com/"]]) {
    assert.throws(() => licencesFit(program(bytes), text(...right)), says(`lacks ${name}, which the program holds`));
    assert.throws(() => licencesFit(program(), text(...right, name)), says(`names ${name}, which the program does not hold`));
  }
  assert.throws(() => licencesFit(Buffer.from("nothing of this kind"), text(...right)), says("names no package"));
});

test("the overlay may not grow past its limit", () => {
  assert.equal(isSmall(Buffer.alloc(MOST_BYTES)).length, MOST_BYTES);
  assert.throws(() => isSmall(Buffer.alloc(MOST_BYTES + 1)), says("What came into it?"));
});
