// What comes while the Progression Tracker saves an ended session: a folder that does not answer for long neither fills the memory nor changes what the next session counts.
import { readFileSync } from "node:fs";
import type { Area, Slot } from "@leafpeek/plugin-kit";
import { type ToPlugin, event, state } from "@leafpeek/plugin-kit/testing";
import { afterEach, describe, expect, test, vi } from "vitest";
import { Session } from "../progression_tracker/session.js";
import { Chance } from "./trackers-evenings.js";
import { Disk, Player } from "./trackers-files.js";

const area = (reason = ""): Area => ({ x: 10, y: 50, width: 190, height: 280, reason, scale: 1 });
const EMPTY: Slot = { name: null, count: null, id: null, empty: true, place: null, covered: null, could_be: [] };

afterEach(() => { vi.restoreAllMocks(); });

/** A plugin whose first session has just ended. Each use of a file waits for the test from now on. */
async function ended(): Promise<Player> {
  const player = await Player.starts(new Disk());
  await player.plays(10);
  await player.clicks("End");
  player.answers = null;
  return player;
}

/** What the player has on the screen, which changes by chance from one picture to the next. */
class Screen {
  bag: [name: string, count: number][] = [["Leaf", 3], ["Tree Branch", 8]];
  exp = 1000;
  shownExp = 1000;
  hp = 50;
  mp = 50;
  map = "one";
  /** What the mouse is on. */
  item = "one";
  /** When the EXP was last read: something can lie over it. */
  expReadAt = 0;
  isCovered = false;
  isOpen = false;
  isShop = false;
  arrives = true;

  /**
   * @param kind "quiet": nobody does much, so that a single change says that the player is there. "unread": nothing is read from the pictures
   */
  constructor(readonly chance: Chance, public time: number, readonly kind: "usual" | "quiet" | "unread") {}

  /** Something happens between two pictures. Gives what LeafPeek tells of it. */
  happens(): ToPlugin[] {
    const told: ToPlugin[] = [], { chance } = this;
    if (this.kind === "quiet") {
      if (!chance.percent(3)) return told;
      const sign = chance.of(["hp", "mp", "map", "item", "shop"] as const);
      if (sign === "shop") this.isShop = !this.isShop;
      else if (sign === "hp" || sign === "mp") this[sign] = this[sign] === 50 ? 20 : 50;
      else this[sign] = this[sign] === "one" ? "another" : "one";
      return told;
    }
    if (chance.percent(8)) this.isCovered = !this.isCovered;
    if (chance.percent(12)) this.isOpen = !this.isOpen;
    if (chance.percent(3)) this.isShop = !this.isShop;
    if (chance.percent(4)) this.arrives = !this.arrives;
    if (chance.percent(6)) this.hp = chance.of([20, 35, 50]);
    if (chance.percent(10)) {
      const thing = chance.of(this.bag), count = chance.of([1, 1, 1, 4]);
      thing[1] += count;
      if (chance.percent(75)) told.push(event("item_gained", { item: thing[0], count, category: "Etc", id: null }, this.time + chance.of([-0.2, 0, 0.1])));
    }
    if (chance.percent(6)) {
      const thing = chance.of(this.bag);
      thing[1] = Math.max(1, thing[1] - chance.of([1, 2, 30]));
    }
    if (chance.percent(8)) {
      this.exp += 7;
      if (chance.percent(90)) told.push(event("exp_progress", { amount: 7, across_gap: false }, this.time + chance.of([-0.2, 0, 0.1])));
    }
    if (chance.percent(1)) told.push(event("stint_started", {}, this.time));
    return told;
  }

  picture(): ToPlugin {
    const { time, arrives } = this, at = arrives ? time : time - 1, given = { time, picture_time: arrives ? time : null, new_picture_time: arrives ? time : null };
    if (this.kind === "unread") return state({}, given);
    const slots = Array.from({ length: 30 }, (_, place): Slot => (this.bag[place] ? { ...EMPTY, name: this.bag[place][0], count: this.bag[place][1], empty: false } : EMPTY));
    if (arrives && !this.isCovered) [this.shownExp, this.expReadAt] = [this.exp, time];
    const read = <Value>(value: Value) => ({ value, read_at: at, visible: arrives });
    return state({}, {
      ...given,
      values: { exp: { value: this.shownExp, read_at: this.expReadAt, visible: arrives && !this.isCovered }, hp: read(this.hp), mp: read(this.mp), map: read({ id: null, name: this.map, street: "", ids: [] }), descriptions: read([{ name: this.item, improved: 0, gender: null, id: null, equipment: null, place: null, at_edge: false }]),
        gain_lines: read([{ kind: "exp", amount: 7, item: "", category: "", strength: time % 1, drawn: false }]), // it fades from picture to picture
        ...(this.isOpen && { inventory: read({ tab: "etc", slots, mesos: 1000 }), inventory_part: read("whole") }) },
      areas: arrives ? { exp_text: area(), ...(this.isOpen && { inventory: area(), inventory_part: area() }), ...(this.isShop && { shop: area() }) } : {},
    } as Parameters<typeof state>[1]);
  }
}

/** An evening in which so much comes between the click on Start and its effect. `waits`: whether the folder answers only after all of it. Gives what the new session has then, and at its end. */
async function evening(seed: number, { waits }: { waits: boolean }): Promise<unknown> {
  const chance = new Chance(seed), player = await ended(), screen = new Screen(chance, player.time, chance.of(["usual", "usual", "usual", "quiet", "unread"]));
  await player.hand(screen.picture());
  player.time = screen.time += 1;
  screen.isCovered = chance.percent(50);
  await player.hand(screen.picture());
  await player.hand({ type: "settings", settings: { pause_when_away: true, away_after_minutes: 1 } } as ToPlugin);
  await player.clicks("Start session");
  if (!waits) await player.letsAll();
  const found: unknown[] = [], apart = chance.of([0.2, 0.2, 1, 3]), many = 30 + Math.floor(chance.next() * 400);
  for (let times = 0; times < many + 60; times += 1) {
    if (times === many) await player.letsAll();
    if (times >= many && player.answers === null) player.answers = () => "done";
    player.time = screen.time += chance.percent(2) ? 8 : apart;
    for (const message of screen.happens()) await player.hand(message);
    await player.hand(screen.picture());
    // Things of which as many came stand in the order in which a drawing first counted them, and while the click waited nothing was drawn of them
    if (times > many + 1) found.push({ ...player.shown, items: [...player.shown!.items as { name: string }[]].sort((one, other) => (one.name < other.name ? -1 : 1)) });
  }
  return { found, log: player.log };
}

describe("while the folder gives no answer", () => {
  test("what the new session counts is the same as with a folder that answers at once", async () => {
    for (let seed = 1; seed <= 150; seed += 1) expect(await evening(seed, { waits: true }), `evening ${seed}`).toEqual(await evening(seed, { waits: false }));
  }, 120_000);

  /** So many states of a quarter of an hour, five in a second, are given to the new session. */
  async function given(before: (player: Player) => Promise<void>, after: (player: Player) => Promise<void>): Promise<number> {
    const player = await ended(), takes = vi.spyOn(Session.prototype, "expRead");
    await before(player);
    const screen = new Screen(new Chance(1), player.time, "usual");
    for (let times = 0; times < 4500; times += 1) {
      player.time = screen.time += 0.2;
      await player.hand(screen.picture());
    }
    await after(player);
    takes.mockClear();
    await player.letsAll();
    return takes.mock.calls.length;
  }

  test("states that say nothing new do not pile up, whether a click waits or not", async () => {
    const start = async (player: Player): Promise<void> => player.clicks("Start session"), nothing = async (): Promise<void> => undefined;
    expect(await given(start, nothing)).toBeLessThan(300);
    expect(await given(async (player) => player.after(3), nothing)).toBeLessThan(300);
  });

  test("the first state after a click is the new session's own, also when it says what the one before the click said", async () => {
    const player = await ended();
    await player.clicks("Clear");
    await player.after(1);
    await player.after(1);
    await player.clicks("Start session");
    const clicked = player.time;
    await player.after(1);
    await player.after(1);
    const takes = vi.spyOn(Session.prototype, "picture");
    await player.letsAll();
    expect(takes.mock.calls).toEqual([[clicked], [clicked + 2]]); // after a click LeafPeek has the last state drawn once more
  });
});

describe("the player is told that the last session is being saved", () => {
  /** The card with it is among those whose look tests/browser/overview.test.mjs measures. */
  const SAVING = "saving the last session…", CARDS = Object.values((JSON.parse(readFileSync(new URL("../../tests/data/overview-cards.json", import.meta.url), "utf8")) as { progression_tracker: Record<string, object[]> }).progression_tracker).map((card) => card.at(-1));
  const lastOf = (player: Player): string => JSON.stringify(player.drawing?.overview?.at(-1) ?? null);

  test.each(["Start session", "Clear"])("once a click on %s has waited for more than 2 seconds, on the panel and on the card", async (button) => {
    const player = await ended();
    await player.after(1);
    await player.clicks(button);
    await player.after(2);
    expect([player.panel.includes(SAVING), lastOf(player).includes(SAVING)]).toEqual([false, false]);
    await player.after(0.5);
    expect([player.panel.includes(SAVING), lastOf(player).includes(SAVING), player.notice]).toEqual([true, true, ""]);
    expect(CARDS).toContainEqual(player.drawing!.overview!.at(-1));
    await player.letsAll();
    await player.after(0.5);
    expect([player.panel.includes(SAVING), lastOf(player).includes(SAVING)]).toEqual([false, false]);
  });

  test("and not while it is saved without a click", async () => {
    const player = await ended();
    for (let times = 0; times < 5; times += 1) await player.after(3);
    expect([player.waitsFor, player.panel.includes(SAVING)]).toEqual(["write current.json", false]);
  });

  test("when it is refused the notice takes the line's place", async () => {
    const player = await ended();
    await player.clicks("Start session");
    await player.after(3);
    await player.lets("write current.json", "read sessions.jsonl");
    await player.refuses("append sessions.jsonl");
    await player.after(0.5);
    expect([player.panel.includes(SAVING), player.notice]).toEqual([false, "could not save the session: LeafPeek could not write the file"]);
  });
});
