// Plays an answer book: the messages of many runs, each with what the plugin drew. rust/dev/src/changes.rs reads the same form.
import { type BookDatabase, DatabaseOfRun } from "./book-database.js";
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

/** Words of the system in a notice, which the book has otherwise: they are left out of the comparison, for the test to look at. */
export interface LeftOut {
  line: number;
  run: string;
  /** Where the notice stands, such as "panel/0/pieces/0". */
  at: string;
  book: string;
  now: string;
}

export interface PlayedInTurn extends PlayedBook {
  leftOut: LeftOut[];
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
  /** In a run's first line: whole seconds that the computer's clock is ahead of LeafPeek's own. */
  ahead?: number;
  date?: string;
  clock?: number;
  /** What somebody else puts into the plugin's folder before the message, by the files' names. */
  laid?: Fields;
  /** The files that change through the plugin, in the same form. */
  files?: Fields;
  /** Of the plugin's database, for each table that changes: the rows that are `gone` and `new`, each with its number first. */
  database?: unknown;
  log?: string[];
}

/** What a book is played with. */
type Given = Omit<With, "where" | "date" | "files"> & {
  /** Gives a text's checksum in hexadecimal digits, for a book that has some answers by theirs alone. */
  sha256?: (text: string) => string;
  /** Changes each answer of the plugin before it is compared, for a book that is older than the forms in which the kit answers. Only LeafPeek's own tests use it. */
  turned?: (answer: Fields) => Fields;
};

/** What a book of a plugin that waits for something is played with. */
type GivenInTurn = Given & {
  /** For a book that tells of the plugin's database: where its rows are to be found. */
  database?: BookDatabase;
};

/**
 * Notices of a file that could not be written or opened: what comes before the system's own words, such as "Is a directory", those words, and what comes after them. Another system has others, and a plugin of the kit has its own. Without
 * any words it is no such notice.
 */
const NOTICES = [/^(could not save the session: )(.*\S.*)()$/s, /^(.* could not be opened \()([^()]*[^()\s][^()]*)(\).*)$/s];
const noticeOf = (text: unknown): readonly [words: string, around: string] | undefined => {
  const [, before, words, after] = (typeof text === "string" && NOTICES.map((one) => one.exec(text)).find(Boolean)) || [];
  return words === undefined ? undefined : [words, `${before}|${after}`];
};
const PARTS = ["panel", "web_panel", "overview"];

/** The drawing with the book's words of the system in its notices, where both have the same notice in the same place. Everywhere else, as in the data, each word counts. */
function withBooksWords(book: unknown, now: unknown, tells: (at: string, book: string, now: string) => void): unknown {
  if (!isFields(book) || !isFields(now)) return now;
  const list = (value: unknown): readonly unknown[] => (Array.isArray(value) ? value : []);
  const inParts = (name: string, parts: unknown): unknown => Array.isArray(parts) ? parts.map((part, place) => {
    const other = list(book[name])[place];
    if (!isFields(part) || !isFields(other) || !Array.isArray(part.pieces)) return part;
    return { ...part, pieces: part.pieces.map((piece, number) => {
      const its = list(other.pieces)[number];
      if (!isFields(piece) || !isFields(its)) return piece;
      const [words, expected] = [noticeOf(piece.text), noticeOf(its.text)];
      if (!words || !expected || words[1] !== expected[1]) return piece;
      if (words[0] !== expected[0]) tells(`${name}/${place}/pieces/${number}`, expected[0], words[0]);
      return { ...piece, text: its.text };
    }) };
  }) : parts;
  return Object.fromEntries(Object.entries(now).map(([name, value]) => [name, PARTS.includes(name) ? inParts(name, value) : value]));
}

/** Why a line cannot be played by this function, or nothing. */
function unplayable(line: Line, inTurn: boolean, database: BookDatabase | undefined): string | undefined {
  const told = "database" in line || Object.values(line.laid ?? {}).some((what) => isFields(what) && "database" in what);
  if (told && !inTurn) return 'has a database: playBook waits for nothing, and a plugin with a database does. Use: await playBookInTurn(plugin, text, { database: { file: "scans.sqlite3" } }), with the name of its file';
  if (told && !database) return 'has a database: playBookInTurn needs to know which file of the plugin it is, as in { database: { file: "scans.sqlite3" } }';
  const files = inTurn ? undefined : ["laid", "files"].find((name) => name in line);
  return files && `has ${files}: playBook waits for nothing, and a plugin with files does. Use: await playBookInTurn(plugin, text)`;
}

/** Plays a book, and hands out each promise that has to be kept before it goes on. There are some only with `inTurn`. */
function* played(plugin: Plugin | PluginFile, text: string, { sha256, turned, database: ofDatabase, ...given }: GivenInTurn, inTurn: boolean): Generator<Promise<unknown>, PlayedInTurn, void> {
  const [first = "", ...lines] = text.split("\n").filter((line) => line !== "");
  const head = JSON.parse(first || "null") as Fields | null;
  if (head?.format !== 1) throw new Error("this is no answer book of format 1");
  const found: PlayedInTurn = { runs: 0, messages: 0, different: [], leftOut: [] };
  let [run, stage, folder]: [string | undefined, Stage | undefined, BookFolder | undefined] = [undefined, undefined, undefined];
  let rows: DatabaseOfRun | undefined, ahead = 0;
  let [state, answer]: unknown[] = [null, null];
  for (const [at, one] of lines.entries()) {
    const line = JSON.parse(one) as Line;
    const number = at + 2;
    if (line.run === undefined || line.given === undefined || line.answer === undefined) throw new Error(`line ${number} lacks run, given or answer`);
    const wrong = unplayable(line, inTurn, ofDatabase);
    if (wrong) throw new Error(`line ${number} ${wrong}`);
    if (line.run !== run || !stage || !folder) {
      run = line.run;
      found.runs += 1;
      stage = new Stage(plugin, { ...given, where: line.web === true ? "page" : "program" });
      folder = new BookFolder(stage, ofDatabase?.file);
      rows = ofDatabase && new DatabaseOfRun(stage, ofDatabase);
      ahead = line.ahead ?? 0;
      if (!Number.isSafeInteger(ahead)) throw new Error(`line ${number} has an ahead that is no whole number`);
      stage.seconds = ahead; // LeafPeek's own clock begins at 0, and the plugin may look at the computer's while it starts
    } else if (line.ahead !== undefined) throw new Error(`line ${number} has ahead, which belongs into the first line of a run`);
    found.messages += 1;
    const message = changed(state, line.given) as ToPlugin;
    if (message.type === "state" || message.type === "now") state = message;
    if (line.date !== undefined) stage.date = line.date;
    let expected: unknown = null;
    const checksum = isFields(line.answer) && typeof line.answer.sha256 === "string" ? line.answer.sha256 : undefined;
    // A run in which something differed already is only read on, for what the next lines are changes of
    if (line.answer !== null && checksum === undefined) expected = unpacked((answer = changed(answer, line.answer)));
    if (found.different.at(-1)?.run === run) continue;
    try {
      const laid = Object.entries(line.laid ?? {}), isDatabase = (name: string): boolean => rows !== undefined && name.endsWith(".sqlite3");
      folder.lays(Object.fromEntries(laid.filter(([name]) => !isDatabase(name))));
      for (const [name, what] of laid) if (isDatabase(name)) yield rows!.lays(name, what);
      folder.changes(line.files ?? {});
      if (line.database !== undefined) rows!.changes(line.database);
    } catch (error) {
      throw new Error(`line ${number}: ${(error as Error).message}`);
    }
    const logged = stage.log.length;
    let now: unknown;
    try {
      const told = unpacked(message) as ToPlugin;
      // A book names the clock where it does not go along with the time of the state
      stage.seconds = line.clock ?? (told.type === "state" || told.type === "now" ? told.time + ahead : stage.seconds);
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
      if (turned && isFields(now)) now = turned(now);
    } catch (error) {
      found.different.push({ line: number, run, why: `the plugin did not start: ${String(error)}` });
      continue;
    }
    const why = ((): string | undefined => {
      const log = difference(line.log ?? [], stage.log.slice(logged), "log") ?? (inTurn ? difference(...folder.compared((book, its) => difference(book, its, "") === undefined), "files") : undefined);
      if (checksum === undefined) {
        const book = inTurn ? withoutOldRows(expected) : expected;
        return difference(book, inTurn ? withBooksWords(book, now, (at, words, its) => found.leftOut.push({ line: number, run: line.run!, at, book: words, now: its })) : now, "answer") ?? log;
      }
      if (!sha256) throw new Error(`line ${number} has a checksum for an answer: ${inTurn ? "playBookInTurn" : "playBook"} needs a function sha256`);
      if (!isFields(now)) return "answer: nothing was drawn";
      return sha256(textForChecksum(now)).startsWith(checksum) ? log : `answer: another checksum; now ${JSON.stringify(now)}`;
    })();
    let inDatabase: string | undefined;
    if (!why && rows && (line.database !== undefined || rows.hasChanged)) yield rows.compared(difference).then((its) => { inDatabase = its; });
    if (why ?? inDatabase) found.different.push({ line: number, run, why: (why ?? inDatabase)! });
  }
  for (const what of ["runs", "messages"] as const) if (head[what] !== undefined && head[what] !== found[what]) throw new Error(`the book's first line says ${head[what]} ${what}, and it has ${found[what]}`);
  return found;
}

/**
 * Plays every run of a book with the plugin. `text`: the whole book, unpacked. One whose first line says how many `runs` and `messages` it has is refused where it has others.
 *
 * The clocks are the book's: `seconds` says the time of the last state, unless a line names another. Numbers are compared as numbers, so 1.0 is 1. It waits for nothing, so a book of a plugin with files or a database is for `playBookInTurn`. A run's first line can say how many
 * seconds the computer's clock is `ahead` of LeafPeek's own: then `seconds` is so much more than the time of the last state, and just that before the first one.
 */
export function playBook(plugin: Plugin | PluginFile, text: string, given: Given = {}): PlayedBook {
  const { value, done } = played(plugin, text, given, false).next();
  if (!done) throw new Error("playBook waits for nothing");
  const { leftOut: _, ...found } = value;
  return found;
}

/**
 * As `playBook`, for a plugin that waits for something, as one with files or a database does: gives it a message only when it is done with the one before.
 *
 * It lays the files that the book lays into the plugin's folder, and after each message compares what lies there with the book: in `.json` the value counts, and in `.jsonl` that of each line, but lines that were laid there stay as
 * they are to the letter. Rows from before there were parts, in an answer of the book, count as the parts that LeafPeek makes of them. The system's own words in a notice about a file do not count, and `leftOut` has them.
 *
 * With `database` it does the same for the rows of the plugin's database: it lays those that the book lays, and after each message that changed something all tables have to hold what the book has by then. Numbers compare by their value.
 */
export async function playBookInTurn(plugin: Plugin | PluginFile, text: string, given: GivenInTurn = {}): Promise<PlayedInTurn> {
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
