// What the Debugger's answer books do not ask.
import { readFileSync } from "node:fs";
import type { PlayerShop } from "@leafpeek/plugin-kit";
import { play, state, tableTexts } from "@leafpeek/plugin-kit/testing";
import { expect, test } from "vitest";
import { PANELS_OF_READERS } from "../../web/plugin-kit/src/panels.js";
import { shows } from "../debugger/areas.js";
import { justBefore } from "../debugger/between.js";
import { wide } from "../debugger/geometry.js";
import theDebugger from "../debugger/index.js";
import { fitting } from "../debugger/unread.js";
import { cut, fixed, lettersIn } from "../debugger/words.js";

/** A new reader of LeafPeek's has to be thought of: a label of its own, a group, or the place of another one. Of these two the area is enough. */
test("the Debugger knows how to show what each reader reads, but for two of which it has the box alone", () => {
  expect(Object.keys(PANELS_OF_READERS).filter((reader) => !shows(reader))).toEqual(["to_sell", "character_info"]);
});

test("a text that is cut to a width is as long as it can be", () => {
  /** As the Debugger in Rust did it: each length is tried, the longest first. */
  const tried = (text: string, size: number, room: number): string => {
    for (let longest = lettersIn(text); longest >= 24; longest -= 1) if (wide(cut(text, longest), size) <= room) return cut(text, longest);
    return text;
  };
  // The narrowest and the widest letters, each kind of text that the Debugger writes, and letters that are two units of a JavaScript text
  const texts = [
    "i".repeat(60), "W".repeat(60), "iW".repeat(40), "a. name: the known letters do not fit all of it", "b. lines 2 (STR), 3 (DEX) and 4 (Weapon Def.) of 7 found: label read, value not", "🍁".repeat(30), "a🍁 …".repeat(12),
    "short", "exactly twenty-four long",
  ];
  let isCut = 0;
  for (const text of texts) {
    for (const size of [7.5, 10, 20]) {
      const whole = wide(text, size);
      for (let room = 0; room <= whole + size; room += size / 4) {
        const found = fitting(text, size, room);
        expect(found, `${text} at ${size} in ${room}`).toBe(tried(text, size, room));
        isCut += Number(found !== text);
      }
    }
  }
  expect(isCut).toBeGreaterThan(500);
});

test("a number exactly in the middle is rounded to the even one", () => {
  expect([0.5, 1.5, 2.5, 1234.5, 0.49999999999999994, 2.5000000000000004, -0.5, -1.5].map((number) => fixed(number))).toEqual(["0", "2", "2", "1234", "0", "3", "-0", "-2"]);
  expect([0.25, 0.35, 0.75, 12.05, 3].map((number) => fixed(number, 1))).toEqual(["0.2", "0.3", "0.8", "12.1", "3.0"]);
});

test("the time just before another one is smaller, and nothing lies between them", () => {
  for (const time of [0, 1, 0.1, 1000.25, 1e9, 2 ** 52, -1, -1000.25]) {
    const before = justBefore(time);
    expect(before, String(time)).toBeLessThan(time);
    expect([before, time], String(time)).toContain((before + time) / 2);
  }
  expect([justBefore(0), justBefore(1), justBefore(-1)]).toEqual([-Number.MIN_VALUE, 1 - Number.EPSILON / 2, -1 - Number.EPSILON]);
});

/** A player's shop with these rows, of which "" is one that does not read, and its bar at this place. */
const shopOf = (seller: string | null, rows: readonly string[], position: number | null = 0): PlayerShop => ({
  title: seller && `${seller}'s wares`, seller, scroll_position: position, first_row_visible: position === 0, last_row_visible: position === 186, own_open: null, buy_item: false, seller_unread: null, seller_letters: [], seller_info: false,
  rows: rows.map((name, at) => (name === "" ? null : { name, id: null, category: "Etc", count: 1, per_bundle: 1, price: 100, sold: false, place: [5, 156 + 40 * at, 199, 36] })),
  covered: rows.map((name) => (name === "" ? true : null)), price_end_covered: rows.map(() => false), text_in_view: rows.map(() => true),
});

/** The texts of the last panel and the colours of its rows, for shops that are seen one after the other. */
function drawnOf(shops: readonly PlayerShop[]): { texts: string[]; tones: Set<unknown> } {
  const tables = tableTexts(["items"], (file) => readFileSync(new URL(`../../leafpeek/tables/${file}`, import.meta.url), "utf8"));
  const area = { x: 500, y: 100, width: 400, height: 500, reason: "", scale: 1 };
  const { last, log } = play(theDebugger, shops.map((player_shop, at) => state({ player_shop, character_name_folded: "Ann" }, { time: at + 1, areas: { player_shop: area } })), { tables });
  expect(log).toEqual([]);
  const rows = (last?.panel ?? []) as { pieces: { text: string }[]; tone?: string }[];
  return { texts: rows.map(({ pieces }) => pieces.map(({ text }) => text).join("")), tones: new Set(rows.map(({ tone }) => tone)) };
}

/** The same shop as a plugin from a file gets it, without the names (rust/host/src/plugins/names_of_others.rs). */
const unnamed = (shop: PlayerShop): PlayerShop => ({ ...shop, title: null, seller: null });

// What a copy of it from a file shows otherwise, where no picture of tests/browser/built-as-a-strangers.test.mjs has it
test("without the seller's name the player's own shop is drawn as any other", () => {
  const own = shopOf("Ann", ["Leaf"]);
  const [its, copied] = [drawnOf([own]), drawnOf([unnamed(own)])];
  expect([its.texts[0], copied.texts[0]]).toEqual([expect.stringMatching(/^your shop: Ann's wares by Ann,/), expect.stringMatching(/^player shop: \? by \?,/)]);
  expect([its.tones.has("info"), copied.tones.has("info"), copied.tones.has("good")]).toEqual([true, false, true]);
  expect(copied.texts.slice(1)).toEqual(its.texts.slice(1));
});

test("without the names a shop that follows another one at once can have the numbers of the first one's pages", () => {
  const names = ["Leaf", "Garnet", "Opal", "Topaz", "Emerald", "Sapphire"];
  const covered = names.map(() => "");
  // Two places of the bar tell of three pages. Of the next shop nothing but its bar reads yet, at the end of its list
  const shops = [shopOf("Bea", names, 93), shopOf("Bea", names.map((name) => `${name} Ore`), 186), shopOf("Cid", covered, 186)];
  const [its, copied] = [drawnOf(shops), drawnOf(shops.map(unnamed))];
  const pages = (one: { texts: string[] }): unknown[] => [/page [^,]*/.exec(one.texts[0] ?? "")?.[0], one.texts[1]];
  expect([pages(its), pages(copied)]).toEqual([["page 2? of 2?", " 7?. covered"], ["page 3 of 3", " 13. covered"]]);
});
