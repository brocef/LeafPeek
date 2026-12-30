// Plays an answer book: the messages of many runs, each with what the plugin drew. rust/dev/src/small_plugins.rs reads the same form.
import type { Plugin } from "./kit.js";
import type { ToPlugin } from "./messages.js";
import { Stage, type With } from "./stage.js";

export interface Different {
  /** The number of the line in the book, from 1. */
  line: number;
  run: string;
  /** Where the two differ first, and how. */
  why: string;
}

export interface PlayedBook {
  runs: number;
  messages: number;
  /** The first difference of each run that has one. */
  different: Different[];
}

type Fields = Record<string, unknown>;
const isFields = (value: unknown): value is Fields => typeof value === "object" && value !== null && !Array.isArray(value);

/** The value that a change makes of the one before: `{"~": {name or place: change}, "-": [names that are gone]}`. Anything else stands for itself. */
function changed(before: unknown, change: unknown): unknown {
  if (!isFields(change) || !isFields(change["~"])) return change;
  if (Array.isArray(before)) {
    const found: unknown[] = [...before];
    for (const [place, one] of Object.entries(change["~"])) {
      if (!(place in found)) throw new Error(`a change of place ${place}, which is not there`);
      found[Number(place)] = changed(found[Number(place)], one);
    }
    return found;
  }
  if (!isFields(before)) throw new Error("a change of what is neither an object nor a list");
  const gone = Array.isArray(change["-"]) ? change["-"] : [];
  const found = Object.fromEntries(Object.entries(before).filter(([name]) => !gone.includes(name)));
  for (const [name, one] of Object.entries(change["~"])) found[name] = changed(found[name] ?? null, one);
  return found;
}

const bits = new DataView(new ArrayBuffer(8));

/** With the numbers that stand by their bits, `{"f64": …}`, as numbers. */
function unpacked(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(unpacked);
  if (!isFields(value)) return value;
  if (typeof value.f64 === "string" && Object.keys(value).length === 1) {
    bits.setBigUint64(0, BigInt(`0x${value.f64}`));
    return bits.getFloat64(0);
  }
  return Object.fromEntries(Object.entries(value).map(([name, one]) => [name, unpacked(one)]));
}

/** As Python's JSON writes it, in which the books were made: letters beyond ASCII by their numbers. */
function written(value: unknown, comma: string, colon: string): string {
  if (Array.isArray(value)) return `[${value.map((one) => written(one, comma, colon)).join(comma)}]`;
  if (isFields(value)) return `{${Object.entries(value).map(([name, one]) => written(name, comma, colon) + colon + written(one, comma, colon)).join(comma)}}`;
  return JSON.stringify(value).replace(/[\u007f-\uffff]/g, (unit) => `\\u${unit.charCodeAt(0).toString(16).padStart(4, "0")}`);
}

/** With each object's fields in the order of their names, and each fraction by its bits. */
function forChecksum(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(forChecksum);
  if (isFields(value)) return Object.fromEntries(Object.keys(value).sort().map((name) => [name, forChecksum(value[name])]));
  if (typeof value !== "number" || Number.isSafeInteger(value)) return value;
  bits.setFloat64(0, value);
  return { f64: bits.getBigUint64(0).toString(16).padStart(16, "0") };
}

/** The text of which a book has the checksum in place of a long answer. The data stand in it as the text that is sent. @internal */
export function textForChecksum(answer: Fields): string {
  return written(forChecksum({ ...answer, data: written(answer.data ?? null, ", ", ": ") }), ",", ":");
}

/** The first place where the two differ, in words. */
function difference(book: unknown, now: unknown, at: string): string | undefined {
  if (Array.isArray(book) && Array.isArray(now)) {
    for (let place = 0; place < Math.min(book.length, now.length); place += 1) {
      const found = difference(book[place], now[place], `${at}/${place}`);
      if (found) return found;
    }
    return book.length === now.length ? undefined : `${at}: ${book.length} in the book, ${now.length} now`;
  }
  if (isFields(book) && isFields(now)) {
    for (const name of new Set([...Object.keys(book), ...Object.keys(now)])) {
      const found = !(name in now) ? `${at}/${name}: only in the book` : !(name in book) ? `${at}/${name}: not in the book` : difference(book[name], now[name], `${at}/${name}`);
      if (found) return found;
    }
    return undefined;
  }
  return Object.is(book, now) || book === now ? undefined : `${at}: ${JSON.stringify(book)} in the book, ${JSON.stringify(now)} now`;
}

/** What a line of a book holds. */
interface Line {
  run?: string;
  given?: unknown;
  answer?: unknown;
  /** In a run's first line: whether it is in a web page. */
  web?: boolean;
  date?: string;
  clock?: number;
  log?: string[];
}

/**
 * Plays every run of a book with the plugin. `text`: the whole book, unpacked. `sha256`: gives a text's checksum in hexadecimal digits, for a book that has some answers by theirs alone.
 *
 * Numbers are compared as numbers, so 1.0 is 1. Books that lay files into the plugin's folder cannot be played yet.
 */
export function playBook(plugin: Plugin, text: string, { sha256, ...given }: Omit<With, "where"> & { sha256?: (text: string) => string } = {}): PlayedBook {
  const [first = "", ...lines] = text.split("\n").filter((line) => line !== "");
  if ((JSON.parse(first || "null") as Fields | null)?.format !== 1) throw new Error("this is no answer book of format 1");
  const found: PlayedBook = { runs: 0, messages: 0, different: [] };
  let [run, stage]: [string | undefined, Stage | undefined] = [undefined, undefined];
  let [state, answer]: unknown[] = [null, null];
  for (const [at, one] of lines.entries()) {
    const line = JSON.parse(one) as Line;
    const number = at + 2;
    if (line.run === undefined || line.given === undefined || line.answer === undefined) throw new Error(`line ${number} lacks run, given or answer`);
    for (const name of ["laid", "files", "database"]) if (name in line) throw new Error(`line ${number} has ${name}, and the kit has no files yet`);
    if (line.run !== run || !stage) {
      run = line.run;
      found.runs += 1;
      stage = new Stage(plugin, { ...given, where: line.web === true ? "page" : "program" });
    }
    found.messages += 1;
    const message = changed(state, line.given) as ToPlugin;
    if (message.type === "state") state = message;
    if (line.date !== undefined) stage.date = line.date;
    let expected: unknown = null;
    const checksum = isFields(line.answer) && typeof line.answer.sha256 === "string" ? line.answer.sha256 : undefined;
    // A run in which something differed already is only read on, for what the next lines are changes of
    if (line.answer !== null && checksum === undefined) expected = unpacked((answer = changed(answer, line.answer)));
    if (found.different.at(-1)?.run === run) continue;
    const logged = stage.log.length;
    const why = ((): string | undefined => {
      let now: unknown;
      try {
        now = stage.tell(unpacked(message) as ToPlugin, line.clock);
      } catch (error) {
        return `the plugin did not start: ${String(error)}`;
      }
      const log = difference(line.log ?? [], stage.log.slice(logged), "log");
      if (checksum === undefined) return difference(expected, now, "answer") ?? log;
      if (!sha256) throw new Error(`line ${number} has a checksum for an answer: playBook needs a function sha256`);
      if (!isFields(now)) return "answer: nothing was drawn";
      return sha256(textForChecksum(now)).startsWith(checksum) ? log : `answer: another checksum; now ${JSON.stringify(now)}`;
    })();
    if (why) found.different.push({ line: number, run, why });
  }
  return found;
}
