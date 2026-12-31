// What the finished overlay may not hold, looked for in the file itself: code that takes pictures, asks another computer, sends input or reads another program. It is the one program for a player's computer
// (docs/design.md, section 2), and tools/build-program.mjs gives it out only after this. Nor may it hold anything of LeafPeek for development. What it is built from, and what that names, `rust/dev/tests/repository/overlay_alone/` looks at.
//
// Two nets. What it takes from the system when it is loaded has to be in what-it-asks.txt, beside this file, function by function. And a name of FORBIDDEN may be nowhere in the file, touching other letters or not: a
// program can also ask for something by its name while it runs, with `dlsym`, `GetProcAddress` or Objective-C's `objc_getClass` and `sel_registerName`, all of which the overlay rightly has.
//
// **What this cannot see:** a name that is put together while the program runs, or that is written in it in another form; one that nobody thought to forbid, if it is asked for only then; and what an allowed function is
// used for. Rust's own library has the functions that start a program, and each of macOS' classes is reached through the one function `objc_msgSend`: that nothing uses these for something else is the source's to show.
// Whoever wants to hide a name from all of this can, and only a review finds that.
import { readFileSync } from "node:fs";
import { heldBy } from "./development-words.mjs";
import { asksOf, kindOf } from "./program-file.mjs";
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

/** The functions under each head of what-it-asks.txt, as "its library its name". macOS' stand there without a library. */
export function allowed(text = readFileSync(new URL("what-it-asks.txt", import.meta.url), "utf8")) {
  const heads = new Map();
  let its, library;
  for (const line of text.split(/\r?\n/).filter((one) => one && !one.startsWith("#"))) {
    const head = /^\[(.+)\]$/.exec(line), [, begins, rest] = /^([\w.-]+\.dll):(.*)$/.exec(line) ?? [null, null, line];
    if (head) {
      heads.set(head[1], its = new Set());
      library = head[1] === "mac" ? "macos" : null;
      continue;
    }
    library = begins ?? library;
    if (!its || !library) throw new Stop(`tools/what-it-asks.txt: under what does this stand? ${line}`);
    for (const name of rest.split(/\s+/).filter(Boolean)) its.add(`${library} ${name}`);
  }
  return heads;
}
const TOOLS_OWN = "windows, Microsoft's C library";

/** Each is forbidden wherever it stands, in a longer name too. Those of files count in capitals too. */
export const FORBIDDEN = {
  mac: [
    // takes a picture, or reads a title
    "ScreenCaptureKit", "SCStream", "SCShareableContent", "SCScreenshot", "SCContentFilter", "SCRecording", "CGWindowListCreateImage", "CGDisplayStream", "CGDisplayCreateImage", "CGDisplayCapture", "CGSHWCaptureWindow",
    "CGPreflightScreenCaptureAccess", "CGRequestScreenCaptureAccess", "AVCaptureScreenInput", "screencapture", "kCGWindowName",
    // asks another computer
    "NSURL", "CFURL", "ContentsOfURL", "CFHTTP", "CFNetwork", "CFSocket", "CFStreamCreatePair", "nw_connection", "getaddrinfo", "gethostbyname", "osmsdataexplorer",
    // starts something, or brings in code or a class from elsewhere
    "NSTask", "NSUserUnixTask", "NSUserScriptTask", "NSWorkspace", "NSAppleScript", "osascript", "LSOpen", "NSBundle", "CFBundle", "NSClassFromString", "dlopen",
    // sends input, or moves the mouse
    "CGEventPost", "CGEventCreate", "CGEventTap", "CGPostMouseEvent", "CGPostKeyboardEvent", "CGPostScrollWheelEvent", "CGWarpMouseCursorPosition", "CGDisplayMoveCursorToPoint", "CGAssociateMouse", "IOHIDPostEvent",
    "IOHIDSetMouseLocation", "AXUIElement",
    // reads or changes another program, or asks about it
    "task_for_pid", "mach_vm_", "vm_read", "vm_write", "ptrace", "proc_pid", "proc_list",
  ],
  windows: [
    "Graphics.Capture", "GraphicsCapture", "d3d11.dll", "dxgi.dll", "BitBlt", "StretchBlt", "PlgBlt", "MaskBlt", "TransparentBlt", "PrintWindow", "GetDC", "GetWindowDC", "GetPixel", "DwmRegisterThumbnail", "GetWindowText",
    "winhttp.dll", "wininet.dll", "urlmon.dll", "getaddrinfo", "GetAddrInfoW", "GetAddrInfoExW", "gethostbyname", "DnsQuery", "osmsdataexplorer",
    "CreateProcess", "WinExec", "ShellExecuteA", "ShellExecuteW", "cmd.exe", "powershell",
    "SendInput", "keybd_event", "mouse_event", "SendMessage", "PostMessage", "PostThreadMessage", "SendNotifyMessage", "SetCursorPos", "AttachThreadInput", "BlockInput", "InputInjector", "SetWindowsHook",
    "OpenProcess", "ReadProcessMemory", "WriteProcessMemory", "ReadVirtualMemory", "WriteVirtualMemory", "VirtualQueryEx", "VirtualAllocEx", "VirtualProtectEx", "CreateRemoteThread", "Toolhelp32", "DebugActiveProcess",
    "GetExtendedTcpTable", "GetExtendedUdpTable",
  ],
};

/** What every overlay takes from the system, since it looks for the game's window. Without it this is another file, or one that cannot be read so, and to find nothing in it would say nothing. */
const NAMED = { mac: "CGWindowListCopyWindowInfo", windows: "EnumWindows" };

/** Those of the names that stand anywhere in the file, touching other letters or not: Rust puts its texts one behind the other, with nothing between them. In one byte for each letter, or in two as Windows has them. */
export function namesIn(data, names) {
  const text = data.toString("latin1"), small = text.toLowerCase();
  return names.filter((name) => {
    const [where, what] = name.endsWith(".dll") || name.endsWith(".exe") ? [small, name.toLowerCase()] : [text, name];
    return where.includes(what) || where.includes([...what].join("\0"));
  });
}

/** The name for a message, with the longer word that it was found in, which can be a harmless one. */
function inItsWord(data, name) {
  const [word = name] = new RegExp(`\\w{0,60}${RegExp.escape(name)}\\w{0,60}`, "i").exec(data.toString("latin1")) ?? [];
  return word.length === name.length ? name : `${name} (in ${word})`;
}

const written = ({ library, name, number }) => `${library.toLowerCase()} ${name ?? `number ${number}`}`;

/** Which functions of the list the program does not take any more. Those of Microsoft's C library are left out, since they go by its build tools. */
export function notNeeded(data, system) {
  const taken = new Set(asksOf(data, system).functions.map(written));
  return [...allowed().get(kindOf(system))].filter((one) => !taken.has(one));
}

/** Gives the program back when it holds nothing of LeafPeek for development. */
export function holdsNoDevelopment(data) {
  const held = heldBy("The overlay", data);
  if (held.length) throw new Stop(`${held.join(", ")}. That belongs to LeafPeek for development, so this overlay may not be given out.`);
  return data;
}

/** Gives the program back when it holds nothing that takes pictures, asks another computer, sends input or reads another program. `system`: as in the name of a zip, such as "mac-arm64". */
export function holdsNoCapture(data, system) {
  const kind = kindOf(system), { libraries, functions, odd } = asksOf(data, system), lists = allowed();
  if (!libraries.length || !functions.some(({ name }) => name === NAMED[kind])) {
    throw new Stop(`The program loads ${libraries.length} libraries and may not take ${NAMED[kind]} from one: this is not the overlay, or it cannot be read so.`);
  }
  const right = new Set([...lists.get(kind), ...(kind === "windows" ? lists.get(TOOLS_OWN) : [])]);
  const others = [...new Set(libraries.filter((one) => !LIBRARIES[kind].some((is) => is(one))))], more = [...new Set(functions.filter((one) => one.name === undefined || !right.has(written(one))).map(written))];
  const wrong = [...others.map((one) => `loads ${one}`), ...odd, ...more.map((one) => `takes ${one}`), ...namesIn(data, FORBIDDEN[kind]).map((one) => `names ${inItsWord(data, one)}`)];
  if (!wrong.length) return data;
  const why = !more.length ? "" : ` What it may take is listed in tools/what-it-asks.txt.${kind === "windows" ? " Microsoft's build tools can be the cause of a new function too, when their version changed and no source did." : ""}`;
  throw new Stop(`The overlay may not be given out, since it could do what players were promised that it cannot. It ${wrong.join(", ")}.${why}`);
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
