// What a finished program asks of the system when it is loaded, read from the file itself: its libraries, and each function that it takes from one, by name or by number. It reads what the system's own loader goes by, and
// nothing that a program can be stripped of. Every length and place is checked: what does not fit is an error, and never the end of the list.
//
// A program can also ask for a function while it runs, by its name: that is in no such list (tools/what-it-holds.mjs says what is done about it).
import { Stop } from "./program-parts.mjs";

const unfit = (what) => new Stop(`The finished program cannot be read: ${what}.`);

/** The text from `at` to the next 0, which has to stand before `end`. */
function upTo0(data, at, end, what) {
  const last = at >= 0 && end <= data.length && at < end ? data.indexOf(0, at) : -1;
  if (last < 0 || last >= end) throw unfit(`${what} has no end`);
  if (last === at) throw unfit(`${what} is empty`);
  return data.toString("latin1", at, last);
}

/** Load commands that name a library: in the usual way, late, if it is there, handed on, and upwards. */
const LOADS = [0xc, 0x20, 0x80000018, 0x8000001f, 0x80000023];
/** The list of what is taken from the libraries, as macOS has read it since version 11 ("chained fixups"). */
const TAKES = 0x80000034;
/** What else stands in every program and brings nothing in: symbols (2, b), the loader's own name (e), segments (19), an identity (1b), the signature (1d), where functions and data lie (26, 29), versions (2a, 32),
 * where it begins (80000028), and what it offers others (80000033). Of any other nobody has looked at what it does. */
const PLAIN = [0x2, 0xb, 0xe, 0x19, 0x1b, 0x1d, 0x26, 0x29, 0x2a, 0x32, 0x80000028, 0x80000033];

/** https://github.com/apple-oss-distributions/xnu/blob/main/EXTERNAL_HEADERS/mach-o/loader.h, and fixup-chains.h beside it. */
function ofMac(data) {
  if (data.length < 32 || data.readUInt32LE(0) !== 0xfeedfacf) throw new Stop("This is no program for a Mac with 64 bits.");
  const libraries = [], odd = [], takes = [], end = 32 + data.readUInt32LE(20);
  if (end > data.length) throw unfit("its load commands go past its end");
  let at = 32;
  for (let n = data.readUInt32LE(16); n > 0; n -= 1) {
    if (at + 8 > end) throw unfit("it has fewer load commands than it says");
    const kind = data.readUInt32LE(at), length = data.readUInt32LE(at + 4);
    if (length < 8 || length % 8 || at + length > end) throw unfit(`a load command has the length ${length}`);
    if (LOADS.includes(kind)) {
      const name = data.readUInt32LE(at + 8);
      if (length < 24 || name < 24) throw unfit("the name of a library lies outside its load command");
      libraries.push(upTo0(data, at + name, at + length, "the name of a library"));
    } else if (kind === TAKES) {
      if (length < 16) throw unfit("the list of what it takes has no place");
      takes.push([data.readUInt32LE(at + 8), data.readUInt32LE(at + 12)]);
    } else if (!PLAIN.includes(kind)) odd.push(`holds a load command 0x${kind.toString(16)}, which nobody looked at`);
    at += length;
  }
  if (at !== end) throw unfit("its load commands do not end where it says");
  if (takes.length !== 1) throw unfit(`it has ${takes.length} lists of what it takes from the libraries`);
  const [[from, size]] = takes, last = from + size;
  if (size < 28 || last > data.length) throw unfit("the list of what it takes goes past its end");
  const [version, , imports, symbols, count, form, packed] = Array.from({ length: 7 }, (_, n) => data.readUInt32LE(from + 4 * n)), long = { 1: 4, 2: 8, 3: 16 }[form];
  if (version || packed || !long) throw unfit("the list of what it takes has a form that is not known here");
  if (imports < 28 || symbols < imports + count * long || symbols > size) throw unfit("the list of what it takes does not fit its place");
  const functions = Array.from({ length: count }, (_, n) => {
    const one = from + imports + n * long, name = form === 3 ? data.readUInt32LE(one + 4) : data.readUInt32LE(one) >>> 9;
    return { library: "macOS", name: upTo0(data, from + symbols + name, last, "the name of a function").replace(/^_/, "") }; // a linker's `_` stands before each
  });
  return { libraries, functions, odd };
}

/** https://learn.microsoft.com/en-us/windows/win32/debug/pe-format */
function ofWindows(data) {
  const head = data.length > 64 && data.toString("latin1", 0, 2) === "MZ" ? data.readUInt32LE(60) : data.length;
  if (data.toString("latin1", head, head + 4) !== "PE\0\0" || data.readUInt16LE(head + 24) !== 0x20b) throw new Stop("This is no program for Windows with 64 bits.");
  const more = head + 24, tables = data.readUInt32LE(more + 108), length = data.readUInt16LE(head + 20), libraries = [], functions = [];
  if (tables > 16 || length < 112 + 8 * tables) throw unfit("its head is shorter than its tables");
  const sections = Array.from({ length: data.readUInt16LE(head + 6) }, (_, n) => {
    const [begins, held, from] = [12, 16, 20].map((part) => data.readUInt32LE(more + length + 40 * n + part));
    if (from + held > data.length) throw unfit("a section goes past its end");
    return { begins, held, from };
  });
  /** Where in the file these bytes of the running program stand, and where their section ends in it. What the file does not hold, Windows fills with zeros: nothing that is looked for here may lie there. */
  const place = (address, bytes, what) => {
    const its = sections.filter(({ begins, held }) => address >= begins && address + bytes <= begins + held);
    if (its.length !== 1) throw unfit(`${what} lies outside the file`);
    return { at: address - its[0].begins + its[0].from, end: its[0].from + its[0].held };
  };
  const text = (address, what) => {
    const { at, end } = place(address, 1, what);
    return upTo0(data, at, end, what);
  };
  /** The functions of one library, each as its 8 bytes: a number, or where its name stands. */
  const entries = (address, library) => {
    const found = [];
    for (;; address += 8) {
      const one = data.readBigUInt64LE(place(address, 8, `the list of what it takes from ${library}`).at);
      if (!one) return found;
      found.push(one);
    }
  };
  // Of each table: its number, how long an entry is, and where in it stand the library's name, the names of the functions, and the place for their addresses
  for (const [number, long, called, names, addresses] of [[1, 20, 12, 0, 16], [13, 32, 4, 16, 12]]) {
    const [table, size] = number < tables ? [0, 4].map((part) => data.readUInt32LE(more + 112 + 8 * number + part)) : [0, 0];
    if (!table && !size) continue;
    const what = "the list of its libraries";
    for (let entry = table, ended = false; !ended; entry += long) {
      if (entry + long > table + size) throw unfit(`${what} has no end`);
      const { at } = place(entry, long, what), part = (offset) => data.readUInt32LE(at + offset);
      if (data.subarray(at, at + long).every((byte) => !byte)) {
        const rest = table + size - entry; // behind the end nothing more may stand
        if (!data.subarray(at, place(entry, rest, what).at + rest).every((byte) => !byte)) throw unfit(`${what} goes on behind its end`);
        ended = true;
        continue;
      }
      if (!part(called) || !part(addresses)) throw unfit(`${what} has an entry without a name or a place`);
      if (number === 13 && part(0) !== 1) throw unfit("a library that is loaded late is told in the old form");
      if (number === 13 && !part(names)) throw unfit("a library that is loaded late has no names of functions");
      const library = text(part(called), "the name of a library");
      libraries.push(library);
      const asked = entries(part(names) || part(addresses), library);
      // Both lists say the same until Windows writes the addresses into the second. A late library's second list holds addresses from the start.
      if (number === 1 && part(names) && String(entries(part(addresses), library)) !== String(asked)) throw unfit(`its two lists of what it takes from ${library} differ`);
      for (const one of asked) {
        if (one >> 63n) functions.push({ library, number: Number(one & 0xffffn) });
        else if (one >> 31n) throw unfit(`the name of a function of ${library} lies outside the file`);
        else functions.push({ library, name: text(Number(one) + 2, "the name of a function") }); // two bytes before it are a hint where to look
      }
    }
  }
  return { libraries, functions, odd: [] };
}

/** Which of the two forms a program for this system has. Any other system is an error: nobody has looked at what its programs may hold. */
export function kindOf(system) {
  const kind = new Map([["mac-arm64", "mac"], ["windows-x64", "windows"]]).get(system);
  if (!kind) throw new Stop(`No program for ${system} can be looked at here: LeafPeek is not given out for it.`);
  return kind;
}

/** The libraries as they are written there, the functions with their library, and what else nobody looked at. `system`: as in the name of a zip, such as "mac-arm64". */
export function asksOf(data, system) {
  try {
    return (kindOf(system) === "mac" ? ofMac : ofWindows)(data);
  } catch (error) {
    if (error instanceof RangeError) throw unfit("it ends before it should");
    throw error;
  }
}
