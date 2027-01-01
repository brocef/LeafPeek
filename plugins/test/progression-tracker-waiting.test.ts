// What comes while the Progression Tracker saves an ended session: a folder that does not answer for long changes nothing of what the next session counts.
import { readFileSync } from "node:fs";
import type { Area, Slot } from "@leafpeek/plugin-kit";
import { type ToPlugin, event, state } from "@leafpeek/plugin-kit/testing";
import { afterEach, describe, expect, test, vi } from "vitest";
import type { KeptSession } from "../progression_tracker/kept.js";
import { Saving } from "../progression_tracker/saving.js";
import { Session } from "../progression_tracker/session.js";
import { Chance } from "./trackers-evenings.js";
import { Disk, Player } from "./trackers-files.js";

const area = (reason = ""): Area => ({ x: 10, y: 50, width: 190, height: 280, reason, scale: 1 });
const EMPTY: Slot = { name: null, count: null, id: null, empty: true, place: null, covered: null, could_be: [] };

afterEach(() => { vi.restoreAllMocks(); });

const away = (isOn: boolean, minutes: number): ToPlugin => ({ type: "settings", settings: { pause_when_away: isOn, away_after_minutes: minutes } });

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
  /** What LeafPeek said as the pictures stopped, if it said anything. */
  stopped: "capture" | "window" | null = null;
  /** When the last picture was due. */
  before: number;

  /**
   * @param kind "quiet": nobody does much, so that a single change says that the player is there. "unread": nothing is read from the pictures
   */
  constructor(readonly chance: Chance, public time: number, readonly kind: "usual" | "quiet" | "unread") {
    this.before = time;
  }

  /** LeafPeek tells that no pictures come, or that they come again, at a time between the last picture and this one. */
  #tells(what: "capture" | "window", again: boolean): ToPlugin {
    const time = this.before + this.chance.next() * (this.time - this.before);
    if (what === "window") return again ? event("game_window_found", {}, time) : event("game_window_lost", {}, time);
    return again ? event("capture_resumed", { reason: "minimized" }, time) : event("capture_paused", { reason: "minimized" }, time);
  }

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
    if (chance.percent(4)) {
      this.arrives = !this.arrives;
      if (!this.arrives) this.stopped = chance.of(["capture", "window", null]);
      if (this.stopped) told.push(this.#tells(this.stopped, this.arrives));
    }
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
    if (chance.percent(5)) told.push(event("mesos_gained", { amount: chance.of([10, 25]) }, this.time + chance.of([-0.2, 0, 0.1])));
    if (chance.percent(3)) {
      // A death, whose loss is known at once or only later. Or EXP that was lost in another way
      const time = this.time + chance.of([-0.2, 0]), death = chance.of(["died", "death_updated", null] as const);
      this.exp -= 3;
      told.push(event("exp_progress", { amount: -3, across_gap: false }, time));
      if (death) told.push(event(death, { exp_lost: 3 }, time));
    }
    if (chance.percent(1)) told.push(event("stint_started", {}, this.time));
    return told;
  }

  picture(): ToPlugin {
    this.before = this.time;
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
  if (!waits) player.answers = () => "done";
  await player.hand(screen.picture());
  // After 2 seconds the Tracker begins to save by itself, so that the click can come before that or while it goes on
  for (let times = chance.of([1, 1, 4, 12]); times > 0; times -= 1) {
    player.time = screen.time += 1;
    for (const message of screen.happens()) await player.hand(message);
    if (times === 1) screen.isCovered = chance.percent(50);
    await player.hand(screen.picture());
  }
  await player.hand(away(true, 1));
  await player.clicks("Start session");
  const found: unknown[] = [], apart = chance.of([0.2, 0.2, 1, 3]), many = 30 + Math.floor(chance.next() * 400);
  for (let times = 0; times < many + 60; times += 1) {
    if (times === many) await player.letsAll();
    if (times >= many && player.answers === null) player.answers = () => "done";
    player.time = screen.time += chance.percent(2) ? 8 : apart;
    for (const message of screen.happens()) await player.hand(message);
    // The player turns the switch or changes the minutes, also while the click waits
    if (chance.percent(2)) await player.hand(away(chance.percent(70), chance.of([1, 1, 2])));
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

  /** A new session of which the first minutes are told: what it has after them, with a folder that answers only then, and with one that answers at once. `before`: what comes between End and the click on Start. */
  async function both(tells: (player: Player, began: number) => Promise<void>, before = async (player: Player): Promise<void> => player.after(1)): Promise<unknown[]> {
    const found: unknown[] = [];
    for (const waits of [true, false]) {
      const player = await ended();
      if (!waits) player.answers = () => "done";
      await player.hand(away(true, 1));
      await before(player);
      await player.clicks("Start session");
      expect(player.waitsFor).toBe(waits ? "write current.json" : null);
      await tells(player, player.time);
      await player.letsAll();
      player.answers = () => "done";
      await player.after(1.5);
      await player.after(0); // the data are those of the drawing before, as in the book
      found.push(player.shown);
    }
    return found;
  }
  const until = async (player: Player, time: number): Promise<void> => { while (player.time < time) await player.after(1); };

  test("a gain that is told late is from after the picture in which the player was found to be away, and so they were", async () => {
    // Silent from the click on, away after 60 seconds: the picture of the 60th second shows it. Without that picture the next one would, and the gain would seem to be from before it
    const found = await both(async (player, began) => {
      await player.after(4);
      await until(player, began + 61);
      await player.gains(5, began + 60.5);
    });
    expect(found[0]).toEqual(found[1]);
    expect(found[0]).toMatchObject({ status: "running", seconds: 2, exp: 5 });
  });

  test.each([
    ["the switch is turned off", away(false, 1)],
    ["the minutes become more", away(true, 5)],
  ])("the settings of then hold for what came before %s", async (_, after) => {
    const found = await both(async (player, began) => {
      await until(player, began + 70); // away since the click
      await player.hand(after);
    });
    expect(found[0]).toEqual(found[1]);
    if (after.type === "settings" && after.settings.pause_when_away) expect(found[0]).toMatchObject({ status: "waits", seconds: 0, exp: 0 });
  });

  test.each([
    ["turned on", away(false, 1), away(true, 1)],
    ["turned off and on", away(true, 1), away(false, 1)],
    ["fewer", away(true, 5), away(true, 1)],
  ])("and for the time in which they were others: %s", async (_, first, second) => {
    const found = await both(async (player, began) => {
      await player.hand(first);
      await until(player, began + 90);
      await player.gains(5);
      await until(player, began + 100);
      await player.hand(second);
      await until(player, began + 130);
      await player.gains(7);
      await until(player, began + 131);
      await player.hand(away(true, 1));
    });
    expect(found[0]).toEqual(found[1]);
  });

  // Each kind by itself, so that one that is lost or counted twice is named
  const died = (time: number): ToPlugin[] => [event("exp_progress", { amount: -3, across_gap: false }, time), event("died", { exp_lost: 3 }, time)];
  const updated = (time: number): ToPlugin[] => [event("died", { exp_lost: null }, time - 1), event("exp_progress", { amount: -3, across_gap: false }, time), event("death_updated", { exp_lost: 3 }, time)];
  test.each([
    ["mesos", (time: number) => [event("mesos_gained", { amount: 10 }, time)], { mesos: 10, seconds: 21 }],
    ["a death", died, { exp: 0, exp_lost: 3, seconds: 21 }],
    ["a death whose loss is known later", updated, { exp: 0, exp_lost: 3, seconds: 21 }],
    ["pictures that stop and come again", (time: number) => [event("capture_paused", { reason: "minimized" }, time), event("capture_resumed", { reason: "minimized" }, time + 10)], { seconds: 11 }],
    ["a game window that goes and comes again", (time: number) => [event("game_window_lost", {}, time), event("game_window_found", {}, time + 10)], { seconds: 11 }],
  ])("events that came while the click waited count once: %s", async (_, events, expected) => {
    const found = await both(async (player, began) => {
      for (const message of events(began + 5)) await player.hand(message);
      player.time = began + 19.8;
      await player.after(0);
    });
    expect(found[0]).toEqual(found[1]);
    expect(found[0]).toMatchObject({ status: "running", exp: 0, exp_lost: 0, mesos: 0, ...expected });
  });

  /** Hands over what is on the screen so many seconds later. */
  const shows = async (player: Player, screen: Screen, seconds: number): Promise<void> => {
    player.time = screen.time += seconds;
    await player.hand(screen.picture());
  };

  /** Like `both`, with a click on Start after the Tracker has begun to save by itself, and a change on the screen since then. */
  async function changed(change: (screen: Screen) => void, tells: (player: Player, screen: Screen) => Promise<void>): Promise<unknown[]> {
    let screen: Screen;
    return both(async (player) => tells(player, screen), async (player) => {
      screen = new Screen(new Chance(1), player.time, "usual");
      await shows(player, screen, 3);
      change(screen);
      await shows(player, screen, 1);
    });
  }

  test("a click while the Tracker saves by itself takes the EXP of that moment: what was gained since it was covered is not all of the new session", async () => {
    const found = await changed((screen) => { screen.isCovered = true; }, async (player, screen) => {
      await shows(player, screen, 1);
      await player.gains(7);
      await shows(player, screen, 1);
      await player.gains(5);
    });
    expect(found[0]).toEqual(found[1]);
    expect(found[0]).toMatchObject({ status: "running", exp: 5 });
  });

  test("and whether pictures came then: where none did, the player's absence is counted from the first one", async () => {
    const found = await changed((screen) => { screen.arrives = false; }, async (player, screen) => {
      for (let times = 0; times < 70; times += 1) await shows(player, screen, 1); // longer than the minute after which the player counts as away
      screen.arrives = true;
      for (let times = 0; times < 10; times += 1) await shows(player, screen, 1);
    });
    expect(found[0]).toEqual(found[1]);
    expect(found[0]).toMatchObject({ status: "running", seconds: 10 });
  });

  test("the picture at the click is the first of the new session: what the inventory has more soon after it was gained in the session", async () => {
    const found = await changed((screen) => { screen.isOpen = true; }, async (player, screen) => {
      // What was there before is known after a little more than 2 seconds of pictures, and a change once two show it. Were the picture at the click lost, this one would come a second too early
      for (let times = 0; times < 2; times += 1) await shows(player, screen, 1);
      screen.bag[0]![1] += 1;
      for (let times = 0; times < 5; times += 1) await shows(player, screen, 1);
    });
    expect(found[0]).toEqual(found[1]);
    expect(found[0]).toMatchObject({ items: [{ name: "Leaf", count: 1 }] });
  });

  /** A quarter of an hour, five states in a second, comes while nothing is answered. Gives the times of the pictures that the next session then got, and the times of all. */
  async function given(clicks: boolean, isAnswered: boolean): Promise<{ player: Player; got: number[]; all: number[] }> {
    const player = await ended(), all: number[] = [];
    if (clicks) {
      await player.clicks("Start session");
      all.push(player.time); // the kit draws the last state again at a click
    } else await player.after(3);
    const takes = vi.spyOn(Session.prototype, "expRead"), screen = new Screen(new Chance(1), player.time, "usual");
    screen.arrives = true;
    const got = vi.spyOn(Session.prototype, "picture"), none = vi.spyOn(Session.prototype, "noPicture");
    for (let times = 0; times < 4500; times += 1) {
      player.time = screen.time += 0.2;
      all.push(player.time);
      await player.hand(screen.picture());
    }
    expect([takes, got, none].map((one) => one.mock.calls.length)).toEqual([0, 0, 0]);
    if (isAnswered) await player.letsAll();
    return { player, got: [...got.mock.calls].map(([time]) => time), all };
  }

  test.each([["a click waits", true], ["none does", false]])("every state is given to the session in its order, when %s", async (_, clicks) => {
    const { got, all } = await given(clicks, true);
    expect(got).toEqual(all);
  });

  test("with a use that never gets an answer the click goes on waiting, the player reads why, and the ended session stays", async () => {
    // Neither the kit nor the Tracker gives such a use up, so nothing bounds what waits then. LeafPeek answers each, or hands out no more states (docs/browser-reader.md)
    const { player, got } = await given(true, false);
    expect(got).toEqual([]);
    expect([player.waitsFor, player.shown!.status, player.shown!.exp, player.panel.includes("saving the last session…")]).toEqual(["write current.json", "ended", 10, true]);
  });
});

describe("the saves of a session that goes on, while the folder gives no answer", () => {
  const kept = (exp: number): KeptSession => ({ started: "2026-12-10T10:00:00+00:00", seconds: 60, exp, exp_lost: 0, mesos: 0, items: [] });

  /** A `Saving` whose folder answers only when the test says so, and what it was asked for. */
  function slow() {
    const asked: string[] = [], waiting: (() => void)[] = [], disk = new Disk();
    const comes = <Result>(use: string, result: Result): Promise<Result> => {
      asked.push(use);
      return new Promise((over) => { waiting.push(() => over(result)); });
    };
    const files = {
      read: async (name: string) => comes(`read ${name}`, null), readBytes: async (name: string) => comes(`read ${name}`, null), list: async () => comes("list", []),
      write: async (name: string, text: string) => comes(`write ${name} ${(JSON.parse(text) as KeptSession).exp}`, undefined),
      append: async (name: string, text: string) => comes(`append ${name} ${(JSON.parse(text) as KeptSession).exp}`, undefined),
      move: async (name: string) => comes(`move ${name}`, undefined), remove: async (name: string) => comes(`remove ${name}`, undefined),
    };
    const turn = (): Promise<void> => new Promise((over) => { setImmediate(over); });
    return { saving: new Saving(files as ConstructorParameters<typeof Saving>[0], () => undefined), asked, disk, turn, async answers(): Promise<void> {
      await turn();
      for (let next = waiting.shift(); next; next = waiting.shift()) {
        next();
        await turn();
      }
    } };
  }

  test("only one of them waits beside the one under way, and it writes the newest", async () => {
    const { saving, asked, answers, turn } = slow();
    saving.keep(kept(1));
    await turn();
    saving.keep(kept(2));
    const waits = vi.spyOn(Promise.prototype, "then");
    for (let exp = 3; exp <= 1000; exp += 1) saving.keep(kept(exp));
    const added = waits.mock.calls.length;
    waits.mockRestore();
    expect(added).toBe(0);
    await answers();
    expect(asked).toEqual(["write current.json 1", "write current.json 1000"]);
    saving.keep(kept(1001));
    await answers();
    expect(asked.at(-1)).toBe("write current.json 1001");
  });

  test("none of them is written over the end of its session, and one that comes after that is written after it", async () => {
    const { saving, asked, answers, turn } = slow();
    saving.keep(kept(1));
    await turn();
    saving.keep(kept(2)); // waits, and is older than the end
    void saving.putAway({ ...kept(3), ended: "2026-12-10T10:01:00+00:00" });
    saving.keep(kept(4));
    await answers();
    expect(asked).toEqual(["write current.json 1", "write current.json 3", "read sessions.jsonl", "append sessions.jsonl 3", "remove current.json", "write current.json 4"]);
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
