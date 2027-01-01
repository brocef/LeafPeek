// The Progression Tracker on a folder whose answers a test gives: each use of a file waits until the test lets it be done or refuses it, and the plugin can end in the middle of one.
import { readFileSync } from "node:fs";
import { type Draw, type ToPlugin, event, state, tableTexts } from "@leafpeek/plugin-kit/testing";
import { expect } from "vitest";
import { inMemory } from "../../web/plugin-kit/src/files-in-memory.js";
import type { Came, Folder, Refused, Wanted } from "../../web/plugin-kit/src/files.js";
import { Running } from "../../web/plugin-kit/src/kit.js";
import type { Plugin } from "../../web/plugin-kit/src/leafpeek.js";
import { turn } from "../../web/plugin-kit/src/turn.js";
import tracker from "../progression_tracker/index.js";

const tables = tableTexts(["items"], (file) => readFileSync(new URL(`../../leafpeek/tables/${file}`, import.meta.url), "utf8"));

/** A session as it lies in a file. */
export interface Saved {
  started: string;
  seconds: number;
  exp: number;
  ended?: string;
  [more: string]: unknown;
}
/** One without items. */
export const session = (more: Partial<Saved> = {}): Saved => ({ started: "2026-12-10T10:00:00+00:00", seconds: 60, exp: 5, exp_lost: 0, mesos: 0, items: [], ...more });
export const lineOf = (...sessions: object[]): string => sessions.map((one) => `${JSON.stringify(one)}\n`).join("");

/** What lies in the plugin's folder, whichever plugin uses it. */
export class Disk {
  readonly files = new Map<string, Uint8Array>();
  /** Names at which a folder lies in a file's place. */
  readonly folders = new Set<string>();
  readonly does: Folder = inMemory(this.files, this.folders);

  constructor(files: Readonly<Record<string, string | Uint8Array>> = {}) {
    for (const [name, content] of Object.entries(files)) this.lay(name, content);
  }

  lay(name: string, content: string | Uint8Array | object): void {
    this.files.set(name, content instanceof Uint8Array ? content : new TextEncoder().encode(typeof content === "string" ? content : JSON.stringify(content)));
  }

  text(name: string): string | null {
    const bytes = this.files.get(name);
    return bytes ? new TextDecoder("utf-8", { ignoreBOM: true }).decode(bytes) : null;
  }

  get names(): string[] {
    return [...this.files.keys()].sort();
  }

  get current(): Saved | null {
    const text = this.text("current.json");
    return text === null ? null : JSON.parse(text) as Saved;
  }

  /** The sessions in all lists, the oldest first. Lines that are none are left out. */
  get sessions(): Saved[] {
    const number = (name: string): number => Number(/\d+/.exec(name)?.[0] ?? Infinity);
    return this.names.filter((name) => /^sessions(-\d+)?\.jsonl$/.test(name)).sort((one, other) => number(one) - number(other)).flatMap((name) => this.text(name)!.split(/[\r\n]/)).flatMap((line) => {
      try {
        return [JSON.parse(line) as Saved];
      } catch {
        return [];
      }
    });
  }

  /** The EXP of each, by which the tests tell them apart. */
  get exps(): number[] {
    return this.sessions.map(({ exp }) => exp);
  }
}

/** "write current.json", and so on. */
const named = (wanted: Wanted): string => (wanted.does === "list" ? "list" : `${wanted.does} ${wanted.name}`);
export type Answer = "done" | Refused;
/** LeafPeek ends at this use: before it is done, or once it is done and the plugin has not heard of it. */
export type Ends = "ends before" | "ends after";

/** One run of the plugin, from its start until it ends in one way or another. */
export class Player {
  /** What the plugin waits for. The kit asks for one thing after the other. */
  #waiting: { wanted: Wanted; over: (came: Came) => void } | null = null;
  /** Without one each use waits for the test. */
  answers: ((use: string) => Answer | Ends) | null;
  /** All uses that the plugin asked for. */
  readonly uses: string[] = [];
  readonly log: string[] = [];
  #running!: Running;
  #gone = false;
  #isReady = false;
  drawing: Draw | null = null;

  private constructor(readonly disk: Disk, public time: number, answers: Player["answers"]) {
    this.answers = answers;
  }

  /** The plugin, once it is ready, or once it waits for a file. */
  static async starts(disk: Disk, { time = 100, answers = () => "done" }: { time?: number; answers?: Player["answers"] } = {}): Promise<Player> {
    const player = new Player(disk, time, answers);
    player.#running = new Running(tracker as unknown as Plugin, { // the kit's sources and what is built of them have classes of their own
      type: "hello", settings: { pause_when_away: false, away_after_minutes: 2 } }, {
      where: "program", tables, log: (line) => player.log.push(line), files: (wanted) => player.#asks(wanted),
      clock: { seconds: () => player.time, date: () => player.date },
    });
    void player.#running.starting?.then(() => { player.#isReady = true; });
    await turn();
    if (player.#isReady) await player.after(0);
    return player;
  }

  /** The clock goes on from one player to the next, as far as the test gives each its time. */
  get date(): string {
    return dateOf(this.time);
  }

  async #asks(wanted: Wanted): Promise<Came> {
    if (this.#gone) return new Promise(() => undefined);
    this.uses.push(named(wanted));
    if (!this.answers) return new Promise((over) => { this.#waiting = { wanted, over }; });
    const answer = this.answers(named(wanted));
    if (answer === "ends before" || answer === "ends after") {
      this.#gone = true;
      if (answer === "ends after") await this.disk.does(wanted);
      return new Promise(() => undefined);
    }
    return answer === "done" ? this.disk.does(wanted) : { refused: answer };
  }

  /** The use that waits for the test, or null. */
  get waitsFor(): string | null {
    return this.#waiting && named(this.#waiting.wanted);
  }

  /** Lets these be done, one after the other, each of which the plugin has to wait for by then. */
  async lets(...uses: string[]): Promise<void> {
    for (const use of uses) await this.#settles(use, "done");
  }

  async refuses(use: string, why: Refused = "failed"): Promise<void> {
    await this.#settles(use, why);
  }

  async #settles(use: string, answer: Answer): Promise<void> {
    expect(this.waitsFor).toBe(use);
    await this.settle(answer);
  }

  async settle(answer: Answer): Promise<void> {
    const { wanted, over } = this.#waiting!;
    this.#waiting = null;
    over(answer === "done" ? await this.disk.does(wanted) : { refused: answer });
    await turn();
  }

  /** Lets everything be done that it waits for, and what follows from it. */
  async letsAll(): Promise<void> {
    while (this.#waiting) await this.settle("done");
  }

  async hand(message: ToPlugin): Promise<void> {
    if (this.#gone) return;
    if (!this.#isReady) return; // LeafPeek hands a plugin nothing before it is ready
    const drawing = this.#running.receive(message);
    if (drawing && !(drawing instanceof Promise)) this.drawing = drawing;
    await turn();
  }

  /** So many seconds later LeafPeek has a picture. */
  async after(seconds: number): Promise<void> {
    this.time += seconds;
    await this.hand(state({}, { time: this.time }));
  }

  async gains(amount: number, time = this.time): Promise<void> {
    await this.hand(event("exp_progress", { amount, across_gap: false }, time));
  }

  async clicks(button: string): Promise<void> {
    if (!this.#gone) expect(this.buttons, `the button ${button}`).toContain(button);
    await this.hand({ type: "click", id: this.#idOf(button) ?? button });
  }

  get #pieces(): { text?: string; button?: string; id?: string }[] {
    return ((this.drawing?.panel ?? []) as { pieces?: object[] }[]).flatMap(({ pieces }) => pieces ?? []);
  }

  #idOf(button: string): string | undefined {
    return this.#pieces.find((piece) => piece.button === button)?.id;
  }

  get buttons(): string[] {
    return this.#pieces.flatMap(({ button }) => button ?? []);
  }

  /** All lines of the panel. */
  get panel(): string {
    return ((this.drawing?.panel ?? []) as { pieces?: { text?: string }[] }[]).map(({ pieces }) => (pieces ?? []).map(({ text }) => text ?? "").join("")).join("\n");
  }

  /** What the plugin says of the files, which is the one line in the colour for what is bad. */
  get notice(): string {
    return ((this.drawing?.panel ?? []) as { tone?: string; pieces?: { text?: string }[] }[]).filter(({ tone }) => tone === "bad").map(({ pieces }) => pieces?.[0]?.text).join("\n");
  }

  /** The session that is shown. */
  get shown(): (Saved & { status: string }) | null {
    return (this.drawing?.data ?? null) as (Saved & { status: string }) | null;
  }

  /** LeafPeek is ended in the middle of whatever goes on. `done`: the use that waits is still done, but the plugin never hears of it. */
  async killed({ done = false } = {}): Promise<void> {
    this.#gone = true;
    const waiting = this.#waiting;
    this.#waiting = null;
    if (done && waiting) await this.disk.does(waiting.wanted);
  }

  /** LeafPeek says goodbye. `over` is kept once the plugin is done, which this does not wait for. */
  async goodbye(): Promise<{ over: Promise<void> }> {
    const over = this.#running.receive({ type: "goodbye" }).then(() => { this.#gone = true; });
    await turn();
    return { over };
  }

  /** A session of 20 seconds in which so much EXP was gained. It runs on. */
  async plays(exp: number): Promise<void> {
    await this.clicks("Start session");
    await this.after(20);
    await this.gains(exp);
    await this.after(0.5);
  }
}

const BEGIN = Date.parse("2026-12-27T19:00:00Z");
/** The date at this time of LeafPeek's. Each tenth of a second has one of its own. */
export const dateOf = (time: number): string => `${new Date(BEGIN + Math.round(time * 1000)).toISOString().slice(0, 23)}+00:00`;
