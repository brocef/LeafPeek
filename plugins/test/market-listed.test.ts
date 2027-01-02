// The Market Analyzer on a shop's list answers what the version in Rust does: what the book `market-visits-now` asks of it, and questions by chance. Single rules are in market-listed-rules.test.ts.
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { Listed } from "../market_analyzer/stocking.js";
import { type Answers, type Book, type Fields, type Playing, lineFrom, played, visitsNow } from "./market-book.js";
import { answers, pictureFrom, toldList } from "./market-listed-asked.js";
import { LEAFPEEK } from "./market-leafpeek.js";

interface Take { rows: Parameters<typeof pictureFrom>[0]; page: readonly [boolean, boolean, number] | null; stocking: boolean }

/** A run `listed`: the list of the own shop, which the book tells of as visit 0. */
function listed(): Playing {
  const list = new Listed();
  return {
    step(line: Fields) {
      if (line.do === "take") {
        const { rows, page, stocking } = line as unknown as Take;
        list.take(pictureFrom(rows), page && { first: page[0], last: page[1], position: page[2] }, stocking);
      } else if (line.do === "forget") list.forget();
      else throw new Error(`a list has no step ${String(line.do)}`);
      return {};
    },
    told: (visit) => visit === 0 ? { ...toldList(list) } : undefined,
  };
}

const ANSWERS = answers(LEAFPEEK.items);
const ALL: Answers = { runs: { listed }, functions: ANSWERS };

/** How many answers the book has for step 3. */
const BY_THE_BOOK = { "listed: take": 987, change: 7, confirmed: 6, news: 76, rows_moved_up: 77, sold_between: 33, most_sold: 21, pair: 21, dates: 154, pieces_sold: 517 };

/** What else the book asks, each with the step of the plan in which it comes. */
const LATER: Record<string, string> = {
  ...Object.fromEntries(["checks", "same_page", "moves", "taken_over", "ways", "origins", "changed", "full", "named", "short", "group_of", "average", "misfit", "needing_a_hover"].map((kind) => [kind, "4a"])),
  ...Object.fromEntries(["hovers", "under", "stats_text", "not_read", "every_code", "unread_box", "name_covered"].map((kind) => [kind, "4b"])),
  ...Object.fromEntries(["visits", "compare"].map((kind) => [kind, "5"])),
  ...Object.fromEntries(["deal_colours", "widths"].map((kind) => [kind, "10a"])),
};

/** What `cargo dev market-questions` wrote, in the form of the book. */
const written = (name: string, file: URL | string): Book =>
  ({ name, lines: readFileSync(file, "utf8").trimEnd().split("\n").map((text, at) => ({ number: at + 1, line: lineFrom(text) })).filter(({ line }) => !("book" in line)) });

const sum = (counts: Record<string, number>): number => Object.values(counts).reduce((all, some) => all + some, 0);

test("the book: 32 runs of the own shop's list, and nine functions", () => {
  const book = visitsNow(), functions = Object.fromEntries(Object.entries(ANSWERS).filter(([name]) => name in BY_THE_BOOK));
  expect(played(book, { answers: { runs: { listed }, functions }, least: BY_THE_BOOK, later: LATER })).toEqual({ right: BY_THE_BOOK, wrong: [] });
  expect(book.lines.filter(({ line }) => line.of === "listed")).toHaveLength(32);
}, 60_000);

/**
 * Each is the shortest question by chance that noticed a fault which was planted in the plugin and which the book did not notice, with the answer of the version in Rust. A new one: write the question into the file without an
 * answer, and give the whole file to `cargo dev market-questions --answer`.
 */
test("questions that notice what the book does not", () => {
  const least = {
    "listed: take": 60, change: 1, confirmed: 2, counted: 3, counts: 9, dates: 4, divided: 2, fields: 2, limits: 8, look: 12, looked_at: 6, most_sold: 16, names: 6, pair: 3, pieces_sold: 5, row: 5, same_shop: 3, shops: 3, shows: 1,
    sold_between: 3, spot_price: 5, texts: 3, two_rows: 5, unread_place: 1, waiting: 11, worlds: 5,
  };
  expect(played(written("market-listed-cases", new URL("market-listed-cases.jsonl", import.meta.url)), { answers: ALL, least })).toEqual({ right: least, wrong: [] });
  expect(Object.keys(ANSWERS).filter((name) => !(name in BY_THE_BOOK) && !(name in least))).toEqual([]);
});

const QUESTIONS = process.env.LEAFPEEK_MARKET_QUESTIONS;

test.skipIf(QUESTIONS === undefined)("10,000 questions by chance, which `cargo dev market-questions listed <seed> 10000 <file>` writes: left out without LEAFPEEK_MARKET_QUESTIONS=<file>", () => {
  const least = { ...Object.fromEntries(Object.keys(ANSWERS).map((name) => [name, 80])), "listed: take": 5000, "listed: forget": 1 };
  const { right, wrong } = played(written("market-questions", QUESTIONS!), { answers: ALL, least });
  console.log(JSON.stringify(right));
  expect(wrong.slice(0, 5)).toEqual([]);
  expect((right["listed: take"] ?? 0) + (right["listed: forget"] ?? 0)).toBeGreaterThanOrEqual(6000);
  expect(sum(right)).toBeGreaterThanOrEqual(10_000);
}, 120_000);
