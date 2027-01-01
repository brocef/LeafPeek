// What the Progression Tracker's answer book does not say. The books of its counting rule and of the whole plugin are in progression-tracker-bag.test.ts and books.test.ts.
import { readFileSync } from "node:fs";
import type { Area, Description, Slot } from "@leafpeek/plugin-kit";
import { type Draw, type ToPlugin, event, playInTurn, state, tableTexts } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import tracker from "../progression_tracker/index.js";
import { isKept } from "../progression_tracker/kept.js";
import { TABS } from "../progression_tracker/looks.js";
import { ASKS, ASKS_AGAIN, ASKS_AGAIN_SHORT, ASKS_SHORT, named } from "../progression_tracker/panel.js";
import { duration, grouped, groupedWhole, inMinutes, rounded } from "../progression_tracker/texts.js";

const read = (path: string): string => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
const given = { manifest: read("plugins/progression_tracker/plugin.yaml"), tables: tableTexts(["items"], (file) => read(`leafpeek/tables/${file}`)), where: "program" as const };
const click = (id: string): ToPlugin => ({ type: "click", id });
/** All texts of the panel. */
const panelOf = (drawing: Draw | null | undefined): string => JSON.stringify(drawing?.panel);

describe("texts", () => {
  test("numbers have commas, and a half goes to the even neighbour", () => {
    expect([0, 999, 1000, -1000, -999, 1_234_567].map(grouped)).toEqual(["0", "999", "1,000", "-1,000", "-999", "1,234,567"]);
    expect([0.5, 1.5, 2.5, 999.5, 1000.5, -0.4, 1234567.89].map(groupedWhole)).toEqual(["0", "2", "2", "1,000", "1,000", "-0", "1,234,568"]);
    expect([0.5, 1.5, -0.5, -1.5, 59.4].map(rounded)).toEqual([0, 2, 0, -2, 59]);
  });

  test("lengths of time go down to the whole second, also below 0", () => {
    expect([0, 59.999, 60, 3599.99, 3600, 7325].map(duration)).toEqual(["0 min 00 s", "0 min 59 s", "1 min 00 s", "59 min 59 s", "1 h 00 min", "2 h 02 min"]);
    expect([-0.5, 179.99999999999997].map(duration)).toEqual(["-1 min 59 s", "2 min 59 s"]);
    expect([0, 119.9, 3599.99, 3661].map(inMinutes)).toEqual(["0 min", "1 min", "59 min", "1 h 01 min"]);
  });

  test("the requests name the tabs", () => {
    for (const text of [ASKS, ASKS_AGAIN, ASKS_SHORT, ASKS_AGAIN_SHORT]) expect(text).toContain(named(TABS));
    expect([named(["use"]), named(["equip", "use"])]).toEqual(["use", "equip and use"]);
  });
});

test.each([["9223372036854774784", true], ["-9.223372036854774e18", true], ["9223372036854775808", false], ["-1e19", false], ["1e300", false], ["1e999", false]])("a kept session of %s seconds may be used: %s", (seconds, right) => {
  expect(isKept(JSON.parse(`{"started": "", "seconds": ${seconds}, "exp": 0, "exp_lost": 0, "mesos": 0, "items": []}`))).toBe(right);
});

test("whole numbers that JavaScript cannot tell apart are refused in a kept session, and not changed", () => {
  const kept = { started: "", seconds: 0, exp: 0, exp_lost: 0, mesos: 0, items: [] as object[] }, [last, beyond] = [2 ** 53 - 1, 2 ** 53];
  expect([isKept({ ...kept, mesos: last }), isKept({ ...kept, mesos: beyond }), isKept({ ...kept, exp: last, exp_lost: -1 }), isKept({ ...kept, items: [{ name: "Leaf", count: beyond }] })]).toEqual([true, false, false, false]);
});

/** Each alone is wrong. A loss that is no number, such as null, would come out of the subtraction as a whole number all the same. */
test.each([{ items: [{ name: "Leaf", count: 1, tabs: [{ tab: "etc" }] }] }, { exp_lost: null }, { exp_lost: "5" }, { exp_lost: 0.5, exp: 10.5 }])("a kept session with %j is refused", (wrong) => {
  const kept = { started: "", seconds: 0, exp: 10, exp_lost: 0, mesos: 0, items: [{ name: "Leaf", count: 1, tabs: [{ tab: "etc", count: 1 }] }] };
  expect([isKept(kept), isKept({ ...kept, ...wrong })]).toEqual([true, false]);
});

const area = (reason: string): Area => ({ x: 10, y: 50, width: 190, height: 280, reason, scale: 1 });
/** The whole of a tab that holds so many of one thing and nothing else. */
function inventory(tab: "use" | "etc", name: string, count: number) {
  const empty: Slot = { name: null, count: null, id: null, empty: true, place: null, covered: null, could_be: [] };
  return { inventory: { tab, slots: Array.from({ length: 30 }, (_, at) => (at === 3 ? { ...empty, name, count, empty: false } : empty)), mesos: 1000 }, inventory_part: "whole" as const };
}
/** States without a sign of the player, one in each second from the one time to the other. */
const quiet = (from: number, to: number): ToPlugin[] => Array.from({ length: to - from + 1 }, (_, at) => state({}, { time: from + at }));

/** The old EXP was read at 9.5. The event of that very reading arrives after the click, and the gain after it is the one left out. */
test("an event that the state at the click already held does not use up the old EXP", async () => {
  const gains = ([[9.5, 400], [10.25, 70], [10.5, 5]] as const).map(([time, amount]) => event("exp_progress", { amount, across_gap: false }, time));
  const now = state({}, { time: 10, values: { exp: { value: 1400, read_at: 9.5, visible: true } } });
  const { last, log } = await playInTurn(tracker, [now, click("Start session"), ...gains, state({}, { time: 11 })], given);
  expect([(last?.data as { exp: number }).exp, log]).toEqual([5, []]);
});

test("a fall of EXP long before a death is not that death's", async () => {
  const fall = event("exp_progress", { amount: -3, across_gap: false }, 11), lostAfter = async (time: number): Promise<unknown> => {
    const { last } = await playInTurn(tracker, [state({}, { time: 10 }), click("Start session"), fall, event("died", { exp_lost: 3 }, time), state({}, { time: 32 })], given);
    return (last?.data as { exp_lost: number }).exp_lost;
  };
  expect([await lostAfter(11), await lostAfter(31)]).toEqual([3, 0]);
});

/** The picture with the gain is the one that made the silence long enough, and its event comes after the state. */
test("a gain that is told late takes back that the player was away, and the whole time counts", async () => {
  const found = [...quiet(100, 100), click("Start session"), ...quiet(101, 221)];
  const { drawings, log } = await playInTurn(tracker, [...found, event("exp_progress", { amount: 5, across_gap: false }, 220), ...quiet(222, 223)], given);
  const [away, back] = [drawings[found.length - 1], drawings.at(-1)];
  expect([panelOf(away).includes("You seem to be away."), panelOf(back).includes("You seem to be away.")]).toEqual([true, false]);
  expect([(away?.data as { seconds: number }).seconds, (back?.data as { seconds: number }).seconds]).toEqual([0, 122]); // the data tell of the state before
  expect(log).toEqual(["no sign of the player for 120 s, then EXP"]);
});

test("who said \"Not now\" in one session is asked again in the next", async () => {
  const asks = (drawing: Draw | null | undefined): boolean => panelOf(drawing).includes(ASKS);
  const { drawings } = await playInTurn(tracker, [state({}, { time: 10 }), click("Start session"), click("Not now"), click("End"), click("Start session"), state({}, { time: 11 })], given);
  expect(drawings.map(asks)).toEqual([false, true, false, false, false, true]); // the second one begins once the first is put away
});

test("while the player is away the time does not run in which they are asked for the inventory", async () => {
  const before = [...quiet(100, 100), click("Start session"), ...quiet(101, 600)];
  const { drawings } = await playInTurn(tracker, [...before, event("mesos_gained", { amount: 5 }, 601), ...quiet(601, 602)], given);
  expect([panelOf(drawings[before.length - 1]), panelOf(drawings.at(-1))].map((panel) => [panel.includes("You seem to be away."), panel.includes(ASKS)])).toEqual([[true, true], [false, true]]);
});

test("what another character's inventory shows after End counts for nothing", async () => {
  const shows = (from: number, leaves: number) => [0, 0.25, 0.5].map((more) => state(inventory("etc", "Leaf", leaves), { time: from + more, areas: { inventory: area(""), inventory_part: area("") } }));
  const evening = (another: ToPlugin[]) => [...shows(10, 3), click("Start session"), ...shows(11, 3), ...shows(15, 3), click("End"), ...another, ...shows(16, 5), ...shows(16.75, 9), state({}, { time: 17.3 })];
  const leaves = async (messages: ToPlugin[]) => ((await playInTurn(tracker, messages, given)).last?.data as { items: { name: string; count: number }[] }).items.map(({ name, count }) => [name, count]);
  expect(await leaves(evening([]))).toEqual([["Leaf", 6]]);
  expect(await leaves(evening([event("stint_started", {}, 15.75)]))).toEqual([]);
});

/**
 * LeafPeek hands a plugin only what its manifest names under `reads` (`each_plugin_gets_the_panels_that_it_names_and_no_other` in rust/host/tests/only_what_it_reads.rs). The Tracker's does not name a player's shop, so it gets the place of one and never what stands in it. The kit's functions
 * for tests leave the value out in the same way.
 */
describe("a player's shop", () => {
  /** An evening with the inventory open, whose messages are played at its end. */
  class Evening {
    readonly messages: ToPlugin[] = [];
    time = 1000;
    /** What the mouse is on. */
    item: string | null = null;

    /** @param read whether another plugin needs what stands in the shop, so that it is read */
    constructor(readonly read: boolean) {
      this.show(20, 0, 1);
      this.messages.push(click("Start session"));
    }

    /** So many potions in the inventory, and beside it perhaps a shop, scrolled so far. Gives the number of the last message. */
    show(potions: number, scrolled: number | null, times: number): number {
      for (let time = 0; time < times; time += 1) {
        this.time += 0.5;
        const described: Description[] = this.item === null ? [] : [{ name: this.item, improved: 0, gender: null, id: null, equipment: null, place: null, at_edge: false }];
        const shop = { title: "Made-up wares", seller: null, rows: [], covered: [], price_end_covered: [], text_in_view: [], first_row_visible: null, last_row_visible: null, scroll_position: scrolled, own_open: null, buy_item: false, seller_unread: null, seller_letters: [], seller_info: false };
        this.messages.push(state({
          ...inventory("use", "Red Potion", potions),
          ...(described.length > 0 && { descriptions: described }), ...(scrolled !== null && this.read && { player_shop: shop }),
        }, {
          time: this.time,
          areas: { inventory: area(""), inventory_part: area(""), ...(scrolled !== null && { player_shop: area(this.read ? "" : "not_needed") }), ...(described.length > 0 && { descriptions: area("") }) },
        }));
      }
      return this.messages.length - 1;
    }

    /** The panel after each message. */
    async panels(): Promise<string[]> {
      const { drawings, log } = await playInTurn(tracker, this.messages, given);
      expect(log.filter((line) => !line.startsWith("no sign of the player for "))).toEqual([]);
      return drawings.map(panelOf);
    }
  }
  const AWAY = "You seem to be away.";

  test.each([false, true])("what is bought in it counts for nothing, whoever reads the shop (read: %s)", async (isRead) => {
    for (const [scrolled, counted] of [[0, false], [null, true]] as const) {
      const evening = new Evening(isRead);
      evening.show(20, scrolled, scrolled === null ? 28 : 16); // where none is open, the one before must be long closed
      evening.show(63, scrolled, 8);
      const last = evening.show(63, null, 20);
      expect((await evening.panels())[last]!.includes("Red Potion"), `scrolled ${scrolled}`).toBe(counted);
    }
  });

  test("turning its pages is no sign of the player, and the Tracker says the same whoever reads the shop", async () => {
    const [unread, others] = await Promise.all([false, true].map(async (isRead) => {
      const evening = new Evening(isRead);
      for (let page = 1; page <= 65; page += 1) evening.show(20, page * 10, 4);
      const there = evening.messages.length - 1, closed = evening.show(20, null, 1), panels = await evening.panels(); // a window that closes is a sign
      return [panels[there], panels[closed]];
    }));
    expect(unread).toEqual(others);
    expect([unread![0]!.includes(AWAY), unread![1]!.includes(AWAY)]).toEqual([true, false]);
  });

  test.each([[["Blue Hat", "Red Hat"], false], [["Blue Hat", "Blue Hat"], true]] as const)("the mouse on another item of it is a sign of the player (%s: away %s)", async (items, away) => {
    for (const isRead of [false, true]) {
      const evening = new Evening(isRead);
      for (const item of [...items, ...items, ...items]) {
        evening.item = item;
        evening.show(20, 0, 120); // a minute on each; two without a sign are too long
      }
      expect((await evening.panels()).at(-1)!.includes(AWAY), `read ${isRead}`).toBe(away);
    }
  });

  test.each([false, true])("a session that waits while its pages are turned goes on by itself at the next sign, and counts (read: %s)", async (isRead) => {
    const evening = new Evening(isRead);
    evening.item = "Blue Hat";
    for (let page = 1; page <= 65; page += 1) evening.show(20, page * 10, 4);
    const waits = evening.messages.length - 1;
    evening.item = "Red Hat";
    const back = evening.show(20, 650, 1), later = evening.show(20, 650, 60);
    evening.item = null;
    evening.show(20, null, 20);
    const last = evening.show(63, null, 8), panels = await evening.panels();
    expect([waits, back, later, last].map((at) => panels[at]!.includes(AWAY))).toEqual([true, false, false, false]);
    expect(panels[later], "the time runs").not.toBe(panels[back]);
    expect(panels[last]).toContain("Red Potion");
  });
});
