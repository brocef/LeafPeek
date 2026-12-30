// The kinds of events and what each one's `data` holds. docs/design.md, sections 7.5 and 8, says when each comes. test/events.test.ts holds this to the code of the core that makes them.
import { ANNOUNCED } from "./panels.js";
import type { Values } from "./values.js";
import { kindOf, noSuch } from "./words.js";

/** What is no picture, in one word: "window_gone", "minimized", "off_screen", "permission_missing", "timed_out", "failed" or "stream_lost". */
export type CaptureReason = "window_gone" | "minimized" | "off_screen" | "permission_missing" | "timed_out" | "failed" | "stream_lost";

/** The values of which a change is told. Of any other look at `state.values`. */
export type AnnouncedValue = "level" | "exp" | "exp_percent" | "exp_format" | "hp" | "hp_max" | "mp" | "mp_max" | "character_name" | "job" | "map";

/** Values by their names, as an event `value_changed` has them. */
export type ChangedValues = { [Name in AnnouncedValue]?: Values[Name] | null };

/** What the `data` of each kind of event holds. */
export interface Events {
  /** A character came into sight. */
  stint_started: { size: [width: number, height: number] };
  /** `reason`: "character_changed", "character_unknown", "another_window" or "window_gone". */
  stint_ended: { reason: string; character_name: string | null };
  game_window_found: { size: [width: number, height: number] };
  game_window_lost: {};
  /** No pictures come for now. */
  capture_paused: { reason: CaptureReason };
  /** They come again. `length`: how many seconds there were none. */
  capture_resumed: { reason: CaptureReason; length: number };
  /** LeafPeek is not sure whether it is still the same character. */
  identity_check_started: {};
  /** It is. If it is another one, `stint_ended` comes in place of this. */
  identity_check_ended: { outcome: "same_character" };
  /** Something keeps LeafPeek from reading, in a sentence for the player. */
  problem: { text: string; panel?: string };
  problem_ended: { text: string; panel: string };
  /** More events came than the plugin took. `kinds`: how many of each kind are gone. */
  events_dropped: { kinds: Record<string, number> };
  /** `old` and `new` hold the values that are read together, also those of them that stayed the same. `old` is null and `first` true for the first ones. */
  value_changed: { old: ChangedValues | null; new: ChangedValues; first: boolean; across_gap: boolean };
  /** `since`: from when on the character was on this channel for certain. */
  whereabouts_changed: { server: string | null; channel: number | null; since: number | null };
  /** null where the level does not read. */
  level_up: { old: number | null; new: number | null; across_gap: boolean };
  /** `amount` is below 0 where EXP was lost, and null where it cannot be told, for the `reason`. `gained`, `lost` and `net` are of the whole stint. */
  exp_progress: { amount: number | null; estimated: boolean; reason: "table_missing" | "level_unknown" | null; across_gap: boolean; gained: number; lost: number; net: number };
  died: { exp_lost: number | null; across_gap: boolean };
  /** The loss of EXP became known, or grew. */
  death_updated: { exp_lost: number };
  revived: {};
  /** The game's message at the bottom right. */
  exp_received: { amount: number; party_bonus: boolean };
  mesos_gained: { amount: number };
  /** `id`: null when several items have the name. `ids` has all of them. */
  item_gained: { item: string; count: number; category: string; id: number | null; ids: number[] };
  /** The same for a name that LeafPeek's tables do not have. */
  item_not_in_table: { item: string; count: number; category: string };
  /** An item that the tables do not have was seen for the first time. */
  new_item: { item: string; category: string | null; seen_in: string };
}

/** What `on` takes: a kind of event, or the change of one value, such as "value_changed:map". */
export type EventKind = keyof Events | `value_changed:${AnnouncedValue}`;

/** The kind that an event has which comes for this. */
export type KindOfEvent<Kind extends EventKind> = Kind extends keyof Events ? Kind : "value_changed";

/** The fields of each kind's `data`. @internal */
export const FIELDS: { readonly [Kind in keyof Events]: readonly (keyof Events[Kind])[] } = {
  stint_started: ["size"],
  stint_ended: ["reason", "character_name"],
  game_window_found: ["size"],
  game_window_lost: [],
  capture_paused: ["reason"],
  capture_resumed: ["reason", "length"],
  identity_check_started: [],
  identity_check_ended: ["outcome"],
  problem: ["text", "panel"],
  problem_ended: ["text", "panel"],
  events_dropped: ["kinds"],
  value_changed: ["old", "new", "first", "across_gap"],
  whereabouts_changed: ["server", "channel", "since"],
  level_up: ["old", "new", "across_gap"],
  exp_progress: ["amount", "estimated", "reason", "across_gap", "gained", "lost", "net"],
  died: ["exp_lost", "across_gap"],
  death_updated: ["exp_lost"],
  revived: [],
  exp_received: ["amount", "party_bonus"],
  mesos_gained: ["amount"],
  item_gained: ["item", "count", "category", "id", "ids"],
  item_not_in_table: ["item", "count", "category"],
  new_item: ["item", "category", "seen_in"],
};

/** Two that had other names once. */
const RENAMED: Readonly<Record<string, string>> = { session_started: "stint_started", session_ended: "stint_ended" };

/** Why this is no kind of event, or undefined. `parts`: whether the change of one value is one here. `toDeveloper`: as `noSuch` has it. @internal */
export function noKind(kind: unknown, { parts = true, toDeveloper = false } = {}): string | undefined {
  if (typeof kind !== "string") return `the kind of an event is a text, and not ${kindOf(kind)}`;
  if (Object.hasOwn(FIELDS, kind)) return undefined;
  if (Object.hasOwn(RENAMED, kind)) return `the event ${kind} is now called ${RENAMED[kind]}`;
  const value = /^value_changed:(.*)$/s.exec(kind)?.[1];
  if (value === undefined || !parts) return noSuch("event", kind, Object.keys(FIELDS), toDeveloper);
  return ANNOUNCED.includes(value) ? undefined : `${noSuch("value whose change is told", value, ANNOUNCED, toDeveloper).replace(/(?<!\?)$/, ".")} Look at any other in state.values`;
}
