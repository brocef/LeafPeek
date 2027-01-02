// The Market Analyzer on visits, and on looks at shops without a name, answers what the version in Rust does: what the book `market-visits-now` asks of it, and questions by chance. Single rules are in
// market-visits-rules.test.ts.
import { expect, test } from "vitest";
import { type Answers, played, visitsNow, written } from "./market-book.js";
import { ANSWERS, looksRun, ofOneProgram, visitsRun } from "./market-visits-asked.js";

const ALL: Answers = { runs: { visits: visitsRun, looks: looksRun }, functions: ANSWERS };

/** How many answers the book has for step 5, but for three runs of two LeafPeeks on one database. */
const BY_THE_BOOK = {
  "visits: see": 7787, "visits: look": 6630, "visits: follow": 13_122, "visits: add": 281, "visits: told": 249, "visits: seen_then": 63, "visits: still": 9, "visits: place": 9, "visits: told_late": 9, "visits: tried": 4,
  compare: 34,
};

test("the book: 295 runs of visits, and one function", () => {
  const { book, shut, first, without } = ofOneProgram(visitsNow());
  const kinds = new Set(book.lines.map(({ line }) => line.of ?? line.function).filter((kind) => kind !== undefined).map(String));
  const elsewhere = Object.fromEntries([...kinds].filter((kind) => kind !== "visits" && kind !== "compare").map((kind) => [kind, "another test plays it, or market-listed.test.ts names the step in which it comes"]));
  expect(played(book, { answers: { runs: { visits: visitsRun }, functions: { compare: ANSWERS.compare! } }, least: BY_THE_BOOK, later: elsewhere })).toEqual({ right: BY_THE_BOOK, wrong: [] });
  expect(book.lines.filter(({ line }) => line.of === "visits")).toHaveLength(295);
  // What was taken out of the book, and no more: see `ofOneProgram`. The three runs are among the kept questions below, as one LeafPeek alone saw them
  expect([shut, first, without.length]).toEqual([1133, 662, 3]);
}, 120_000);

/**
 * First the three runs of the book in which another LeafPeek saw something sold, without that step. Then the shortest questions that noticed a fault which was planted in the plugin and which the book did not notice: most by
 * chance, some by hand. All have the answers of the version in Rust. For a new one see market-checks.test.ts.
 */
test("questions that notice what the book does not", () => {
  const least = {
    "visits: see": 388, "visits: follow": 282, "visits: look": 185, "visits: sold since": 12, "visits: told": 4, "visits: told_late": 7, "visits: place": 2, "visits: still": 3, "looks: see": 79, "looks: stored": 6, "visits: set": 3, "visits: earlier": 2, compare: 4,
    own: 1, stock_of: 1,
  };
  const { book, without } = ofOneProgram(written("market-visits-cases", new URL("market-visits-cases.jsonl.gz", import.meta.url)));
  expect(played(book, { answers: ALL, least })).toEqual({ right: least, wrong: [] });
  expect(without).toEqual([]);
  expect(Object.keys(ANSWERS).filter((name) => !(name in BY_THE_BOOK) && !(name in least))).toEqual([]);
}, 60_000);

const QUESTIONS = process.env.LEAFPEEK_MARKET_QUESTIONS;

test.skipIf(QUESTIONS === undefined)("10,000 questions by chance, which `cargo dev market-questions visits <seed> 10000 <file>` writes: left out without LEAFPEEK_MARKET_QUESTIONS=<file>", () => {
  // Far below what the seeds gave at the least: it holds that each was asked, whatever the seed
  const steps = { "visits: see": 1500, "visits: look": 1000, "visits: follow": 500, "visits: add": 40, "visits: told": 20, "visits: still": 20, "visits: place": 15, "visits: told_late": 5, "visits: sold since": 30, "looks: see": 1000, "looks: stored": 5, "looks: end": 2 };
  const least = { ...steps, compare: 1500, own: 250, stock_of: 250 };
  const { right, wrong } = played(ofOneProgram(written("market-questions", QUESTIONS!)).book, { answers: ALL, least });
  console.log(JSON.stringify(right));
  expect(wrong.slice(0, 5)).toEqual([]);
  expect(Object.values(right).reduce((sum, many) => sum + many, 0)).toBeGreaterThanOrEqual(10_000);
}, 300_000);
