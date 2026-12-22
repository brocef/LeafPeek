// readView: the view's keys the pages need, read leniently. Nothing it is given makes it throw.
import { describe, expect, it } from "vitest";
import { readView, type ReadView } from "../src/read/view.js";

const EMPTY: ReadView = {
  plugins: [],
  reading: { state: "waiting", reason: null, per_second: null },
  declarations: {},
  settings: {},
  unsaved: {},
  notices: [],
  areas: [],
  values: null,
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

  it("reads the values the host could not write, by owner, leaving out what is not a list of names", () => {
    expect(readView({ unsaved: { core: ["text_size", 3, null], kills: [], market: "rows" } }).unsaved).toEqual({ core: ["text_size"], kills: [] });
    expect(readView({ unsaved: ["core"] }).unsaved).toEqual({});
  });

  it("reads a well-formed view", () => {
    const entry = {
      name: "kills", title: "Kill Counter", on: true, problem: "", own_page: false, shown: true, started: true,
      settings: { started: true, shown: true, kills_counted: 10 }, panel: [{ type: "row", pieces: [{ text: "12" }] }],
    };
    const view = readView({
      plugins: [entry],
      reading: { state: "reading", reason: null, per_second: 4 },
      declarations: {
        core: [{ name: "font_set", type: "text", default: "auto", description: "Letters.", minimum: null, maximum: null,
          restart: true, choices: ["auto", "crossover", "windows"] }],
        kills: [{ name: "kills_counted", type: "integer", default: 10, description: "Kills.", minimum: 1, maximum: 100, restart: false }],
      },
      settings: { text_size: 1 },
      notices: [{ text: "Hello", tone: "warning" }],
      areas: { hp_text: [1, 2, 3, 4], minimap: [0, 0, 1, 1] },
    });
    expect(view.plugins).toEqual([{
      name: "kills", title: "Kill Counter", on: true, problem: "", own_page: false, shown: true,
      settings: { started: true, shown: true, kills_counted: 10 }, entry,
      panel: [{ type: "row", pieces: [{ text: "12" }], mono: false, mark: "auto", colour: null, tone: "neutral" }],
    }]);
    expect(view.reading).toEqual({ state: "reading", reason: null, per_second: 4 });
    expect(view.declarations).toEqual({
      core: [{ name: "font_set", type: "text", default: "auto", description: "Letters.", minimum: null, maximum: null,
        restart: true, choices: ["auto", "crossover", "windows"] }],
      kills: [{ name: "kills_counted", type: "integer", default: 10, description: "Kills.", minimum: 1, maximum: 100,
        restart: false, choices: null }],
    });
    expect(view.settings).toEqual({ text_size: 1 });
    expect(view.notices).toEqual([{ text: "Hello", tone: "warning" }]);
    expect(view.areas).toEqual(["hp_text", "minimap"]);
  });

  it("leaves out a plugin whose name is not text, and gives a title that is not text the name", () => {
    const view = readView({ plugins: [{ name: 3 }, "x", { name: "a", title: 7, on: "yes", problem: null }] });
    expect(view.plugins.map((p) => [p.name, p.title, p.on, p.problem, p.own_page, p.shown])).toEqual([["a", "a", false, "", false, false]]);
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
      expect(readView({ reading }).reading).toEqual({ state: "waiting", reason: null, per_second: null });
    }
    expect(readView({ reading: { state: "no_picture", reason: "minimized", per_second: null } }).reading)
      .toEqual({ state: "no_picture", reason: "minimized", per_second: null });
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
        { name: "big", type: "integer", default: 1, description: "Big.", minimum: null, maximum: null, restart: false, choices: null },
        { name: "words", type: "text", default: "a", description: "", minimum: null, maximum: null, restart: false, choices: null },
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
    report: "https://example.org/issues", captures_in: "~/LeafPeekData/recordings", capture: { state: "counting", left: 4 },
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
      here: false, can: [], started_with: "leafpeek run", version: "", report: null, captures_in: null, capture: null, told: [], stopping: false,
    };
    expect(controls({})).toEqual(empty);
    for (const wrong of [null, 3, "x", [], {}, [3, null], { state: 4 }, { state: "counting", left: "5" }, { state: "counting", left: -1 }, { state: "saved" }]) {
      expect(controls(Object.fromEntries(Object.keys(whole).map((key) => [key, wrong])))).toMatchObject({
        here: false, can: [], report: null, capture: null, told: [], stopping: false,
      });
    }
  });

  it("offers nothing for a name it does not know, and nothing at all to a page elsewhere", () => {
    expect(controls({ ...whole, can: ["logs", "format_disk", 3, "logs"] })?.can).toEqual(["logs"]);
    expect(controls({ ...whole, here: false })?.can).toEqual([]);
  });

  it("takes only an https address for the issues page", () => {
    for (const report of ["http://example.org", "javascript:alert(1)", "//example.org", "HTTPS", "", " https://example.org"]) {
      expect(controls({ ...whole, report })?.report).toBeNull();
    }
  });
});
