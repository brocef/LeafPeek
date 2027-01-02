// Runs a plugin without the game: with messages that a test makes up, or with those of an answer book.
import { refusalOf } from "./check.js";
import { dateIn } from "./computers-clock.js";
import { type Events, FIELDS, noKind } from "./events.js";
import type { Plugin } from "./leafpeek.js";
import type { State } from "./messages.js";
import { ANNOUNCED, PANELS_OF_VALUES } from "./panels.js";
import type { Draw, ToPlugin } from "./protocol.js";
import { Stage, type With } from "./stage.js";
import type { PluginFile } from "./tested.js";
import { turn } from "./turn.js";
import type { Values } from "./values.js";
import { noSuch } from "./words.js";

/** Node's, in which tests run. */
declare const TextDecoder: new (label: string, how: { fatal: boolean; ignoreBOM: boolean }) => { decode(bytes: Uint8Array): string };

export { type Different, type LeftOut, playBook, playBookInTurn, type PlayedBook, type PlayedInTurn } from "./book.js";
export type { BookDatabase } from "./book-database.js";
export type { Draw, ToPlugin } from "./protocol.js";
export type { With } from "./stage.js";
export { type TableName, type TableTexts, tableTexts } from "./tables.js";
export type { PluginFile } from "./tested.js";

export interface Played {
  /** What the plugin drew after each message, or null where a message brings no drawing. */
  drawings: (Draw | null)[];
  /** The last drawing. */
  last: Draw | null;
  /**
   * The lines in the plugin's log: errors in its functions, what it uses and its manifest does not name, and why LeafPeek would refuse a drawing. Empty when all went well.
   *
   * What an `async` function says comes after `play` has ended: use `playInTurn`, or wait for `ended`.
   */
  log: string[];
  /** The plugin's files as they are now, by their names. One that is no text, and a database, is a Uint8Array. */
  readonly files: Record<string, string | Uint8Array>;
  /** Is kept when the plugin's `end` is over, after a message `goodbye`. */
  ended: Promise<void>;
}

/** An error for a name that is none of these. */
function lookAtNames(given: object, known: readonly string[], place: string, what: string): void {
  const strange = Object.keys(given).find((name) => !known.includes(name));
  if (strange !== undefined) throw new TypeError(`${place}: ${noSuch(what, strange, known, true)}`);
}

/** An event, as LeafPeek tells it: `event("exp_received", { amount: 40 })`. A test may leave out what its plugin does not look at. */
export function event<Kind extends keyof Events>(kind: Kind, data: Partial<Events[Kind]> = {}, time = 0): ToPlugin {
  const strange = noKind(kind, { parts: false, toDeveloper: true });
  if (strange !== undefined) throw new TypeError(`event: ${strange}`);
  lookAtNames(data, FIELDS[kind] as readonly string[], `event("${kind}")`, "field in its data");
  if (kind === "value_changed") for (const values of Object.values(data as Partial<Events["value_changed"]>)) if (typeof values === "object" && values !== null) lookAtNames(values, ANNOUNCED, `event("${kind}")`, "value whose change is told");
  return { type: "event", event: { kind, stint: 1, time, sequence: 1, data } } as ToPlugin;
}

const MESSAGES: readonly string[] = ["hello", "settings", "handed", "event", "click", "input", "page", "state", "now", "goodbye"] satisfies ToPlugin["type"][];

const FIELDS_OF_A_STATE = ["time", "picture_time", "new_picture_time", "values", "areas", "scale", "text_size", "unread", "look"];

/** A state in which these values have just been read: `state({ level: 12 })`. `more`: other fields of the state, such as its `time` or `areas`. */
export function state(values: Partial<Values> = {}, more: Partial<State> = {}): ToPlugin {
  lookAtNames(values, Object.keys(PANELS_OF_VALUES), "state", "value");
  lookAtNames(more, FIELDS_OF_A_STATE, "state's second argument", "field");
  const time = more.time ?? 0;
  const read = Object.fromEntries(Object.entries(values).map(([name, value]) => [name, { value, read_at: time, visible: true }]));
  return { type: "state", time, picture_time: time, new_picture_time: time, values: read, areas: {}, scale: 1, text_size: 1, unread: [], ...more };
}

/** The seconds since 1970 of a date with its zone, and how many minutes the zone is ahead. */
function moment(date: string): [seconds: number, ahead: number] {
  const [, sign, hours, minutes] = /(?:Z|([-+])(\d\d):(\d\d))$/.exec(date) ?? [];
  const seconds = Date.parse(date) / 1000;
  if (Number.isNaN(seconds) || !/(Z|[-+]\d\d:\d\d)$/.test(date)) throw new TypeError(`a test's date has its zone, as "2026-12-29T19:58:07-05:00"`);
  return [seconds, sign ? (sign === "-" ? -1 : 1) * (Number(hours) * 60 + Number(minutes)) : 0];
}

/** A plugin that is given one message after the other. */
class Playing {
  readonly stage: Stage;
  readonly #at: (time: number) => void;
  readonly #given: With;
  readonly #drawings: (Draw | null)[] = [];
  #elapsed = 0;
  #refused: string | undefined;
  #ended: Promise<unknown> = Promise.resolve();

  constructor(plugin: Plugin | PluginFile, given: With) {
    const stage = this.stage = new Stage(plugin, given);
    this.#given = given;
    const [begin, ahead] = moment(given.date ?? stage.date);
    this.#at = (time) => { [this.#elapsed, stage.seconds, stage.date] = [time, begin + time, dateIn(begin + time, ahead)]; };
    this.#at(0);
  }

  /** Starts the plugin as LeafPeek does, for a test that sends no `hello` of its own. */
  start(): Promise<void> | undefined {
    if (!this.stage.running) this.stage.tell({ type: "hello", settings: this.#given.settings, development: this.#given.development });
    return this.stage.running?.starting;
  }

  /** Gives it a message, and keeps what it drew. */
  hand(message: ToPlugin): void {
    const { stage } = this;
    if (!MESSAGES.includes(message?.type)) throw new TypeError(`a test's message: ${noSuch("type", String(message?.type), MESSAGES, true)}`);
    if (message.type === "state" || message.type === "now") this.#at(message.time);
    if (message.type === "event") this.#at(Math.max(message.event.time, this.#elapsed));
    const used = message.type === "click" || message.type === "input" || message.type === "page" ? message : undefined;
    if (used && !stage.running?.takes(used.type, used.id)) stage.log.push(`the test's message "${used.type}" goes nowhere: nothing that is drawn takes it with this id`);
    // As LeafPeek sends them: a plugin that changes a message must not change the test's
    const drawing = stage.tell(JSON.parse(JSON.stringify(message)));
    if (drawing instanceof Promise) this.#ended = drawing;
    const drawn = drawing instanceof Promise ? null : drawing;
    this.#drawings.push(drawn);
    const why = drawn ? refusalOf(drawn, stage.manifest?.groups) : this.#refused;
    if (why !== undefined && why !== this.#refused) stage.log.push(`LeafPeek would refuse this drawing. ${why}`);
    this.#refused = why;
  }

  played(): Played {
    const { log, files } = this.stage, drawings = this.#drawings;
    return { drawings, last: drawings.filter((drawing) => drawing !== null).at(-1) ?? null, log, get files() { return textsOf(files); }, ended: this.#ended.then(() => undefined) };
  }
}

/**
 * Starts the plugin, gives it these messages, and says what it drew.
 *
 * `plugin`: its file, `new URL("./kill-counter.js", import.meta.url)`, so that the manifest at its head counts too. Or its function alone.
 */
export function play(plugin: Plugin | PluginFile, messages: Iterable<ToPlugin>, given: With = {}): Played {
  const playing = new Playing(plugin, given);
  /** Everything here is over before `play` is, and nothing that the plugin waits for can come meanwhile. */
  const mayNotWait = (): void => {
    if (!playing.stage.running?.starting) return;
    playing.stage.running.starting.catch(() => undefined);
    throw new TypeError("the plugin's function is async, and play does not wait for it. Use: await playInTurn(plugin, messages)");
  };
  for (const message of messages) {
    playing.hand(message);
    mayNotWait();
  }
  // Without a message the plugin starts all the same, so that what it does wrong there is told
  playing.start();
  mayNotWait();
  return playing.played();
}

/**
 * As `play`, for a plugin that waits for something, as one with files does: gives it a message only when it is done with the one before, as LeafPeek does. An `async` function that waits for a timer counts as done.
 */
export async function playInTurn(plugin: Plugin | PluginFile, messages: Iterable<ToPlugin>, given: With = {}): Promise<Played> {
  const playing = new Playing(plugin, given), [first, ...rest] = messages;
  if (first?.type === "hello") playing.hand(first);
  await playing.start();
  for (const message of first && first.type !== "hello" ? [first, ...rest] : rest) {
    await turn();
    playing.hand(message);
  }
  await turn();
  return playing.played();
}

/** The files by their names: a text, or the bytes of what is none. */
function textsOf(files: ReadonlyMap<string, Uint8Array>): Record<string, string | Uint8Array> {
  const one = (bytes: Uint8Array): string | Uint8Array => {
    try {
      return new TextDecoder("utf-8", { fatal: true, ignoreBOM: true }).decode(bytes);
    } catch {
      return bytes.slice();
    }
  };
  return Object.fromEntries([...files].sort(([name], [other]) => (name < other ? -1 : 1)).map(([name, bytes]) => [name, name.endsWith(".sqlite3") ? bytes.slice() : one(bytes)])); // a small database can look like a text
}
