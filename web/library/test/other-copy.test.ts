// What a player reads when a file that LeafPeek keeps cannot be read and the browser's other copy of everything may help: what is lost, how old the other copy is, and what each button does.
import { describe, expect, it } from "vitest";
import { otherCopyWords } from "../src/read/other-copy.js";

const DATABASE = "plugin-data/market_analyzer/scans.sqlite3", CORE = "settings/core.yaml", HOUR = 3_600_000;
const NEWEST = Date.UTC(2026, 11, 31, 16, 20), THEN = NEWEST - 2 * HOUR - 15 * 60_000;
const TRY_AGAIN = "LeafPeek looks at both copies once more. Nothing is lost by it.";
const USE_OLDER = "Everything is as it was then: settings, records, and which plugins you had loaded and turned on. What is newer is lost, and what you have deleted since then is back.";
const GO_ON = "What was in the files that cannot be read is lost for good, since the older copy is overwritten too. Everything else stays as it is in the newest one.";
const older = (change: { savedAt?: number; newest?: number; has?: string[] } = {}) => ({ savedAt: THEN, newest: NEWEST, has: [DATABASE], ...change });
/** The text on the other copy, of a file that it has. */
const about = (change: Parameters<typeof older>[0], zone = "UTC") => otherCopyWords({ lost: [DATABASE], other: older(change) }, zone)!.about[1];

describe("the texts", () => {
  it("of an older whole copy", () => {
    expect(otherCopyWords({ lost: [DATABASE], other: older() }, "UTC")).toEqual({
      about: ["It holds the Market Analyzer's records.",
        "There is an older copy, and LeafPeek can read every file in it. It is from 2026-12-31 14:05, 2 hours older than the newest one (2026-12-31 16:20).", "Nothing changes until you choose."],
      tryAgain: TRY_AGAIN, useOlder: USE_OLDER, goOn: GO_ON,
    });
  });

  it("of one that has only some of the lost files", () => {
    const words = otherCopyWords({ lost: [DATABASE, CORE], other: older({ has: [CORE] }) }, "UTC")!;
    expect(words.about[0]).toBe("They hold the Market Analyzer's records and LeafPeek's settings.");
    expect(words.about[1]).toMatch(/\(2026-12-31 16:20\)\. It has only 1 of these 2 files\. Not in it: plugin-data\/market_analyzer\/scans\.sqlite3\.$/);
    expect(words.useOlder).toBe(`${USE_OLDER} The files that it does not have stay lost.`);
    expect([words.tryAgain, words.goOn]).toEqual([TRY_AGAIN, GO_ON]);
    const lost = Array.from({ length: 1200 }, (_, n) => `settings/${n}.yaml`);
    expect(otherCopyWords({ lost, other: older({ has: lost.slice(0, 1100) }) }, "UTC")!.about[1]).toMatch(
      /It has only 1,100 of these 1,200 files\. Not in it: settings\/1100\.yaml, settings\/1101\.yaml, settings\/1102\.yaml, settings\/1103\.yaml, settings\/1104\.yaml and 95 more\.$/);
  });

  it("of a second copy that did not open", () => {
    expect(otherCopyWords({ lost: [DATABASE], other: "did not open" })).toEqual({
      about: ["It holds the Market Analyzer's records.", "LeafPeek may have a second copy here, but could not look into it now. What cannot be read may still be whole there.", "Nothing changes until you choose."],
      tryAgain: TRY_AGAIN, useOlder: null,
      goOn: "What was in the files that cannot be read is lost for good, also if it is whole in the second copy. Everything else stays as it is.",
    });
  });

  it.each([["null", null], ["an absent field, as from a reader of before", undefined], ["a word of a later reader", "something new"], ["times that are none", { savedAt: undefined, newest: NaN, has: [DATABASE] }],
    ["no time of the newest", { savedAt: THEN, has: [DATABASE] }], ["none of the lost files", older({ has: [] })], ["files that are no list", { savedAt: THEN, newest: NEWEST }]])("are none for %s", (_, other) => {
    expect(otherCopyWords({ lost: [DATABASE], other: other as null })).toBeNull();
  });
});

describe("what was lost", () => {
  it.each([
    [[CORE], "It holds LeafPeek's settings."], [["settings/loaded.json"], "It holds LeafPeek's settings."], [["settings/plugins/progression_tracker.yaml"], "It holds the Progression Tracker's settings."],
    [["settings/plugins/market_analyzer.broken-20261231.yaml"], "It holds the Market Analyzer's settings."], [["plugin-data/progression_tracker/sessions.jsonl"], "It holds the Progression Tracker's records."],
    [["items/a.png"], "It holds pictures of items."], [["items/seen.json"], "It holds pictures of items."], [["what.json"], "It holds something else of LeafPeek's."],
    [["loaded/kill_counter/data/a", "loaded/kill_counter/plugin.js"], 'They hold something of the plugin "kill_counter".'],
    [[DATABASE, `${DATABASE}-journal`, CORE, "settings/plugins/market_analyzer.yaml"], "They hold the Market Analyzer's records, LeafPeek's settings and the Market Analyzer's settings."],
    [["a", "items/a.png", CORE, DATABASE, "loaded/a/x", "loaded/b/x", "loaded/c/x"], 'They hold something else of LeafPeek\'s, pictures of items, LeafPeek\'s settings, the Market Analyzer\'s records, something of the plugin "a" and 2 more.'],
  ])("%j: %s", (lost, words) => {
    expect(otherCopyWords({ lost, other: "did not open" })!.about[0]).toBe(words);
  });
});

describe("how old the older copy is", () => {
  it.each([[59_999, "less than a minute"], [60_000, "1 minute"], [119_999, "1 minute"], [59 * 60_000, "59 minutes"], [HOUR, "1 hour"], [24 * HOUR - 1, "23 hours"], [24 * HOUR, "1 day"], [1200 * 24 * HOUR, "1,200 days"]])(
    "%i milliseconds: %s", (age, words) => {
      expect(about({ savedAt: NEWEST - age })).toContain(`, ${words} older than the newest one (2026-12-31 16:20).`);
    });

  it.each([["later", Date.UTC(2027, 0, 3, 14, 5), "2027-01-03 14:05"], ["the same", NEWEST, "2026-12-31 16:20"]])("is not known when its time is %s: the clock was changed", (_, savedAt, time) => {
    expect(about({ savedAt })).toBe(`There is an older copy, and LeafPeek can read every file in it. It says ${time}, and the newest one 2026-12-31 16:20. The computer's clock may have been changed, so its age is not known.`);
  });

  it("is told in the time zone that is given", () => {
    expect(about({}, "Asia/Tokyo")).toContain("It is from 2026-12-31 23:05, 2 hours older than the newest one (2027-01-01 01:20).");
  });
});
