// How a display writes values (tests/ui_parts/formats.json), as leafpeek/host/ui_parts.py's formats do, case for case: numbers,
// prices, price ranges, ages and clocks, in English (United States) style.
import { floorOf, scaled, written } from "./decimal.js";

/** UTC seconds of the first moment of year 1 and the last second of year 9999: the years every display's clock can write. */
export const EARLIEST_TIME = -62_135_596_800;
export const LATEST_TIME = 253_402_300_799;
const DAY = 86_400;

/** 1234.5 is "1,235"; with 2 decimals, "1,234.50". Rounded half away from zero. */
export function numberText(n: number, decimals = 0): string {
  return written(scaled(n, decimals), decimals);
}

/** Whole mesos with separators: "1,380,000". */
export function exactPrice(price: number): string {
  return numberText(price);
}

/** Three significant figures with K, M or B: "744K", "1.38M"; under 1,000, the whole mesos. Rounded on the exact figure. */
export function shortPrice(price: number): string {
  const whole = scaled(price, 0);
  const size = whole < 0n ? -whole : whole;
  if (size < 1000n) return written(whole, 0);
  let figures = size.toString().length - 1; // the power of ten of its first digit
  const divisor = 10n ** BigInt(figures - 2);
  let kept = size / divisor + ((size % divisor) * 2n >= divisor ? 1n : 0n);
  if (kept >= 1000n) {
    // 999,500 rounds up to 1,000,000
    figures += 1;
    kept /= 10n;
  }
  const unit = Math.min(Math.floor(figures / 3), 3);
  const power = figures - 2 - 3 * unit;
  const units = power >= 0 ? kept * 10n ** BigInt(power) : kept;
  return written(whole < 0n ? -units : units, Math.max(0, -power)) + " KMB"[unit].trim();
}

/** A price in its short form, with "~" before it when it is approximate. */
export function priceText(price: number, approx = false): string {
  return (approx ? "~" : "") + shortPrice(price);
}

/** "744K – 1.38M"; `approx` puts "~" before it. */
export function priceRangeText(low: number, high: number, approx = false): string {
  return `${approx ? "~" : ""}${shortPrice(low)} – ${shortPrice(high)}`;
}

/** How long ago: whole seconds under a minute ("53 s ago"), then minutes, hours and days, each rounded down. */
export function ageText(seconds: number): string {
  const found = floorOf(seconds);
  const whole = found < 0n ? 0n : found;
  for (const [size, unit] of [[86_400n, "d"], [3_600n, "h"], [60n, "min"]] as const) {
    if (whole >= size) return `${whole / size} ${unit} ago`;
  }
  return `${whole} s ago`;
}

function two(n: number): string {
  return String(n).padStart(2, "0");
}

function writtenUtc(moment: Date): string {
  return `${String(moment.getUTCFullYear()).padStart(4, "0")}-${two(moment.getUTCMonth() + 1)}-${two(moment.getUTCDate())} `
    + `${two(moment.getUTCHours())}:${two(moment.getUTCMinutes())}`;
}

function writtenIn(moment: Date, zone: string | undefined): string {
  const format = new Intl.DateTimeFormat("en-US", {
    timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  });
  const parts = Object.fromEntries(format.formatToParts(moment).map((part) => [part.type, part.value]));
  return `${parts.year.padStart(4, "0")}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute}`;
}

/**
 * A moment (UTC seconds since 1970, in the years 1 to 9999) as date and time to the minute in a time zone, by default the
 * browser's: "2026-12-15 14:03". Within a day of the first or last moment of those years, and for a zone name this browser
 * does not know, it is written in UTC followed by " UTC". Never throws for a time in those years.
 */
export function clockText(time: number, zone?: string): string {
  const whole = Number(floorOf(time));
  const moment = new Date(whole * 1000);
  if (zone === "UTC") return writtenUtc(moment);
  if (!(EARLIEST_TIME + DAY <= whole && whole <= LATEST_TIME - DAY)) return `${writtenUtc(moment)} UTC`;
  try {
    return writtenIn(moment, zone);
  } catch {
    // RangeError: a zone name this browser does not know
    return `${writtenUtc(moment)} UTC`;
  }
}
