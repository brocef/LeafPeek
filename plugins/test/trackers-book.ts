// The Progression Tracker's answer book (rust/books/tracker-played.jsonl.gz) as the kit's function for books takes it.
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { changed } from "../../web/plugin-kit/src/book.js";

/** What the times of the book's longer evenings have too much, which count from 1970. They then begin at 1000 seconds: with fewer than 10 the first save would come later than in the book, since the Tracker takes 0 for the last one. */
const TOO_MUCH = 1_797_999_000;
const TIMES = ["time", "picture_time", "new_picture_time", "read_at"];

const isFields = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null && !Array.isArray(value);

/**
 * The message with its times as LeafPeek has them, on a clock that begins near 0. The kit refuses a time since 1970 where one of LeafPeek's own clock belongs, and the evenings in the book have such. Taking away the same whole
 * number from all of them leaves every length of time as it is, to the last bit. Nothing that the Tracker answers holds a time.
 */
function onLeafPeeksClock(given: unknown): unknown {
  if (Array.isArray(given)) return given.map(onLeafPeeksClock);
  if (!isFields(given)) return given;
  return Object.fromEntries(Object.entries(given).map(([name, value]) => {
    const time = TIMES.includes(name) ? numberOf(value) : undefined;
    return [name, time !== undefined && time >= TOO_MUCH ? time - TOO_MUCH : onLeafPeeksClock(value)];
  }));
}

/** A number, also one that stands by its bits. */
function numberOf(value: unknown): number | undefined {
  if (typeof value === "number") return value;
  return isFields(value) && typeof value.f64 === "string" ? Buffer.from(value.f64, "hex").readDoubleBE() : undefined;
}

/** The message with the setting of today by which all time counts. The book is of version 0.3, which took a player to be away after two minutes without a sign, and had two settings for that. But for it, all is answered as it was. */
function withoutPauses(given: unknown): unknown {
  return isFields(given) && isFields(given.settings) ? { ...given, settings: { only_while_fighting: false } } : given;
}

export interface Line {
  run: string;
  given: unknown;
  answer: unknown;
  [more: string]: unknown;
}

/** The lines after the first, which has the numbers of runs and messages. `packed`: a whole book, as it lies in the folder. */
export function linesOf(packed: Uint8Array): { head: Record<string, unknown>; lines: Line[] } {
  const [head = "", ...lines] = gunzipSync(packed).toString("utf8").split("\n").filter((line) => line !== "");
  return { head: JSON.parse(head), lines: lines.map((line) => { const one = JSON.parse(line) as Line; return { ...one, given: withoutPauses(onLeafPeeksClock(one.given)) }; }) };
}

/** The lines of one run, each with its whole answer and not only with what has changed since the one before. So a test can put another answer in the place of one, and the lines after it stay as they are. */
export function wholeRun(run: string, lines: readonly Line[] = BOOK.lines): Line[] {
  let before: unknown = null;
  return lines.filter((line) => line.run === run).map((line) => {
    const isChecksum = isFields(line.answer) && "sha256" in line.answer;
    return line.answer === null || isChecksum ? line : { ...line, answer: before = changed(before, line.answer) };
  });
}

/** A book of these lines, with the numbers that its first line has to have. */
export const bookOf = (lines: readonly Line[]): string =>
  [{ format: 1, runs: new Set(lines.map(({ run }) => run)).size, messages: lines.length }, ...lines].map((line) => JSON.stringify(line)).join("\n");

export const BOOK = linesOf(readFileSync(new URL("../../rust/books/tracker-played.jsonl.gz", import.meta.url)));

/**
 * The runs of the book in which the player was taken to be away, or a line in the log told of a long silence. So their answers are not in the book, but in one of their own: what the plugin answered without its own pause just before that rule went
 * (2 January 2027), to the same messages. Never change a line of it either.
 */
export const NOT_AWAY = linesOf(readFileSync(new URL("./tracker-not-away.jsonl.gz", import.meta.url)));
