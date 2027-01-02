// The Market Analyzer on a shop's list answers what the version in Rust does: what the book `market-visits` asks of it, and questions by chance. Single rules are in market-listed-rules.test.ts.
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { expect, test } from "vitest";
import { Listed } from "../market_analyzer/stocking.js";
import { type Json, answers, pictureFrom, toldList } from "./market-listed-asked.js";
import { LEAFPEEK } from "./market-leafpeek.js";

interface Run { run: string; of: string }
interface Asked { function: string; arguments: Json; answer: Json }
interface Take { do: "take"; rows: Parameters<typeof pictureFrom>[0]; page: readonly [boolean, boolean, number] | null; stocking: boolean }
type Step = (Take | { do: "forget" }) & { then: { visits: { 0: Record<string, Json> } } };
type Line = Run | Asked | Step;

const ANSWERS = answers(LEAFPEEK.items);

/** Whether both hold the same. What is missing is no null. */
function same(one: unknown, other: unknown): boolean {
  if (typeof one !== "object" || typeof other !== "object" || one === null || other === null) return one === other;
  const names = Object.keys(one);
  return Array.isArray(one) === Array.isArray(other) && names.length === Object.keys(other).length && names.every((name) => same((one as Record<string, unknown>)[name], (other as Record<string, unknown>)[name]));
}

/** What the book asks. The other functions are asked by the cases and by chance alone. */
const BY_THE_BOOK = ["change", "confirmed", "news", "rows_moved_up", "sold_between", "most_sold", "pair", "dates", "pieces_sold"];

interface Compared {
  /** How many answers of each kind were compared. */
  counts: Record<string, number>;
  runs: number;
  /** The first lines that differ, each with what was asked. Of a run only its first. */
  different: unknown[];
}

/** Plays what a book asks on a shop's list, and passes over all else in it. */
function compared(lines: readonly string[]): Compared {
  const found: Compared = { counts: {}, runs: 0, different: [] };
  let listed: Listed | null = null, before: Record<string, Json> = {};
  const count = (kind: string, number: number, asked: unknown, book: unknown, here: unknown): boolean => {
    found.counts[kind] = (found.counts[kind] ?? 0) + 1;
    const isSame = same(book, here);
    if (!isSame && found.different.length < 5) found.different.push({ line: number, kind, asked, book, here });
    return isSame;
  };
  for (const [at, text] of lines.entries()) {
    const line = JSON.parse(text) as Line, number = at + 1;
    if ("run" in line) {
      listed = line.of === "listed" ? new Listed() : null;
      found.runs += Number(listed !== null);
      before = {};
    } else if ("function" in line) {
      const answer = ANSWERS[line.function];
      if (answer) count(line.function, number, line.arguments, line.answer, answer(line.arguments));
    } else if (listed && "do" in line) {
      if (line.do === "take") listed.take(pictureFrom(line.rows), line.page && { first: line.page[0], last: line.page[1], position: line.page[2] }, line.stocking);
      else listed.forget();
      // The book names only what changed
      before = { ...before, ...line.then.visits[0] };
      if (!count(line.do, number, line, before, toldList(listed))) listed = null;
    }
  }
  return found;
}

test("the book: 32 runs of the own shop's list, and nine functions", () => {
  const lines = gunzipSync(readFileSync(new URL("../../rust/books/market-visits.jsonl.gz", import.meta.url))).toString("utf8").trimEnd().split("\n");
  const { counts, runs, different } = compared(lines);
  expect(different).toEqual([]);
  expect(runs).toBe(32);
  expect(counts).toEqual({ take: 987, change: 7, confirmed: 6, news: 76, rows_moved_up: 77, sold_between: 33, most_sold: 21, pair: 21, dates: 154, pieces_sold: 517 });
}, 60_000);

/**
 * Each is the shortest question by chance that noticed a fault which was planted in the plugin and which the book did not notice, with the answer of the version in Rust. A new one: write the question into the file without an
 * answer, and give the whole file to `cargo dev market-questions --answer`.
 */
test("questions that notice what the book does not", () => {
  const { counts, runs, different } = compared(readFileSync(new URL("market-listed-cases.jsonl", import.meta.url), "utf8").trimEnd().split("\n"));
  expect(different).toEqual([]);
  expect([runs, counts.take]).toEqual([19, 56]);
  expect(Object.keys(ANSWERS).filter((name) => !BY_THE_BOOK.includes(name) && !(name in counts))).toEqual([]);
  expect(Object.values(counts).reduce((all, some) => all + some, 0)).toBe(174);
});

const QUESTIONS = process.env.LEAFPEEK_MARKET_QUESTIONS;

test.skipIf(QUESTIONS === undefined)("10,000 questions by chance, which `cargo dev market-questions listed <seed> 10000 <file>` writes: left out without LEAFPEEK_MARKET_QUESTIONS=<file>", () => {
  const { counts, different } = compared(readFileSync(QUESTIONS!, "utf8").trimEnd().split("\n"));
  console.log(JSON.stringify(counts));
  expect(different).toEqual([]);
  expect(Object.keys(ANSWERS).filter((name) => (counts[name] ?? 0) < 80)).toEqual([]);
  expect((counts.take ?? 0) + (counts.forget ?? 0)).toBeGreaterThanOrEqual(6000);
  expect(Object.values(counts).reduce((all, some) => all + some, 0)).toBeGreaterThanOrEqual(10_000);
}, 120_000);
