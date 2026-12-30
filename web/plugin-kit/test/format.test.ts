// A plugin's formats give exactly each case of tests/ui_parts/formats.json.
import { readFileSync } from "node:fs";
import { expect, test } from "vitest";
import { given } from "./given.js";

const { about: _, ...cases } = JSON.parse(readFileSync(new URL("../../../tests/ui_parts/formats.json", import.meta.url), "utf8"));
const { format } = given();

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
