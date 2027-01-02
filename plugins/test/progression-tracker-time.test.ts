// Which time of a session counts for the Progression Tracker: that in which the player fights. What a sign of it is stands in progression-tracker-fighting.test.ts. The pictures come and read as in play, one every quarter of a second.
import { readFileSync } from "node:fs";
import type { Event, LeafPeek, State, Values } from "@leafpeek/plugin-kit";
import { type Draw, type ToPlugin, event, play, playInTurn, state, tableTexts } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import tracker from "../progression_tracker/index.js";
import { isKept } from "../progression_tracker/kept.js";
import { ASKS } from "../progression_tracker/panel.js";
import { Session } from "../progression_tracker/session.js";
import { Chance } from "./trackers-evenings.js";

const read = (path: string): string => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");
const given = { manifest: read("plugins/progression_tracker/plugin.yaml"), tables: tableTexts(["items"], (file) => read(`leafpeek/tables/${file}`)), where: "program" as const };
const WAITS = "waiting for a fight";

interface Data { started: string; seconds: number; exp: number; mesos: number; status: string; items: { name: string; count: number }[]; time?: string; exp_apart?: number; mesos_apart?: number }
interface Stat { type: string; label?: string; value?: { text?: string; hint?: string; note?: string }; pieces?: { text?: string }[] }

/** What the player does, and what LeafPeek tells of it. */
class Play {
  readonly messages: ToPlugin[] = [];
  time = 1000;
  values: Partial<Values> = { exp: 10_000, hp: 500, mp: 500 };
  /** Whether the values read. */
  reads = true;
  more: Parameters<typeof state>[1] = {};
  #read: Partial<Values> = {};
  #readAt = 0;

  constructor(settings?: Record<string, boolean>) {
    if (settings) this.messages.push({ type: "settings", settings });
    this.picture();
  }

  /** One that does not read stays as it was last read, as in LeafPeek. */
  get #state(): ToPlugin {
    if (this.reads) [this.#read, this.#readAt] = [this.values, this.time];
    const now = state(this.#read, { time: this.time, ...this.more }) as ToPlugin & { values: Record<string, { read_at: number; visible: boolean }> };
    for (const one of Object.values(now.values)) [one.read_at, one.visible] = [this.#readAt, this.reads];
    return now;
  }

  picture(): this {
    this.messages.push(this.#state);
    return this;
  }

  /** So many seconds pass. */
  passes(seconds: number): this {
    for (const end = this.time + seconds; this.time < end;) {
      this.time += 0.25;
      this.picture();
    }
    return this;
  }

  tells(...given: Parameters<typeof event>): this {
    this.messages.push(event(given[0], given[1], given[2] ?? this.time));
    return this;
  }

  /** In the picture after the last one. */
  kills(amount = 100): this {
    this.time += 0.25;
    this.values = { ...this.values, exp: this.values.exp! + amount };
    return this.tells("exp_progress", { amount, across_gap: false }).picture();
  }

  /** MP or HP is so much less in the next picture. */
  loses(of: "mp" | "hp", by = 10): this {
    this.time += 0.25;
    this.values = { ...this.values, [of]: this.values[of]! - by };
    return this.picture();
  }

  clicks(button: string): this {
    this.messages.push({ type: "click", id: button });
    return this;
  }

  turns(isOn: boolean): this {
    this.messages.push({ type: "settings", settings: { only_while_fighting: isOn } });
    return this;
  }

  /** What is shown now. The data of a drawing are those of the state before, so there is one more. */
  async shown(): Promise<{ data: Data; panel: string; rows: number; card: Stat[]; log: string[]; all: (Draw | null)[] }> {
    const { drawings, last, log } = await playInTurn(tracker, [...this.messages, this.#state], given);
    const rows = last!.panel as { pieces?: { text?: string }[] }[];
    return { data: last!.data as unknown as Data, panel: rows.map(({ pieces }) => pieces?.map(({ text }) => text ?? "").join("") ?? "").join("\n"), rows: rows.length, card: last!.overview as Stat[], log, all: drawings };
  }
}
const session = (settings?: Record<string, boolean>): Play => new Play(settings).clicks("Start session");
const figure = (card: Stat[], label: string): string => card.find((part) => part.label === label)?.value?.hint ?? `no ${label}`;

const SIGNS: [string, (play: Play) => Play][] = [["EXP", (play) => play.kills()], ["MP", (play) => play.loses("mp")], ["HP", (play) => play.loses("hp")]];

describe("the time begins with a fight", () => {
  test("after Start it stands still for an hour", async () => {
    const play = session();
    for (let times = 0; times < 3600; times += 1) { play.time += 1; play.picture(); }
    expect((await play.shown()).data).toMatchObject({ status: "waits", seconds: 0 });
  });

  test.each(SIGNS)("%s starts it, and only from then on it counts", async (_, sign) => {
    const play = sign(session().passes(30));
    expect((await play.shown()).data).toMatchObject({ status: "running", seconds: 0 });
    expect((await play.passes(6).loses("mp").shown()).data.seconds).toBe(6);
  });

  test("nothing else does, and nothing else keeps it going", async () => {
    const area = (reason: string) => ({ x: 10, y: 50, width: 190, height: 280, reason, scale: 1 });
    const others: [string, (play: Play) => void][] = [
      ["the inventory opens and closes", (play) => { play.more = { areas: { inventory: area("") } }; play.passes(1); play.more = {}; }],
      ["a shop opens", (play) => { play.more = { areas: { shop: area("") } }; play.passes(1); play.more = {}; }],
      ["another item", (play) => { play.values = { ...play.values, descriptions: [{ name: "Blue Hat", improved: 0, gender: null, id: null, equipment: null, place: null, at_edge: false }] }; play.passes(1); }],
      ["another map", (play) => { play.values = { ...play.values, map: { name: "Made-up Hill" } as unknown as Values["map"] }; }],
      ["mesos", (play) => play.tells("mesos_gained", { amount: 5 })],
      ["an item", (play) => play.tells("item_gained", { item: "Leaf", count: 1, category: "etc", id: null })],
      ["a death", (play) => play.tells("died", { exp_lost: 3 })],
      ["HP and MP that rise", (play) => { play.values = { ...play.values, hp: 900, mp: 900 }; }],
      ["an unknown amount of EXP", (play) => play.tells("exp_progress", { amount: null, across_gap: false })],
      ["another character", (play) => { play.tells("stint_started", {}); play.values = { exp: 5, hp: 50, mp: 50 }; }],
      ["the game comes back", (play) => play.tells("capture_resumed", { reason: "minimized" }).tells("game_window_found", {})],
      ["Not now", (play) => play.clicks("Not now")],
    ];
    for (const [name, does] of others) {
      const waiting = session().passes(1), fighting = session().loses("mp").passes(4).loses("mp").passes(15);
      for (const play of [waiting, fighting]) { does(play); play.passes(6); }
      expect((await waiting.shown()).data, name).toMatchObject({ status: "waits", seconds: 0 });
      expect((await fighting.shown()).data, name).toMatchObject({ status: "waits", seconds: 4 });
    }
  });
});

describe("20 seconds", () => {
  const apart = async (seconds: number): Promise<number> => (await session().kills().passes(seconds - 0.25).kills().shown()).data.seconds;
  test("between two signs count, and nothing of more", async () => expect([await apart(20), await apart(20.25), await apart(3600)]).toEqual([20, 0, 0]));

  test("after the last sign the session waits, and the clock has stood at that sign all the while", async () => {
    const play = session().loses("mp").passes(9.75).loses("mp").passes(20);
    expect((await play.shown()).data).toMatchObject({ status: "running", seconds: 10 });
    expect((await play.passes(0.25).shown()).data).toMatchObject({ status: "waits", seconds: 10 });
  });
});

test("the time goes on by itself once fighting begins again, in the same session and with its numbers", async () => {
  const play = session().kills().passes(9.75).kills().tells("mesos_gained", { amount: 30 }).tells("item_gained", { item: "Leaf", count: 2, category: "etc", id: null }).passes(300);
  const { data: waits } = await play.shown(), { data: again } = await play.loses("mp").shown(), { data: later } = await play.passes(4.75).kills().shown();
  expect(waits).toMatchObject({ status: "waits", seconds: 10, exp: 200, mesos: 30 });
  expect(again).toEqual({ ...waits, status: "running" });
  expect(later).toEqual({ ...waits, status: "running", seconds: 15, exp: 300 });
});

test("a session paused with the button waits for the button", async () => {
  const play = session().kills().passes(9.75).kills().passes(3).clicks("Pause");
  const { data: paused } = await play.shown();
  expect(paused).toMatchObject({ status: "paused", seconds: 10, exp: 200 });
  for (let times = 0; times < 10; times += 1) play.kills().loses("mp").loses("hp").passes(1);
  expect((await play.shown()).data).toEqual(paused);
  // HP and MP are far lower now than at the click on Pause, and that is no fight
  play.values = { ...play.values, hp: 20, mp: 20 };
  expect((await play.passes(1).clicks("Resume").passes(3).shown()).data).toEqual({ ...paused, status: "waits" });
  expect((await play.kills().passes(4.75).kills().shown()).data).toMatchObject({ status: "running", seconds: 15, exp: 400 });
});

test("the time never runs from a sign before a pause to one after it", async () => {
  expect((await session().kills().passes(1.75).kills().clicks("Pause").passes(1).clicks("Resume").passes(1).kills().shown()).data.seconds).toBe(2);
});

test("the player reads whether the session waits for a fight or for the button, and no row comes or goes", async () => {
  const play = session().loses("mp").passes(59.75).loses("mp"), first = ({ card }: { card: Stat[] }): string => card[0]!.pieces!.at(-1)!.text!;
  for (let times = 0; times < 4; times += 1) play.passes(14.75).loses("mp");
  const fights = await play.shown(), waits = await play.passes(21).shown(), paused = await play.clicks("Pause").shown();
  expect([fights, waits, paused].map(({ panel }) => panel.split("\n").find((line) => / min \d\d s$/.test(line)))).toEqual(["session running         1 min 00 s", "waiting for a fight     1 min 00 s", "session paused          1 min 00 s"]);
  expect([fights, waits, paused].map(first)).toEqual(["  running, 1 min", `  ${WAITS}, 1 min`, "  paused, 1 min"]);
  expect([waits.rows, waits.card.length]).toEqual([fights.rows, fights.card.length]);
});

describe("the numbers per hour", () => {
  /** A kill every 2 seconds for so long. */
  const hunts = (play: Play, seconds: number): Play => { for (let time = 0; time < seconds; time += 2) play.passes(1.75).kills(); return play; };
  /** To three figures. */
  const perHour = (card: Stat[], what = "EXP"): string => figure(card, `${what} per fighting hour`);

  test("are of the time of fighting: a shop in the middle changes none of them", async () => {
    const [without, shop] = [hunts(session().kills(), 600), hunts(hunts(session().kills(), 300).passes(300), 302)];
    const [one, other] = [await without.shown(), await shop.shown()];
    expect([perHour(one.card), perHour(other.card)]).toEqual(Array(2).fill("Per hour: 180,000 in the last 10 minutes, 180,000 over the session"));
    expect([one.data.seconds, other.data.seconds, other.data.exp]).toEqual([600, 600, 30_200]);
  });

  test("begin after 30 seconds of fighting", async () => {
    const play = session().passes(60).kills();
    expect(perHour((await hunts(play, 28).shown()).card)).toBe("no EXP per fighting hour");
    expect(perHour((await hunts(play, 14).shown()).card)).toContain("180,000 in the last 10 minutes");
  });

  test("are of the time since the first sign, and not since the first mesos", async () => {
    const play = hunts(hunts(session().loses("mp"), 20).tells("mesos_gained", { amount: 100 }), 30);
    const found = Number(/^Per hour: ([\d,]+) in/.exec(perHour((await play.shown()).card, "Mesos"))?.[1]?.replace(",", ""));
    expect([found > 7_000, found < 9_000]).toEqual([true, true]); // 100 in 42 to 50 seconds, by when the card last made its numbers
  });

  test("are made anew on the card every 10 seconds, and not at each kill", async () => {
    const play = session().kills();
    for (let kill = 0; kill < 20; kill += 1) play.passes(1.75).kills(100 + kill);
    const before = play.messages.length;
    for (let kill = 20; kill < 50; kill += 1) play.passes(1.75).kills(100 + kill);
    const cards = (await play.shown()).all.slice(before).filter((drawing) => drawing !== null).map((drawing) => JSON.stringify((drawing.overview as Stat[]).filter(({ label }) => label?.startsWith("EXP per"))));
    expect([new Set(cards).size >= 6, new Set(cards).size <= 7]).toEqual([true, true]);
  });

  test("do not have the mesos that come while the session waits, and its sum has them", async () => {
    const play = session().kills();
    for (let times = 0; times < 30; times += 1) hunts(play, 2).tells("mesos_gained", { amount: 10 });
    const before = perHour((await play.passes(21).shown()).card, "Mesos"), { card, data } = await play.tells("mesos_gained", { amount: 50_000 }).passes(11).shown();
    expect([before, perHour(card, "Mesos"), data.mesos, data.mesos_apart]).toEqual(["Per hour: 18,000 in the last 10 minutes, 18,000 over the session", before, 50_300, 50_000]);
  });
});

test("mesos and items count before the first sign, in a wait and after the last sign, and not in a pause", async () => {
  const gets = (play: Play): Play => play.tells("mesos_gained", { amount: 1 }).tells("item_gained", { item: "Leaf", count: 1, category: "etc", id: null }).passes(1);
  const play = gets(gets(gets(session().passes(1)).kills().passes(25)).kills().passes(5));
  const { data } = await gets(play.clicks("Pause").passes(1)).shown();
  expect([data.mesos, data.items.map(({ name, count }) => [name, count])]).toEqual([3, [["Leaf", 3]]]);
});

describe("no reading is no silence", () => {
  /** A fight of 10 seconds, then so long without a reading, and then what comes. */
  const unread = (seconds: number, comes: (play: Play) => Play, before = 10): Play => {
    const play = session().kills().passes(before - 0.25).kills();
    play.reads = false;
    play.passes(seconds - 0.25);
    play.reads = true;
    return comes(play);
  };
  const seconds = async (play: Play): Promise<number> => (await play.shown()).data.seconds;
  /** The state comes before the event, and MP fell in the same picture. */
  const stateFirst = (play: Play): Play => {
    play.time += 0.25;
    play.values = { ...play.values, exp: play.values.exp! + 100, mp: 450 };
    return play.picture().tells("exp_progress", { amount: 100, across_gap: false });
  };

  test("where the EXP has risen", async () => {
    expect([await seconds(unread(60, (play) => play.kills())), await seconds(unread(60, stateFirst)), await seconds(unread(90, (play) => play.kills()))]).toEqual([70, 70, 100]);
  });

  test("where it has not, the time is as any without a sign", async () => {
    expect([await seconds(unread(60, (play) => play.picture().passes(1).kills())), await seconds(unread(15, (play) => play.picture().passes(1).kills()))]).toEqual([10, 26]);
  });

  test("one kill after ten minutes, or after the computer's sleep, brings none of them, and stays out of the numbers per hour", async () => {
    const sleeps = session().kills().passes(9.75).kills();
    sleeps.time += 30_000;
    for (const play of [unread(600, (one) => one.kills(777)), sleeps.kills(777)]) expect((await play.shown()).data).toMatchObject({ seconds: 10, exp: 977, exp_apart: 877 }); // the first gain of all is apart too
  });

  test("pictures a minute apart each bring their minute, and a kill after an hour's wait no more than 90 seconds", async () => {
    const play = session().kills();
    for (let times = 0; times < 5; times += 1) { play.time += 59.75; play.kills(); }
    expect((await play.shown()).data).toMatchObject({ seconds: 300, exp: 600, exp_apart: 100 });
    for (let times = 0; times < 60; times += 1) { play.time += 60; play.picture(); }
    play.time += 59.75;
    const { seconds: after } = (await play.kills().shown()).data;
    expect([after >= 300, after <= 390]).toEqual([true, true]);
  });

  test("with MP that fell before it, in the picture before the gain: its EXP is in the sum alone, since the clock did not run for it", async () => {
    const play = unread(60, (one) => {
      // The EXP is read a picture later than the MP
      [one.values, one.time] = [{ hp: 500, mp: 400 }, one.time + 0.25];
      one.picture().values = { exp: 10_200, hp: 500, mp: 400 };
      return one.kills(777);
    });
    expect((await play.shown()).data).toMatchObject({ exp: 977, exp_apart: 877, seconds: 10 });
  });
});

test("the gain from an EXP that was not read at Start is not counted, and brings no time before it", async () => {
  const play = new Play();
  play.reads = false;
  play.passes(5).clicks("Start session").passes(60);
  play.reads = true;
  expect((await play.kills().passes(4.75).kills().shown()).data).toMatchObject({ seconds: 5, exp: 100 });
});

test("the game that was gone: what fell meanwhile is no sign", async () => {
  const play = session().kills().passes(1.75).kills().tells("capture_paused", { reason: "minimized" });
  play.time += 60;
  play.values = { ...play.values, hp: 5, mp: 5 };
  expect((await play.tells("capture_resumed", { reason: "minimized" }).passes(3).shown()).data).toMatchObject({ status: "waits", seconds: 2 });
});

test("another character with less of everything is no sign, and a level-up with less EXP on the bar is one", async () => {
  const other = session().passes(1).tells("stint_started", {});
  other.values = { exp: 1, hp: 5, mp: 5 };
  expect((await other.passes(2).shown()).data).toMatchObject({ status: "waits", seconds: 0 });
  const up = session().kills().passes(4.75);
  up.time += 0.25;
  up.values = { ...up.values, exp: 7 };
  expect((await up.tells("exp_progress", { amount: 300, across_gap: false }).picture().shown()).data).toMatchObject({ status: "running", seconds: 5, exp: 400 });
});

describe("the switch", () => {
  const OFF = { only_while_fighting: false };
  test("names the numbers by what they are of, on the panel and on the card", async () => {
    const labels = async (play: Play): Promise<(string | undefined)[]> => {
      const { card, panel } = await play.passes(1).shown();
      return [...card.map(({ label }) => label).filter((label) => label?.includes(" per ")), ...panel.split("\n").filter((line) => line.includes(" per "))];
    };
    const fighting = ["EXP per fighting hour", "Mesos per fighting hour", "EXP per fighting hour   -", "mesos per fighting hour -"], all = ["EXP per hour", "Mesos per hour", "EXP per hour            -", "mesos per hour          -"];
    expect([await labels(session()), await labels(session(OFF)), await labels(session().passes(2).turns(false))]).toEqual([fighting, all, all]);
    // Without a session the card has them too
    expect((await new Play().passes(1).shown()).card.map(({ label }) => label)).toContain("EXP per fighting hour");
  });

  test("off: all time from Start counts, and the labels are of an hour", async () => {
    const { data, panel, card } = await session(OFF).passes(90).shown();
    expect([data.seconds, data.status, data.time, panel.includes("EXP per hour"), card.some(({ label }) => label === "EXP per hour")]).toEqual([90, "running", undefined, true, true]);
  });

  test("off and on within a fight loses nothing, and within a wait counts the time between", async () => {
    const fight = session().kills().passes(4.75).kills().passes(5).turns(false).passes(1).turns(true).passes(3.75).kills();
    expect((await fight.shown()).data).toMatchObject({ seconds: 15, time: "mixed" });
    const wait = session().kills().passes(100).turns(false).passes(30.25).turns(true).passes(4.75).kills();
    expect((await wait.shown()).data.seconds).toBe(35);
  });

  test("on in a session that runs: 20 seconds later it waits", async () => {
    const play = session(OFF).passes(50).turns(true).passes(20.25);
    expect((await play.shown()).data).toMatchObject({ status: "running", seconds: 50 });
    expect((await play.passes(0.25).shown()).data).toMatchObject({ status: "waits", seconds: 50 });
  });
});

describe("a kept session", () => {
  const kept = { started: "2026-12-10T10:00:00+00:00", seconds: 60, exp: 1000, exp_lost: 0, mesos: 0, items: [] };
  const goesOn = async (file: object): Promise<{ data: Data; card: Stat[] }> => {
    const play = new Play().clicks("Resume").kills();
    const { last } = await playInTurn(tracker, [...play.passes(11).messages], { ...given, files: { "current.json": JSON.stringify(file) } });
    return { data: last!.data as unknown as Data, card: last!.overview as Stat[] };
  };

  test("says by which rule its seconds were counted", async () => {
    expect([(await goesOn(kept)).data.time, (await goesOn({ ...kept, time: "fighting" })).data.time, (await session().kills().shown()).data.time]).toEqual(["mixed", "fighting", "fighting"]);
  });

  test("keeps what is not in its numbers per hour", async () => {
    const { data, card } = await goesOn({ ...kept, time: "fighting", exp_apart: 400, mesos: 70, mesos_apart: 10 });
    expect(data).toMatchObject({ seconds: 60, exp: 1100, exp_apart: 500, mesos_apart: 10 });
    expect([figure(card, "EXP per fighting hour"), figure(card, "Mesos per fighting hour")]).toEqual(["Per hour: 36,000 over the session", "Per hour: 3,600 over the session"]);
  });

  test.each([{ time: 5 }, { exp_apart: "5" }, { mesos_apart: 0.5 }, { exp_apart: null }])("with %j is refused", (wrong) => expect([isKept(kept), isKept({ ...kept, ...wrong })]).toEqual([true, false]));
});

test("the log tells of each silence of more than 10 seconds with the sign that ended it, and of nothing else", async () => {
  const play = session().passes(30).kills().passes(9.75).kills().passes(10).loses("mp").passes(50).loses("hp").clicks("Pause").passes(50).clicks("Resume").passes(50).kills().passes(13.75).kills();
  expect((await play.shown()).log).toEqual(["no sign of fighting for 10 s, then MP", "no sign of fighting for 50 s, then HP", "no sign of fighting for 14 s, then EXP"]);
});

test("the request for the inventory goes after five minutes in which the session ran, over any number of waits", async () => {
  const play = session(), asks = async (): Promise<boolean> => (await play.shown()).panel.includes(ASKS);
  expect(await (play.passes(400), asks())).toBe(true);
  const fights = (minutes: number): void => { for (let times = 0; times < minutes; times += 1) { for (let time = 0; time < 60; time += 4) play.passes(3.75).kills(); play.passes(60); } };
  fights(3); // each with 20 seconds more until it waits
  expect(await asks()).toBe(true);
  fights(1);
  expect(await asks()).toBe(false);
});

describe("evenings by chance", () => {
  /** What LeafPeek gives a plugin. */
  function ofLeafPeek(): LeafPeek {
    let its: LeafPeek | undefined;
    play((leafpeek) => { its = leafpeek; }, [state({}, { time: 1 })], given);
    return its!;
  }
  const leafpeek = ofLeafPeek(), HOLDS = 20;

  /** Gives the lengths that were shown, and the one that the signs make. `inOrder`: each event comes before its state, and not late. */
  function evening(seed: number, inOrder: boolean): { lengths: number[]; expected: number } {
    const chance = new Chance(seed), session = new Session({ helpers: leafpeek.helpers, get items() { return leafpeek.items; }, log: () => undefined }, "");
    const values = { exp: 1000, hp: 30_000, mp: 30_000 }, late: { at: number; event: Event }[] = [], lengths: number[] = [];
    let time = 100, last: number | null = null, expected = 0, quiet = 0;
    session.resume(time, null, true, true);
    session.watch(state({ ...values }, { time }) as unknown as State, true);
    for (let pictures = 0; pictures < 1500; pictures += 1) {
      time += 0.25;
      if (quiet > 0) quiet -= 1;
      else if (chance.percent(3)) quiet = Math.floor(chance.next() * 200);
      const fights = quiet === 0 && chance.percent(40), kind = chance.of(["exp", "mp", "hp", "exp and mp"] as const), told: Event[] = [];
      if (fights) {
        if (kind.startsWith("exp")) {
          values.exp += 50;
          const gain = (event("exp_progress", { amount: 50, across_gap: false }, time) as unknown as { event: Event }).event;
          if (inOrder || chance.percent(50)) told.push(gain);
          else late.push({ at: time + chance.next() * 3, event: gain });
        }
        if (kind.endsWith("mp")) values.mp -= 1;
        if (kind === "hp") values.hp -= 1;
        if (last !== null && time - last <= HOLDS) expected += time - last;
        last = time;
      }
      for (const one of told) session.add(one);
      session.watch(state({ ...values }, { time }) as unknown as State, true);
      for (const one of late.filter(({ at }) => at <= time)) session.add(one.event);
      late.splice(0, late.length, ...late.filter(({ at }) => at > time));
      lengths.push(session.length(time));
    }
    return { lengths, expected };
  }

  test("the time shown never goes back, also with events that come late and out of order", () => {
    for (let seed = 1; seed <= 100; seed += 1) {
      const { lengths } = evening(seed, false);
      expect(lengths.every((length, at) => at === 0 || length >= lengths[at - 1]! - 1e-9), `evening ${seed}`).toBe(true);
    }
  });

  test("and is the sum of the times of at most 20 seconds between two signs", () => {
    for (let seed = 1; seed <= 100; seed += 1) {
      const { lengths, expected } = evening(seed, true);
      expect(lengths.at(-1), `evening ${seed}`).toBeCloseTo(expected, 6);
    }
  });
});

test("a gain from before the click on Pause that is told after it counts, with its time", async () => {
  const play = session().kills().passes(9.75).kills().passes(9).clicks("Pause");
  const at = play.time - 1;
  expect((await play.tells("exp_progress", { amount: 5, across_gap: false }, at).shown()).data).toMatchObject({ status: "paused", seconds: 18, exp: 205 });
});

test("a gain that is told after a newer sign does not turn the time back", async () => {
  const play = session().kills().passes(9.75).kills().passes(3).loses("mp"), before = (await play.shown()).data.seconds;
  expect((await play.tells("exp_progress", { amount: 5, across_gap: false }, play.time - 2).shown()).data).toMatchObject({ seconds: before, exp: 205 });
});
