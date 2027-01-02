// The Market Analyzer writes the same rows as the version in Rust, when both see the same pictures: all tables are compared after each, in the order of their rows. Single rules, refusals and ends are in market-store.test.ts and
// market-store-ends.test.ts.
import { expect, test } from "vitest";
import { makeTables } from "../market_analyzer/store/tables.js";
import { played, written } from "./market-book.js";
import { opened } from "./market-database.js";
import { inTheirForm, writtenRun } from "./market-written-asked.js";

const { db } = await opened();
makeTables(db);
let parted = 0;
const ANSWERS = { runs: { written: () => writtenRun(db, () => { parted += 1; }) } };

/** The shortest questions by chance that noticed a fault which was planted in the plugin and which the tests by hand did not notice, and some by hand. All have the answers of the version in Rust. For a new one see market-checks.test.ts. */
test("questions that notice what the tests by hand do not", () => {
  const least = { "written: see": 293, "written: look": 119, "written: follow": 61, "written: begin": 15, "written: still": 15, "written: place": 10, "written: add": 8 };
  expect(played(inTheirForm(written("market-written-cases", new URL("market-written-cases.jsonl.gz", import.meta.url))), { answers: ANSWERS, least })).toEqual({ right: least, wrong: [] });
  expect(parted).toBe(0);
}, 60_000);

const QUESTIONS = process.env.LEAFPEEK_MARKET_QUESTIONS;

test.skipIf(QUESTIONS === undefined)("10,000 steps by chance, which `cargo dev market-questions written <seed> 10000 <file>` writes: left out without LEAFPEEK_MARKET_QUESTIONS=<file>", () => {
  // Far below what the seeds gave at the least: it holds that each was asked, whatever the seed
  const least = { "written: begin": 60, "written: see": 3000, "written: look": 1500, "written: follow": 700, "written: add": 60, "written: still": 40, "written: place": 30 };
  const { right, wrong } = played(inTheirForm(written("market-questions", QUESTIONS!)), { answers: ANSWERS, least });
  console.log(JSON.stringify(right));
  expect(wrong.slice(0, 5)).toEqual([]);
  expect(parted).toBeLessThanOrEqual(3); // the difference on purpose: `writtenRun`. One run in 100,000 steps had it
  expect(Object.values(right).reduce((sum, many) => sum + many, 0)).toBeGreaterThanOrEqual(10_000);
}, 300_000);
