// What a kept session has to look like, so that one that cannot be used is refused when it is read, and does not fail at a later drawing. The rules are those of rust/tracker/src/kept.rs (there until commit 04d1a1ab4).
//
// JSON.parse makes one number of 5 and 5.0, so a whole number that is written with .0 is taken here, where Rust refuses it. And it cannot tell whole numbers above 2^53 apart, so these are refused here. LeafPeek writes neither.

/** The first number that 64 bits cannot hold. */
const BEYOND = 2 ** 63;

/** An item under one tab, or without one. */
export interface KeptPart {
  readonly tab?: string;
  readonly count: number;
  /** Of the two that follow: only once the inventory was seen. */
  readonly used?: number;
  readonly by_messages?: number;
}

/** An item as the file has it. One that is a thing in two tabs has a part for each under `tabs`. */
export interface KeptItem extends KeptPart {
  readonly name: string;
  readonly game_id?: number | null;
  readonly tabs?: readonly KeptPart[];
}

/** What the file holds. */
export interface KeptSession {
  /** The date. */
  readonly started: string;
  /** Can be below 0: old versions could write that. */
  readonly seconds: number;
  /** All that was gained. */
  readonly exp: number;
  readonly exp_lost: number;
  readonly mesos: number;
  readonly items: readonly KeptItem[];
  /** By which rule the seconds were counted: "fighting" where all are time in which the player fought, and "mixed" where some are. Without it none are, as in every session from before 2 January 2027. */
  readonly time?: string;
  /** What of the EXP and the mesos came while the time stood still. It is not in the numbers per hour. */
  readonly exp_apart?: number;
  readonly mesos_apart?: number;
  /** The date of a session that has ended. */
  readonly ended?: string;
}

type Fields = Readonly<Record<string, unknown>>;
const isFields = (value: unknown): value is Fields => typeof value === "object" && value !== null && !Array.isArray(value);
const isWhole = Number.isSafeInteger;
const isText = (value: unknown): value is string => typeof value === "string";
/** Whether it is missing or of this kind. null is not missing. */
const mayBe = (value: unknown, is: (value: unknown) => boolean): boolean => value === undefined || is(value);

const isPart = (part: unknown): boolean => isFields(part) && mayBe(part.tab, isText) && mayBe(part.used, isWhole) && mayBe(part.by_messages, isWhole) && isWhole(part.count);

function isItem(item: unknown): boolean {
  if (!isFields(item) || !isText(item.name) || !isWhole(item.count) || !(item.game_id === null || mayBe(item.game_id, isWhole))) return false;
  const parts = item.tabs === undefined ? [item] : item.tabs;
  return Array.isArray(parts) && parts.length > 0 && parts.every(isPart);
}

/** Whether every value is of the right kind. */
export function isKept(saved: unknown): saved is KeptSession {
  if (!isFields(saved) || !isText(saved.started) || ![saved.ended, saved.time].every((text) => mayBe(text, isText)) || ![saved.exp_apart, saved.mesos_apart].every((apart) => mayBe(apart, isWhole))) return false;
  const { seconds, exp, exp_lost: lost, mesos, items } = saved;
  return typeof seconds === "number" && Math.abs(seconds) < BEYOND && isWhole(exp) && isWhole(lost) && isWhole((exp as number) - (lost as number)) && isWhole(mesos) && Array.isArray(items) && items.every(isItem);
}
