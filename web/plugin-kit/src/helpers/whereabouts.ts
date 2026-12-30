// The rules are those of rust/helpers/src/whereabouts.rs, and rust/books/helpers.jsonl holds both to the same answers.

import { aText, kindOf } from "../words.js";

/**
 * What an event `whereabouts_changed` says, in words such as "world Windia, channel 3". `now` is the event's `data`. `worldBefore` is the world that was known before it: one that
 * stayed is not named again.
 */
export function whereaboutsInWords(now: { server?: string | null; channel?: number | null }, worldBefore: string | null = null): string {
  if (typeof now !== "object" || now === null || (now.server === undefined && now.channel === undefined)) throw new TypeError(`whereaboutsInWords takes the data of an event whereabouts_changed, and not ${now && typeof now === "object" ? "another object" : kindOf(now)}`);
  if (worldBefore !== null) aText(worldBefore, "the world before, which whereaboutsInWords takes second,");
  const server = now.server ?? null;
  const channel = now.channel ?? null;
  if (server === null) return "the world is not known any more"; // and with it the channel
  if (server !== worldBefore) return channel === null ? `world ${server}` : `world ${server}, channel ${channel}`;
  return channel === null ? "the channel is not known any more" : `channel ${channel}`;
}
