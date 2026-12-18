// The formats give exactly each case of tests/ui_parts/formats.json, read from where it is (never a copy).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { ageText, clockText, exactPrice, numberText, priceRangeText, priceText } from "../src/read/formats.js";

const FILE = join(import.meta.dirname, "..", "..", "..", "tests", "ui_parts", "formats.json");
const cases = JSON.parse(readFileSync(FILE, "utf-8"));

type Case = Record<string, any>;
const LISTS: Record<string, [(c: Case) => string, (c: Case) => [string, string][]]> = {
  numbers: [(c) => `${c.number} with ${c.decimals} decimals`, (c) => [[numberText(c.number, c.decimals), c.text]]],
  prices: [(c) => `the price ${c.price}`, (c) => [[priceText(c.price), c.text], [exactPrice(c.price), c.exact]]],
  price_ranges: [(c) => `the range ${c.price_range} (approx ${c.approx})`,
    (c) => [[priceRangeText(c.price_range[0], c.price_range[1], c.approx), c.text]]],
  approx_prices: [(c) => `the price ${c.price} (approx ${c.approx})`, (c) => [[priceText(c.price, c.approx), c.text]]],
  ages: [(c) => `${c.seconds} seconds ago`, (c) => [[ageText(c.seconds), c.text]]],
  clocks: [(c) => `the time ${c.time} in ${c.zone}`, (c) => [[clockText(c.time, c.zone), c.text]]],
};

describe("formats.json", () => {
  it("has only the lists this test knows, none of them empty", () => {
    const lists = Object.keys(cases).filter((key) => key !== "about");
    expect(lists.sort()).toEqual(Object.keys(LISTS).sort());
    for (const list of lists) expect(cases[list].length, list).toBeGreaterThan(0);
  });

  for (const [list, [name, check]] of Object.entries(LISTS)) {
    describe(list, () => {
      for (const c of (cases[list] ?? []) as Case[]) {
        it(name(c), () => {
          for (const [found, expected] of check(c)) expect(found).toBe(expected);
        });
      }
    });
  }
});
