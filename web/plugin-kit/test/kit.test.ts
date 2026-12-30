import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { dateOf } from "../src/clock.js";
import { LIMITS, type Plugin, manifestOf } from "../src/index.js";
import type { ToPlugin } from "../src/messages.js";
import { event, play, state } from "../src/testing.js";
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
  // An id that is used in another way than its element is
  const { drawings, log } = play(plugin, [...messages, { type: "input", id: "Reset", text: "x" }, click("search")]);
  expect(used).toEqual(["reset", "again", "open", ["chosen", "b"], ["typed", "opal"], ["page", 5], "row", ["clicked", "plain"], ["clicked", "gone"], ["clicked", "search"]]);
  expect(log).toEqual([]);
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
  const { drawings } = play(plugin, [event("exp_received"), click("x"), state({ level: 3 }), event("exp_received"), { type: "settings", settings: { word: "new" } }, { type: "handed", data: 1 },
    { type: "something new" } as unknown as ToPlugin, { type: "goodbye" }, state()], { settings: { word: "old" } });
  expect(drawings.map((one) => one && (one.panel[0] as ReturnType<typeof text>).pieces[0].text)).toEqual([null, null, "1 3 old", null, null, "2 3 new", null, null, null]);
});

test("the plugin is told what it asked for", () => {
  const told: unknown[] = [];
  const plugin: Plugin = (leafpeek) => {
    told.push(leafpeek.where, leafpeek.version, leafpeek.clock.seconds(), leafpeek.clock.date(), leafpeek.limits.most_letters);
    leafpeek.on("value_changed", ({ data }) => told.push(["any", data.new]));
    leafpeek.on("value_changed:map", () => told.push("map"));
    leafpeek.handed((data) => told.push(["handed", data]));
    leafpeek.settingsChanged((settings) => told.push(["settings", settings, leafpeek.settings === settings, Object.isFrozen(settings)]));
    leafpeek.end(() => told.push(["end", leafpeek.clock.seconds()]));
    leafpeek.log("one\ntwo");
  };
  const { log } = play(plugin, [{ type: "hello", leafpeek: "0.5.0" }, event("value_changed", { old: {}, new: { map: null } }), event("value_changed", { old: {}, new: { hp: 1 } }),
    { type: "handed", data: { a: 1 } }, { type: "settings", settings: { a: 2 } }, state({}, { time: 7 }), { type: "goodbye" }, { type: "goodbye" }], { where: "program", date: "2026-12-29T10:00:00+01:00", seconds: 5 });
  expect(told).toEqual(["program", "0.5.0", 5, "2026-12-29T10:00:00+01:00", 20_000, ["any", { map: null }], "map", ["any", { hp: 1 }], ["handed", { a: 1 }], ["settings", { a: 2 }, true, true], ["end", 7]]);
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
  }, [state()]);
  const row = { type: "row", pieces: [{ button: "Pause", id: "Pause" }] };
  expect(last).toEqual({ type: "draw", shapes: [{ shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 }], panel: [row], web_panel: [text("page")], overview: [row], data: { kills: 1, report: { code: "a" } } });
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
    [[{ type: "table", columns: ["x"], rows: [{ cells: ["1"] }, { cells: [{ number: NaN }] }] }], "TypeError: item 1 of draw, rows 2, cells 1, number is NaN"],
    [[{ type: "stat", label: "x", value: () => 1 }], "TypeError: item 1 of draw, value is a function"],
    [[{ type: "stat", label: "x", value: new Own() }], "TypeError: item 1 of draw, value is a Own, and not a plain object"],
    [[{ type: "table", columns: [undefined], rows: [] }], "TypeError: item 1 of draw, columns 1 is undefined"],
    [[{ type: "row", pieces: [{ button: "x", action: "reset" }] }], "TypeError: item 1 of draw, pieces 1: what it has to call is not a function"],
    [[{ type: "table", columns: ["x"], rows: [{ cells: ["1"], action: () => {} }] }], "TypeError: item 1 of draw, rows 1 has a function to call, and needs an id for it"],
    [[{ type: "input", button: "x", action: () => {} }], "TypeError: item 1 of draw has a function to call, and needs an id for it"],
    [[{ type: "table", columns: [], rows: [], action: () => {} }], `TypeError: item 1 of draw: a table has a "page" to call, and its rows an "action"`],
    [[{ type: "chips", choices: [], page: () => {} }], `TypeError: item 1 of draw: only a table has a "page" to call`],
    [[{ type: "row", pieces: [{ button: "x", id: "a" }, { button: "a", action: () => {} }] }], `Error: two things have the id "a"`],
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
  expect(last?.web_panel).toEqual([{ type: "row", pieces: [{ text: `Error: two things have the id "Go"` }], wrap: true, tone: "bad" }]);
  expect(last?.overview).toEqual([{ type: "row", pieces: [{ text: expect.stringContaining(`the id "Go" would do something else here`) }], wrap: true, tone: "bad" }]);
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
  expect([...long]).toHaveLength(LIMITS.longest_text);
  expect(errorFor(`${"a ".repeat(240)}/made/up/${"b".repeat(50)}`)).toBe(`Error: ${"a ".repeat(240)}…`);
});

test("an error in any other function goes into the log, once, and the plugin goes on", async () => {
  let calls = 0;
  const plugin: Plugin = (leafpeek) => {
    leafpeek.on("died", () => { calls += 1; throw new Error("same"); });
    leafpeek.on("died", () => { calls += 1; });
    leafpeek.on("revived", async () => { throw new Error("later"); });
  };
  const died = event("died");
  const { log } = play(plugin, [died, died, died, state({}, { time: 100 }), died, event("revived"), { type: "goodbye" }]);
  expect(calls).toBe(8);
  await new Promise<void>((done) => queueMicrotask(done));
  expect(log.filter((line) => !line.startsWith("    at "))).toEqual(["Error: same", "the same error again, 3 times", "Error: later"]);
  expect(log[1]).toContain("    at ");
});

test("a plugin that cannot start says why", () => {
  const start = (plugin: unknown) => () => play(plugin as Plugin, [state()]);
  expect(start({})).toThrow("gives no function as its default");
  expect(start(async () => { throw new Error("x"); })).toThrow("is async");
  expect(start(() => { throw new Error("its own"); })).toThrow("its own");
  expect(start((leafpeek: Parameters<Plugin>[0]) => { leafpeek.draw(() => []); leafpeek.draw(() => []); })).toThrow("leafpeek.draw was given a function already");
  expect(start((leafpeek: Parameters<Plugin>[0]) => leafpeek.draw([] as never))).toThrow("leafpeek.draw takes a function");
  expect(start((leafpeek: Parameters<Plugin>[0]) => leafpeek.on("died", undefined as never))).toThrow("the kind of an event and a function");
});

test("the plugin with every part shows them all, and answers", () => {
  const { drawings, log } = play(everyPart, [state(), { type: "input", id: "search", text: "Item 11" }, { type: "page", id: "listings", offset: 50 }, click("large"), click("Reset")]);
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
