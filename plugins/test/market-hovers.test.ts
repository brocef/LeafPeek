// The Market Analyzer on hovers and on the item under the mouse answers what the version in Rust does: what the book `market-visits-now` asks of it, and questions by chance. Single rules are in market-hovers-rules.test.ts.
import { expect, test } from "vitest";
import { type Answers, played, visitsNow, written } from "./market-book.js";
import { ANSWERS, hoversRun, underRun } from "./market-hovers-asked.js";

const RUNS = { hovers: hoversRun, under: underRun };
const ALL: Answers = { runs: RUNS, functions: ANSWERS };

/** How many answers the book has for step 4b. */
const BY_THE_BOOK = {
  "hovers: look over": 2261, "hovers: forget hovers": 388, "under: see under": 670, "under: follow under": 662, "under: miss": 876, "under: forget under": 263, "under: see box": 32, "under: speaks against": 30,
  "under: pause": 26, stats_text: 4, not_read: 18, every_code: 11, unread_box: 15, name_covered: 8,
};

test("the book: 154 runs of hovers over a shop's list, 110 of the item under the mouse, and five functions", () => {
  const book = visitsNow(), functions = Object.fromEntries(Object.entries(ANSWERS).filter(([name]) => name in BY_THE_BOOK)), answers: Answers = { runs: RUNS, functions };
  const mine = new Set([...Object.keys(RUNS), ...Object.keys(functions)]), kinds = new Set(book.lines.map(({ line }) => line.of ?? line.function).filter((kind) => kind !== undefined).map(String));
  const elsewhere = Object.fromEntries([...kinds].filter((kind) => !mine.has(kind)).map((kind) => [kind, "market-listed.test.ts plays it, or names the step in which it comes"]));
  expect(played(book, { answers, least: BY_THE_BOOK, later: elsewhere })).toEqual({ right: BY_THE_BOOK, wrong: [] });
  expect(Object.keys(RUNS).map((of) => book.lines.filter(({ line }) => line.of === of).length)).toEqual([154, 110]);
}, 60_000);

const QUESTIONS = process.env.LEAFPEEK_MARKET_QUESTIONS;

test.skipIf(QUESTIONS === undefined)("10,000 questions by chance, which `cargo dev market-questions hovers <seed> 10000 <file>` writes: left out without LEAFPEEK_MARKET_QUESTIONS=<file>", () => {
  const steps = {
    "hovers: look over": 2500, "hovers: forget hovers": 20, "hovers: ask hovers": 200, "under: see under": 500, "under: miss": 200, "under: follow under": 200, "under: speaks against": 120, "under: see box": 120,
    "under: ask under": 120, "under: pause": 20, "under: forget under": 10,
  };
  const least = { ...steps, ...Object.fromEntries(Object.keys(ANSWERS).map((name) => [name, 200])) };
  const { right, wrong } = played(written("market-questions", QUESTIONS!), { answers: ALL, least });
  console.log(JSON.stringify(right));
  expect(wrong.slice(0, 5)).toEqual([]);
  expect(Object.values(right).reduce((sum, many) => sum + many, 0)).toBeGreaterThanOrEqual(10_000);
}, 120_000);
