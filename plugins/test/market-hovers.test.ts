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

/**
 * Each is the shortest question that noticed a fault which was planted in the plugin and which the book did not notice, with the answer of the version in Rust: most by chance, some by hand. The file is packed, as the
 * answer books are; market-checks.test.ts says how a question is added.
 */
test("questions that notice what the book does not", () => {
  const least = {
    "hovers: look over": 524, "hovers: forget hovers": 4, "hovers: ask hovers": 28, "under: see under": 87, "under: follow under": 24, "under: miss": 58, "under: forget under": 4, "under: see box": 23,
    "under: speaks against": 25, "under: pause": 9, "under: ask under": 33, agree: 4, codes: 4, every_code: 2, name_covered: 2, not_read: 4, numbers: 9, one_named: 7, stats_text: 2, two_sights: 3, unread_box: 1,
  };
  expect(played(written("market-hovers-cases", new URL("market-hovers-cases.jsonl.gz", import.meta.url)), { answers: ALL, least })).toEqual({ right: least, wrong: [] });
  expect(Object.keys(ANSWERS).filter((name) => !(name in least))).toEqual([]);
});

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
