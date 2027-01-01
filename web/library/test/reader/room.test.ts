// @vitest-environment node
// Who may use how much of the room in a player's browser (src/reader/room.ts): tests/room.json, which LeafPeek's program is held to as well (rust/host/tests/room.rs), and what a save does when several things grow at once.
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { ALL, FROM_FILES, isKept, ownOf, plan, rowOf, ROWS } from "../../src/reader/room.js";

interface Case {
  what: string;
  files: Record<string, [count: number, size: number]>;
  held?: Record<string, number | null>;
  /** `saved`: what the save does with it, where that differs from what the program says of the write. */
  writes: [path: string, size: number, fits: boolean, saved?: boolean][];
}
const cases = JSON.parse(readFileSync(new URL("../../../../tests/room.json", import.meta.url), "utf8")) as { rows: typeof ROWS; all_from_files: typeof FROM_FILES; all: typeof ALL; belongs: [string, string | null][]; folders: Case[] };
const folder = (files: Case["files"]) => new Map(Object.entries(files).flatMap(([path, [count, size]]) => Array.from({ length: count }, (_, number): [string, number] => [path.replace("#", String(number)), size])));

describe("the table of both languages", () => {
  it("has these numbers", () => expect([ROWS, FROM_FILES, ALL]).toEqual([cases.rows, cases.all_from_files, cases.all]));
  it.each(cases.belongs)("%s: %s", (path, row) => expect(isKept(path) ? rowOf(path) : null).toBe(row));
  it.each(cases.folders)("$what", ({ files, held = {}, writes }) => {
    const now = new Map([...folder(files)].filter(([path]) => isKept(path))), kept = new Map(now);
    for (const [path, size] of Object.entries(held)) size === null ? kept.delete(path) : kept.set(path, size);
    for (const [path, size, fits, saved = fits] of writes) {
      const does = plan(new Map([...now, [path, size]]), kept);
      expect([path, size, !does.full && !does.held.has(path)]).toEqual([path, size, saved]);
      // What is held back stays in the list, with the size that is kept of it
      for (const [one, had] of does.held) expect([one, had, does.files.get(one) ?? null]).toEqual([one, kept.get(one) ?? null, kept.get(one) ?? null]);
    }
  });
});

const sizes = (files: Record<string, number>) => new Map(Object.entries(files));
const MB = 1_000_000, DB = "plugin-data/market_analyzer/scans.sqlite3", SESSION = "plugin-data/progression_tracker/current.json";
const what = (now: Record<string, number>, kept: Record<string, number>) => {
  const { full, files, heldBack } = plan(sizes(now), sizes(kept));
  return { full, files: Object.fromEntries(files), heldBack };
};

describe("when several things grow at once", () => {
  it("the small files come first, then the records, and what is from files last", () => {
    const one = "loaded/one/data/a", kept = { [DB]: 178 * MB, [SESSION]: 100, [one]: 10 };
    // All fit
    expect(what({ [DB]: 179 * MB, [SESSION]: 200, [one]: 20 }, kept)).toEqual({ full: false, files: { [DB]: 179 * MB, [SESSION]: 200, [one]: 20 }, heldBack: [] });
    // The records take the room that the plugin from a file would have had
    expect(what({ [DB]: 180 * MB - 300, [SESSION]: 200, [one]: MB }, kept)).toEqual({ full: false, files: { [DB]: 180 * MB - 300, [SESSION]: 200, [one]: 10 }, heldBack: [{ what: "from files", plugin: "one" }] });
    // And where the records do not fit, the smaller one behind them still does
    expect(what({ [DB]: 190 * MB, [SESSION]: 200, [one]: MB }, kept)).toEqual({ full: false, files: { [DB]: 178 * MB, [SESSION]: 200, [one]: MB }, heldBack: [{ what: "databases", plugin: "market_analyzer" }] });
  });

  it("only small files can fill all, and then nothing is saved", () => {
    const many = Object.fromEntries(Array.from({ length: 2201 }, (_, n) => [`settings/${n}`, 1]));
    expect(plan(sizes(many), new Map()).full).toBe(true);
    delete many["settings/0"];
    expect(plan(sizes(many), new Map()).full).toBe(false);
    // Whoever only takes something away is never stopped, also above all limits
    expect(what({ a: 100 }, { a: 100, b: 230 * MB })).toEqual({ full: false, files: { a: 100 }, heldBack: [] });
    expect(what({ [DB]: 230 * MB, a: 100 }, { [DB]: 231 * MB, a: 100 }).heldBack).toEqual([]);
  });
});

describe("what belongs together is of one moment", () => {
  it("a session that ends: its line is in the list and its own file gone, also when the full list got a number with it, and however full the records", () => {
    const LIST = "plugin-data/progression_tracker/sessions.jsonl", FULL = "plugin-data/progression_tracker/sessions-1.jsonl";
    expect(what({ [DB]: 185 * MB + 4096, [FULL]: 999_900, [LIST]: 400 }, { [DB]: 185 * MB, [LIST]: 999_900, [SESSION]: 400 })).toEqual({ full: false, files: { [DB]: 185 * MB, [FULL]: 999_900, [LIST]: 400 }, heldBack: [{ what: "databases", plugin: "market_analyzer" }] });
  });

  it("a database and the files that SQLite lays beside it, while the plugin's small files go on", () => {
    const journal = `${DB}-journal`, notes = "plugin-data/market_analyzer/notes.json";
    const { files, held, heldBack } = plan(sizes({ [DB]: 199 * MB + 4096, [journal]: 512, [notes]: 20 }), sizes({ [DB]: 199 * MB, [notes]: 10 }));
    expect([Object.fromEntries(files), [...held], heldBack]).toEqual([{ [DB]: 199 * MB, [notes]: 20 }, [[DB, 199 * MB], [journal, null]], [{ what: "databases", plugin: "market_analyzer" }]]);
    // A journal that is gone in memory stays beside the database that it belongs to
    expect(what({ [DB]: 199 * MB }, { [DB]: 198 * MB, [journal]: 512 }).files).toEqual({ [DB]: 198 * MB, [journal]: 512 });
  });

  it("a damaged database that was put aside is not given up for the new one", () => {
    const aside = "plugin-data/market_analyzer/scans-damaged.sqlite3";
    // With both the store grows: then the damaged one stays under its old name
    expect(what({ [aside]: 199 * MB, [DB]: 90_000 }, { [DB]: 199 * MB })).toMatchObject({ files: { [DB]: 199 * MB }, heldBack: [{ what: "databases", plugin: "market_analyzer" }] });
    expect(what({ [aside]: 100 * MB, [DB]: 90_000 }, { [DB]: 100 * MB })).toMatchObject({ files: { [aside]: 100 * MB, [DB]: 90_000 }, heldBack: [] });
  });

  it("all that a plugin from a file has, and nothing of another one", () => {
    const kept = { "loaded/one/data/a": 100, "loaded/one/data/b": 100, "loaded/two/data/a": 5 };
    const found = what({ "loaded/one/data/a": 60 * MB, "loaded/one/data/c": 1, "loaded/two/data/a": 9 }, kept);
    expect(found).toEqual({ full: false, files: { "loaded/one/data/a": 100, "loaded/one/data/b": 100, "loaded/two/data/a": 9 }, heldBack: [{ what: "from files", plugin: "one" }] });
  });

  it("the list of the items' pictures, which would else name one that is not there", () => {
    const pictures = Object.fromEntries(Array.from({ length: 1999 }, (_, n) => [`items/${n}.png`, 900])), seen = "items/seen.json";
    const { files, held, heldBack } = plan(sizes({ ...pictures, "items/new.png": 900, [seen]: 5100 }), sizes({ ...pictures, [seen]: 5000 }));
    expect([files.get(seen), files.has("items/new.png"), [...held.keys()], heldBack]).toEqual([5000, false, ["items/new.png", seen], [{ what: "pictures", plugin: null }]]);
    expect(what({ ...pictures, [seen]: 5100 }, { ...pictures, [seen]: 5000 })).toMatchObject({ files: { [seen]: 5100 }, heldBack: [] });
  });

  it("ten plugins from files with 200 files each: 200 of them are kept, and all of LeafPeek's own", () => {
    const theirs = Object.fromEntries(Array.from({ length: 2000 }, (_, n) => [`loaded/p${Math.floor(n / 200)}/data/${n}`, 1]));
    const { full, files, heldBack } = plan(sizes({ ...theirs, [SESSION]: 9, [DB]: 100 }), new Map());
    expect([full, files.size, files.get(SESSION), files.get(DB), heldBack.length]).toEqual([false, 202, 9, 100, 9]);
  });
});
