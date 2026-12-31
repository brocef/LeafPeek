// A misspelt name in anything that LeafPeek gives is an error, and what can be missing by its nature is none. The names are held here to what the core sends (test/answers/states.ts).
import assert from "node:assert";
import { deepStrictEqual } from "node:assert/strict";
import { format, inspect } from "node:util";
import { expect, test } from "vitest";
import type { Event, LeafPeek, State } from "../src/index.js";
import type { ToPlugin } from "../src/protocol.js";
import { event, play, state } from "../src/testing.js";
import { MESSAGES } from "./answers/states.js";
import { given } from "./given.js";

const NOBODY = "MadeUpPlayer";
const isObject = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null && !Array.isArray(value);
/** What a plugin is given of these messages. */
function seen(messages: ToPlugin[]): { states: State[]; events: Event[] } {
  const [states, events]: [State[], Event[]] = [[], []];
  const { log } = play(({ draw, on }) => {
    draw((now) => { states.push(now); return []; });
    for (const kind of ["level_up", "value_changed", "events_dropped", "exp_received", "problem"] as const) on(kind, (one) => events.push(one));
  }, messages);
  expect(log).toEqual([]);
  return { states, events };
}
const SENT = MESSAGES.filter(({ type }) => type === "state" || type === "now" || type === "event");

test("each object of a state and an event knows the fields that the core sends, and no other", () => {
  const { states, events } = seen(SENT);
  const sent = new Map<string, Set<string>>(), known = new Map<string, string>();
  const walk = (value: unknown, path: string): void => {
    if (Array.isArray(value)) for (const one of value) walk(one, `${path}[]`);
    if (!isObject(value) || path.endsWith(".facts")) return; // the facts are others for each code
    sent.set(path, new Set([...(sent.get(path) ?? []), ...Object.keys(value)]));
    try {
      void value[NOBODY];
      known.set(path, "takes any name");
    } catch (error) {
      known.set(path, /^TypeError: .* of this name\. There are (.*)$/.exec(String(error))?.[1] ?? String(error));
    }
    for (const [name, one] of Object.entries(value)) walk(one, `${path}.${name}`);
  };
  for (const one of states) walk(one, "state");
  for (const one of events) walk(one, "event");
  expect(sent.size).toBeGreaterThan(40);
  for (const [path, fields] of sent) {
    if (path === "state") fields.delete("type"); // the message's own
    if (path === "state.areas") expect(known.get(path)?.split(", "), path).toEqual(expect.arrayContaining([...fields]));
    else expect(known.get(path)?.split(", ").sort(), path).toEqual([...fields].sort());
  }
});

test("a misspelt name is an error at any depth, and says the right one", () => {
  const { states: [now], events: [up, change] } = seen([...SENT, event("value_changed", { old: null, new: { map: { id: 1, name: "Hut", street: "Road", region: "Other", town: false } } })]);
  const ask = now as any, [level, map] = [up as any, change as any];
  for (const [does, why] of [
    [() => ask.vales, 'the state: there is no such field; did you mean "values"?'],
    [() => ask.areas.player_shpo, 'state.areas: there is no such area; did you mean "player_shop"?'],
    [() => ask.areas.shop.heigth, 'an area: there is no such field; did you mean "height"?'],
    [() => ask.values.level.vale, 'state.values.level: there is no such field; did you mean "value"?'],
    [() => ask.values.player_shop.value.titel, 'the value of player_shop: there is no such field; did you mean "title"?'],
    [() => ask.values.player_shop.value.rows[0].pirce, 'a row of a player\'s shop: there is no such field; did you mean "price"?'],
    [() => ask.values.descriptions.value[0].equipment.stats[0].totl, 'a stat: there is no such field; did you mean "total"?'],
    [() => ask.unread[0].plaec, 'an entry of state.unread: there is no such field; did you mean "place"?'],
    [() => level.tiem, 'an event: there is no such field; did you mean "time"?'],
    [() => level.data.odl, 'the event level_up: there is no such field in its data; did you mean "old"?'],
    [() => map.data.new.map.nmae, 'a map: there is no such field; did you mean "name"?'],
    [() => event("events_dropped") && (seen([event("events_dropped", { kinds: { died: 3 } })]).events[0] as any).data.kinds.revivd, "did you mean \"revived\"?"],
  ] as [() => unknown, string][]) expect(does, why).toThrow(why);
});

test("what can be missing by its nature is undefined, and what a newer LeafPeek has besides can be read", () => {
  const { states: [none, title, newer], events: [problem, received] } = seen([
    state(), state({ map: { street: "Hidden Street", name: "A Cave", ids: [1, 2], id: null } }),
    { ...state({ level: 3 }), weather: "rain", areas: { sky: { x: 1, y: 2, width: 3, height: 4, reason: "", scale: 1, colour: "blue" } } } as never,
    event("problem", { text: "x" }), { type: "event", event: { kind: "exp_received", stint: 1, time: 1, sequence: 1, data: { amount: 4, party_bonus: false, double: true }, from: "x" } } as never,
  ]) as unknown as { states: any[]; events: any[] };
  expect([none.values.level, none.values.player_shop, none.areas.player_shop, none.look, title.values.map.value.region, "region" in title.values.map.value, problem.data.panel]).toEqual([undefined, undefined, undefined, undefined, undefined, false, undefined]);
  expect([newer.weather, newer.areas.sky.colour, received.data.double, received.from, "double" in received.data, "triple" in received.data]).toEqual(["rain", "blue", true, "x", true, false]);
  expect(newer.areas.sky.reason).toBe("");
});

test("what the kit itself gives, the tables' records and the helpers' answers know their names too", () => {
  const found: string[] = [];
  const leafpeek = given("items", "equipment", "maps") as any;
  const { items, equipment, maps, helpers } = leafpeek;
  const presence = new helpers.Presence(0);
  const slots = new helpers.ShopSlots();
  slots.take({ rows: [], first_row_visible: true, last_row_visible: true });
  const cap = equipment.of("Brown Skullcap")[0];
  for (const ask of [
    () => leafpeek.setings, () => leafpeek.format.prise, () => leafpeek.limits.lettres, () => leafpeek.look.tones.goood, () => leafpeek.clock.secnds, () => leafpeek.helpers.RateTraker, () => leafpeek.helpers.shopWindow.firstRow.widht,
    () => items.named("Red Potion").npc_prise, () => cap.slotz, () => cap.stats["Weapon Def"], () => equipment.scrollsFor(105)[0].succes, () => maps.titled("Victoria Road", "Henesys")[0].nmae, () => leafpeek.room([]).lettres,
    () => presence.sign(5, "a click").awya, () => slots.spot(0).pgae, () => helpers.slotOf(slots.spot(0), 1).certian, () => helpers.covered.remember(null, [], [], 5).memry, () => helpers.compareLetters("Ann", []).agre,
  ]) try { found.push(String(ask())); } catch (error) { found.push(/did you mean "(.*)"\?$/.exec(String(error))?.[1] ?? String(error)); }
  expect(found).toEqual(["settings", "price", "letters", "good", "seconds", "RateTracker", "width", "npc_price", "slots", "Weapon Def.", "success", "name", "letters", "away", "page", "certain", "memory", "agree"]);
  // A stat that this piece alone does not have
  const missing = equipment.statNames.find((name: string) => !(name in cap.stats));
  expect(cap.stats[missing]).toBeUndefined();
});

test("Node and vitest can print and compare what a plugin is given", () => {
  let kept: [LeafPeek["settings"], State, Event] | undefined;
  play(({ on, draw, settings }) => { let last: Event; on("exp_received", (one) => { last = one; }); draw((now) => { kept = [settings, now, last]; return []; }); }, [event("exp_received", { amount: 4 }), state({ level: 3 })], { settings: { goal: 5 } });
  const [settings, now, one] = kept ?? assert.fail();
  const lines: string[] = [];
  const log = (...said: unknown[]): void => { lines.push(format(...said)); }; // as console.log makes its lines
  for (const [what, same, other, word] of [[settings, { goal: 5 }, { goal: 6 }, "goal: 5"], [now, structuredClone(now), {}, "read_at: 0"], [now.values, structuredClone(now.values), { level: 4 }, "value: 3"], [one.data, { amount: 4 }, { amount: 5 }, "amount: 4"]] as const) {
    log(what);
    expect(lines.at(-1)).toContain(word);
    expect(inspect(what, { showHidden: true, getters: true, depth: 9 })).toContain(word);
    for (const pattern of ["%s", "%o", "%O", "%j"]) expect(() => log(pattern, what)).not.toThrow();
    assert.deepEqual(what, same);
    deepStrictEqual(what, same);
    expect(what).toEqual(same);
    expect(what).toStrictEqual(same);
    // A comparison that fails says so, and not something of a misspelt name
    expect(() => assert.deepEqual(what, other)).toThrow(/^Expected values to be loosely deep-equal/);
    expect(() => deepStrictEqual(what, other)).toThrow(/^Expected values to be strictly deep-equal/);
    expect(() => assert.equal(what, 5)).toThrow(assert.AssertionError);
    expect(() => expect(what).toEqual({ ...other, more: 1 })).toThrow(/to deeply equal/);
    expect(() => expect(what).toMatchObject({ more: 1 })).toThrow(/to match object/);
    expect(() => expect(what).toBe({})).toThrow(/to be/);
    // What a snapshot of vitest's asks for, and Jest
    for (const name of ["$$typeof", "nodeType", "tagName", "hasAttribute", "@@__IMMUTABLE_ITERABLE__@@", "_isMockFunction", "asymmetricMatch", "toJSON", "then", "href"]) expect((what as Record<string, unknown>)[name]).toBeUndefined();
  }
});

test("a drawing may hold what LeafPeek gave", () => {
  const { last, log } = play(({ draw, data }) => {
    let kept: unknown = null;
    data(() => kept);
    draw((now) => { kept = [now.values, now.areas]; return [{ type: "stat", label: "x", value: now.values.level as never }]; });
  }, [state({ level: 3 }), state({ level: 3 })]);
  expect(last?.data).toEqual([{ level: { value: 3, read_at: 0, visible: true } }, {}]);
  expect(log[0]).toMatch(/^LeafPeek would refuse this drawing\. panel 1, stat, value: it has a field "value"/);
});
