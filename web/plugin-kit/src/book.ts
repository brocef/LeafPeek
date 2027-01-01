// Plays an answer book: the messages of many runs, each with what the plugin drew. rust/dev/src/small_plugins.rs reads the same form.
import type { Plugin } from "./leafpeek.js";
import type { ToPlugin } from "./protocol.js";
import { Stage, type With } from "./stage.js";
import type { PluginFile } from "./tested.js";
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

/** The value that a change makes of the one before: `{"~": {name or place: change}, "-": [names that are gone]}`. Anything else stands for itself. @internal */
export function changed(before: unknown, change: unknown): unknown {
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
  log?: string[];
}

/**
 * Plays every run of a book with the plugin. `text`: the whole book, unpacked. `sha256`: gives a text's checksum in hexadecimal digits, for a book that has some answers by theirs alone.
 *
 * `turned`: changes each answer of the plugin before it is compared, for a book that is older than the forms in which the kit answers. Only LeafPeek's own tests use it.
 *
 * A book whose first line says how many `runs` and `messages` it has is refused where it has others.
 *
 * The clocks are the book's: `seconds` says the time of the last state, unless a line names another. Numbers are compared as numbers, so 1.0 is 1. Books that lay files into the plugin's folder cannot be played yet.
 */
export function playBook(plugin: Plugin | PluginFile, text: string, { sha256, turned, ...given }: Omit<With, "where" | "date"> & { sha256?: (text: string) => string; turned?: (answer: Fields) => Fields } = {}): PlayedBook {
  const [first = "", ...lines] = text.split("\n").filter((line) => line !== "");
  const head = JSON.parse(first || "null") as Fields | null;
  if (head?.format !== 1) throw new Error("this is no answer book of format 1");
  const found: PlayedBook = { runs: 0, messages: 0, different: [] };
  let [run, stage]: [string | undefined, Stage | undefined] = [undefined, undefined];
  let [state, answer]: unknown[] = [null, null];
  for (const [at, one] of lines.entries()) {
    const line = JSON.parse(one) as Line;
    const number = at + 2;
    if (line.run === undefined || line.given === undefined || line.answer === undefined) throw new Error(`line ${number} lacks run, given or answer`);
    for (const name of ["laid", "files", "database"]) if (name in line) throw new Error(`line ${number} has ${name}: playBook cannot play a book with files yet`);
    if (line.run !== run || !stage) {
      run = line.run;
      found.runs += 1;
      stage = new Stage(plugin, { ...given, where: line.web === true ? "page" : "program" });
    }
    found.messages += 1;
    const message = changed(state, line.given) as ToPlugin;
    if (message.type === "state" || message.type === "now") state = message;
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
        const told = unpacked(message) as ToPlugin;
        // A book names the clock where it is another than the time of the state
        stage.seconds = line.clock ?? (told.type === "state" || told.type === "now" ? told.time : stage.seconds);
        now = stage.tell(told);
        if (turned && isFields(now)) now = turned(now);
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
  for (const name of ["runs", "messages"] as const) {
    if (name in head && head[name] !== found[name]) throw new Error(`the first line tells of ${String(head[name])} ${name}, and there are ${found[name]}: a part is missing`);
  }
  return found;
}
