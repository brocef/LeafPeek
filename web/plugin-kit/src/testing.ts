// Runs a plugin without the game: with messages that a test makes up, or with those of an answer book.
import type { Plugin } from "./kit.js";
import type { Draw, Event, State, ToPlugin } from "./messages.js";
import { Stage, type With } from "./stage.js";
import type { Values } from "./values.js";

export { type Different, playBook, type PlayedBook } from "./book.js";
export type { With } from "./stage.js";

export interface Played {
  /** What the plugin drew after each message, or null where a message brings no drawing. */
  drawings: (Draw | null)[];
  /** The last drawing. */
  last: Draw | null;
  /** The lines in the plugin's log, errors in its functions among them. */
  log: string[];
}

/** An event, as LeafPeek tells it: `event("exp_received", { amount: 40 })`. */
export function event(kind: string, data: Event["data"] = {}, time = 0): ToPlugin {
  return { type: "event", event: { kind, stint: 1, time, sequence: 1, data } };
}

/** A state in which these values have just been read: `state({ level: 12 })`. `more`: other fields of the state, such as its `time` or `areas`. */
export function state(values: Partial<Values> = {}, more: Partial<State> = {}): ToPlugin {
  const time = more.time ?? 0;
  const read = Object.fromEntries(Object.entries(values).map(([name, value]) => [name, { value, read_at: time, visible: true }]));
  return { type: "state", time, picture_time: time, new_picture_time: time, values: read, areas: {}, scale: 1, text_size: 1, unread: [], ...more };
}

/** Starts the plugin, gives it these messages, and says what it drew. */
export function play(plugin: Plugin, messages: Iterable<ToPlugin>, given: With = {}): Played {
  const stage = new Stage(plugin, given);
  // As LeafPeek sends them: a plugin that changes a message must not change the test's
  const drawings = Array.from(messages, (message) => stage.tell(JSON.parse(JSON.stringify(message))));
  return { drawings, last: drawings.filter((drawing) => drawing !== null).at(-1) ?? null, log: stage.log };
}
