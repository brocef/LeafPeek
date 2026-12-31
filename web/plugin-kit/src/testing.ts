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
import type { Values } from "./values.js";
import { noSuch } from "./words.js";

export { type Different, playBook, type PlayedBook } from "./book.js";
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
   * What an `async` function says comes after `play` has ended: wait for `ended`, or for whatever the plugin waits for.
   */
  log: string[];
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

/**
 * Starts the plugin, gives it these messages, and says what it drew.
 *
 * `plugin`: its file, `new URL("./kill-counter.js", import.meta.url)`, so that the manifest at its head counts too. Or its function alone.
 */
export function play(plugin: Plugin | PluginFile, messages: Iterable<ToPlugin>, given: With = {}): Played {
  const stage = new Stage(plugin, given);
  const [begin, ahead] = moment(given.date ?? stage.date);
  let elapsed = 0;
  const at = (time: number): void => { [elapsed, stage.seconds, stage.date] = [time, begin + time, dateIn(begin + time, ahead)]; };
  at(0);
  let refused: string | undefined;
  let ended: Promise<unknown> = Promise.resolve();
  const drawings = Array.from(messages, (message) => {
    if (!MESSAGES.includes(message?.type)) throw new TypeError(`a test's message: ${noSuch("type", String(message?.type), MESSAGES, true)}`);
    if (message.type === "state" || message.type === "now") at(message.time);
    if (message.type === "event") at(Math.max(message.event.time, elapsed));
    const used = message.type === "click" || message.type === "input" || message.type === "page" ? message : undefined;
    if (used && !stage.running?.takes(used.type, used.id)) stage.log.push(`the test's message "${used.type}" goes nowhere: nothing that is drawn takes it with this id`);
    // As LeafPeek sends them: a plugin that changes a message must not change the test's
    const drawing = stage.tell(JSON.parse(JSON.stringify(message)));
    if (drawing instanceof Promise) {
      ended = drawing;
      return null;
    }
    const why = drawing ? refusalOf(drawing, stage.manifest?.groups) : refused;
    if (why !== undefined && why !== refused) stage.log.push(`LeafPeek would refuse this drawing. ${why}`);
    refused = why;
    return drawing;
  });
  // Without a message the plugin starts all the same, so that what it does wrong there is told
  if (!stage.running) stage.tell({ type: "hello", settings: given.settings, development: given.development });
  return { drawings, last: drawings.filter((drawing) => drawing !== null).at(-1) ?? null, log: stage.log, ended: ended.then(() => undefined) };
}
