// The words for what a plugin from a file asks for. The shared list of panels and events is that of LeafPeek's program, so a new one without words is found here.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { ALWAYS, allOf, compared, inWords, megabytes, refusal } from "../../src/pages/plugin-words.js";
import { REPOSITORY } from "../helpers.js";

const { panels, events, announced } = JSON.parse(readFileSync(join(REPOSITORY, "tests", "plugin-manifests.json"), "utf-8")) as Record<string, string[]>;
const NONE = /no words for/;

describe("what a plugin asks for", () => {
  it("has words for every panel and every event, each of its own", () => {
    for (const names of [true, false]) {
      const { sees } = inWords(panels!.map((name) => `reads:${name}`), names);
      expect(sees).toHaveLength(panels!.length - 3); // those that every plugin gets
      expect(sees.join()).not.toMatch(NONE);
    }
    const { told } = inWords([...events!, ...announced!.map((name) => `value_changed:${name}`)].map((name) => `events:${name}`), false);
    expect(told.join()).not.toMatch(NONE);
    expect(told).toHaveLength(events!.length + announced!.length - 1); // "exp_progress" and the change of `exp` are the same to a player
  });

  it("says what every plugin gets, also where the game's windows are, which no manifest asks for", () => {
    for (const said of ["level", "job", "HP", "MP", "EXP", "your character's name", "the map", "your world", "your channel", "which of the game's windows are open, and where"]) expect(ALWAYS).toContain(said);
  });

  it("never leaves out a word that it does not know, also one that JavaScript has a meaning for", () => {
    expect(inWords(["reads:mail", "events:constructor", "events:value_changed:toString", "camera"], false)).toEqual({
      sees: ["Something that this page has no words for: mail", "Something that this page has no words for: camera"],
      told: ["of something that this page has no words for: constructor", "of something that this page has no words for: value_changed:toString"],
      keeps: [],
    });
  });

  it("says of a shop whether the names of its owner go along", () => {
    expect(inWords(["reads:player_shop"], false).sees[0]).toContain("without the seller's name");
    expect(inWords(["reads:player_shop", "names"], true).sees).toEqual(["Shops of other players: their items and prices", "The names of other players, for example in their shops"]);
    expect(allOf({ reads: ["shop"], events: ["died"], every_picture: true, sees_names: true, database: true })).toEqual(["reads:shop", "events:died", "every_picture", "names", "database"]);
    expect(allOf({ reads: [], events: [], every_picture: false, sees_names: false, database: false })).toEqual([]);
  });

  it("says that it keeps a database in a group of its own, and within which room where that is named below", () => {
    expect(inWords(["database"], false)).toEqual({ sees: [], told: [], keeps: ["Records in a database"] });
    expect(inWords(["database"], false, 7_500_000).keeps).toEqual(["Records in a database, within the 7.5 MB below"]);
  });
});

it("compares versions by their numbers", () => {
  expect([compared("1.10.0", "1.9.0") > 0, compared("1.2.0", "2.0.0") < 0, compared("1.2.3", "1.2.3")]).toEqual([true, true, 0]);
});

it("never says that something takes less room than it does", () => {
  expect([0, 99_999, 100_000, 100_001, 5_000_000].map(megabytes)).toEqual(["less than 0.1 MB", "less than 0.1 MB", "0.1 MB", "0.2 MB", "5 MB"]);
});

describe("why a file is refused", () => {
  // As the program says it. Each is made there and found again by tests/browser/load-plugin.test.mjs, or stands in the source
  const SOURCE = ["package.rs", "loaded.rs", "manifest.rs"].map((name) => readFileSync(join(REPOSITORY, "rust", "host", "src", "plugins", name), "utf-8")).join("");

  it.each([
    ["the plugin's file has more than 2 MB", "The file is too large. A plugin may have 2 MB at most."],
    ["the manifest: the plugin needs a newer LeafPeek: it says \"kit: 2\", and this one has 1", "This plugin was made for a newer LeafPeek"],
    ["the plugin's file does not begin with a manifest: /* leafpeek-plugin", "This file is no plugin for LeafPeek."],
    ["LeafPeek takes no plugin from a file here: this browser does not keep plugins from files apart, so one could read what another has written.", "Chrome and Edge keep them apart."],
  ])("%s", (why, says) => {
    expect(refusal(why)).toEqual({ says: expect.stringContaining(says), more: null, quotes: null });
  });

  it("says what to do when there is no room, and hands on what only the plugin's writer can mend", () => {
    const room = "LeafPeek has no room for it in this browser: each plugin from a file needs 5.0 MB free for what it keeps, and 1.2 MB are missing.";
    expect(refusal(room)).toEqual({ says: room, more: expect.stringContaining("remove a plugin"), quotes: null });
    const wrong = 'the manifest: it needs a "version" of three numbers, such as 1.0.0';
    expect(refusal(wrong)).toEqual({ says: expect.stringContaining("Whoever wrote the plugin"), more: null, quotes: wrong });
    expect(refusal("Something new.")).toEqual({ says: "Something new.", more: null, quotes: null });
  });

  it("goes by words that the program still says", () => {
    for (const words of ["needs a newer LeafPeek", "the plugin's file has more than", "does not keep plugins from files apart", "has no room for it", "does not begin with a manifest", "its title is the name of"]) expect(SOURCE, words).toContain(words);
  });
});
