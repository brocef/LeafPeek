// Numbers, prices and times as texts, written as LeafPeek itself writes them (tests/ui_parts/formats.json). The web library has the functions.
import { ageText, clockText, exactPrice, numberText, priceRangeText, priceText } from "../../library/src/read/formats.js";

/** For a text that holds a number. A value such as `{ number: 5 }` or `{ price: 5 }` needs none of these: LeafPeek writes it. */
export interface Formats {
  /** 1234.5 is "1,235", and with 2 decimals "1,234.50". */
  number(number: number, decimals?: number): string;
  /** Three figures with K, M or B: "744K", "1.38M". `approx` puts "~" before it. */
  price(mesos: number, approx?: boolean): string;
  /** Every figure: "1,380,000". */
  exactPrice(mesos: number): string;
  /** "744K – 1.38M". */
  priceRange(low: number, high: number, approx?: boolean): string;
  /** How long ago: "53 s ago", "2 h ago". */
  age(seconds: number): string;
  /** A moment, in seconds since 1970, as "2026-12-15 14:03". `zone` is a name such as "UTC" or "Europe/Berlin"; without it the player's own. */
  clock(time: number, zone?: string): string;
}

/** @internal */
export const FORMATS: Formats = Object.freeze<Formats>({
  number: numberText,
  price: priceText,
  exactPrice,
  priceRange: priceRangeText,
  age: ageText,
  clock: clockText,
});
