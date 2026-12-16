// The small readers every part uses (leafpeek/host/ui_parts.py, `_n` to `_dicts`). Each takes any JSON value and never throws.
import { EARLIEST_TIME, LATEST_TIME } from "./formats.js";

/** The largest whole number JavaScript and Python's floats both hold exactly. */
export const BIGGEST = 2 ** 53 - 1;
/** Pixels from 0, for shapes' places and sizes only. */
export const FARTHEST = 20_000;
export const COLOUR = /^#[0-9a-fA-F]{6}$/;

export type Json = unknown;
export type Dict = Record<string, Json>;

export function isDict(value: Json): value is Dict {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** A finite number at most `most` from 0, not true or false. */
export function within(value: Json, most: number): value is number {
  return typeof value === "number" && Number.isFinite(value) && Math.abs(value) <= most;
}

/** A number a part may hold, or null for anything else (true and false, too large, not finite, not a number). */
export function n(value: Json): number | null {
  return within(value, BIGGEST) ? value : null;
}

/** A whole number. JSON's 2.0 arrives as 2, so it counts (the host never sends one; the spec accepts the difference). */
export function whole(value: Json): value is number {
  return typeof value === "number" && Number.isInteger(value);
}

/** A value's time, or null outside the years 1 to 9999. */
export function time(value: Json): number | null {
  const found = n(value);
  return found !== null && EARLIEST_TIME <= found && found <= LATEST_TIME ? found : null;
}

export function s(value: Json): string | null {
  return typeof value === "string" ? value : null;
}

export function choice<T extends string>(value: Json, choices: readonly T[], fallback: T): T {
  return typeof value === "string" && (choices as readonly string[]).includes(value) ? (value as T) : fallback;
}

export function b(value: Json, fallback = false): boolean {
  return typeof value === "boolean" ? value : fallback;
}

export function strength(value: Json): number {
  return whole(value) && value >= 0 && value <= 3 ? value : 3;
}

export function dicts(value: Json): Dict[] {
  return Array.isArray(value) ? value.filter(isDict) : [];
}

/** A colour written as "#" and six hex digits, or null. */
export function colour(value: Json): string | null {
  return typeof value === "string" && COLOUR.test(value) ? value : null;
}
