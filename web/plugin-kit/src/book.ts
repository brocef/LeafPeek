// Plays an answer book: the messages of many runs, each with what the plugin drew. rust/dev/src/small_plugins.rs reads the same form.
import { BookFolder } from "./book-files.js";
import type { Plugin } from "./leafpeek.js";
import { withoutOldRows } from "./old-rows.js";
import type { ToPlugin } from "./protocol.js";
import { Stage, type With } from "./stage.js";
import type { PluginFile } from "./tested.js";
import { turn } from "./turn.js";
import { isFields, written } from "./written.js";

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
  /** What somebody else puts into the plugin's folder before the message, by the files' names. */
  laid?: Fields;
  /** The files that change through the plugin, in the same form. */
  files?: Fields;
  log?: string[];
}

/** What a book is played with. */
type Given = Omit<With, "where" | "date" | "files"> & {
  /** Gives a text's checksum in hexadecimal digits, for a book that has some answers by theirs alone. */
  sha256?: (text: string) => string;
};

/** Where a file could not be written or opened, the Rust version ends the notice with the system's own words, such as "Is a directory". They do not count: another system has others, and a plugin of the kit has none. */
const withoutSystemsWords = (text: string): string => text.replace(/(could not save the session: ).*$/s, "$1").replace(/(could not be opened) \([^()]*\)/, "$1");
const counts = (value: unknown): unknown => (typeof value === "string" ? withoutSystemsWords(value) : Array.isArray(value) ? value.map(counts) : isFields(value) ? Object.fromEntries(Object.entries(value).map(([name, one]) => [name, counts(one)])) : value);

/** Why a line cannot be played by this function, or nothing. */
function unplayable(line: Line, inTurn: boolean): string | undefined {
  if ("database" in line) return "has database: a book with a database cannot be played yet";
  const files = inTurn ? undefined : ["laid", "files"].find((name) => name in line);
  return files && `has ${files}: playBook waits for nothing, and a plugin with files does. Use: await playBookInTurn(plugin, text)`;
}

/** Plays a book, and hands out each promise that has to be kept before it goes on. There are some only with `inTurn`. */
function* played(plugin: Plugin | PluginFile, text: string, { sha256, ...given }: Given, inTurn: boolean): Generator<Promise<unknown>, PlayedBook, void> {
  const [first = "", ...lines] = text.split("\n").filter((line) => line !== "");
  if ((JSON.parse(first || "null") as Fields | null)?.format !== 1) throw new Error("this is no answer book of format 1");
  const found: PlayedBook = { runs: 0, messages: 0, different: [] };
  let [run, stage, folder]: [string | undefined, Stage | undefined, BookFolder | undefined] = [undefined, undefined, undefined];
  let [state, answer]: unknown[] = [null, null];
  for (const [at, one] of lines.entries()) {
    const line = JSON.parse(one) as Line;
    const number = at + 2;
    if (line.run === undefined || line.given === undefined || line.answer === undefined) throw new Error(`line ${number} lacks run, given or answer`);
    const wrong = unplayable(line, inTurn);
    if (wrong) throw new Error(`line ${number} ${wrong}`);
    if (line.run !== run || !stage || !folder) {
      run = line.run;
      found.runs += 1;
      stage = new Stage(plugin, { ...given, where: line.web === true ? "page" : "program" });
      folder = new BookFolder(stage);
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
    try {
      folder.lays(line.laid ?? {});
      folder.changes(line.files ?? {});
    } catch (error) {
      throw new Error(`line ${number}: ${(error as Error).message}`);
    }
    const logged = stage.log.length;
    let now: unknown;
    try {
      const told = unpacked(message) as ToPlugin;
      // A book names the clock where it is another than the time of the state
      stage.seconds = line.clock ?? (told.type === "state" || told.type === "now" ? told.time : stage.seconds);
      if (inTurn && !stage.running && told.type !== "hello") stage.tell({ type: "hello", settings: given.settings, development: given.development });
      if (inTurn && stage.running?.starting && told.type !== "hello") yield stage.running.starting;
      now = stage.tell(told);
      if (inTurn) {
        if (now instanceof Promise) { // after the goodbye, which brings no drawing
          yield now;
          now = null;
        }
        if (told.type === "hello" && stage.running?.starting) yield stage.running.starting;
        yield turn();
      }
    } catch (error) {
      found.different.push({ line: number, run, why: `the plugin did not start: ${String(error)}` });
      continue;
    }
    const why = ((): string | undefined => {
      const log = difference(line.log ?? [], stage.log.slice(logged), "log") ?? (inTurn ? difference(...folder.compared((book, its) => difference(book, its, "") === undefined), "files") : undefined);
      if (checksum === undefined) return (inTurn ? difference(counts(withoutOldRows(expected)), counts(now), "answer") : difference(expected, now, "answer")) ?? log;
      if (!sha256) throw new Error(`line ${number} has a checksum for an answer: ${inTurn ? "playBookInTurn" : "playBook"} needs a function sha256`);
      if (!isFields(now)) return "answer: nothing was drawn";
      return sha256(textForChecksum(now)).startsWith(checksum) ? log : `answer: another checksum; now ${JSON.stringify(now)}`;
    })();
    if (why) found.different.push({ line: number, run, why });
  }
  return found;
}

/**
 * Plays every run of a book with the plugin. `text`: the whole book, unpacked.
 *
 * The clocks are the book's: `seconds` says the time of the last state, unless a line names another. Numbers are compared as numbers, so 1.0 is 1. It waits for nothing, so a book of a plugin with files is for `playBookInTurn`.
 */
export function playBook(plugin: Plugin | PluginFile, text: string, given: Given = {}): PlayedBook {
  const { value, done } = played(plugin, text, given, false).next();
  if (!done) throw new Error("playBook waits for nothing");
  return value;
}

/**
 * As `playBook`, for a plugin that waits for something, as one with files does: gives it a message only when it is done with the one before.
 *
 * It lays the files that the book lays into the plugin's folder, and after each message compares what lies there with the book: in `.json` the value counts, in `.jsonl` that of each line. Rows from before there were parts, in
 * an answer of the book, count as the parts that LeafPeek makes of them. The system's own words at the end of a notice about a file do not count.
 */
export async function playBookInTurn(plugin: Plugin | PluginFile, text: string, given: Given = {}): Promise<PlayedBook> {
  const playing = played(plugin, text, given, true);
  for (let step = playing.next(); ;) {
    if (step.done) return step.value;
    try {
      await step.value;
    } catch (error) {
      step = playing.throw(error);
      continue;
    }
    step = playing.next();
  }
}
