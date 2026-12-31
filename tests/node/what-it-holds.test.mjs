// tools/what-it-holds.mjs and program-file.mjs, on made-up programs: small files in the form that a Mac's and Windows' have, with libraries, functions and some texts. That the real overlay passes and the program with
// everything in it fails is tried in tests/program/, which builds both as they are given out.
import assert from "node:assert/strict";
import { test } from "node:test";
import { asksOf } from "../../tools/program-file.mjs";
import { WORDS } from "../../tools/development-words.mjs";
import { FORBIDDEN, MOST_BYTES, allowed, holdsNoCapture, holdsNoDevelopment, isSmall, licencesFit, namesIn, notNeeded } from "../../tools/what-it-holds.mjs";
import { Stop, written } from "../../tools/program-parts.mjs";

const says = (words) => (error) => error instanceof Stop && error.message.includes(words);
const numbers = (...values) => Buffer.concat(values.map((value) => { const four = Buffer.alloc(4); four.writeUInt32LE(value >>> 0); return four; }));
const longs = (...values) => Buffer.concat(values.map((value) => { const eight = Buffer.alloc(8); eight.writeBigUInt64LE(BigInt(value)); return eight; }));
const changed = (data, at, value) => { const other = Buffer.from(data); other.writeUInt32LE(value >>> 0, at); return other; };

/** A Mac's program: its head, a load command for each library, one for the list of functions, that list, and texts. `form`: one of the three ways in which the list may stand. */
function forMac(libraries, functions, texts = [], { kind = 0xc, more = [], form = 1 } = {}) {
  const loads = libraries.map((path) => {
    const text = Buffer.alloc(Math.ceil((path.length + 1) / 8) * 8, 0);
    text.write(path);
    return Buffer.concat([numbers(kind, 24 + text.length, 24, 0, 0, 0), text]);
  });
  const names = Buffer.from(`\0${functions.map((name) => `_${name}\0`).join("")}`), places = [];
  for (let n = 0, at = 1; n < functions.length; at += functions[n].length + 2, n += 1) places.push(at);
  const entries = Buffer.concat([numbers(), ...places.map((at) => ({ 1: numbers(at << 9 | 1), 2: numbers(at << 9 | 1, 7), 3: numbers(1, at, 7, 0) })[form])]);
  const list = Buffer.concat([numbers(0, 0, 28, 28 + entries.length, functions.length, form, 0), entries, names]);
  const commands = [numbers(0x1b, 24, 1, 2, 3, 4), ...loads, ...more], begins = 32 + commands.reduce((sum, one) => sum + one.length, 16); // the first is one that every program has
  const all = Buffer.concat([...commands, numbers(0x80000034, 16, begins, list.length)]);
  return Buffer.concat([numbers(0xfeedfacf, 0, 0, 2, commands.length + 1, all.length, 0, 0), all, list, Buffer.from(texts.join(""))]);
}

const FILE = 0x200, MEMORY = 0x1000;
/** Windows' program: one section, which is found at another place in memory than in the file, with the table of libraries, that of the late ones, their functions, and texts. A library: [its name, [its functions]]; a
 * function that is a number is taken by it. */
function forWindows(libraries, texts = [], late = []) {
  const parts = [], begins = 20 * (libraries.length + 1) + 32 * (late.length + 1);
  let at = begins;
  const put = (data) => { const its = MEMORY + at; parts.push(data); at += data.length; return its; };
  const placed = [...libraries, ...late].map(([name, functions]) => {
    const list = longs(...functions.map((one) => (typeof one === "number" ? 1n << 63n | BigInt(one) : put(Buffer.from(`\0\0${one}\0`)))), 0);
    return { name: put(Buffer.from(`${name}\0`)), names: put(list), addresses: put(list) };
  });
  const usual = placed.slice(0, libraries.length).map((one) => numbers(one.names, 0, 0, one.name, one.addresses));
  const later = placed.slice(libraries.length).map((one) => numbers(1, one.name, 0, one.addresses, one.names, 0, 0, 0));
  const inside = Buffer.concat([...usual, Buffer.alloc(20), ...later, Buffer.alloc(32), ...parts, Buffer.from(texts.join(""))]);
  const head = Buffer.alloc(FILE);
  head.write("MZ");
  head.writeUInt32LE(64, 60);
  head.write("PE", 64);
  head.writeUInt16LE(1, 64 + 6); // sections
  head.writeUInt16LE(240, 64 + 20);
  head.writeUInt16LE(0x20b, 88);
  head.writeUInt32LE(16, 88 + 108); // tables
  if (libraries.length) numbers(MEMORY, 20 * (libraries.length + 1)).copy(head, 88 + 112 + 8);
  if (late.length) numbers(MEMORY + 20 * (libraries.length + 1), 32 * (late.length + 1)).copy(head, 88 + 112 + 8 * 13);
  numbers(inside.length, MEMORY, inside.length, FILE).copy(head, 88 + 240 + 8);
  return Buffer.concat([head, inside]);
}

const APPKIT = "/System/Library/Frameworks/AppKit.framework/Versions/C/AppKit", SYSTEM = "/usr/lib/libSystem.B.dylib";
const ASKS = ["CGWindowListCopyWindowInfo", "posix_spawnp", "CGWindowListCreateDescriptionFromArray"];
// One library stands twice, as in the real file, and one function is Microsoft's C library's
const RIGHT = [["kernel32.dll", ["CloseHandle"]], ["KERNEL32.dll", ["IsDebuggerPresent", "LoadLibraryA"]], ["user32.dll", ["EnumWindows"]], ["ole32.dll", ["CoInitializeEx"]]];
const KINDS = {
  "mac-arm64": { makes: (texts, functions = []) => forMac([APPKIT, SYSTEM], [...ASKS, ...functions], texts), libraries: [APPKIT, SYSTEM], functions: ASKS, new: "takes macos NSNewThing" },
  "windows-x64": {
    makes: (texts, functions = []) => forWindows([...RIGHT, ["USER32.dll", functions]], texts),
    libraries: [...RIGHT.map(([name]) => name), "USER32.dll"], functions: RIGHT.flatMap(([, its]) => its), new: "takes user32.dll NSNewThing",
  },
};
const forbidden = (system) => FORBIDDEN[system.split("-")[0]];

for (const [system, { makes, libraries, functions, new: another }] of Object.entries(KINDS)) {
  test(`${system}: a program with nothing that it may not hold is given back`, () => {
    const data = makes(["a text", "dbghelp.dll"]), asks = asksOf(data, system);
    assert.deepEqual([asks.libraries, asks.functions.map(({ name }) => name), asks.odd], [libraries, functions, []]);
    assert.equal(holdsNoCapture(data, system), data);
  });

  test(`${system}: a function that is not in the list is found, though its name is not forbidden`, () => {
    assert.throws(() => holdsNoCapture(makes([], ["NSNewThing"]), system), says(`It ${another}. What it may take is listed in tools/what-it-asks.txt.`));
    // Those that the reviews of step 10 found a way to
    for (const name of system === "mac-arm64" ? ["system", "sendmsg", "sendto", "syscall", "dlopen", "CGPostMouseEvent"] : ["ShellExecuteW", "WinExec", "SendInput"]) {
      assert.throws(() => holdsNoCapture(makes([], [name]), system), says(` ${name}`), name);
    }
  });

  test(`${system}: each forbidden name is found wherever it stands, in one byte for each letter and in two`, () => {
    assert.ok(forbidden(system).length >= 40);
    const right = makes([]);
    for (const name of forbidden(system)) {
      for (const text of [name, `a kind of ${name}getting`]) {
        assert.throws(() => holdsNoCapture(Buffer.concat([right, Buffer.from(text)]), system), says(`names ${name}`), text);
        assert.throws(() => holdsNoCapture(Buffer.concat([right, Buffer.from(`a${text}`, "utf16le")]), system), says(`names ${name}`), `${text}, in two bytes`);
      }
      assert.deepEqual(namesIn(Buffer.from(`${name.slice(0, -1)} ${name.slice(1)}`), [name]), []);
    }
  });

  test(`${system}: a file in which nothing can be found is not taken for a good one`, () => {
    for (const wrong of [Buffer.alloc(0), Buffer.from("a text that is no program at all, and longer than sixty-four letters"), makes([]).subarray(0, 90)]) assert.throws(() => holdsNoCapture(wrong, system), Stop);
    const [none, noWindow] = system === "mac-arm64" ? [forMac([], ASKS), forMac([SYSTEM], ["posix_spawnp"], ASKS)] : [forWindows([]), forWindows([RIGHT[0]], ["EnumWindows"])];
    assert.throws(() => holdsNoCapture(none, system), says("loads 0 libraries"));
    assert.throws(() => holdsNoCapture(noWindow, system), says("this is not the overlay")); // the name stands there as a text alone
    const other = Object.keys(KINDS).find((one) => one !== system);
    assert.throws(() => holdsNoCapture(makes([]), other), says("This is no program for"));
  });

  test(`${system}: it is told which functions of the list are not needed any more`, () => {
    const all = allowed().get(system.split("-")[0]), gone = notNeeded(makes([]), system);
    assert.equal(gone.length, all.size - functions.length + (system === "mac-arm64" ? 0 : 1)); // Microsoft's C library's are not counted
    assert.ok(!gone.some((one) => functions.some((name) => one.endsWith(` ${name}`))));
  });
}

test("a library that is not in the list is found, however it is loaded", () => {
  const kit = "/System/Library/Frameworks/ScreenCaptureKit.framework/Versions/A/ScreenCaptureKit";
  for (const kind of [0xc, 0x20, 0x80000018, 0x8000001f, 0x80000023]) assert.throws(() => holdsNoCapture(forMac([APPKIT, kit], ASKS, [], { kind }), "mac-arm64"), says(`loads ${kit}, names ScreenCaptureKit.`));
  // The right name in another folder is another library
  for (const path of ["/tmp/AppKit.framework/Versions/C/AppKit", "/usr/local/lib/libSystem.B.dylib", "/System/Library/Frameworks/AppKit.framework/Versions/C/Other"]) {
    assert.throws(() => holdsNoCapture(forMac([SYSTEM, path], ASKS), "mac-arm64"), says(`loads ${path}.`));
  }
  assert.throws(() => holdsNoCapture(forWindows([...RIGHT, ["version.dll", []]]), "windows-x64"), says("loads version.dll."));
  assert.throws(() => holdsNoCapture(forWindows(RIGHT, [], [["D3D11.dll", ["Something"]]]), "windows-x64"), says("loads D3D11.dll, takes d3d11.dll Something, names d3d11.dll."));
});

test("a function that is taken by its number is refused, late or not, and one that another library has too", () => {
  assert.throws(() => holdsNoCapture(forWindows([...RIGHT, ["WS2_32.dll", ["bind", 4]]]), "windows-x64"), says("It takes ws2_32.dll number 4. "));
  assert.throws(() => holdsNoCapture(forWindows(RIGHT, [], [["shell32.dll", [7]]]), "windows-x64"), says("It takes shell32.dll number 7. "));
  assert.throws(() => holdsNoCapture(forWindows([...RIGHT, ["gdi32.dll", ["CloseHandle"]]]), "windows-x64"), says("It takes gdi32.dll CloseHandle. "));
  assert.throws(() => holdsNoCapture(forWindows([...RIGHT, ["user32.dll", ["Another"]]]), "windows-x64"), says("Microsoft's build tools can be the cause of a new function too"));
});

test("each of the three forms of macOS' list is read", () => {
  for (const form of [1, 2, 3]) assert.deepEqual(asksOf(forMac([SYSTEM], ASKS, [], { form }), "mac-arm64").functions.map(({ name }) => name), ASKS, `form ${form}`);
  for (const form of [0, 4]) assert.throws(() => asksOf(changed(forMac([SYSTEM], ASKS), forMac([SYSTEM], ASKS).indexOf(numbers(3, 1, 0)) + 4, form), "mac-arm64"), says("has a form that is not known here"));
});

test("a Mac's file whose lengths and places do not fit is an error, and never the end of a list", () => {
  const right = forMac([APPKIT, SYSTEM], ASKS), first = 32, library = 32 + 24, takes = right.indexOf(numbers(0x80000034, 16)), list = right.readUInt32LE(takes + 8);
  const wrong = (at, value, words) => assert.throws(() => asksOf(changed(right, at, value), "mac-arm64"), says(words), `${at}: ${value}`);
  wrong(16, right.readUInt32LE(16) + 1, "fewer load commands than it says");
  wrong(16, right.readUInt32LE(16) - 1, "do not end where it says");
  wrong(20, right.length, "go past its end");
  for (const length of [0, 4, 12, 0x10000]) wrong(first + 4, length, `a load command has the length ${length}`);
  for (const name of [0, 8, 0x1000]) wrong(library + 8, name, "the name of a library");
  wrong(takes, 0x26, "it has 0 lists");
  assert.throws(() => asksOf(forMac([SYSTEM], ASKS, [], { more: [numbers(0x80000034, 16, 0, 0)] }), "mac-arm64"), says("it has 2 lists"));
  wrong(takes + 8, right.length, "goes past its end");
  wrong(takes + 12, 8, "goes past its end");
  wrong(list + 16, 1000, "does not fit its place");
  wrong(list + 12, 28, "does not fit its place");
  wrong(list + 28, 0x7fffff << 9, "the name of a function has no end");
  // The older way to say what is taken, which would be read past
  assert.deepEqual(asksOf(forMac([SYSTEM], ASKS, [], { more: [numbers(0x80000022, 8)] }), "mac-arm64").odd, ["holds a load command 0x80000022, which nobody looked at"]);
  assert.throws(() => holdsNoCapture(forMac([SYSTEM], ASKS, [], { more: [numbers(0x27, 8)] }), "mac-arm64"), says("It holds a load command 0x27"));
});

test("Windows' file whose lengths and places do not fit is an error, and never the end of a list", () => {
  const late = [["user32.dll", ["IsWindow"]]], right = forWindows(RIGHT, [], late), tables = 88 + 112, second = FILE + 20, later = FILE + 20 * (RIGHT.length + 1);
  const wrong = (at, value, words) => assert.throws(() => asksOf(changed(right, at, value), "windows-x64"), says(words), `${at}: ${value}`);
  assert.equal(asksOf(right, "windows-x64").libraries.length, 5);
  wrong(second + 12, 0, "an entry without a name or a place"); // more would stand behind it
  wrong(second + 16, 0, "an entry without a name or a place");
  wrong(second + 12, 0x900000, "the name of a library lies outside the file");
  wrong(second, 0x900000, "the list of what it takes from KERNEL32.dll lies outside the file");
  wrong(second, right.readUInt32LE(FILE), "its two lists of what it takes from KERNEL32.dll differ");
  wrong(tables + 8 + 4, 40, "the list of its libraries has no end");
  wrong(tables + 8 + 4, 20 * (RIGHT.length + 1) + 32, "goes on behind its end");
  const gap = Buffer.from(right);
  gap.fill(0, second, second + 20); // an end in the middle
  assert.throws(() => asksOf(gap, "windows-x64"), says("goes on behind its end"));
  wrong(later, 0, "in the old form");
  wrong(later + 16, 0, "has no names of functions");
  const section = 88 + 240;
  wrong(section + 16, right.length, "a section goes past its end");
  // The section is larger in memory than what the file holds of it: what stands there is no list of zeros
  assert.throws(() => asksOf(changed(changed(right, section + 8, 0x9000), tables + 8, 0x8000), "windows-x64"), says("lies outside the file"));
  wrong(88 + 108, 17, "its head is shorter than its tables");
});

test("the list of what may be asked for is read under its heads, and a line that stands nowhere is an error", () => {
  const lists = allowed();
  assert.deepEqual([...lists.keys()], ["mac", "windows", "windows, Microsoft's C library"]);
  assert.ok([...lists.values()].every((list) => list.size > 30));
  assert.ok(lists.get("mac").has("macos objc_msgSend") && lists.get("windows").has("user32.dll UpdateLayeredWindowIndirect"));
  for (const [kind, heads] of [["mac", ["mac"]], ["windows", ["windows", "windows, Microsoft's C library"]]]) {
    const all = heads.flatMap((head) => [...lists.get(head)]);
    assert.equal(new Set(all).size, all.length, "a function stands there twice");
    assert.deepEqual(all.filter((one) => FORBIDDEN[kind].some((name) => one.includes(name))), []);
  }
  for (const text of ["CloseHandle", "[windows]\nCloseHandle", "[mac]\nopen\n[windows]\nCloseHandle"]) assert.throws(() => allowed(text), says("under what does this stand?"));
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

test("a forbidden name within a longer word is told with that word", () => {
  assert.throws(() => holdsNoCapture(forWindows(RIGHT, ["\0GetDCBrushColor\0"]), "windows-x64"), says("It names GetDC (in GetDCBrushColor)."));
  assert.throws(() => holdsNoCapture(forWindows(RIGHT, ["\0GetDC\0"]), "windows-x64"), says("It names GetDC."));
});

test("a system that LeafPeek is not given out for is an error, and is not taken for a Mac", () => {
  for (const system of ["linux-x64", "mac-x64", "windows-arm64", "windows", "", undefined]) {
    for (const look of [asksOf, holdsNoCapture, notNeeded]) assert.throws(() => look(KINDS["mac-arm64"].makes([]), system), says(`No program for ${system} can be looked at here`));
  }
});

test("an overlay with a word of LeafPeek for development is refused, in one byte for each letter and in two", () => {
  const right = forWindows(RIGHT);
  assert.equal(holdsNoDevelopment(right), right);
  for (const word of WORDS) {
    for (const coding of ["utf8", "utf16le"]) assert.throws(() => holdsNoDevelopment(Buffer.concat([right, Buffer.from(`a${word}b`, coding)])), says(`The overlay holds "${word}"`), `${word}, ${coding}`);
  }
});

test("the overlay may not grow past its limit", () => {
  assert.equal(isSmall(Buffer.alloc(MOST_BYTES)).length, MOST_BYTES);
  assert.throws(() => isSmall(Buffer.alloc(MOST_BYTES + 1)), says("What came into it?"));
});
