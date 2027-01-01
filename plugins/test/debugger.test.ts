// What the Debugger's answer books do not ask.
import { existsSync, readFileSync, readdirSync } from "node:fs";
import type { LeafPeek, PlayerShop, State, Unread } from "@leafpeek/plugin-kit";
import { play, state, tableTexts } from "@leafpeek/plugin-kit/testing";
import { expect, test } from "vitest";
import { declared } from "../../web/plugin-kit/src/declared.js";
import { PANELS_OF_READERS } from "../../web/plugin-kit/src/panels.js";
import { shows } from "../debugger/areas.js";
import { justBefore } from "../debugger/between.js";
import { type Edges, LINE, isLabel, isOutline, wide } from "../debugger/geometry.js";
import theDebugger from "../debugger/index.js";
import { ITEMS, groupOf } from "../debugger/items.js";
import { beside, fitting, rowWords, rowsBeside, said, within, withMargins } from "../debugger/unread.js";
import { age, cut, either, fixed, grouped, lettersIn, signed } from "../debugger/words.js";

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

const MANIFEST = readFileSync(new URL("../debugger/plugin.yaml", import.meta.url), "utf8");

test("it listens to each event that its file declares, and every group that it uses is declared", () => {
  const { events, groups } = declared(MANIFEST), heard: string[] = [];
  void theDebugger({ on: (kind: string) => heard.push(kind), draw: () => {}, helpers: { RememberedShop: class {}, ShopSlots: class {} }, items: {} } as unknown as LeafPeek);
  expect(heard).toEqual(events);
  expect([...new Set([...ITEMS, "gain_lines", "hp_text"].map(groupOf)), "recent_events"].sort()).toEqual([...groups].sort());
});

test("of LeafPeek's own plugins the Debugger alone asks for every picture", () => {
  const files = ["../../plugins/", "../../leafpeek/plugins/"].flatMap((folder) => readdirSync(new URL(folder, import.meta.url)).map((name) => new URL(`${folder}${name}/plugin.yaml`, import.meta.url))).filter((file) => existsSync(file));
  expect(files.length).toBeGreaterThanOrEqual(4);
  expect(files.filter((file) => /^\s*every_picture/m.test(readFileSync(file, "utf8"))).map(({ pathname }) => pathname.split("/").at(-2))).toEqual(["debugger"]);
});

test("a text is cut between two letters, never within one", () => expect([cut("🍁".repeat(30), 24), cut("🍁".repeat(24), 24)]).toEqual([`${"🍁".repeat(23)}…`, "🍁".repeat(24)]));

test("numbers, ages and empty values are written as they always were", () => {
  expect([0, 999, 1000, -1_234_567].map(grouped)).toEqual(["0", "999", "1,000", "-1,234,567"]);
  expect([5, -5].map(signed)).toEqual(["+5", "-5"]);
  expect([null, "", "Etc"].map(either)).toEqual(["?", "?", "Etc"]);
  expect([0.5, 1.5, 2.5, -3].map((since) => age(since, 0))).toEqual(["0 s ago", "2 s ago", "2 s ago", "0 s ago"]);
});

test("the item details are kept free with their margins", () => {
  for (const scale of [1, 2]) expect(withMargins([[400, 200, 624, 465]], scale)).toEqual([[400 - 4 * scale, 200 - 13 * scale, 624 + 3 * scale, 465]]);
});

test("a width counts small text wider, and an unknown letter widest", () => {
  const each = (size: number): number => wide("covered", size) / size;
  expect(each(10)).toBeGreaterThan(each(15));
  expect(each(15)).toBeCloseTo(each(30), 12);
  expect(wide("\u8449", 20)).toBeGreaterThanOrEqual(wide("W", 20));
  expect(wide("W", 20)).toBeGreaterThan(wide("i", 20));
});

const END = [1280, 720] as const, EVERYWHERE: Edges = [0, 0, ...END];
const PICTURE = { areas: { exp_text: { x: 0, y: 0, width: END[0], height: END[1], reason: "", scale: 1 } }, values: {}, unread: [], scale: 1, text_size: 1, time: 1 } as unknown as State;
const unread = (part: string, more: Partial<Unread> = {}): Unread => ({ reader: "somebody.radar", part, code: "torn", facts: {}, place: null, ...more }) as Unread;

/** What is said on the game of the covered row at (505, 256), beside a window from (500, 100) to (1012, 500), with these texts there already. */
function besideTheWindow(others: readonly Edges[]): { y: number; text: string; anchor?: string }[] {
  const one = unread("row", { reader: "player_shop", code: "covered", facts: { row: 1, name: "not_read", price: "not_read" }, place: [505, 256, 199, 36] });
  return rowsBeside([{ place: [505, 256, 704, 292], number: "1", one, words: rowWords(one), tone: "bad", since: null, past: null }], [500, 100, 1012, 500], PICTURE, others).filter(isLabel);
}

test("without any room there is no letter and no number over what it is about", () => {
  expect(besideTheWindow([EVERYWHERE])).toEqual([]);
  const lines = said([unread("dot", { place: [505, 256, 199, 36] })], 400, END);
  const drawn = (others: readonly Edges[]): number[] => [isOutline, isLabel].map((kind) => beside(lines, [[500, 200, 724, 400]], PICTURE, others, others).filter(kind).length);
  expect([drawn([]), drawn([EVERYWHERE])]).toEqual([[1, 1], [1, 0]]);
});

test("a line moves within its row before it is shortened", () => {
  const size = 10;
  const crossings: [others: Edges[], top: number][] = [[[], 256 + (36 - size * LINE) / 2], [[[0, 270, 1280, 275]], 256], [[[0, 256, 1280, 272]], 292 - size * LINE]];
  for (const [others, top] of crossings) {
    const found = besideTheWindow(others);
    expect(found).toEqual([expect.objectContaining({ anchor: "top-right", text: expect.stringMatching(/\[row covered\]$/) })]);
    expect(found[0]?.y).toBeCloseTo(top, 6);
  }
});

test("any number of parts is one line with as many outlines as a drawing takes", () => {
  const lines = said(Array.from({ length: 5000 }, (_, n) => unread("dot", { facts: { dot: n }, place: [n, 300, 5, 5] })), 400, END);
  expect(lines.map(({ parts, places }) => [parts.length, places.length])).toEqual([[5000, 60]]);
});

test("lines with more letters than there are left are left out", () => {
  const lines = said(Array.from({ length: 200 }, (_, n) => unread(`step_${n}`)), 400, END);
  const [rows, left] = within(lines, 1000);
  expect(rows.length).toBeGreaterThan(0);
  expect(rows.length).toBeLessThan(200);
  expect(left).toBeLessThan(200);
  expect(within(lines, 1_000_000)[0]).toHaveLength(200);
});

/** Each line counts twice, since it can stand on the game and in the panel. */
test("the lines of all readers together have at most 9,000 letters, and the last one says how many parts are left out", () => {
  const parts = ["one", "two", "three"].flatMap((reader) => Array.from({ length: 60 }, (_, n) => unread(`step_${n}`, { reader: `somebody.${reader}` })));
  const tables = tableTexts(["items"], (file) => readFileSync(new URL(`../../leafpeek/tables/${file}`, import.meta.url), "utf8"));
  const { last } = play(theDebugger, [state({}, { time: 1, unread: parts })], { tables });
  const texts = (last?.panel ?? []).flatMap((row) => ("pieces" in row ? [row.pieces.map((piece) => ("text" in piece ? piece.text : "")).join("")] : []));
  const lines = texts.filter((text) => text.includes("step_")), letters = 2 * lines.reduce((sum, text) => sum + lettersIn(text), 0);
  expect([letters <= 9000, letters > 8500]).toEqual([true, true]);
  expect(texts.join("\n")).toMatch(/\d+ more parts do not read: too many to show/);
});

/** LeafPeek's own sentences name every code of its readers (leafpeek/reasons.yaml). Each needs words here too, since the general ones do not say why. */
test("each code of the item details and of a shop's row has words", () => {
  const sentences = readFileSync(new URL("../../leafpeek/reasons.yaml", import.meta.url), "utf8").replaceAll("\r\n", "\n");
  let seen = 0;
  for (const reader of ["descriptions", "player_shop"]) {
    const panel = new RegExp(`\\n  ${reader}:\\n((?: {4}.*\\n)+)`).exec(sentences)?.[1] ?? "";
    for (const [, part = "", codes = ""] of panel.matchAll(/\{part: (\w+), codes: \[([^\]]*)\]/g)) {
      if (reader === "player_shop" && part !== "row") continue; // these have the general words
      for (const code of codes.split(", ")) {
        const one = unread(part, { reader, code, facts: { box: 1, line: 4, lines: 5, read: 3, row: 1, need: "level" } });
        const words = reader === "player_shop" ? rowWords(one) : said([one], 400, END)[0]?.words;
        expect(words, `${reader} ${part} ${code}`).toMatch(/^(?!.* does not read[;]).+/); // how the general words begin
        seen += 1;
      }
    }
  }
  expect(seen).toBeGreaterThan(20);
});
