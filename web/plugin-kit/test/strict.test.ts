// A wrong input is an error in plain words with its place, and never a wrong answer or nothing.
import { expect, test } from "vitest";
import type { LeafPeek, Plugin, State } from "../src/index.js";
import type { ToPlugin } from "../src/protocol.js";
import { type With, event, play, state } from "../src/testing.js";
import { given, manifest } from "./given.js";

const NOW = Date.parse("2026-01-01T12:00:00Z") / 1000; // the date of a test that names none
const notice = (text: unknown) => ({ type: "notice" as const, text: String(text) });
/** The first line of the log. A plugin's own list in `draw` comes from `list`. */
const said = (list: (leafpeek: LeafPeek, state: State) => unknown, messages: ToPlugin[] = [state()], how: With = {}, more: Plugin = () => {}): string | undefined =>
  play((leafpeek) => { leafpeek.draw((now) => list(leafpeek, now) as []); more(leafpeek); }, messages, how).log[0];

test("a misspelt setting, value or field of an event is an error that names the right one", () => {
  const how = { manifest: manifest("events: [exp_received, value_changed]", "reads: [player_shop]", "settings:", "  goal: {type: integer, default: 3, description: x}") };
  const ask = (does: (leafpeek: any, state: any) => unknown): string | undefined => said((leafpeek, now) => [notice(does(leafpeek, now))], undefined, how);
  expect(ask(({ settings }) => settings.gaol)).toBe('TypeError: there is no such setting; did you mean "goal"?');
  expect(ask((_, { values }) => values.player_shpo)).toBe('TypeError: state.values: there is no such value; did you mean "player_shop"?');
  expect(ask((_, { values }) => values.monsters)).toMatch(/^TypeError: state.values: there is no value of this name\. There are level, exp, /);
  // What every object of JavaScript has is no misspelt name
  expect(ask(({ settings }, { values }) => [`${settings}`, String(values), values.hasOwnProperty("level"), settings.toString()])).toBeUndefined();
  // One that was not read yet is no mistake
  expect(ask(({ settings }, { values }) => [settings.goal, values.player_shop, values.level, "gaol" in settings, "levl" in values])).toBeUndefined();
  const heard = (does: (data: any) => unknown): string | undefined => said(() => [], [event("exp_received", { amount: 4 }), event("value_changed", { old: null, new: { level: 4 } })], how, (leafpeek) => {
    leafpeek.on("exp_received", ({ data }) => { if (!("new" in data)) does({ exp: data }); });
    leafpeek.on("value_changed", ({ data }) => does({ change: data }));
  });
  expect(heard(({ exp }) => exp?.amuont)).toBe('TypeError: the event exp_received: there is no such field in its data; did you mean "amount"?');
  expect(heard(({ change }) => change?.new.levl)).toBe('TypeError: the event value_changed: there is no such value whose change is told; did you mean "level"?');
  expect(heard(({ exp, change }) => [exp?.party_bonus, change?.new.map, change?.old, change?.first])).toBeUndefined();
});

test("a test's misspelt names are errors", () => {
  const ask = { event, state, play } as unknown as Record<string, (...given: unknown[]) => unknown>;
  expect(() => ask.state({ levl: 3 })).toThrow('state: there is no value "levl". Did you mean "level"?');
  expect(() => ask.state({}, { tme: 3 })).toThrow('state\'s second argument: there is no field "tme". Did you mean "time"?');
  expect(() => ask.event("exp_recieved")).toThrow('event: there is no event "exp_recieved". Did you mean "exp_received"?');
  expect(() => ask.event("exp_received", { amuont: 3 })).toThrow('Did you mean "amount"?');
  expect(() => ask.event("value_changed", { new: { shop: 3 } })).toThrow("there is no value whose change is told of this name");
  expect(() => ask.event("value_changed:map")).toThrow("there is no event of this name");
  expect(() => ask.play(() => {}, [{ type: "clik", id: "a" }])).toThrow('a test\'s message: there is no type "clik". Did you mean "click"?');
  expect(() => ask.play(() => {}, [], { setings: {} })).toThrow('the third argument: there is no field "setings". Did you mean "settings"?');
});

test("leafpeek's functions are called while the plugin starts, and not later", () => {
  let calls = 0;
  const later = "is called after the plugin has started. Call it once, in the plugin's own function and not in one that is called later";
  expect(said(({ on }) => { on("died", () => { calls += 1; }); return []; }, [state(), event("died"), state()])).toBe(`Error: leafpeek.on ${later}`);
  expect(calls).toBe(0);
  expect(said(({ data }) => { data(() => 1); return []; })).toBe(`Error: leafpeek.data ${later}`);
  expect(() => play(({ on }) => on("diedd" as never, () => {}), [])).toThrow('leafpeek.on: there is no such event; did you mean "died"?');
  expect(() => play(({ on }) => on("session_ended" as never, () => {}), [])).toThrow("the event session_ended is now called stint_ended");
  expect(() => play(({ on }) => on("value_changed:shop" as never, () => {}), [])).toThrow("Look at any other in state.values");
});

test("one value's change is told only when that value is another one", () => {
  const told: string[] = [];
  const plugin: Plugin = ({ on }) => {
    for (const kind of ["value_changed", "value_changed:level", "value_changed:exp"] as const) on(kind, () => told.push(kind.replace("value_changed", "")));
  };
  play(plugin, [
    event("value_changed", { old: null, new: { level: 3, exp: 5 }, first: true }),
    event("value_changed", { old: { level: 3, exp: 5 }, new: { level: 3, exp: 9 } }),
    event("value_changed", { old: { level: 3, exp: 9 }, new: { level: null, exp: 9 } }),
  ]);
  expect(told).toEqual(["", ":level", ":exp", "", ":exp", "", ":level"]);
});

test("a time of the wrong clock is an error", () => {
  const at = [state({}, { time: 813 })];
  const wrong = "is a time of LeafPeek's own clock, and has to be in seconds since 1970";
  expect(said((_, { time }) => [{ type: "stat", label: "x", value: { time } }], at)).toContain(`item 1 of draw, value, time ${wrong}`);
  const points = (time: number) => [[NOW, 1], [time, 2]];
  expect(said((_, { time }) => [{ type: "chart", series: [{ name: "a", points: points(time) }] }], at)).toContain(`item 1 of draw, series 1, point 2 ${wrong}`);
  expect(said((_, { time }) => [{ type: "chart", series: [], band: { name: "a", points: [[time, 1, 2]] } }], at)).toContain(`band, point 1 ${wrong}`);
  expect(said((_, { time }) => [{ type: "chart", series: [], end: time }], at)).toContain(`end ${wrong}`);
  expect(said(({ clock }, { time }) => [{ type: "stat", label: "x", value: { time: clock.secondsOf(time) } }, { type: "chart", series: [{ name: "a", points: points(NOW) }], end: clock.seconds() }], at)).toBeUndefined();
  expect(said(({ clock }) => [notice(clock.secondsOf(clock.seconds()))], at)).toContain("This one is in seconds since 1970 already");
  expect(said(({ helpers, clock }) => [notice(helpers.covered.remember(null, [], [], clock.seconds()))], at)).toContain('the time that covered.remember takes is one since 1970');
  // Milliseconds are no seconds of either clock
  const wrongUnit = "is in milliseconds, as Date.now() gives it";
  const now = Date.parse("2026-12-30T10:00:00Z");
  expect(said(() => [{ type: "stat", label: "x", value: { time: now } }], at)).toBe(`RangeError: item 1 of draw, value, time ${wrongUnit}. LeafPeek has every time in seconds. Take clock.seconds(), or divide it by 1000`);
  expect(said(() => [{ type: "chart", series: [{ name: "a", points: points(now) }] }], at)).toContain(`point 2 ${wrongUnit}`);
  expect(said(() => [{ type: "chart", series: [], end: now }], at)).toContain(`end ${wrongUnit}`);
  for (const ask of [({ format }: LeafPeek) => format.clock(now, "UTC"), ({ clock }: LeafPeek) => clock.secondsOf(now), ({ helpers }: LeafPeek) => helpers.covered.remember(null, [], [], now), ({ helpers }: LeafPeek) => new helpers.RateTracker().add(now, 1)]) {
    expect(said((leafpeek) => [notice(ask(leafpeek))], at)).toContain(wrongUnit);
  }
  expect(said(({ format, limits }) => [notice(format.clock(limits.latest_time, "UTC"))], at)).toBeUndefined();
  // Where both clocks say the same, as in some answer books, none is the wrong one
  const both = { date: "1970-01-01T00:00:00Z" };
  expect(said(({ clock, format, helpers }, { time }) => [{ type: "stat", label: format.clock(time), value: { time: clock.secondsOf(time) } }, notice(helpers.covered.remember(null, [], [], time).places.length)], at, both)).toBeUndefined();
});

test("a copy can be made of a state, of the settings and of an event", () => {
  const copies: any[] = [];
  const { log } = play(({ draw, on, settings }) => {
    on("died", (one) => { copies.push(structuredClone(one)); });
    draw((now) => { copies.push(structuredClone(now), structuredClone(settings), JSON.parse(JSON.stringify(now)), { ...settings }); return []; });
  }, [event("died", { exp_lost: 4 }), state({ level: 3 })], { settings: { goal: 5 } });
  expect(log).toEqual([]);
  const [died, now, settings, written, spread] = copies;
  expect([died.data, now.values.level.value, settings, written.values.level.value, spread]).toEqual([{ exp_lost: 4 }, 3, { goal: 5 }, 3, { goal: 5 }]);
  expect(now.values.levl).toBeUndefined(); // an ordinary object
});

test("what the player uses never goes nowhere", () => {
  const input = { type: "input", id: "i", button: "Save" }, table = { type: "table", columns: ["a"], rows: [], id: "t", total: 5, offset: 0 };
  const clicked: Plugin = (leafpeek) => leafpeek.clicked(() => {});
  for (const more of [undefined, clicked]) {
    expect(said(() => [input], undefined, {}, more)).toBe('TypeError: item 1 of draw: an input needs an "action", which gets what was typed: `action: (text) => search(text)`');
    expect(said(() => [table], undefined, {}, more)).toContain('item 1 of draw: a table with an id needs a "page"');
  }
  const nowhere = `a click on it would go nowhere. Give it an "action", or the plugin a function for all clicks, with leafpeek.clicked`;
  for (const [list, place] of [
    [{ type: "row", pieces: [{ button: "x", id: "i" }] }, "item 1 of draw, piece 1"],
    [{ type: "stat", label: "x", value: { button: { text: "x", id: "i" } } }, "item 1 of draw, value, button"],
    [{ type: "table", columns: ["a"], rows: [{ cells: ["1"], id: "i" }] }, "item 1 of draw, row 1"],
    [{ type: "chips", choices: [{ id: "a", text: "A" }] }, "item 1 of draw"],
  ] as const) {
    expect(said(() => [list])).toBe(`TypeError: ${place}: ${nowhere}`);
    expect(said(() => [list], undefined, {}, clicked)).toBeUndefined();
  }
  expect(said(() => [{ type: "table", columns: ["a"], rows: [{ cells: ["1"], id: "i", detail: [notice("x")] }] }])).toBeUndefined();
});

test("a function on something that cannot have one says what cannot", () => {
  const action = (): void => {};
  for (const [list, what] of [
    [{ ...notice("x"), action }, "item 1 of draw: a notice cannot be clicked"],
    [{ type: "stat", label: "x", value: "1", action }, "item 1 of draw: a stat cannot be clicked"],
    [{ shape: "outline", x: 1, y: 2, width: 3, height: 4, action }, "item 1 of draw: an outline cannot be clicked"],
    [{ type: "row", pieces: [{ text: "x", action }] }, "item 1 of draw, piece 1: a text cannot be clicked"],
    [{ type: "stat", label: "x", value: { number: 5, action } }, "item 1 of draw, value: this cannot be clicked"],
    [{ type: "MadeUpPlayer", action }, "item 1 of draw: this cannot be clicked"],
  ] as const) expect(said(() => [list])).toBe(`TypeError: ${what}. An "action" stands beside the text of a button, in a table's row, or in chips or an input`);
});

test("no error of the kit says what a plugin gave where it can be a player's name", () => {
  const name = "MadeUpPlayer";
  const { items } = given("items");
  const { log } = play(({ draw, data }) => {
    data(() => ({ [name]: () => 1 }));
    draw(() => [{ ...notice("x"), when: { [name]: () => true } } as never]);
  }, [state()]);
  expect(log.filter((line) => !line.startsWith("    at "))).toEqual(["TypeError: data, field 1 is a function", "TypeError: item 1 of draw, when, group 1 is a function"]);
  expect(said(() => [{ type: name, action: () => {} }])).not.toContain(name);
  for (const ask of [() => items.straight([name] as never), () => items.named("Leaf", name as never), () => items.lookAlikes("Leaf", name as never)]) {
    let text = "";
    try { ask(); } catch (error) { text = String(error); }
    expect(text).toMatch(/^TypeError: /);
    expect(text).not.toContain(name);
  }
  expect(said((_, { values }) => [notice((values as any)[name])])).not.toContain(name);
});

test("no text that a plugin puts as a key gets into the log", () => {
  const name = "MadeUpPlayer";
  const bad: unknown[] = [NaN, () => 1, 5n, Promise.resolve(1), new Map(), { [name]: NaN }, [{ [name]: () => 1 }]];
  const spots: ((its: object) => unknown)[] = [
    (its) => ({ ...notice("x"), ...its }), (its) => its, (its) => ({ type: "stat", label: "x", value: its }), (its) => ({ type: "stat", label: "x", value: { number: 1, ...its } }),
    (its) => ({ type: "stat", label: "x", value: { button: { text: "x", ...its } } }), (its) => ({ type: "row", pieces: [its] }), (its) => ({ type: "row", pieces: [{ button: "x", ...its }] }),
    (its) => ({ type: "pairs", pairs: its }), (its) => ({ type: "pairs", pairs: [{ label: "x", value: "y", ...its }] }), (its) => ({ type: "table", columns: ["a"], rows: [{ cells: [its], ...its }] }),
    (its) => ({ type: "section", title: "x", parts: [{ ...notice("x"), ...its }] }), (its) => ({ type: "chart", series: [{ name: "a", points: [], ...its }], band: its, clip: its }), (its) => ({ type: "chips", choices: [its], action: () => {} }),
    (its) => ({ ...notice("x"), when: its }), (its) => ({ shape: "line", ...its, follows: its }),
  ];
  let tried = 0;
  for (const spot of spots) {
    for (const value of bad) {
      const list = [spot({ [name]: value })];
      const { log, last } = play((leafpeek) => { leafpeek.draw(() => list as []); leafpeek.webPanel(() => list as []); leafpeek.data(() => list); leafpeek.report(() => list); leafpeek.clicked(() => {}); }, [state()], { development: true });
      const lines = log.filter((line) => !line.startsWith("LeafPeek would refuse")); // that is said by the function for tests, and to the developer alone
      expect(lines.length).toBeGreaterThan(0);
      expect(lines.join("\n")).not.toContain(name);
      expect(JSON.stringify(last)).not.toContain(name);
      tried += 1;
    }
  }
  expect(tried).toBe(spots.length * bad.length);
  expect(said(() => [{ type: "stat", label: "x", value: { number: 1, [name]: NaN } }])).toBe("TypeError: item 1 of draw, value, field 2 is NaN");
  // As a name that is asked for, also where it is nearly a right one
  for (const wrong of [name, "Levela", "goalie"]) {
    const asks: ((leafpeek: any, now: any) => unknown)[] = [
      ({ settings }) => settings[wrong], (_, now) => now[wrong], (_, now) => now.values[wrong], (_, now) => now.values.level[wrong], (_, now) => now.areas[wrong], (leafpeek) => leafpeek[wrong], ({ helpers }, now) => helpers.lookedAt(now, wrong),
      ({ helpers }) => new helpers.RateTracker({ [wrong]: 1 }), ({ helpers }) => new helpers.Presence(0, { [wrong]: 1 }), ({ helpers }) => helpers.covered.unmoved(null, [], [], { [wrong]: 1 }), ({ on }) => on(wrong, () => {}), ({ on }) => on(`value_changed:${wrong}`, () => {}),
    ];
    for (const ask of asks) {
      const line = said((leafpeek, now) => [notice(ask(leafpeek, now))], [state({ level: 3 })], { settings: { goal: 1 } });
      expect(line, String(ask)).toMatch(/^\w*Error: /);
      expect(line).not.toContain(wrong);
    }
    expect(() => play(({ on }) => on(wrong as never, () => {}), [])).toThrow(expect.objectContaining({ message: expect.not.stringContaining(wrong) }));
  }
});

test("a drawing without data is one with none", () => {
  expect(play(({ draw }) => draw(() => [notice("x")]), [state()]).log).toEqual([]);
});

test("the helpers refuse what they can tell to be wrong", () => {
  const { helpers } = given();
  const { RateTracker, Stretches, Presence, ShopSlots, RememberedShop, covered, slotOf, lookedAt, hoveredPoints, whereaboutsInWords, sameName, compareLetters } = helpers as unknown as Record<string, any>;
  const now = (state({ level: 3 }) as unknown as State);
  const twice = new RateTracker();
  twice.add(100_000, 40);
  for (const [ask, why] of [
    [() => new RateTracker(5), "new RateTracker takes an object, { minutes: 10 }, and not a number"],
    [() => new RateTracker({ minute: 5 }), 'new RateTracker: there is no such field; did you mean "minutes"?'],
    [() => new RateTracker({ minutes: 0 }), "the minutes of a RateTracker have to be more than 0"],
    [() => new RateTracker({ minutes: "5" }), "the minutes of a RateTracker has to be a number, and not a text"],
    [() => new RateTracker({ leftOut: [] }), "the leftOut of a RateTracker has to be a Stretches"],
    [() => new RateTracker().add(NOW, 5), "the time, which RateTracker.add takes first, is a time since 1970"],
    [() => new RateTracker().add(5), "the amount, which RateTracker.add takes second, has to be a number, and not undefined"],
    [() => twice.add(50, 100), "RateTracker.add got a time more than a day before the last one. It takes the time first and then the amount"],
    [() => new RateTracker().perHour(NOW), "the time that RateTracker.perHour takes is a time since 1970"],
    [() => new RateTracker().skip(1, NOW), "is a time since 1970"],
    [() => new Stretches().begin(50), 'the reason, which Stretches.begin takes first, such as "pause", has to be a text, and not a number'],
    [() => new Stretches().begin("pause"), "the time, which Stretches.begin takes second, has to be a time in seconds, such as a state's or an event's \"time\", and not undefined"],
    [() => new Stretches().end(50), "the reason, which Stretches.end takes first"],
    [() => new Stretches().seconds(0, NOW), "is a time since 1970"],
    [() => new Presence({ awayAfter: 10 }), 'the time, which new Presence takes first, has to be a time in seconds, such as a state\'s or an event\'s "time", and not an object'],
    [() => new Presence(NOW), "is a time since 1970"],
    [() => new Presence(0, 300), "new Presence takes an object, { awayAfter: 300 }, after the time, and not a number"],
    [() => new Presence(0, { awayAfter: -1 }), "the awayAfter of a Presence has to be more than 0 seconds"],
    [() => { new Presence(0).awayAfter = 0; }, "the awayAfter of a Presence has to be more than 0 seconds"],
    [() => { new Presence(0).awayAfter = "5" as never; }, "the awayAfter of a Presence has to be a number, and not a text"],
    [() => { new Presence(0).awayAfter = NaN; }, "the awayAfter of a Presence"],
    [() => new Presence(0).hear("exp_received"), "Presence.hear takes the whole event that on gives, and not a text"],
    [() => new Presence(0).see(now.values), "Presence.see takes the whole state that draw gets, and not a part of it"],
    [() => new Presence(0).sign("a click", 5), "the time, which Presence.sign takes first"],
    [() => slotOf(3, 2), "slotOf takes a spot first, as ShopSlots.spot(at) gives it, and not a number"],
    [() => slotOf(undefined, 2), "and not undefined"],
    [() => slotOf({ page: "top", row: 0 }, "2"), "the number of pages, which slotOf takes second, has to be a number, and not a text"],
    [() => new ShopSlots().follow({ rows: [] }), "ShopSlots.follow takes the whole state"],
    [() => new ShopSlots().take({}), "ShopSlots.take takes the value of a player_shop, with its rows, and not another object"],
    [() => new ShopSlots().rowText("1"), "the row, from 0, that ShopSlots takes has to be a number, and not a text"],
    [() => new RememberedShop((name: string) => name), "new RememberedShop takes an object, { isItem: (name) => … }, and not a function"],
    [() => new RememberedShop({ isItem: true }), "the isItem of a RememberedShop has to be a function"],
    [() => new RememberedShop().follow(null), "RememberedShop.follow takes the whole state that draw gets, and not null"],
    [() => lookedAt(now, "levl"), 'lookedAt: there is no such value; did you mean "level"?'],
    [() => covered.remember([], [], [], 5), "the memory, which covered takes first, has to be null"],
    [() => covered.remember(null, "use", [], 5), "the key, which covered takes second, such as [tab], has to be a list, and not a text"],
    [() => covered.remember(null, [], [{ name: "x" }], 5), "each place of the list that covered takes has to be { entry, place }, and not another object"],
    [() => covered.remember(null, [], []), "the time that covered.remember takes has to be a number, and not undefined"],
    [() => covered.unmoved(null, [], [], { shift: [1] }), 'there is no such field; did you mean "shifts"?'],
    [() => hoveredPoints(null), "hoveredPoints takes the place of a description, which is a list of four numbers, and not null"],
    [() => whereaboutsInWords({}), "whereaboutsInWords takes the data of an event whereabouts_changed, and not another object"],
    [() => sameName({ value: "Bob" }, "Bob"), "each name that sameName takes has to be a text, and not an object"],
    [() => compareLetters(null, []), "the name, which compareLetters takes first, has to be a text, and not null"],
    [() => compareLetters("Ann", ["a"]), "one of the letters is no pair of a letter and its column, but a text"],
  ] as [() => unknown, string][]) expect(ask, why).toThrow(why);
});
