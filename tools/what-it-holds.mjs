// What the finished overlay may not hold, looked for in the file itself: code that takes pictures or asks another computer. It is the one program for a player's computer (docs/design.md, section 2), and
// tools/build-program.mjs gives it out only after this. What it is built from, and what that names, `rust/dev/tests/repository/overlay_alone/` looks at.
//
// What this cannot see: a function whose name is put together while the program runs, or that is asked for by a number; a library that is loaded only then, unless its name is forbidden here; and what a function that it
// does find is used for. So a Mac's program rightly names `posix_spawnp`, for /usr/bin/open, and that it starts nothing else is shown by the source.
import { Stop, namedIn } from "./program-parts.mjs";

/** The most bytes that the finished overlay may have. It has 1.6 to 2.5 million; the program with everything in it has 13 million and more. */
export const MOST_BYTES = 3_000_000;

const framework = (name) => `/System/Library/Frameworks/${name}.framework/Versions/`;
/** The only libraries that may be loaded with the program, each with whether it is this one. On a Mac macOS chooses the letter of a framework's version. */
const LIBRARIES = {
  mac: [...["AppKit", "CoreGraphics", "Foundation", "CoreFoundation"].map((name) => (path) => path.startsWith(framework(name)) && path.slice(framework(name).length).replace(/^[A-Z]\//, "") === name),
    ...["libobjc.A", "libiconv.2", "libSystem.B"].map((name) => (path) => path === `/usr/lib/${name}.dylib`)],
  // Of these ole32 came with rust/windows/src/open.rs: Windows' component system, by which it opens an address
  windows: ["kernel32", "ntdll", "user32", "gdi32", "shell32", "dwmapi", "ws2_32", "userenv", "oleaut32", "ole32", "bcryptprimitives", "api-ms-win-core-synch-l1-2-0"].map((name) => (file) => file.toLowerCase() === `${name}.dll`),
};

/** Each as a whole name. Those of files count in capitals too. */
export const FORBIDDEN = {
  mac: ["ScreenCaptureKit", "SCStream", "SCShareableContent", "SCScreenshotManager", "CGWindowListCreateImage", "CGWindowListCreateImageFromArray", "CGDisplayStreamCreate", "CGDisplayCreateImage",
    "CGDisplayCreateImageForRect", "CGPreflightScreenCaptureAccess", "CGRequestScreenCaptureAccess", "NSURLSession", "getaddrinfo", "osmsdataexplorer"],
  windows: ["Windows.Graphics.Capture", "d3d11.dll", "dxgi.dll", "winhttp.dll", "BitBlt", "StretchBlt", "PrintWindow", "GetDC", "GetWindowDC", "GetPixel", "getaddrinfo", "GetAddrInfoW", "GetAddrInfoExW",
    "CreateProcessW", "CreateProcessAsUserW", "WinExec", "osmsdataexplorer"],
};

/** What every overlay names, since it looks for the game's window. Without it this is another file, or one in which names cannot be found so, and to find nothing in it would say nothing. */
const NAMED = { mac: "CGWindowListCopyWindowInfo", windows: "EnumWindows" };

const upTo0 = (data, at) => data.toString("latin1", at, data.indexOf(0, at));

/** The libraries that a Mac loads with the program: https://github.com/apple-oss-distributions/xnu/blob/main/EXTERNAL_HEADERS/mach-o/loader.h. */
function ofMac(data) {
  if (data.length < 32 || data.readUInt32LE(0) !== 0xfeedfacf) throw new Stop("This is no program for a Mac with 64 bits.");
  const loads = [0xc, 0x20, 0x80000018, 0x8000001f, 0x80000023], found = []; // in the usual way, late, if it is there, handed on, and upwards
  let at = 32;
  for (let n = 0; n < data.readUInt32LE(16); n += 1) {
    if (loads.includes(data.readUInt32LE(at))) found.push(upTo0(data, at + data.readUInt32LE(at + 8)));
    at += data.readUInt32LE(at + 4);
  }
  return found;
}

/** The libraries that Windows loads with the program or at the first call of one: https://learn.microsoft.com/en-us/windows/win32/debug/pe-format. */
function ofWindows(data) {
  const head = data.length > 64 && data.toString("latin1", 0, 2) === "MZ" ? data.readUInt32LE(60) : data.length;
  if (data.toString("latin1", head, head + 4) !== "PE\0\0" || data.readUInt16LE(head + 24) !== 0x20b) throw new Stop("This is no program for Windows with 64 bits.");
  const more = head + 24, sections = more + data.readUInt16LE(head + 20), tables = data.readUInt32LE(more + 108), found = [];
  const place = (address) => {
    for (let n = 0; n < data.readUInt16LE(head + 6); n += 1) {
      const [size, begins, held, from] = [8, 12, 16, 20].map((part) => data.readUInt32LE(sections + 40 * n + part));
      if (address >= begins && address < begins + Math.max(size, held)) return address - begins + from;
    }
    throw new Stop("The program's list of libraries lies outside the file.");
  };
  // Of each table: its number, how long an entry is, and where in it the library's name is told
  for (const [number, length, name] of [[1, 20, 12], [13, 32, 4]]) {
    const table = number < tables ? data.readUInt32LE(more + 112 + 8 * number) : 0;
    if (table) for (let at = place(table); data.readUInt32LE(at + name); at += length) found.push(upTo0(data, place(data.readUInt32LE(at + name))));
  }
  return found;
}

const kindOf = (system) => (system.startsWith("windows") ? "windows" : "mac");

export function librariesOf(data, system) {
  try {
    return (kindOf(system) === "mac" ? ofMac : ofWindows)(data);
  } catch (error) {
    if (error instanceof RangeError) throw new Stop("The program's list of libraries cannot be read."); // it ends before it should
    throw error;
  }
}

/** Those of the names that are in the file, as whole names: in one byte for each letter, or in two as Windows has them. A linker's `_` may stand before one. */
export function namesIn(data, names) {
  const text = data.toString("latin1");
  return names.filter((name) => {
    const how = name.endsWith(".dll") ? "i" : "", wide = [...name].map((letter) => `${RegExp.escape(letter)}\\0`).join("");
    return new RegExp(`(?<![A-Za-z0-9])${RegExp.escape(name)}(?![A-Za-z0-9_])`, how).test(text) || new RegExp(`(?<![A-Za-z0-9]\\0)${wide}(?![A-Za-z0-9_]\\0)`, how).test(text);
  });
}

/** Gives the program back when it holds nothing that takes pictures or asks another computer. `system`: as in the name of a zip, such as "mac-arm64". */
export function holdsNoCapture(data, system) {
  const kind = kindOf(system), libraries = librariesOf(data, system), others = libraries.filter((one) => !LIBRARIES[kind].some((is) => is(one))), names = namesIn(data, FORBIDDEN[kind]);
  if (!libraries.length || !namesIn(data, [NAMED[kind]]).length) throw new Stop(`The program loads ${libraries.length} libraries and may not name ${NAMED[kind]}: this is not the overlay, or it cannot be searched so.`);
  const wrong = [...others.map((one) => `loads ${one}`), ...names.map((one) => `names ${one}`)];
  if (wrong.length) throw new Stop(`The overlay may not be given out, since it could do what players were promised that it cannot. It ${wrong.join(", ")}.`);
  return data;
}

/** The beginning of the table of letters without a picture of their own in rust/python/src/unicode.rs, as it lies in a program. */
const UNICODE = Buffer.from(Uint32Array.of(0, 0x1f, 0x7f, 0xa0, 0xad, 0xad, 0x378, 0x379).buffer);
/** What is no package of cargo's and can be told from the bytes: the name in LICENCES.txt, and whether it is there. The game's letters are rows of # and . in rust/picture. */
const TOLD_BY_BYTES = [
  ["Unicode's data on letters", (data) => data.includes(UNICODE)],
  ["Names and pictures from the game", (data) => /(?=[#.]*#)(?=[#.]*\.)[#.]{30}/.test(data.toString("latin1"))],
  ["Item, map and equipment data of OSMS Data Explorer", (data) => namesIn(data, ["osmsdataexplorer"]).length > 0],
  ["SQLite", (data) => data.includes("SQLite format 3")],
];

/** Gives LICENCES.txt back when it fits what the finished program itself tells. It names, for a panic, the files of many of its packages from outside, but not of all: that none is missing of those that cargo knows is
 * for the tests to show, which have the list. */
export function licencesFit(data, licences) {
  const named = namedIn(licences.toString("utf8")), held = [...new Set([...data.toString("latin1").matchAll(/packages[\\/][^\\/\0]{1,80}[\\/]([a-z0-9_-]+)-(\d+\.\d+\.\d+[^\\/\0]{0,40})[\\/]/g)].map(([, name, version]) => `${name} ${version}`))];
  if (!held.length) throw new Stop("The program names no package that it was made of, so nothing can be said of its licences.");
  const begins = (name) => named.some((one) => one.startsWith(`${name} `));
  const missing = [...held.filter((one) => !named.includes(one)), ...TOLD_BY_BYTES.filter(([name, is]) => is(data) && !begins(name)).map(([name]) => name)];
  const more = TOLD_BY_BYTES.filter(([name, is]) => !is(data) && begins(name)).map(([name]) => name);
  if (missing.length) throw new Stop(`LICENCES.txt lacks ${missing.join(", ")}, which the program holds.`);
  if (more.length) throw new Stop(`LICENCES.txt names ${more.join(", ")}, which the program does not hold.`);
  return licences;
}

export function isSmall(data) {
  if (data.length > MOST_BYTES) throw new Stop(`The overlay has ${data.length.toLocaleString("en-US")} bytes, and may have ${MOST_BYTES.toLocaleString("en-US")}. What came into it?`);
  return data;
}
