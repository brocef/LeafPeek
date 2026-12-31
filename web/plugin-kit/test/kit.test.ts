import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { dateOf } from "../src/computers-clock.js";
import { consoleFor } from "../src/console.js";
import type { EventKind, LeafPeek, Plugin } from "../src/index.js";
import { LIMITS, Running, manifestOf } from "../src/running.js";
import type { ToPlugin } from "../src/protocol.js";
import { event, play, state } from "../src/testing.js";
import { manifest } from "./given.js";
import everyPart from "./plugins/every-part.js";

const click = (id: string): ToPlugin => ({ type: "click", id });
const text = (said: string) => ({ type: "row" as const, pieces: [{ text: said }] });
/** What a plugin that only draws this shows, or the error in its panel. */
const drawn = (list: unknown) => play((leafpeek) => leafpeek.draw(() => list as []), [state()]);
const errorOf = (list: unknown): unknown => (drawn(list).last?.panel[0] as { pieces?: [{ text: string }] }).pieces?.[0].text;

test("functions become ids, and what the player uses comes back to them", () => {
  const used: unknown[] = [];
  const plugin: Plugin = (leafpeek) => {
    leafpeek.draw(() => [
      { type: "row", pieces: [{ button: "Reset", action: () => used.push("reset") }, { button: "Reset", id: "again", action: () => used.push("again") }] },
      { type: "stat", label: "x", value: { button: { text: "Open", action: () => used.push("open") } } },
      { type: "chips", choices: [{ id: "a", text: "A" }, { id: "b", text: "B" }], chosen: "a", action: (id) => used.push(["chosen", id]) },
      { type: "input", id: "search", button: "Search", action: (typed) => used.push(["typed", typed]) },
      { type: "table", columns: ["x"], rows: [{ cells: ["1"], id: "row", action: () => used.push("row") }], id: "list", total: 9, offset: 0, page: (offset) => used.push(["page", offset]) },
      { type: "row", pieces: [{ button: "Plain", id: "plain" }] },
    ]);
    leafpeek.clicked((id) => used.push(["clicked", id]));
  };
  const messages: ToPlugin[] = [state(), click("Reset"), click("again"), click("Open"), click("b"), { type: "input", id: "search", text: "opal" }, { type: "page", id: "list", offset: 5 }, click("row"), click("plain"), click("gone")];
  // Nothing comes of an id that is not drawn, or is used in another way than its element is, and the test is told
  const { drawings, log } = play(plugin, [...messages, { type: "input", id: "Reset", text: "x" }, click("search")]);
  expect(used).toEqual(["reset", "again", "open", ["chosen", "b"], ["typed", "opal"], ["page", 5], "row", ["clicked", "plain"]]);
  const lost = (what: string): string => `the test's message "${what}" goes nowhere: nothing that is drawn takes it with this id`;
  expect(log).toEqual([lost("click"), lost("input"), lost("click")]);
  expect(drawings[0]?.panel).toEqual([
    { type: "row", pieces: [{ button: "Reset", id: "Reset" }, { button: "Reset", id: "again" }] },
    { type: "stat", label: "x", value: { button: { text: "Open", id: "Open" } } },
    { type: "chips", choices: [{ id: "a", text: "A" }, { id: "b", text: "B" }], chosen: "a" },
    { type: "input", id: "search", button: "Search" },
    { type: "table", columns: ["x"], rows: [{ cells: ["1"], id: "row" }], id: "list", total: 9, offset: 0 },
    { type: "row", pieces: [{ button: "Plain", id: "plain" }] },
  ]);
});

test("a drawing comes after a state and after what the player does, and not after an event or a setting", () => {
  let kills = 0;
  const plugin: Plugin = (leafpeek) => {
    leafpeek.on("exp_received", () => { kills += 1; });
    leafpeek.draw(({ values }) => [text(`${kills} ${values.level?.value} ${leafpeek.settings.word}`)]);
  };
  const { drawings } = play(plugin, [event("exp_received"), { type: "handed", data: 0 }, state({ level: 3 }), event("exp_received"), { type: "settings", settings: { word: "new" } }, { type: "handed", data: 1 },
    { type: "goodbye" }, state()], { settings: { word: "old" } });
  expect(drawings.map((one) => one && (one.panel[0] as ReturnType<typeof text>).pieces[0].text)).toEqual([null, null, "1 3 old", null, null, "2 3 new", null, null]);
});

test("a message of a kind that a newer LeafPeek sends does nothing", () => {
  const log: string[] = [];
  const clock = { seconds: () => 0, date: () => "1970-01-01T00:00:00Z" };
  const running = new Running(() => {}, { type: "hello" }, { where: "page", clock, log: (line) => log.push(line) });
  expect([running.receive({ type: "something new" } as unknown as ToPlugin), log]).toEqual([null, []]);
});

const MAP = { id: 1, name: "Hut", street: "Road", region: "Other", town: false };

test("the plugin is told what it asked for", () => {
  const told: unknown[] = [];
  const plugin: Plugin = (leafpeek) => {
    told.push(leafpeek.where, leafpeek.version, leafpeek.clock.seconds(), leafpeek.clock.date(), leafpeek.limits.letters);
    leafpeek.on("value_changed", ({ data }) => told.push(["any", data.new]));
    leafpeek.on("value_changed:map", () => told.push("map"));
    leafpeek.handed((data) => told.push(["handed", data]));
    leafpeek.settingsChanged((settings) => told.push(["settings", { ...settings }, leafpeek.settings === settings]));
    leafpeek.end(() => { told.push(["end", leafpeek.clock.seconds()]); });
    leafpeek.log("one\ntwo");
  };
  const { log } = play(plugin, [{ type: "hello", leafpeek: "0.5.0", settings: { a: 1 } }, event("value_changed", { old: { map: MAP }, new: { map: null } }), event("value_changed", { old: {}, new: { hp: 1 } }),
    { type: "handed", data: { a: 1 } }, { type: "settings", settings: { a: 2 } }, state({}, { time: 7 }), { type: "goodbye" }, { type: "goodbye" }], { settings: { a: 1 }, where: "program", date: "1970-01-01T01:00:05+01:00" });
  expect(told).toEqual(["program", "0.5.0", 5, "1970-01-01T01:00:05+01:00", 20_000, ["any", { map: null }], "map", ["any", { hp: 1 }], ["handed", { a: 1 }], ["settings", { a: 2 }, true], ["end", 12]]);
  expect(log).toEqual(["one", "two"]);
});

test("the lists for web pages, the data and the report stand in the drawing", () => {
  const { last } = play((leafpeek) => {
    const pause = () => {};
    leafpeek.draw(() => [{ type: "row", pieces: [{ button: "Pause", action: pause }] }, { shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 }]);
    leafpeek.webPanel(() => [text("page")]);
    leafpeek.overview(() => [{ type: "row", pieces: [{ button: "Pause", action: pause }] }]);
    leafpeek.data(() => ({ kills: 1 }));
    leafpeek.report(() => ({ code: "a" }));
  }, [state()], { development: true });
  const row = { type: "row", pieces: [{ button: "Pause", id: "Pause" }] };
  expect(last).toEqual({ type: "draw", shapes: [{ shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 }], panel: [row], web_panel: [text("page")], overview: [row], data: { kills: 1 }, report: { code: "a" } });
  const none = play((leafpeek) => { leafpeek.webPanel(() => null); leafpeek.overview(() => undefined); }, [state()]);
  expect(none.last).toEqual({ type: "draw", shapes: [], panel: [], data: null });
});

test("groups go with their parts, and what a part explains stands beside the panel", () => {
  const unread = { reader: "descriptions", part: "stat", code: "value_unread", facts: { box: 1, stat: "STR", line: 4 }, place: null };
  const { last } = drawn([false, 0, "", null, undefined, text("a"), { ...text("b"), when: { details: true }, explains: [unread, unread, ["player_shop", "seller", "unread"]] }, { ...text("c"), explains: [] },
    { ...text("d"), explains: [{ ...unread, reader: "status_bar" }] }]);
  expect(last?.panel).toEqual([text("a"), { ...text("b"), when: { details: true } }, text("c"), text("d")]);
  expect(last?.explains).toEqual([{ at: 1, of: [["descriptions", "stat", "value_unread", { box: 1, stat: "STR" }], ["player_shop", "seller", "unread"]] }, { at: 3, of: [["status_bar", "stat", "value_unread"]] }]);
});

test("what cannot be drawn stands in the panel, with its place", () => {
  class Own { a = 1; }
  for (const [list, why] of [
    [undefined, "TypeError: draw gave no list of parts and shapes"],
    ["text", "TypeError: draw gave no list of parts and shapes"],
    [Promise.resolve([]), "TypeError: draw gave a promise: it has to give its list at once"],
    [[text("a"), 7], "TypeError: item 2 of draw is neither a part nor a shape"],
    [[{ type: "table", columns: ["x"], rows: [{ cells: ["1"] }, { cells: [{ number: NaN }] }] }], "TypeError: item 1 of draw, row 2, cell 1, number is NaN"],
    [[{ type: "stat", label: "x", value: () => 1 }], "TypeError: item 1 of draw, value is a function"],
    [[{ type: "stat", label: "x", value: new Own() }], "TypeError: item 1 of draw, value is a Own, and not a plain object"],
    [[{ type: "table", columns: [undefined], rows: [] }], "TypeError: item 1 of draw, columns 1 is undefined"],
    [[{ type: "row", pieces: [{ button: "x", action: "reset" }] }], "TypeError: item 1 of draw, piece 1: its \"action\" is not a function. Give the function itself, `action: () => remove(row)`, and not `action: remove(row)`, which calls it while the plugin draws"],
    [[{ type: "table", columns: ["x"], rows: [{ cells: ["1"], action: () => {} }] }], "TypeError: item 1 of draw, row 1 has a function to call, and needs an id for it"],
    [[{ type: "input", button: "x", action: () => {} }], "TypeError: item 1 of draw has a function to call, and needs an id for it"],
    [[{ type: "table", columns: [], rows: [], action: () => {} }], `TypeError: item 1 of draw: a table has a "page" to call, and its rows an "action"`],
    [[{ type: "chips", choices: [], page: () => {} }], `TypeError: item 1 of draw: only a table has a "page" to call`],
    [[{ type: "row", pieces: [{ button: "x", id: "a", action: () => {} }, { button: "a", action: () => {} }] }], `Error: item 1 of draw, piece 1 and item 1 of draw, piece 2 have the same id. Give each an "id" of its own; a button without one has its text as its id`],
    [[[{ type: "notice", text: "x" }]], "TypeError: item 1 of draw is a list. Write ... before it, so that its entries stand here themselves: [...rows.map(row)]"],
    [[{ type: "section", title: "x", parts: [[]] }], "TypeError: item 1 of draw, part 1 is a list. Write ... before it, so that its entries stand here themselves: [...rows.map(row)]"],
    [[{ text: "x" }], `TypeError: item 1 of draw has neither a "type", as a part has, nor a "shape"`],
    [[{ shape: "line", explains: [] }], `TypeError: item 1 of draw: a shape has no "explains"`],
  ] as const) expect(errorOf(list)).toBe(why);
});

test("an error in one list leaves the others, and the ids in them", () => {
  const used: string[] = [];
  const plugin = (web: unknown, card: unknown): Plugin => (leafpeek) => {
    leafpeek.draw(() => [{ type: "row", pieces: [{ button: "Go", action: () => used.push("go") }] }]);
    leafpeek.webPanel(() => web as []);
    leafpeek.overview(() => card as []);
  };
  const again = [{ type: "row", pieces: [{ button: "Go", action: () => {} }] }];
  const { last, log } = play(plugin(again, again), [state(), click("Go")]);
  expect(used).toEqual(["go"]);
  expect(last?.panel).toEqual([{ type: "row", pieces: [{ button: "Go", id: "Go" }] }]);
  expect(last?.web_panel).toEqual([{ type: "row", pieces: [{ text: `Error: item 1 of draw, piece 1 and item 1 of webPanel, piece 1 have the same id. Give each an "id" of its own; a button without one has its text as its id` }], wrap: true, tone: "bad" }]);
  expect(last?.overview).toEqual([{ type: "row", pieces: [{ text: expect.stringMatching(/^Error: item 1 of overview, piece 1 does something else than item 1 of draw, piece 1, which has the same id/) }], wrap: true, tone: "bad" }]);
  // Each is written once, though there were two drawings
  expect(log.filter((line) => line.startsWith("Error: "))).toHaveLength(2);
  expect(play(plugin([{ shape: "line" }], null), [state()]).last?.web_panel).toEqual([expect.objectContaining({ pieces: [{ text: "TypeError: webPanel gave a shape, and only draw can" }] })]);
  expect(play(plugin([{ ...text("a"), explains: [["a", "b", "c"]] }], null), [state()]).last?.web_panel).toEqual([expect.objectContaining({ tone: "bad" })]);
});

test("an error in draw stands on the card too, and the page is still drawn", () => {
  const { last } = play((leafpeek) => {
    leafpeek.draw(() => { throw new RangeError("no"); });
    leafpeek.webPanel(() => [text("page")]);
    leafpeek.overview(() => [text("old figures")]);
    leafpeek.data(() => { throw new Error("nor this"); });
  }, [state()]);
  const row = { type: "row", pieces: [{ text: "RangeError: no" }], wrap: true, tone: "bad" };
  expect(last).toEqual({ type: "draw", shapes: [], panel: [row], web_panel: [text("page")], overview: [row], data: null });
});

test("a long error is cut, and no half path is left in it", () => {
  const errorFor = (message: string): string => {
    const { last } = play((leafpeek) => leafpeek.draw(() => { throw new Error(message); }), [state()]);
    return (last?.panel[0] as ReturnType<typeof text>).pieces[0].text;
  };
  const long = errorFor("😀".repeat(600));
  expect([...long]).toHaveLength(LIMITS.one_text);
  expect(errorFor(`${"a ".repeat(240)}/made/up/${"b".repeat(50)}`)).toBe(`Error: ${"a ".repeat(240)}…`);
});

/** What a plugin can throw that fails as soon as somebody looks at it. */
const UNSPEAKABLE: [string, () => unknown][] = [
  ["an object without anything", () => Object.create(null)], ["one whose text fails", () => ({ toString() { throw new Error("no text"); } })],
  ["an error whose message fails", () => Object.defineProperty(new Error("x"), "message", { get() { throw new Error("no message"); } })], ["an error whose message is no text", () => Object.assign(new Error("x"), { message: Object.create(null) })],
  ["what is gone", () => { const { proxy, revoke } = Proxy.revocable({}, {}); revoke(); return proxy; }],
];

test.each(UNSPEAKABLE)("%s that a plugin throws stands in its panel as an error, and the plugin goes on", (_, made) => {
  let count = 0;
  const { drawings, log } = play((leafpeek) => {
    leafpeek.on("died", () => { throw made(); });
    leafpeek.draw(() => { count += 1; if (count === 2) return [text("drawn")]; throw made(); });
    leafpeek.webPanel(() => { throw made(); });
  }, [event("died"), state(), state(), state()]);
  const row = { type: "row", pieces: [{ text: "Error: something that cannot be made into text" }], wrap: true, tone: "bad" };
  expect(drawings.slice(1)).toMatchObject([{ panel: [row], web_panel: [row] }, { panel: [text("drawn")] }, { panel: [row] }]);
  expect(log.filter((line) => line === "Error: something that cannot be made into text")).toHaveLength(3); // of each function once
});

test("an error whose trace is no text is told without it", () => {
  const { last, log } = play((leafpeek) => leafpeek.draw(() => { throw Object.assign(new Error("known"), { stack: 5 }); }), [state()]);
  expect(last?.panel).toMatchObject([{ pieces: [{ text: "Error: known" }] }]);
  expect(log[0]).toBe("Error: known");
});

test.each(UNSPEAKABLE)("the plugin's console writes something for %s", (_, made) => {
  const lines: string[] = [], { log } = consoleFor((line) => lines.push(line));
  log("a", made(), "b");
  expect(lines.join("\n")).toMatch(/^a [^]+ b$/);
});

test("an error in any other function goes into the log, once, and the plugin goes on", async () => {
  let calls = 0;
  const plugin: Plugin = (leafpeek) => {
    leafpeek.on("died", () => { calls += 1; throw new Error("same"); });
    leafpeek.on("died", () => { calls += 1; });
    leafpeek.on("revived", async () => { throw new Error("later"); });
  };
  const died = event("died");
  const { log, ended } = play(plugin, [died, died, died, state({}, { time: 50 }), died, event("revived"), { type: "goodbye" }]);
  expect(calls).toBe(8);
  await ended;
  expect(log.filter((line) => !line.startsWith("    at "))).toEqual(["Error: same", `the same error again, 3 times, in on("died")`, "Error: later"]);
  expect(log[1]).toContain("    at ");
});

test("a plugin that cannot start says why", () => {
  const start = (plugin: unknown) => () => play(plugin as Plugin, [state()]);
  expect(start({})).toThrow("play takes a plugin's file");
  expect(start(async () => { throw new Error("x"); })).toThrow("is async");
  expect(start(() => { throw new Error("its own"); })).toThrow("its own");
  expect(start((leafpeek: Parameters<Plugin>[0]) => { leafpeek.draw(() => []); leafpeek.draw(() => []); })).toThrow("leafpeek.draw was given a function already");
  expect(start((leafpeek: Parameters<Plugin>[0]) => leafpeek.draw([] as never))).toThrow("leafpeek.draw takes a function");
  expect(start((leafpeek: Parameters<Plugin>[0]) => leafpeek.on("died", undefined as never))).toThrow("the kind of an event and a function");
  expect(start((leafpeek: LeafPeek) => leafpeek.on(undefined as never, () => {}))).toThrow("the kind of an event and a function");
});

test("the plugin with every part shows them all, and answers", () => {
  const { drawings, log } = play(everyPart, [state(), { type: "input", id: "search", text: "Item 11" }, { type: "page", id: "listings", offset: 50 }, click("large"), click("Reset")], { settings: { many_rows: false } });
  const [first, searched, paged, large, reset] = drawings.map((drawing) => drawing?.panel ?? []);
  expect(new Set(first.map((part) => part.type))).toEqual(new Set(["stat", "notice", "pairs", "progress", "table", "chart", "chips", "input", "section", "row"]));
  const listings = (panel: typeof first) => panel.find((part) => part.type === "table" && part.id === "listings");
  expect(listings(first)).toMatchObject({ total: 1240, offset: 50 });
  expect(searched[0]).toEqual({ type: "notice", text: "Searched for Item 11", tone: "info" });
  expect(listings(searched)).toMatchObject({ total: 111, offset: 0 });
  expect(listings(paged)).toMatchObject({ total: 111, offset: 50 });
  expect(large.find((part) => part.type === "chips")).toMatchObject({ chosen: "large" });
  expect(reset).toEqual(first);
  expect(log).toEqual([]);
});

test("the manifest is the comment at the head of the file", () => {
  expect(manifestOf(readFileSync(new URL("plugins/every-part.js", import.meta.url), "utf8"))).toMatch(/^name: every_part\r?\ntitle: Every Part\r?\n[^]*at once\."\}\r?\n$/);
  expect(manifestOf("\uFEFF\r\n/* leafpeek-plugin\r\nname: a\r\n*/ code /* more */")).toBe("name: a\r\n");
  for (const file of ["", "export default 1;", "/* another\nname: a\n*/", "let a; /* leafpeek-plugin\nname: a\n*/", "/* leafpeek-plugins\nname: a\n*/", "/* leafpeek-plugin\nname: a"]) expect(manifestOf(file)).toBeNull();
});

test("the date has the zone of the computer", () => {
  const moment = (ahead: number) => Object.assign(new Date(Date.UTC(2026, 11, 31, 23, 30, 5, 999)), { getTimezoneOffset: () => -ahead });
  expect([0, 60, -300, 345, -210].map((ahead) => dateOf(moment(ahead)))).toEqual([
    "2026-12-31T23:30:05+00:00", "2027-01-01T00:30:05+01:00", "2026-12-31T18:30:05-05:00", "2027-01-01T05:15:05+05:45", "2026-12-31T20:00:05-03:30",
  ]);
});

test("what is not there may stand in the lists inside of a part too", () => {
  const { last, log } = drawn([
    { type: "row", pieces: [false, { text: "a" }, null, 0, "", undefined] },
    { type: "section", title: "x", parts: [undefined, text("b")] },
    { type: "table", columns: ["x"], rows: [{ cells: ["1"], detail: [false, text("c")] }] },
  ]);
  expect(last?.panel).toEqual([text("a"), { type: "section", title: "x", parts: [text("b")] }, { type: "table", columns: ["x"], rows: [{ cells: ["1"], detail: [text("c")] }] }]);
  expect(log).toEqual([]);
  // An error counts them, so that its number is the one in the plugin's code
  expect(errorOf([{ type: "row", pieces: [false, { button: "x", action: 1 }] }])).toMatch(/^TypeError: item 1 of draw, piece 2: /);
});

test("a function that is called while the plugin draws is told, and what to write in its place", () => {
  const removed: string[] = [];
  const remove = (row: string): void => { removed.push(row); };
  for (const id of [undefined, "own"]) expect(errorOf([{ type: "row", pieces: [{ button: "Remove", id, action: remove("a") }] }])).toContain('piece 1: its "action" is undefined. Give the function itself, `action: () => remove(row)`, and not `action: remove(row)`');
  expect(errorOf([{ type: "table", id: "a", columns: [], rows: [], total: 0, offset: 0, page: undefined }])).toContain('item 1 of draw: its "page" is undefined. Give the function itself, `page: (offset) => show(offset)`');
  expect(errorOf([{ type: "chips", choices: [], action: null }])).toContain('its "action" is null');
});

test("no id and no text of a drawing gets into the log", () => {
  const name = "MadeUpPlayer";
  const button = (id?: string) => ({ type: "row", pieces: [{ button: name, id, action: () => {} }] });
  for (const list of [[button(), button()], [button(name), button(name)], [{ type: "chips", choices: [{ id: name }, { id: name }], action: () => {} }]]) {
    const { log } = drawn(list);
    expect(log[0]).toMatch(/ have the same id\. Give each an "id" of its own/);
    expect(log.join("\n")).not.toContain(name);
  }
  // A plugin's data may have names of players as its keys
  const { log } = play((leafpeek) => leafpeek.data(() => ({ sellers: { [name]: undefined, [`${name}2`]: NaN } })), [state()]);
  expect(log[0]).toBe("TypeError: data, field 1, field 2 is NaN");
  expect(log.join("\n")).not.toContain(name);
});

test("the settings are one object, which has the newest and which nobody but the player changes", () => {
  const plugin: Plugin = ({ settings, draw, settingsChanged, log }) => {
    draw(() => [text(JSON.stringify([settings, "goal" in settings, Object.keys(settings)]))]);
    settingsChanged((given) => {
      for (const change of [() => { (given as { goal: number }).goal = 9; }, () => delete (given as { goal?: number }).goal, () => Object.defineProperty(given, "x", { value: 1 }), () => Object.freeze(given)]) {
        try { change(); log("changed"); } catch (error) { log(String(error)); }
      }
    });
  };
  const { drawings, log } = play(plugin, [state(), { type: "settings", settings: { goal: 2 } }, state()], { settings: { goal: 1 } });
  expect(drawings.map((one) => one?.panel)).toEqual([[text('[{"goal":1},true,["goal"]]')], undefined, [text('[{"goal":2},true,["goal"]]')]]);
  // Freezing them changes no value, and LeafPeek can still hand over newer ones: the last drawing has the 2
  expect(log).toEqual(["TypeError: the settings are the player's: a plugin can only read them", expect.stringMatching(/^TypeError: /), expect.stringMatching(/^TypeError: /), "changed"]);
});

test("two functions that both fail are each told once, and a second line that fails with the same words too", () => {
  const none = undefined as unknown as { value: number };
  let turn = 0;
  const plugin: Plugin = (leafpeek) => {
    leafpeek.draw(() => { throw new Error("one"); });
    leafpeek.data(() => { throw new Error("two"); });
    leafpeek.report(() => { throw new Error("three"); });
    leafpeek.on("died", () => {
      turn += 1;
      if (turn < 3) return none.value;
      return none.value;
    });
  };
  const heads = ({ log }: { log: string[] }): string[] => log.filter((line) => !line.startsWith("    at "));
  const died = event("died");
  const words = "TypeError: Cannot read properties of undefined (reading 'value')";
  expect(heads(play(plugin, [...Array.from({ length: 50 }, (_, at) => state({}, { time: at })), died, died, died, { type: "goodbye" }], { development: true }))).toEqual([
    "Error: two", "Error: one", "Error: three", words, 'the same error again, 1 times, in on("died")', words, "the same error again, 49 times, in data", "the same error again, 49 times, in draw", "the same error again, 49 times, in report",
  ]);
  // One that goes on is counted once a minute
  expect(heads(play(plugin, [0, 30, 60, 90, 120].map((time) => state({}, { time }))))).toEqual(["Error: two", "Error: one", ...["data", "draw", "data", "draw"].map((from) => `the same error again, 2 times, in ${from}`)]);
});

test("data are asked before the panel, and a report last and only in development mode", () => {
  const asked: string[] = [];
  const plugin: Plugin = (leafpeek) => {
    leafpeek.report(() => { asked.push("report"); return { a: 1 }; });
    leafpeek.overview(() => { asked.push("overview"); return null; });
    leafpeek.draw(() => { asked.push("draw"); return []; });
    leafpeek.data(() => { asked.push("data"); return null; });
  };
  expect(play(plugin, [state()]).last?.data).toBeNull();
  expect(asked.splice(0)).toEqual(["data", "draw", "overview"]);
  expect(play(plugin, [state()], { development: true }).last).toMatchObject({ data: null, report: { a: 1 } });
  expect(asked).toEqual(["data", "draw", "overview", "report"]);
  // One that has none says so, since LeafPeek takes a report from the data where the field is missing. So does one that failed
  for (const report of [() => null, () => undefined, () => { throw new Error("no"); }]) {
    expect(play((leafpeek) => { leafpeek.data(() => ({ report: "a field of the plugin's own" })); leafpeek.report(report); }, [state()], { development: true }).last).toMatchObject({ report: null });
  }
  // An error in the data is told in the log alone
  const { last, log } = play((leafpeek) => { leafpeek.draw(() => [text("a")]); leafpeek.data(() => { throw new Error("no"); }); }, [state()]);
  expect([last, log[0]]).toEqual([{ type: "draw", shapes: [], panel: [text("a")], data: null }, "Error: no"]);
});

test("data are of the state that is drawn, also after a click", () => {
  const plugin: Plugin = (leafpeek) => {
    leafpeek.data(({ time, values }) => [time, values.level?.value]);
    leafpeek.draw(() => [{ type: "row", pieces: [{ button: "x", action: () => {} }] }]);
  };
  const { drawings, log } = play(plugin, [state({ level: 12 }, { time: 1 }), state({ level: 13 }, { time: 2 }), { type: "click", id: "x" }], { manifest: manifest("reads: []") });
  expect([drawings.map((drawing) => drawing?.data), log]).toEqual([[[1, 12], [2, 13], [2, 13]], []]);
});

test("the goodbye is over when the plugin's end is", async () => {
  const said: string[] = [];
  let saved = (): void => {};
  const plugin: Plugin = (leafpeek) => leafpeek.end(async () => { await new Promise<void>((done) => { saved = done; }); said.push("saved"); throw new Error("late"); });
  const running = new Running(plugin, { type: "hello" }, { where: "page", clock: { seconds: () => 0, date: () => "" }, log: (line) => said.push(line) });
  const over = running.receive({ type: "goodbye" });
  expect(running.receive({ type: "goodbye" })).toBe(over);
  expect(running.receive(state())).toBeNull();
  void over.then(() => said.push("over"));
  await Promise.resolve();
  expect(said).toEqual([]);
  saved();
  await over;
  expect(said.filter((line) => !line.startsWith("    at "))).toEqual(["saved", "Error: late", "over"]);
  await expect(new Running(() => {}, { type: "hello" }, { where: "page", clock: { seconds: () => 0, date: () => "" }, log: () => {} }).receive({ type: "goodbye" })).resolves.toBeNull();
});

test("a time that LeafPeek told becomes a date's seconds", () => {
  const found: unknown[] = [];
  let now = 1_000_000;
  const running = new Running((leafpeek) => {
    const ask = (time: number): void => { try { found.push(leafpeek.clock.secondsOf(time)); } catch (error) { found.push(String(error)); } };
    ask(1);
    leafpeek.on("died", ({ time }) => ask(time));
    leafpeek.draw(({ time }) => { ask(time - 2); return []; });
  }, { type: "hello" }, { where: "page", clock: { seconds: () => now, date: () => "" }, log: () => {} });
  const tell = (message: ToPlugin, at: number): void => { now = at; running.receive(message); };
  tell(event("died", {}, 10), 1_000_010);
  tell(state({}, { time: 20 }), 1_000_020);
  // The message was a little late: the same moment stays the same
  tell(state({}, { time: 20 }), 1_000_020.4);
  // The computer slept, during which LeafPeek's clock may stand still
  tell(state({}, { time: 21 }), 1_003_621);
  expect(found).toEqual(["Error: clock.secondsOf is of a time that LeafPeek told, and nothing has come from it yet", 1_000_010, 1_000_018, 1_000_018, 1_003_619]);
});

test("an event or a panel that the manifest does not name is told", () => {
  const start = (events: string[], kind: EventKind) => () => new Running((leafpeek) => leafpeek.on(kind, () => {}), { type: "hello" }, { where: "page", clock: { seconds: () => 0, date: () => "" }, manifest: { events, reads: [] }, log: () => {} });
  expect(start(["exp_received"], "died")).toThrow('leafpeek.on asks for "died", which the manifest does not name under "events". It names exp_received');
  expect(start([], "died")).toThrow("It names none");
  expect(start(["value_changed:map"], "value_changed:hp")).toThrow('asks for "value_changed:hp"');
  for (const [events, kind] of [[["died"], "died"], [["value_changed"], "value_changed:map"], [["value_changed:map"], "value_changed:map"], [["value_changed:map"], "value_changed"]] as const) expect(start([...events], kind)).not.toThrow();

  const shop: Plugin = (leafpeek) => leafpeek.draw(({ values }) => [text(`${values.level?.value} ${values.shop?.value}`)]);
  const reads = (...panels: string[]) => ({ manifest: manifest(`reads: [${panels.join(", ")}]`) });
  expect(play(shop, [state({ level: 3 })], reads("inventory")).log[0]).toBe('Error: the plugin never gets state.values.shop: the manifest does not name shop under "reads"');
  expect(play(shop, [state({ level: 3 })], reads("shop")).last?.panel).toEqual([text("3 undefined")]);
  expect(play(shop, [state()], { manifest: manifest("reads: all") }).log).toEqual([]);
  // What a test hands over beyond the manifest does not come
  const seen: unknown[] = [];
  const unread = ["shop", "inventory", "exp_text"].map((reader) => ({ reader, part: "x", code: "y", facts: {}, place: null }));
  play((leafpeek) => leafpeek.draw((given) => { seen.push(...Object.keys(given.values), ...given.unread.map(({ reader }) => reader)); return []; }), [state({ level: 3, shop: { own: [] } as never }, { unread })], reads("inventory"));
  expect(seen).toEqual(["level", "inventory", "exp_text"]);
});

test("a helper that looks at a panel which the manifest does not name is told by its name, once", () => {
  const plugin: Plugin = ({ draw, helpers }) => {
    const shop = new helpers.RememberedShop();
    draw((given) => { shop.follow(given); return []; });
  };
  const shop = { rows: [], first_row_visible: true, last_row_visible: true, covered: [] } as never;
  const messages = [1, 2].map((time) => state({ player_shop: shop }, { time }));
  expect(play(plugin, messages, { manifest: manifest("reads: [player_shop]") }).log).toEqual([
    'the helper RememberedShop looks at state.values.equipment_numbers, which the plugin never gets: the manifest does not name descriptions under "reads". Without it the helper knows less',
  ]);
  expect(play(plugin, messages, { manifest: manifest("reads: [player_shop, descriptions]") }).log).toEqual([]);
});

test("of a text for the log no more than its beginning is gone through, as long as it may be", () => {
  const lines: string[] = [];
  consoleFor((line) => lines.push(line)).log("\n".repeat(50_000_000));
  expect(lines.length).toBeLessThanOrEqual(100_001);
  const { log } = play((leafpeek) => { leafpeek.log("\n".repeat(50_000_000)); }, [state()]);
  expect(log.length).toBeLessThanOrEqual(100_001);
});
