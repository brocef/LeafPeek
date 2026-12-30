// A plugin's formats give exactly each case of tests/ui_parts/formats.json.
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import type { LeafPeek } from "../src/index.js";
import { play, state } from "../src/testing.js";

const { about: _, ...cases } = JSON.parse(readFileSync(new URL("../../../tests/ui_parts/formats.json", import.meta.url), "utf8"));
/** The formats at this date. */
function at(date: string): LeafPeek["format"] {
  let found: LeafPeek["format"] | undefined;
  play((leafpeek) => { found = leafpeek.format; }, [state()], { date });
  return found as LeafPeek["format"];
}
/** The cases have dates of all years. So the clock stands where LeafPeek's own and the computer's cannot be told apart. */
const format = at("1970-01-01T00:00:00Z");

const LISTS: Record<string, (one: any) => [string, string][]> = {
  numbers: ({ number, decimals, text }) => [[format.number(number, decimals), text], ...(decimals === 0 ? [[format.number(number), text] as [string, string]] : [])],
  prices: ({ price, text, exact }) => [[format.price(price), text], [format.exactPrice(price), exact]],
  price_ranges: ({ price_range: [low, high], approx, text }) => [[format.priceRange(low, high, approx), text]],
  approx_prices: ({ price, approx, text }) => [[format.price(price, approx), text]],
  ages: ({ seconds, text }) => [[format.age(seconds), text]],
  clocks: ({ time, zone, text }) => [[format.clock(time, zone), text]],
};

test("a plugin writes numbers, prices and times as LeafPeek does", () => {
  expect(Object.keys(cases).sort()).toEqual(Object.keys(LISTS).sort());
  for (const [list, written] of Object.entries(LISTS)) {
    expect(cases[list].length).toBeGreaterThan(0);
    for (const one of cases[list]) for (const [now, text] of written(one)) expect(now, JSON.stringify(one)).toBe(text);
  }
});

test("what a format would write wrongly is an error", () => {
  const strict = at("2026-12-29T20:00:00Z");
  const now = Date.parse("2026-12-29T20:00:00Z") / 1000;
  expect([strict.clock(now, "UTC"), strict.age(-2), strict.priceRange(5, 5)]).toEqual(["2026-12-29 20:00", "0 s ago", "5 – 5"]);
  const ask = strict as unknown as Record<string, (...given: unknown[]) => unknown>;
  for (const [asked, why] of [
    [() => strict.clock(812), "format.clock takes seconds since 1970, and this is a time of LeafPeek's own clock. Write format.clock(clock.secondsOf(event.time))"],
    [() => strict.age(now - 812), "format.age takes how many seconds ago it was, both times from one clock"],
    [() => strict.priceRange(5000, 100), "format.priceRange takes the lower price first"],
    [() => ask.number(undefined), "what format.number takes has to be a number, and not undefined"],
    [() => ask.number(5, 1.5), "the decimals of format.number has to be a whole number"],
    [() => ask.price("12"), "what format.price takes has to be a number, and not a text"],
    [() => ask.exactPrice(null), "what format.exactPrice takes has to be a number, and not null"],
    [() => ask.age(NaN), "what format.age takes has to be a number, and not NaN"],
    [() => ask.clock(now, 5), "the zone of format.clock has to be a text, and not a number"],
  ] as const) expect(asked).toThrow(why);
});
