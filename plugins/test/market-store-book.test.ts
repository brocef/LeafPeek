// The Market Analyzer's store answers what the version in Rust does: what the book `market-store` asks of it. What the book does not ask, and every rule that differs on purpose, is in market-reading.test.ts.
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { makeTables } from "../market_analyzer/store/tables.js";
import { type Wanted, played, storeNow } from "./market-book.js";
import { opened } from "./market-database.js";
import { ASKED, storeRun } from "./market-store-asked.js";

const WANTED = JSON.parse(readFileSync(new URL("market-otherwise.json", import.meta.url), "utf8")) as Wanted[];

/** How many answers of each kind the book has, and how many of them are to be others here (market-otherwise.json says why). */
const ALL = { worlds_of: 471, counts: 250, previous: 216, newest_world: 201, earlier: 109, _had: 18, checked_listings: 51, listings: 14, identity: 9, items: 3, listing_count: 1, last_seen: 1 };
const DIFFER = { previous: [6454, 6716, 11789, 11791, 11917, 12003, 12028, 12037], counts: [11875], earlier: [12040] };
/** What another step of the plan answers. Most runs ask something of each. */
const LATER = {
  ...Object.fromEntries(["sold", "sales"].map((kind) => [kind, "6b"])),
  ...Object.fromEntries(["own_last", "values", "checked", "low", "item"].map((kind) => [kind, "7"])),
  ...Object.fromEntries(["new", "parts", "card", "search", "everything", "choose", "items_page", "newest_page", "unfold", "set_to"].map((kind) => [`page: ${kind}`, "9"])),
};

test("the book: what its 113 runs ask of the store", async () => {
  const { db } = await opened({ room: 200_000_000 }), book = storeNow();
  makeTables(db);
  let came = 0;
  const functions = Object.fromEntries(book.lines.flatMap(({ line }) => (typeof line.function === "string" ? [[line.function, "7"]] : [])));
  const { right, wrong } = played(book, { answers: { runs: { store: (head) => storeRun(db, head, () => { came += 1; }) } }, least: ALL, later: { ...LATER, ...functions, opening: "8" }, wanted: WANTED });
  await db.close();
  expect({ right, wrong }).toEqual({ right: ALL, wrong: [] });
  expect(Object.keys(LATER).filter((kind) => kind in ASKED)).toEqual([]);
  for (const [kind, lines] of Object.entries(DIFFER)) expect([...new Set(WANTED.map(({ line }) => line))].filter((line) => book.lines[line - 2]!.line.ask === kind)).toEqual(lines);
  expect([book.lines.filter(({ line }) => line.run !== undefined).length, came]).toEqual([113, 526]);
}, 120_000);
