// The Market Analyzer on checks of equipment and price groups answers what the version in Rust does: what the book `market-visits-now` asks of it, and questions by chance. Single rules are in market-checks-rules.test.ts.
import { expect, test } from "vitest";
import { type Answers, played, visitsNow, written } from "./market-book.js";
import { answers, checksRun } from "./market-checks-asked.js";
import { LEAFPEEK } from "./market-leafpeek.js";

const ANSWERS = answers(LEAFPEEK.equipment);
const ALL: Answers = { runs: { checks: checksRun }, functions: ANSWERS };

/** How many answers the book has for step 4a. Ten more steps, `earlier`, hand something in and answer nothing. */
const BY_THE_BOOK = {
  "checks: look": 223, "checks: follow": 128, "checks: add": 89, "checks: tried": 15, "checks: seen_then": 13, same_page: 163, moves: 72, changed: 7, ways: 3, origins: 13, taken_over: 195, misfit: 5,
  group_of: 11, average: 9, named: 9, short: 10, full: 30, needing_a_hover: 1,
};

test("the book: 70 runs of a visit's checks, and thirteen functions", () => {
  const book = visitsNow(), functions = Object.fromEntries(Object.entries(ANSWERS).filter(([name]) => name in BY_THE_BOOK));
  const mine = new Set(["checks", ...Object.keys(functions)]), kinds = new Set(book.lines.map(({ line }) => line.of ?? line.function).filter((kind) => kind !== undefined).map(String));
  const elsewhere = Object.fromEntries([...kinds].filter((kind) => !mine.has(kind)).map((kind) => [kind, "market-listed.test.ts plays it, or names the step in which it comes"]));
  expect(played(book, { answers: { runs: { checks: checksRun }, functions }, least: BY_THE_BOOK, later: elsewhere })).toEqual({ right: BY_THE_BOOK, wrong: [] });
  expect(book.lines.filter(({ line }) => line.of === "checks")).toHaveLength(70);
}, 60_000);

/**
 * Each is the shortest question that noticed a fault which was planted in the plugin and which the book did not notice, with the answer of the version in Rust: most by chance, some by hand. The file is packed, as the
 * answer books are. A new one: unpack it, write the question into it without an answer, and give the whole text to `cargo dev market-questions --answer`. Pack what that writes with `gzip -n`.
 */
test("questions that notice what the book does not", () => {
  const least = {
    "checks: add": 35, "checks: ask": 23, "checks: before": 12, "checks: earlier": 27, "checks: follow": 51, "checks: hold": 12, "checks: look": 276, "checks: next part": 25, "checks: opened": 1,
    "checks: part from": 8, "checks: seen_then": 17, "checks: together": 2, "checks: top now": 10, "checks: tried": 6, group_of: 2, groups: 6, moves: 2, origins: 5, piece: 3, taken_over: 6, two_checks: 13,
    two_visits: 11, variation: 1, ways: 2, moves_in_order: 1,
  };
  expect(played(written("market-checks-cases", new URL("market-checks-cases.jsonl.gz", import.meta.url)), { answers: ALL, least })).toEqual({ right: least, wrong: [] });
  expect(Object.keys(ANSWERS).filter((name) => !(name in BY_THE_BOOK) && !(name in least))).toEqual([]);
});

const QUESTIONS = process.env.LEAFPEEK_MARKET_QUESTIONS;

test.skipIf(QUESTIONS === undefined)("10,000 questions by chance, which `cargo dev market-questions checks <seed> 10000 <file>` writes: left out without LEAFPEEK_MARKET_QUESTIONS=<file>", () => {
  // Far below what thirty seeds gave at the least: it holds that each was asked, whatever the seed
  const steps = { look: 1000, follow: 1000, add: 300, seen_then: 300, ask: 200, earlier: 80, tried: 40, hold: 20, together: 20, "next part": 20, "part from": 15, "top now": 15, before: 15, "ask again": 5, opened: 4 };
  const least = { ...Object.fromEntries(Object.entries(steps).map(([name, many]) => [`checks: ${name}`, many])), ...Object.fromEntries(Object.keys(ANSWERS).map((name) => [name, 100])) };
  const { right, wrong } = played(written("market-questions", QUESTIONS!), { answers: ALL, least });
  console.log(JSON.stringify(right));
  expect(wrong.slice(0, 5)).toEqual([]);
  const all = Object.entries(right);
  expect(all.filter(([kind]) => kind.startsWith("checks: ")).reduce((sum, [, many]) => sum + many, 0)).toBeGreaterThanOrEqual(6000);
  expect(all.reduce((sum, [, many]) => sum + many, 0)).toBeGreaterThanOrEqual(10_000);
}, 120_000);
