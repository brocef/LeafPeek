// Plays the books that say what the Market Analyzer answers while it is written in Rust: market-visits-now.jsonl.gz, and market-store.jsonl.gz with market-store-now.jsonl.gz laid over it. rust/dev/src/market_now.rs describes their
// form. The evenings, market-played.jsonl.gz and market-refused.jsonl.gz, are played by the kit's own `playBookInTurn`.
//
// A test hands in what answers here. So it can begin with a few functions, and has to name what is still to come.
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";

export type Fields = Record<string, unknown>;
/** A line of the book, with its number there. The book's first line is number 1. */
export interface Line { number: number; line: Fields }

/** What a run is played on. */
export interface Playing {
  /** Does a step, and gives what came of it, in the form of the book: all of it is compared but `visits`, for which `told` is asked. */
  step(line: Fields): unknown;
  /** Every field of the visit with this number as it is now, for a step that has a `then`. Nothing for one that is not there: the number after the last visit of the book is asked for too. */
  told?(visit: number): Fields | undefined;
}

/** What answers. */
export interface Answers {
  /** By the kind of a run, which its first line has in `of`: what begins one. A run of market-store.jsonl.gz names none, and is a "store". */
  runs?: Record<string, (head: Fields) => Playing>;
  /** By the name of a function. */
  functions?: Record<string, (given: unknown) => unknown>;
  /** What becomes of a file that is opened, for reading alone and altogether. */
  opening?: (line: Fields) => { read_only: unknown; answer: unknown };
}

/** An answer that is to be another one than in the book. */
export interface Wanted {
  book: string;
  line: number;
  /** The place in the line, such as `then/visits/0/seen`. */
  at: string;
  /** What is there now. It is left out where nothing is. */
  now?: unknown;
  reason: string;
}

export interface Asked {
  answers: Answers;
  /** How many answers of each kind are compared at least, from 1 on. A kind that is played and has no number here counts as wrong. */
  least: Record<string, number>;
  /**
   * The kinds of runs and the functions that nothing answers yet, each with the step of the plan in which it comes. A single step of a run cannot come later, since what follows it would be asked of another state. But for a "store"
   * run: a question changes nothing there, nor does what is done to a page, which is made from the store and never the other way round. Its steps `rows` and `wrote` do, and have to be played.
   */
  later?: Record<string, string>;
  wanted?: readonly Wanted[];
}

export interface Played {
  /** How many answers of each kind were right. */
  right: Record<string, number>;
  /** What is wrong, in words. A run ends with its first wrong step, since the ones after it say nothing more. */
  wrong: string[];
}

export interface Book { name: string; lines: Line[] }

const isFields = (value: unknown): value is Fields => typeof value === "object" && value !== null && !Array.isArray(value);

/**
 * A line of a book. Two kinds of number in market-store.jsonl.gz are none of JSON's, or none that JavaScript can hold: `Infinity`, which Python writes, becomes that number, and a whole number beyond 2 to the power of 53 becomes a
 * bigint, which is equal to no number. Read as a number it would be rounded, and a wrong answer could pass for the right one.
 */
export function lineFrom(text: string): Fields {
  if (!/Infinity|NaN|\d{16}/.test(text)) return JSON.parse(text) as Fields;
  const ODD = "a number that is none of JSON's: ";
  const marked = text.replace(/"(?:[^"\\]|\\.)*"|-?Infinity|NaN/g, (part) => part.startsWith('"') ? part : JSON.stringify(ODD + part));
  const revived = (_: string, value: unknown, context?: { source?: string }): unknown => {
    if (typeof value === "string" && value.startsWith(ODD)) return Number(value.slice(ODD.length));
    return typeof value === "number" && /^-?\d+$/.test(context?.source ?? "") && !Number.isSafeInteger(value) ? BigInt(context!.source!) : value;
  };
  return JSON.parse(marked, revived) as Fields;
}

/** A packed book. Its first line says how many `lines` follow, where it was written by today's tools, so that one that was cut off is no book. */
export function bookFrom(packed: Uint8Array): Book {
  const [head = {}, ...lines] = gunzipSync(packed).toString("utf8").split("\n").filter((line) => line !== "").map(lineFrom);
  if (typeof head.book !== "string" || head.format !== 1) throw new Error("this is no book of format 1");
  if (head.lines !== undefined && head.lines !== lines.length) throw new Error(`the first line of ${head.book} tells of ${String(head.lines)} lines, and there are ${lines.length}`);
  return { name: head.book, lines: lines.map((line, at) => ({ number: at + 2, line })) };
}

/** The book with today's answers in the lines that `now` names. */
export function laidOver(book: Book, now: Book): Book {
  const changes = new Map(now.lines.map(({ line }) => [line.line, line]));
  if (changes.size !== now.lines.length) throw new Error(`${now.name} has two answers for one line`);
  const lines = book.lines.map(({ number, line }) => {
    const change = changes.get(number);
    if (!change) return { number, line };
    changes.delete(number);
    const { line: _, ...answers } = change;
    const unknown = Object.keys(answers).filter((name) => !(name in line));
    if (unknown.length > 0 || !("answer" in answers)) throw new Error(`${now.name} answers line ${number} of ${book.name}, which does not ask that`);
    return { number, line: { ...line, ...answers } };
  });
  if (changes.size > 0) throw new Error(`${now.name} answers lines that ${book.name} does not have: ${[...changes.keys()].join(", ")}`);
  return { name: book.name, lines };
}

const fileOf = (name: string): Uint8Array => readFileSync(new URL(`../../rust/books/${name}.jsonl.gz`, import.meta.url));
export const visitsNow = (): Book => bookFrom(fileOf("market-visits-now"));
export const storeNow = (): Book => laidOver(bookFrom(fileOf("market-store")), bookFrom(fileOf("market-store-now")));

/** What `cargo dev market-questions` wrote, in the form of the book; packed, where the file's name ends in `.gz`. */
export const written = (name: string, file: URL | string): Book =>
  ({ name, lines: (String(file).endsWith(".gz") ? gunzipSync(readFileSync(file)) : readFileSync(file)).toString("utf8").trimEnd().split("\n").map((text, at) => ({ number: at + 1, line: lineFrom(text) })).filter(({ line }) => !("book" in line)) });

interface Difference { at: string; book: unknown; now: unknown }

/** Every place at which two values differ. A field that is missing is no null. */
function differences(book: unknown, now: unknown, at: string): Difference[] {
  if (isFields(book) && isFields(now)) return [...new Set([...Object.keys(book), ...Object.keys(now)])].flatMap((name) => differences(book[name], now[name], `${at}/${name}`));
  if (Array.isArray(book) && Array.isArray(now) && book.length === now.length) return book.flatMap((one, place) => differences(one, now[place], `${at}/${place}`));
  return book === now || Object.is(book, now) ? [] : [{ at, book, now }];
}

const said = (value: unknown): string => { const text = value === undefined ? "nothing" : JSON.stringify(value, (_, one: unknown) => typeof one === "bigint" || one === Infinity ? String(one) : one); return text.length > 300 ? `${text.slice(0, 300)}…` : text; };

/** What a question of a run is counted as. */
const kindOf = (of: string, line: Fields): string => of === "store" ? typeof line.ask === "string" ? line.ask : "page" in line ? `page: ${"new" in line ? "new" : String(line.do)}` : `store: ${Object.keys(line).filter((name) => name !== "at").join()}` : `${of}: ${String(line.do)}`;

/** Whether what follows a step is asked of the same store without it: a question, or what is done to a page. */
const leavesAll = (of: string, line: Fields): boolean => of === "store" && ("ask" in line || "page" in line) && !("rows" in line) && !("wrote" in line);

/** Plays the book, and says what was right and what was not. A test wants `wrong` to be empty. */
export function played(book: Book, { answers, least, later = {}, wanted = [] }: Asked): Played {
  const right: Record<string, number> = {}, wrong: string[] = [], met = new Set<string>();
  const open = new Set(wanted.filter((one) => one.book === book.name));
  /** Whether both are the same, but for what is wanted to differ. */
  const isRight = (number: number, kind: string, parts: [at: string, book: unknown, now: unknown][]): boolean => {
    const found = parts.flatMap(([at, one, now]) => differences(one, now, at)).filter(({ at, now }) => {
      const its = [...open].find((one) => one.line === number && one.at === at && differences(one.now, now, "").length === 0);
      if (its) open.delete(its);
      return !its;
    });
    if (found.length === 0) right[kind] = (right[kind] ?? 0) + 1;
    else wrong.push(`line ${number}, ${kind}: ${found.slice(0, 5).map(({ at, book: one, now }) => `${at}: ${said(one)} in the book, ${said(now)} now`).join("; ")}${found.length > 5 ? `; and ${found.length - 5} more` : ""}`);
    return found.length === 0;
  };
  /** What answers this kind. Without one it has to be among those that come later. */
  const answering = <T>(kind: string, answer: T | undefined): T | undefined => {
    if (met.has(kind)) return kind in later ? undefined : answer;
    met.add(kind);
    if (kind in later && answer !== undefined) wrong.push(`${kind} is to come later, and something answers it already`);
    if (!(kind in later) && answer === undefined) wrong.push(`nothing answers ${kind}, and no step is named in which it comes`);
    return kind in later ? undefined : answer;
  };
  const tried = <T>(number: number, kind: string, does: () => T): { gave: T } | undefined => {
    try {
      return { gave: does() };
    } catch (error) {
      wrong.push(`line ${number}, ${kind}: ${error instanceof Error ? error.message : String(error)}`);
      return undefined;
    }
  };

  let of = "", playing: Playing | undefined, visits = new Map<number, Fields>();
  for (const { number, line } of book.lines) {
    if (typeof line.run === "string") {
      of = typeof line.of === "string" ? line.of : "store";
      visits = new Map();
      const begins = answering(of, answers.runs?.[of]);
      playing = begins && tried(number, of, () => begins(line))?.gave;
    } else if (typeof line.function === "string") {
      const name = line.function, answer = answering(name, answers.functions?.[name]);
      const now = answer && tried(number, name, () => answer(line.arguments));
      if (now) isRight(number, name, [["answer", line.answer, now.gave]]);
    } else if (line.opening !== undefined) {
      const answer = answering("opening", answers.opening);
      const now = answer && tried(number, "opening", () => answer(line));
      if (now) isRight(number, "opening", [["read_only", line.read_only, now.gave.read_only], ["answer", line.answer, now.gave.answer]]);
    } else if (of === "") {
      throw new Error(`line ${number}: a step without a run`);
    } else if (playing) {
      const its: Playing = playing, kind = kindOf(of, line);
      if (kind in later) {
        met.add(kind);
        if (leavesAll(of, line)) continue;
        wrong.push(`line ${number}, ${kind}: a step cannot come later, only a whole run or a function`);
        playing = undefined;
        continue;
      }
      const now = tried(number, kind, () => its.step(line));
      if (!now) playing = undefined;
      else if (isFields(line.then)) {
        const { visits: told, ...gave } = line.then;
        for (const [visit, changed] of Object.entries(isFields(told) ? told : {})) visits.set(Number(visit), { ...visits.get(Number(visit)), ...(changed as Fields) });
        const { visits: _, ...given } = isFields(now.gave) ? now.gave : {};
        const parts: [string, unknown, unknown][] = [["then", gave, isFields(now.gave) ? given : now.gave]];
        // And one visit more than the book has told of, which is not to be there
        for (const visit of [...visits.keys(), Math.max(-1, ...visits.keys()) + 1]) parts.push([`then/visits/${visit}`, visits.get(visit), its.told?.(visit)]);
        if (!isRight(number, kind, parts)) playing = undefined;
      } else if ("answer" in line) {
        if (!isRight(number, kind, [["answer", line.answer, now.gave]])) playing = undefined;
      } else if (typeof line.visit === "number" && visits.has(line.visit)) {
        // It set something that the book does not tell. From here on both have it
        visits.set(line.visit, { ...its.told?.(line.visit) });
      }
    }
  }

  for (const kind of Object.keys(later)) if (!met.has(kind)) wrong.push(`${kind} is to come later, and the book does not ask it`);
  for (const [kind, many] of Object.entries(least)) if (!Number.isSafeInteger(many) || many < 1) wrong.push(`${kind}: at least ${many} answers is no whole number from 1 on`);
  else if ((right[kind] ?? 0) < many) wrong.push(`${kind}: ${right[kind] ?? 0} answers were right, and there are to be ${many}`);
  for (const kind of Object.keys(right)) if (!(kind in least)) wrong.push(`${kind}: nobody says how many answers there are to be`);
  for (const one of open) wrong.push(`line ${one.line}, ${one.at}: this was to differ, and does not so (${one.reason})`);
  return { right, wrong };
}
