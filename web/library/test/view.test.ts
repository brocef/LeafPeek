// readView: the view's keys the pages need, read leniently. Nothing it is given makes it throw.
import { describe, expect, it } from "vitest";
import { readView, type ReadView } from "../src/read/view.js";

const EMPTY: ReadView = {
  plugins: [],
  reading: { state: "waiting", reason: null, per_second: null, missed: false },
  declarations: {},
  settings: {},
  unsaved: {},
  notices: [],
  areas: [],
  now: null,
  not_needed: [],
  silent: [],
  values: null,
  icons: null,
  controls: null,
};

describe("readView", () => {
  it("gives the empty view for anything that is not an object", () => {
    for (const view of [null, undefined, 3, "view", [], true]) expect(readView(view)).toEqual(EMPTY);
  });

  it("gives each key's empty value when every key is missing or of the wrong type", () => {
    expect(readView({})).toEqual(EMPTY);
    expect(readView({
      plugins: {}, reading: "reading", declarations: [], settings: [1], notices: "x", areas: ["hp_text"],
    })).toEqual(EMPTY);
  });

  it("reads which panels nobody needs and which plugins do not say, leaving out what is no name", () => {
    const found = readView({ not_needed: ["shop", 3, null, "inventory"], silent: ["kills", {}] });
    expect([found.not_needed, found.silent]).toEqual([["shop", "inventory"], ["kills"]]);
    for (const odd of ["shop", { shop: true }, 3, null]) expect(readView({ not_needed: odd, silent: odd })).toEqual(EMPTY);
  });

  it("reads the values the host could not write, by owner, leaving out what is not a list of names", () => {
    expect(readView({ unsaved: { core: ["log_files_kept", 3, null], kills: [], market: "rows" } }).unsaved).toEqual({ core: ["log_files_kept"], kills: [] });
    expect(readView({ unsaved: ["core"] }).unsaved).toEqual({});
  });

  it("reads which items' icons are ready, leaving out what could not be an icon's address", () => {
    expect(readView({ icons: {} }).icons).toEqual({});
    expect(readView({ icons: { 2000000: "3f9a01bc", 0: "3f9a01bc", "01": "3f9a01bc", x: "3f9a01bc", 1: "3F9A01BC", 2: "../../x", 3: 5, 4: "3f9a01bc0" } }).icons)
      .toEqual({ 2000000: "3f9a01bc" });
    for (const icons of [null, [], "x", 4]) expect(readView({ icons }).icons).toBeNull();
  });

  it("reads a well-formed view", () => {
    const entry = {
      name: "kills", title: "Kill Counter", on: true, problem: "", own_page: false, started: true,
      settings: { started: true, kills_counted: 10 }, panel: [{ type: "row", pieces: [{ text: "12" }] }],
    };
    const view = readView({
      plugins: [entry],
      reading: { state: "reading", reason: null, per_second: 4 },
      declarations: {
        core: [{ name: "font_set", type: "text", default: "auto", description: "Letters.", minimum: null, maximum: null,
          restart: true, choices: ["auto", "crossover", "windows"] }],
        kills: [{ name: "kills_counted", type: "integer", default: 10, description: "Kills.", minimum: 1, maximum: 100, restart: false }],
        pace: [{ name: "pace", type: "integer", default: 10, description: "Pace.", minimum: 1, maximum: 20, no_limit: -1, restart: false }],
      },
      settings: { log_files_kept: 1 },
      notices: [{ text: "Hello", tone: "warning" }],
      areas: { hp_text: [1, 2, 3, 4], minimap: [0, 0, 1, 1] },
    });
    const panel = [{ type: "row", pieces: [{ text: "12" }], mono: false, mark: "auto", colour: null, tone: "neutral" }];
    expect(view.plugins).toEqual([{
      name: "kills", title: "Kill Counter", from: "leafpeek", on: true, problem: "", started_again: 0, no_room: false, no_room_for_records: false, not_kept: null, starting: false, without_game: false, takes: null, own_page: false,
      settings: { started: true, kills_counted: 10 }, entry, panel, excerpt: panel, web_panel: null, overview: null,
    }]);
    expect(view.reading).toEqual({ state: "reading", reason: null, per_second: 4, missed: false });
    expect(view.declarations).toEqual({
      core: [{ name: "font_set", type: "text", default: "auto", description: "Letters.", minimum: null, maximum: null, no_limit: null,
        restart: true, choices: ["auto", "crossover", "windows"] }],
      kills: [{ name: "kills_counted", type: "integer", default: 10, description: "Kills.", minimum: 1, maximum: 100, no_limit: null,
        restart: false, choices: null }],
      pace: [{ name: "pace", type: "integer", default: 10, description: "Pace.", minimum: 1, maximum: 20, no_limit: -1,
        restart: false, choices: null }],
    });
    expect(view.settings).toEqual({ log_files_kept: 1 });
    expect(view.notices).toEqual([{ text: "Hello", tone: "warning" }]);
    expect(view.areas).toEqual(["hp_text", "minimap"]);
  });

  it("reads where a plugin comes from: what is not said to be LeafPeek's is from a file, but from a host that says nothing of it and no number", () => {
    const given = (from: unknown, elements?: number) => readView({ elements, plugins: [{ name: "a", from }] }).plugins[0].from;
    expect([given("leafpeek", 1), given("leafpeek"), given(undefined)]).toEqual(["leafpeek", "leafpeek", "leafpeek"]);
    expect([given("file", 1), given("file"), given(undefined, 1), given("elsewhere"), given(null, 1), given(1)]).toEqual(Array(6).fill("file"));
  });

  it("reads that a plugin has no room for a file, and takes nothing else for it", () => {
    const takes = (takes: unknown) => readView({ plugins: [{ name: "a", takes }] }).plugins[0].takes;
    expect([12, 0, -1, 1.5, "12", null].map(takes)).toEqual([12, null, null, null, null, null]);
    const given = (fields: object) => readView({ plugins: [{ name: "a", ...fields }] }).plugins[0].no_room;
    expect([{ no_room: true }, {}, { no_room: false }, { no_room: null }].map(given)).toEqual([true, false, false, false]);
    expect([{ no_room_for_records: true }, {}].map((fields) => readView({ plugins: [{ name: "a", ...fields }] }).plugins[0].no_room_for_records)).toEqual([true, false]);
    const lost = (not_kept?: unknown) => readView({ plugins: [{ name: "a", not_kept }] }).plugins[0].not_kept;
    expect([{ since: 1_798_000_000.5 }, { since: null }, { since: "then" }, { since: 1e20 }, undefined, null, true].map(lost)).toEqual([{ since: 1_798_000_000.5 }, { since: null }, { since: null }, { since: null }, null, null, null]);
    const starts = (starting?: unknown) => readView({ plugins: [{ name: "a", starting }] }).plugins[0].starting;
    expect([starts(true), starts(), starts(false), starts(1), starts("true")]).toEqual([true, false, false, false, false]);
  });

  it("reads the parts for web pages alone, and gives null when there are none, as from an older host", () => {
    const given = (fields: object) => readView({ plugins: [{ name: "a", ...fields }] }).plugins[0].web_panel;
    expect(given({ web_panel: [{ type: "notice", text: "x" }, { type: "gauge" }] })).toEqual([
      { type: "notice", text: "x", tone: "info" }, { type: "notice", text: "Needs a newer LeafPeek", tone: "unknown" }]);
    expect(given({ web_panel: [] })).toEqual([]);
    for (const none of [{}, { web_panel: null }, { web_panel: "x" }, { web_panel: { type: "notice" } }]) expect(given(none)).toBeNull();
  });

  it("reads the parts of a plugin's own card, and gives null when there are none, as from an older host", () => {
    const given = (fields: object) => readView({ plugins: [{ name: "a", ...fields }] }).plugins[0].overview;
    expect(given({ overview: [{ type: "notice", text: "x" }, { type: "gauge" }] })).toEqual([
      { type: "notice", text: "x", tone: "info" }, { type: "notice", text: "Needs a newer LeafPeek", tone: "unknown" }]);
    expect(given({ overview: [] })).toEqual([]);
    for (const none of [{}, { overview: null }, { overview: "x" }, { overview: { type: "notice" } }]) expect(given(none)).toBeNull();
  });

  it("leaves out a plugin whose name is not text, and gives a title that is not text the name", () => {
    const view = readView({ plugins: [{ name: 3 }, "x", { name: "a", title: 7, on: "yes", problem: null }] });
    expect(view.plugins.map((p) => [p.name, p.title, p.on, p.problem, p.own_page])).toEqual([["a", "a", false, "", false]]);
    const again = [6, 0, -1, 1.5, "6", null, undefined].map((started_again) => readView({ plugins: [{ name: "a", started_again }] } as never).plugins[0].started_again);
    expect(again).toEqual([6, 0, 0, 0, 0, 0, 0]);
    expect(view.plugins[0].settings).toEqual({});
    expect(view.plugins[0].panel).toEqual([]);
  });

  it("reads the status bar's values, and gives null when the key is missing or is not an object", () => {
    const values = { level: { value: 41, age: null }, job: { value: "Bandit", age: 0 }, hp: { value: 0, age: 12 } };
    expect(readView({ values }).values).toEqual(values);
    expect(readView({ values: {} }).values).toEqual({});
    for (const other of [undefined, null, [], "x", 3, true]) expect(readView({ values: other }).values).toBeNull();
  });

  it("leaves out a value it cannot read, or whose age does not say whether it is current", () => {
    const good = { value: 5, age: null };
    for (const bad of [
      { age: null }, { value: [5], age: null }, { value: true, age: null }, { value: null, age: null },
      { value: JSON.parse("1e400"), age: null }, { value: 5 }, { value: 5, age: -1 }, { value: 5, age: 1.5 }, { value: 5, age: "3" },
      { value: 5, age: JSON.parse("1e400") }, { value: 5, age: true }, 5, null, [5, null],
    ]) {
      expect(readView({ values: { hp: good, mp: bad } }).values).toEqual({ hp: good });
    }
  });

  it("reads a reading it cannot read as waiting", () => {
    for (const reading of [{}, { state: "dancing" }, { state: 1 }, null]) {
      expect(readView({ reading }).reading).toEqual({ state: "waiting", reason: null, per_second: null, missed: false });
    }
    expect(readView({ reading: { state: "no_picture", reason: "minimized", per_second: null } }).reading)
      .toEqual({ state: "no_picture", reason: "minimized", per_second: null, missed: false });
    expect(readView({ reading: { state: "reading", per_second: 4, missed: true } }).reading.missed).toBe(true);
  });

  it("reads per_second only as a whole number of 0 or more, never throwing on one too large", () => {
    const perSecond = (value: unknown) => readView({ reading: { state: "reading", per_second: value } }).reading.per_second;
    expect(perSecond(0)).toBe(0);
    expect(perSecond(7)).toBe(7);
    for (const value of [-1, 1.5, "7", true, null, JSON.parse("1" + "0".repeat(400)), JSON.parse("1e400")]) {
      expect(perSecond(value)).toBeNull();
    }
  });

  it("reads a limit of 1e400 as missing, and leaves out a declaration it cannot read", () => {
    const declarations = readView({
      declarations: {
        core: [
          { name: "big", type: "integer", default: 1, description: "Big.", minimum: JSON.parse("1e400"), maximum: true, restart: 1 },
          { name: "bad", type: "colour", default: 1, description: "Bad." },
          { name: 4, type: "integer" },
          "x",
          { name: "words", type: "text", default: "a", description: 5, choices: ["a", 2] },
        ],
        other: "x",
      },
    }).declarations;
    expect(declarations).toEqual({
      core: [
        { name: "big", type: "integer", default: 1, description: "Big.", minimum: null, maximum: null, no_limit: null, restart: false, choices: null },
        { name: "words", type: "text", default: "a", description: "", minimum: null, maximum: null, no_limit: null, restart: false, choices: null },
      ],
      other: [],
    });
  });

  it("gives a notice's tone it does not know as info, and leaves out a notice with no text", () => {
    expect(readView({ notices: [{ text: "a", tone: "loud" }, { text: 3 }, { tone: "bad" }, { text: "b" }] }).notices)
      .toEqual([{ text: "a", tone: "info" }, { text: "b", tone: "info" }]);
  });
});

describe("the view's controls", () => {
  const whole = {
    here: true, can: ["capture", "screenshots", "configure", "logs", "shut_down"], started_with: "leafpeek run", version: "0.1.0",
    report: "https://example.org/issues", captures_in: "~/LeafPeekData/recordings", capture: { state: "counting", left: 4 }, wait: { last: 5, most: 30 },
    told: [{ text: "It does not exist", tone: "warning" }], stopping: false,
  };
  const controls = (given: unknown) => readView({ controls: given }).controls;

  it("reads them as sent", () => {
    expect(controls(whole)).toEqual(whole);
    for (const state of ["saving", "saved", "failed"]) {
      expect(controls({ ...whole, capture: { state, text: "saved x" } })?.capture).toEqual({ state, text: "saved x" });
    }
  });

  it("gives none when they are missing or no object, as from an older host or another program's", () => {
    for (const given of [undefined, null, 3, "x", true, []]) expect(controls(given)).toBeNull();
  });

  it("gives each key's empty value for a wrong one, and never throws", () => {
    const empty = {
      here: false, can: [], started_with: "leafpeek run", version: "", report: null, captures_in: null, capture: null, wait: null, told: [], stopping: false,
    };
    expect(controls({})).toEqual(empty);
    for (const wrong of [null, 3, "x", [], {}, [3, null], { state: 4 }, { state: "counting", left: "5" }, { state: "counting", left: -1 }, { state: "saved" }]) {
      expect(controls(Object.fromEntries(Object.keys(whole).map((key) => [key, wrong])))).toMatchObject({
        here: false, can: [], report: null, capture: null, wait: null, told: [], stopping: false,
      });
    }
  });

  it("offers nothing for a name it does not know, and nothing at all to a page elsewhere", () => {
    expect(controls({ ...whole, can: ["logs", "format_disk", 3, "logs"] })?.can).toEqual(["logs"]);
    expect(controls({ ...whole, here: false })?.can).toEqual([]);
  });

  it("takes a wait only when both numbers are whole, and the last one asked for is not above the most", () => {
    for (const wait of [{ last: 5 }, { most: 30 }, { last: -1, most: 30 }, { last: 31, most: 30 }, { last: 1.5, most: 30 }, { last: "5", most: 30 }]) {
      expect(controls({ ...whole, wait })?.wait).toBeNull();
    }
  });

  it("takes only an https address for the issues page", () => {
    for (const report of ["http://example.org", "javascript:alert(1)", "//example.org", "HTTPS", "", " https://example.org"]) {
      expect(controls({ ...whole, report })?.report).toBeNull();
    }
  });
});
