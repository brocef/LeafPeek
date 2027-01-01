// The rules are those of rust/helpers/src/presence.rs, and rust/books/helpers.jsonl holds both to the same answers.
import type { Event, State } from "../messages.js";
import type { Description, Values } from "../values.js";
import { ofLeafPeek } from "../clocks.js";
import { ANSWERS } from "../fields.js";
import { aNumber, aText, kindOf, options } from "../words.js";
import { aState, equal } from "./common.js";

/** Seconds without a sign after which the player is away. */
const AWAY_AFTER = 120;
/** Seconds between two pictures after which nothing is known of the time between them. */
const GAP = 5;

/** The windows, as in a state's `areas`, with the words for a sign of each. The first one that changed is named. */
const WINDOWS: readonly (readonly [name: string, words: string])[] = [["descriptions", "an item's details"], ["inventory", "the inventory"], ["player_shop", "a shop"], ["shop", "a shop"]];

/** The values that can hold a sign: its words, the part that can hold it, and whether a change of that part is one. */
interface Telling {
  words: string;
  part?: (value: any) => unknown;
  isSign?: (before: any, now: any) => boolean;
}
const falls = (before: number, now: number): boolean => now < before;
const VALUES: ReadonlyMap<string, Telling> = new Map(Object.entries({
  exp: { words: "EXP", isSign: (before: number, now: number) => now > before },
  hp: { words: "HP", isSign: falls },
  mp: { words: "MP", isSign: falls },
  map: { words: "another map" },
  player_shop: { words: "another page of a shop", part: (shop: Values["player_shop"]) => shop.scroll_position },
  descriptions: {
    words: "another item",
    part: (descriptions: Description[]) => descriptions[0],
    // Its stats may not read in one picture, so they say something only when both are there
    isSign: (before: Description, now: Description) => before.name !== now.name || (!!before.equipment && !!now.equipment && !equal(before.equipment, now.equipment)),
  },
} satisfies { [Name in keyof Values]?: Telling }));

/** A time without a sign of the player, which a sign ended. */
export interface Silence {
  start: number;
  end: number;
  /** What ended it, in words such as "EXP" or "another map": nothing that was read from the game. */
  sign: string;
  /** Whether it was long enough for the player to be away. */
  away: boolean;
}

/**
 * Whether the player is there, told by the game's pictures alone and never by the keys or the mouse. A sign is what seldom happens unless somebody plays: EXP that rises, a gain
 * message, HP or MP that falls, another map, a window that opens or closes. In doubt the player is there.
 *
 * Give it every state and every event, in the order in which they come. `see`, `hear` and `sign` each give the silence that a sign has just ended, or null.
 *
 * Times are those of a state or an event (`time`), never `clock.seconds()`, which is another clock.
 */
export class Presence {
  #awayAfter = AWAY_AFTER;
  #quietSince: number;
  #lastPicture: number;
  /** The picture that made the silence long enough; null while the player is there. */
  #foundAt: number | null = null;
  /** What was last read of each value, as far as it can hold a sign. */
  readonly #values = new Map<string, unknown>();
  #windows: Set<string> | null = null;

  /** `time`: the `time` of the first state. `awayAfter`: the seconds without a sign after which the player is away, 120 without it. */
  constructor(time: number, given: { awayAfter?: number } = {}) {
    ofLeafPeek(time, "the time, which new Presence takes first,");
    options(given, ["awayAfter"], "new Presence", "{ awayAfter: 300 }, after the time");
    const { awayAfter = AWAY_AFTER } = given;
    this.awayAfter = awayAfter;
    this.#quietSince = time;
    this.#lastPicture = time;
  }

  /**
   * The seconds without a sign after which the player is away. Set it when the player of your plugin chooses another time: a silence that lasts already goes on, and the new time counts from the next state. Who is away
   * already stays so until the next sign.
   */
  get awayAfter(): number {
    return this.#awayAfter;
  }

  set awayAfter(seconds: number) {
    if (aNumber(seconds, "the awayAfter of a Presence") <= 0) throw new RangeError("the awayAfter of a Presence has to be more than 0 seconds");
    this.#awayAfter = seconds;
  }

  /** While the player is away: when they gave the last sign. Else null. */
  get awaySince(): number | null {
    return this.#foundAt === null ? null : this.#quietSince;
  }

  /** A sign that your plugin knows of itself, such as a click on one of its buttons. `time`: that of the last state. */
  sign(time: number, words: string): Silence | null {
    ofLeafPeek(time, "the time, which Presence.sign takes first,");
    aText(words, "the sign in words, which Presence.sign takes second,");
    if (time <= this.#quietSince) return null; // told late, after a newer one
    const ended = ANSWERS.silence.alone({ start: this.#quietSince, end: time, sign: words, away: this.#foundAt !== null });
    this.#quietSince = time;
    this.#foundAt = null;
    return ended;
  }

  /** Takes in an event. The manifest has to name the kinds: exp_progress, the gain messages, stint_started, game_window_found and capture_resumed. */
  hear(event: Event): Silence | null {
    if (typeof event?.kind !== "string" || typeof event.data !== "object") throw new TypeError(`Presence.hear takes the whole event that on gives, and not ${event && typeof event === "object" ? "a part of it" : kindOf(event)}`);
    const words = ((): string | null => {
      switch (event.kind) {
        case "exp_progress": return typeof event.data.amount === "number" && event.data.amount > 0 ? "EXP" : null;
        case "exp_received": case "mesos_gained": case "item_gained": case "item_not_in_table": return "a gain message";
        case "stint_started": return "a new character";
        case "game_window_found": return "the game is back";
        case "capture_resumed": return event.data.reason === "minimized" ? "the game is back" : null;
        default: return null;
      }
    })();
    if (words === null) return null;
    const { time } = event;
    // It was in the very picture that made the silence long enough, or in one before it, and is told only now: they were not away
    if (this.#foundAt !== null && this.#quietSince < time && time <= this.#foundAt) this.#foundAt = null;
    return this.sign(time, words);
  }

  /** Takes in a state. One without a picture says nothing. */
  see(state: State): Silence | null {
    const time = aState(state, "Presence.see").picture_time ?? null;
    if (time === null || time < this.#lastPicture) return null;
    // Nothing is known of a gap, so the silence begins again after it. One as long as the whole time, such as the computer's sleep, is judged by the first picture after it: with a
    // sign in it somebody played meanwhile, and without one they were away
    const gap = time - this.#lastPicture;
    if (GAP < gap && gap < this.#awayAfter && this.#foundAt === null) this.#quietSince = Math.max(this.#quietSince, time);
    this.#lastPicture = time;
    const words = this.#found(state);
    if (words !== null) return this.sign(time, words);
    if (this.#foundAt === null && time - this.#quietSince >= this.#awayAfter) this.#foundAt = time;
    return null;
  }

  /** The first sign in this state against the one before. Takes in all of it. */
  #found(state: State): string | null {
    let first: string | null = null;
    // What it showed before is long past when a plugin that needs it is turned on again
    for (const [name, area] of Object.entries(state.areas)) if (area.reason === "not_needed") this.#values.delete(name);
    for (const [name, current] of Object.entries(state.values)) {
      const telling = VALUES.get(name);
      if (!telling || !current.visible || current.value === null) continue;
      const now = telling.part ? telling.part(current.value) : current.value;
      if (now === null || now === undefined) continue;
      const before = this.#values.get(name);
      if (before !== undefined && (telling.isSign ? telling.isSign(before, now) : !equal(before, now))) first ??= telling.words;
      this.#values.set(name, now);
    }
    // With no area at all nothing was looked at, as while a capture fails for a moment, and that closes no window
    if (Object.keys(state.areas).length > 0) {
      const windows = new Set(WINDOWS.map(([name]) => name).filter((name) => Object.hasOwn(state.areas, name)));
      const before = this.#windows;
      this.#windows = windows;
      if (before) first ??= WINDOWS.find(([name]) => before.has(name) !== windows.has(name))?.[1] ?? null;
    }
    return first;
  }
}
