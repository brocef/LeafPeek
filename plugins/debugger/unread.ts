// What does not read, said by the Debugger: an outline at each part's place, a line beside it, and the same line in the panel with all that is known. The parts come from `state.unread`.
//
// - A line says the part, the reason and how far the reading came in plain words, and behind them the reader's own words in brackets, by which the code is found. The words say what the reader saw where it
//   gives that code, and no more.
// - Parts of one kind that fail for one reason are one line, which names each of them. Every one keeps its outline.
// - On the game the lines stand beside the open boxes, or beside the shop's window, and never over the item details or over a line that is there already. Nor do they lie over the other texts that the
//   Debugger draws in that picture (`taken`), such as HP or a row's number. A line that cannot stand level with its part has a letter, which stands at the part's height too. At most MOST_LABELS lines are
//   drawn for one reader, and the last one says how many more the panel has.
// - Without room a line is shortened before it changes sides, and left out where even that does not fit. A row of a shop then has its number alone, another part its letter, and where these would lie over
//   something too, the outline stands alone.
// - The panel has every line. A card that is too short for them says itself how many more there are.
// - A reader of others can say anything that it declares. What cannot be drawn is left out and counted, since LeafPeek refuses a drawing that is too large as a whole.
import type { EquipmentNumbers, State, Unread } from "@leafpeek/plugin-kit";
import { type Edges, type End, type Item, type Label, LINE, type Tone, edges, free, label, outline, rect, textsOf, wide } from "./geometry.js";
import { cut, field, lettersIn, listed } from "./words.js";

/** Lines on the game for one reader. */
const MOST_LABELS = 6;
/** Outlines of one line, and of all lines. */
const MOST_OUTLINES = 60;
export const MOST_DRAWN = 400;
/** Letters of all lines, on the game and in the panel; LeafPeek takes 20,000 in a whole drawing. */
export const MOST_LETTERS = 9000;
/** Different values of one fact in one line. */
const MOST_NAMED = 6;
/** Letters of a fact, of a line's words and of a line; LeafPeek takes 500 in one text. */
const LONGEST_FACT = 40;
const LONGEST_WORDS = 360;
const LONGEST_LINE = 480;
/** Letters: a line cut to fewer says nothing. */
const SHORTEST = 24;
/** Between a box and its lines, in pixels of the interface, and where a letter stands between them. */
const GAP = 4;
const TAG = 14;
/** Of a box of item details: from its last line to its end, and from its name to there where the lines do not say it. */
const FOOT = 6;
const TALLEST = 265;
/** How far such a box goes to the left of its white line, and to the right of its width. */
const SIDE = 4;
const RIM = 3;
/** LeafPeek takes no shape farther from 0, nor a larger one. */
const FARTHEST = 20_000;
/** The rows of such a box above its name, how far apart its lines are, and how wide it is, equipment's and any other. */
const ABOVE_NAME = 13;
const PITCH = 16;
const WIDTH = 224;
const WIDEST = 282;

type Words = ReadonlyMap<string, string>;
// The words for each part and code of LeafPeek's own readers. One that is not here is said by its own words (`other`)
const BOX: Words = new Map([
  ["covered", "the pointer lies on the place of the name's dot: nothing reads"],
  ["no_dot", "no dot is found before the name: nothing reads"],
  ["gave_up", "too many places look like an item's details: none is read"],
  ["normal_size", "item details are not read in a browser's picture with the game's interface at its normal size"],
]);
const NAME: Words = new Map([
  ["covered", "the pointer lies on its line"],
  ["no_ink", "nothing white or orange where it begins"],
  ["letters_unread", "the known letters do not fit all of it"],
  ["several_texts", "it reads in more than one way"],
  ["no_such_item", "it reads, but LeafPeek's list has no such item"],
  ["wrong_colour", "it reads, but is orange without a (+N), or white with one"],
  ["end_hidden", "it reads, but something right after it may hide another word"],
]);
const STAT: Words = new Map([
  ["label_unread", "label not read"],
  ["no_value", "nothing white in it, so no value; label not tried"], // the reader looks for the value first
  ["value_unread", "label read, value not"],
  ["change_unread", "label and value read, what stands after them not"],
  ["sum_differs", "all read, but the value is not the sum of what is in brackets"],
  ["word_unread", "label read, no known word after it"],
]);
const NEEDS: Words = new Map([["level", "level"], ["str", "STR"], ["dex", "DEX"], ["int", "INT"], ["luk", "LUK"], ["fame", "fame"]]);
const ROW: Words = new Map([["covered", "covered"], ["in_view", "in plain view, but not read"], ["perhaps_covered", "not read, perhaps covered"]]);
const SHORT_ROW: Words = new Map([["covered", "covered"], ["in_view", "not read"], ["perhaps_covered", "perhaps covered"]]);
const CAME: Words = new Map([["read", "read"], ["not_read", "not read"], ["not_known", "fits no item, or several"]]);
const NO_OUTLINE = "outside the picture as far as is known, or of size 0, so perhaps without an outline to see";
/** What is read of a shop's row. */
const OF_A_ROW = ["name", "price", "count"] as const;

type Fact = Unread["facts"][string];
const factOf = (one: Unread, name: string): Fact | null => (Object.hasOwn(one.facts, name) ? one.facts[name] : null);

function factWord(one: Unread, name: string): string | null {
  const fact = factOf(one, name);
  return typeof fact === "string" ? fact : null;
}

export function factNumber(one: Unread, name: string): number | null {
  const fact = factOf(one, name);
  return typeof fact === "number" ? fact : null;
}

// What is said

/** Which description a part is of: 1 is the item under the mouse. Only LeafPeek's own reader means that by its fact `box`. */
function boxOf(one: Unread): number | null {
  const found = one.reader === "descriptions" ? factNumber(one, "box") : null;
  return found !== null && found >= 1 ? found : null;
}

/** One line: the parts it is of, which are of one kind and fail for one reason. */
export interface Said {
  parts: Unread[];
  words: string;
  /** What only the panel says. */
  more: string;
  /** The words where the line has to be cut. */
  short: string;
  /** Those that are outlined. */
  places: Edges[];
  reader: string;
  code: string;
  ofBox: number | null;
}

/** Whether LeafPeek takes an outline there. */
export const drawable = (place: Unread["place"]): place is NonNullable<Unread["place"]> =>
  place !== null && Math.abs(place[0]) <= FARTHEST && Math.abs(place[1]) <= FARTHEST && place[2] >= 0 && place[2] <= FARTHEST && place[3] >= 0 && place[3] <= FARTHEST;

/** The smallest number, and the largest; null of none. A list can be too long to be given to Math.min at once. */
const least = (numbers: readonly number[]): number | null => (numbers.length > 0 ? numbers.reduce((one, other) => Math.min(one, other)) : null);
const most = (numbers: readonly number[]): number | null => (numbers.length > 0 ? numbers.reduce((one, other) => Math.max(one, other)) : null);

/** A fact that is a count or a number of a line, or null where it is anything else. */
function countOf(one: Unread, name: string): number | null {
  const found = factNumber(one, name);
  return found !== null && found >= 0 && found < 1000 ? found : null;
}

const factInWords = (fact: Fact): string => (typeof fact === "string" ? cut(fact, LONGEST_FACT) : String(fact));
const spaced = (name: string): string => name.replaceAll("_", " ");

/** A part or code without words here: the part by its own name, and its facts, so that one of a newer reader or of others is told too. */
function other(parts: readonly Unread[]): string {
  const values = new Map<string, Set<string>>();
  for (const one of parts) {
    for (const [name, value] of Object.entries(one.facts)) {
      if (name === "box" && boxOf(one) !== null) continue;
      const found = values.get(name);
      if (found) found.add(factInWords(value));
      else values.set(name, new Set([factInWords(value)]));
    }
  }
  const facts = [...values].map(([name, found]) => `${spaced(name)} ${[...found].slice(0, MOST_NAMED).join(", ")}${found.size > MOST_NAMED ? ` and ${found.size - MOST_NAMED} more` : ""}`);
  return [`${spaced(parts[0].part)} does not read${parts.length > 1 ? ` in ${parts.length} places` : ""}`, ...facts].join("; ");
}

/** The words for parts of one box that fail for one reason, and what the panel adds; null where there are none. `names`: whether they name the stats. */
function description(parts: readonly Unread[], names: boolean): [words: string, more: string] | null {
  const [first] = parts;
  const { part, code } = first;
  const lines = countOf(first, "lines");
  const plain = (words: string | null | undefined): [string, string] | null => (words ? [words, ""] : null);
  switch (part) {
    case "box": return plain(BOX.get(code));
    case "name": return plain(NAME.has(code) ? `name: ${NAME.get(code)}` : null);
    case "stat": {
      const [words, numbers] = [STAT.get(code), parts.map((one) => countOf(one, "line"))];
      if (!words || numbers.includes(null)) return null;
      const its = parts.map((one, at) => {
        const stat = names ? factOf(one, "stat") : null;
        return `${numbers[at]}${stat === null ? "" : ` (${factInWords(stat)})`}`;
      });
      const read = countOf(first, "read");
      // A line whose mark is hidden is not counted, nor those below it
      return [`line${its.length > 1 ? "s" : ""} ${listed(its)}${lines === null ? "" : ` of ${lines} found`}: ${words}`, lines === null || read === null ? "" : `${read} of the ${lines} read`];
    }
    case "stats":
      if (lines === null) return null;
      if (code === "no_type") return plain(`stats: none of the ${lines} lines found is the Type`);
      return plain(code === "no_last_line" ? `stats: the last of the ${lines} lines found is not Remaining Enhancements, so some can be missing` : null);
    case "requirement": {
      const needs = parts.map((one) => NEEDS.get(factWord(one, "need") ?? ""));
      return plain(code === "unread" && needs.every((need) => need !== undefined) ? `the ${listed(needs)} it needs: not read` : null);
    }
    case "jobs": return plain(code === "unread" ? "the row of its jobs: not read" : null);
    default: return null;
  }
}

/** Why a row of a player's shop does not read, and how far the reading came. */
export function rowWords(one: Unread): string {
  const reason = one.part === "row" ? ROW.get(one.code) : undefined;
  if (!reason) return cut(other([one]), LONGEST_WORDS);
  const came = new Map<string, string[]>();
  for (const name of OF_A_ROW) {
    const fact = factOf(one, name);
    if (fact === null) continue;
    const how = (typeof fact === "string" ? CAME.get(fact) : undefined) ?? factInWords(fact);
    came.set(how, [...(came.get(how) ?? []), name]);
  }
  if (one.code === "covered" && came.size === 1 && came.get("not read")?.join() === "name,price") return "covered, nothing read";
  return came.size === 0 ? reason : `${reason}: ${[...came].map(([how, names]) => `${listed(names)} ${how}`).join(", ")}`;
}

/** Whether no outline can be seen there, as far as is known. */
const isHidden = ([left, top, right, bottom]: Edges, end: End): boolean => right <= 0 || bottom <= 0 || left >= end[0] || top >= end[1] || (left === right && top === bottom);

/** The lines for one reader's parts, the hovered item's box first, and from the top down. `outlines`: how many places may be drawn at most. */
export function said(unread: readonly Unread[], outlines: number, end: End): Said[] {
  const together = new Map<string, { box: number; parts: Unread[] }>();
  for (const one of unread) {
    const box = boxOf(one) ?? 0;
    const key = `${box}\n${one.part}\n${one.code}`;
    const its = together.get(key);
    if (its) its.parts.push(one);
    else together.set(key, { box, parts: [one] });
  }
  const sorted = [...together.values()].map((its) => ({ ...its, top: least(its.parts.flatMap(({ place }) => (drawable(place) ? [place[1]] : []))) ?? 0 })).sort((one, two) => one.box - two.box || one.top - two.top);
  let room = outlines;
  return sorted.map(({ parts }): Said => {
    const [first] = parts;
    const own = first.reader === "descriptions" ? description(parts, true) : null;
    const words = own?.[0] ?? other(parts);
    const many = parts.filter(({ place }) => place !== null).length;
    const places = parts.flatMap(({ place }) => (drawable(place) ? [edges(place)] : [])).slice(0, Math.min(MOST_OUTLINES, room));
    room -= places.length;
    const adds = own?.[1] ? [own[1]] : [];
    if (places.length < many) adds.push(`${many - places.length} of its ${many} place${many > 1 ? "s" : ""} not outlined`);
    const unseen = places.filter((place) => isHidden(place, end)).length;
    if (unseen > 0) adds.push(many > 1 ? `${unseen} of its ${many} places ${NO_OUTLINE}` : `its place ${NO_OUTLINE}`);
    const short = (own && description(parts, false)?.[0]) ?? words;
    return { parts, words: cut(words, LONGEST_WORDS), more: adds.join("; "), short, places, reader: first.reader, code: `${first.part} ${first.code}`, ofBox: boxOf(first) };
  });
}

/** A line's letter, from 0. */
const tagOf = (number: number): string => (number < 26 ? String.fromCharCode(97 + number) : `z${number - 25}`);

const whoseIs = ({ ofBox }: Said): string => (ofBox === null ? "" : ofBox === 1 ? "under the mouse, " : ofBox === 2 ? "worn, " : `box ${ofBox}, `);

/** A line with all that is known, for the panel. */
export const inPanel = (number: number, line: Said): string => cut(`${tagOf(number)}. ${whoseIs(line)}${line.words}${line.more ? ` (${line.more})` : ""} [${line.reader} ${line.code}]`, LONGEST_LINE);

/** The first of these lines that have no more letters than that, on the game and in the panel together, each as the panel has it; and how many letters are left. */
export function within(lines: readonly Said[], letters: number): [rows: string[], left: number] {
  const rows: string[] = [];
  let left = letters;
  for (const line of lines) {
    const text = inPanel(rows.length, line);
    const after = left - 2 * lettersIn(text);
    if (after < 0) break;
    left = after;
    rows.push(text);
  }
  return [rows, left];
}

// Where it stands

/** How far the picture goes at least to the right and down: a plugin is not told its size, but every area lies in it. Without an area nothing is known of it. */
export function pictureEnd(state: State): End {
  const areas = Object.values(state.areas);
  return [most(areas.map(({ x, width }) => x + width)) ?? FARTHEST, most(areas.map(({ y, height }) => y + height)) ?? FARTHEST];
}

/**
 * Where the open item details lie, the hovered item's box first. Where its stats do not read, a line of them that has its place tells where the box ends, and without one it is taken at its tallest. A box of
 * which nothing reads is known by its own part.
 */
export function openDetails(state: State): Edges[] {
  const [area, end, numbers] = [field(state.areas, "descriptions"), pictureEnd(state), state.values.equipment_numbers];
  const its = state.unread.flatMap((one) => (one.reader === "descriptions" && drawable(one.place) ? [{ one, place: one.place, box: boxOf(one) }] : []));
  if (!area || !numbers?.visible) {
    const scale = area?.scale ?? state.scale;
    return its.filter(({ one }) => one.part === "box").map(({ place: [x, y, width, height] }): Edges => [x, y, x + width, Math.min(y + TALLEST * scale, Math.max(end[1], y + height))]);
  }
  const { scale } = area;
  /** Where the stats of this box end, by the last of its lines that has its place. */
  const endsAt = (box: number): number | undefined => its.flatMap(({ one, place, box: of }) => {
    const [lines, line] = of === box ? [countOf(one, "lines"), countOf(one, "line")] : [null, null];
    return lines === null || line === null ? [] : [place[1] + (lines - line + 1) * PITCH * scale];
  }).at(-1);
  const isEquipment = (box: number): boolean => its.some(({ one, box: of }) => one.part !== "name" && of === box);
  const entries = numbers.value.filter((one) => field(one, "place") !== null);
  return entries.map((one: EquipmentNumbers, at): Edges => {
    const [[x, y, width, height], hasStats, box] = [one.place, field(one, "stats") !== null, at + 1];
    const [left, top] = [area.x + x * scale, area.y + y * scale];
    const foot = hasStats ? top + height * scale : endsAt(box) ?? top + (TALLEST - FOOT) * scale;
    // Only equipment has a worn one beside it, and its box is narrower
    const narrowest = hasStats || entries.length > 1 || isEquipment(box) ? WIDTH : WIDEST;
    return [left, top, Math.max(Math.min(left + Math.max(width, narrowest) * scale, end[0]), left), Math.max(Math.min(foot + FOOT * scale, end[1]), top)];
  });
}

/** The open item details with their margins, over which no line may lie. */
export const withMargins = (around: readonly Edges[], unit: number): Edges[] => around.map(([left, top, right, bottom]) => [left - SIDE * unit, top - ABOVE_NAME * unit, right + RIM * unit, bottom]);

/** On which side of what they are about the lines stand. A list stands below or above. */
type Side = "right" | "left" | "list";
/** Lines of text, each with its place. */
type Column = [x: number, y: number, text: string][];

/** The texts of one reader: whole, and without the reader's own words. `cuttable` has less before the reason. The last text can be one that belongs to no part. */
interface Texts {
  full: string[];
  plain: string[];
  cuttable: string[];
  /** At which height each would stand level with its part. */
  wanted: number[];
}

/** At which height each text stands: from the top down, each below the one before, and up again where they go past the picture's end. */
function levelsOf(wanted: readonly number[], count: number, step: number, lowest: number): number[] {
  const order = [...wanted.keys()].sort((one, two) => wanted[one] - wanted[two]);
  const levels = Array<number>(count);
  for (let at = wanted.length; at < count; at += 1) order.push(at);
  let low = 0;
  for (const at of order) {
    if (at < wanted.length) low = Math.max(wanted[at], low);
    levels[at] = low;
    low += step;
  }
  let high = lowest;
  for (const at of order.reverse()) {
    levels[at] = Math.min(levels[at], high);
    high = levels[at] - step;
  }
  return levels;
}

/**
 * The text cut to that width, or whole where less than SHORTEST letters of it would be left. Of two that are cut the longer one is the wider one, so half of what is left is ruled out with each try; the whole text can be
 * narrower than both, where "…" is wider than what it stands for.
 */
export function fitting(text: string, size: number, room: number): string {
  let [low, high] = [SHORTEST, lettersIn(text) - 1];
  if (high < low || wide(text, size) <= room || wide(cut(text, low), size) > room) return text;
  while (low < high) {
    const middle = Math.ceil((low + high) / 2);
    if (wide(cut(text, middle), size) <= room) low = middle;
    else high = middle - 1;
  }
  return cut(text, low);
}

/**
 * The best place in which the texts fit: right of all that they are about, level with it, then left, then as a list below or above. On each side the whole texts come before the short ones, and at last the
 * list is cut to the picture's width: a line without room gives way to its one of `cuttable`.
 */
function placeFor({ full, plain, cuttable, wanted }: Texts, every: Edges, aboutBoxes: boolean, unit: number, size: number, end: End, fits: (side: Side, column: Column) => boolean): [Side, Column] | null {
  const inside = (value: number, farthest: number): number => Math.min(Math.max(value, 0), farthest);
  const [left, right, bottom] = [inside(every[0], end[0]), inside(every[2], end[0]), inside(every[3], end[1])];
  const top = inside(every[1], end[1]) - (aboutBoxes ? ABOVE_NAME * unit : 0);
  const step = size * LINE + unit;
  const levels = levelsOf(wanted, full.length, step, end[1] - size * LINE);
  for (const [side, x] of [["right", right + (GAP + TAG) * unit], ["left", left - GAP * unit]] as const) {
    for (const texts of [full, plain]) {
      const column = texts.map((text, at): Column[number] => [x, levels[at], text]);
      if (fits(side, column)) return [side, column];
    }
  }
  const asList = (texts: string[]): [Side, Column] | null => {
    const widest = most(texts.map((text) => wide(text, size))) ?? 0;
    const x = Math.max(0, Math.min(left, end[0] - widest));
    for (const first of [bottom + GAP * unit, top - GAP * unit - full.length * step]) {
      const column = texts.map((text, at): Column[number] => [x, first + at * step, text]);
      if (fits("list", column)) return ["list", column];
    }
    return null;
  };
  return asList(full) ?? asList(plain) ?? asList(plain.map((text, at) => (wide(text, size) <= end[0] ? text : fitting(cuttable[at], size, end[0]))));
}

/** A part's letter, at its height: right of its box, else right of the part, else left of the box, smaller where it must be. null without room: the outline stands alone then. */
function letterFor(text: string, place: Edges, own: Edges, unit: number, end: End, taken: readonly Edges[]): Label | null {
  const spots = [[own[2] + unit, false], [place[2] + unit, false], [own[0] - unit, true], [place[0] - unit, true]] as const;
  for (const size of [8 * unit, 6 * unit]) {
    const y = Math.max(0, Math.min(place[1], end[1] - size * LINE));
    const spot = spots.find(([x, right]) => free(rect(x, y, text, size, right), end, taken));
    if (spot) return label(spot[0], y, text, "bad", size, spot[1]);
  }
  return null;
}

/**
 * The lines of one reader on the game: an outline at each place, and the words beside `around`, the boxes they are about. They lie over none of `others`, nor, like the letters, over the texts at `taken`.
 * Where there is no room for the words, each part has its letter, and the panel says the rest.
 */
export function beside(lines: readonly Said[], around: readonly Edges[], state: State, others: readonly Edges[], taken: readonly Edges[]): Item[] {
  const unit = state.scale;
  const [size, end] = [10 * unit * state.text_size, pictureEnd(state)];
  const placed = lines.map((line, number) => ({ line, tag: tagOf(number) })).filter(({ line }) => line.places.length > 0);
  const found: Item[] = placed.flatMap(({ line }) => line.places.map(([left, top, right, bottom]) => outline(left, top, right - left, bottom - top, "bad")));
  if (placed.length === 0) return found;
  const all = [...around, ...placed.flatMap(({ line }) => line.places)];
  const every: Edges = [least(all.map((one) => one[0])) ?? 0, least(all.map((one) => one[1])) ?? 0, most(all.map((one) => one[2])) ?? 0, most(all.map((one) => one[3])) ?? 0];
  const shown = placed.length <= MOST_LABELS ? placed : placed.slice(0, MOST_LABELS - 1);
  const areSeveral = around.length > 1 || placed.some(({ line }) => line.ofBox !== placed[0].line.ofBox);
  const textsWith = (words: (line: Said) => string): string[] => [
    ...shown.map(({ line, tag }) => `${tag}. ${areSeveral ? whoseIs(line) : ""}${words(line)}`), ...(shown.length < placed.length ? [`${placed.length - shown.length} more in the Debugger's panel`] : []),
  ];
  const texts: Texts = {
    full: textsWith(({ words, code }) => `${words} [${code}]`), plain: textsWith(({ words }) => words), cuttable: textsWith(({ short }) => short),
    wanted: shown.map(({ line: { places: [place] } }) => (place[1] + place[3] - size * LINE) / 2),
  };
  const blocked = [...others, ...taken, ...withMargins(around, unit)];
  const fits = (side: Side, column: Column): boolean => column.every(([x, y, text]) => free(rect(x, y, text, size, side === "left"), end, blocked));
  const [side, column] = placeFor(texts, every, around.length > 0, unit, size, end, fits) ?? ["list", []];
  const words = column.map(([x, y, text]) => label(x, y, text, "bad", size, side === "left"));
  found.push(...words);
  const filled = [...taken, ...textsOf(words)];
  for (const [at, { line, tag }] of placed.entries()) {
    // The box that its parts are in, or its first place where that is not known
    const own = around[(line.ofBox ?? 1) - 1] ?? line.places[0];
    const isBeside = (side === "right" && own[2] >= every[2] - 1) || (side === "left" && own[0] <= every[0] + 1);
    const isLevel = at < shown.length && column.length > 0 && Math.abs(column[at][1] - texts.wanted[at]) <= unit;
    if (line.places.length <= 1 && isBeside && isLevel) continue;
    for (const place of line.places) {
      const letter = letterFor(tag, place, own, unit, end, filled);
      if (letter) {
        filled.push(...textsOf([letter]));
        found.push(letter);
      }
    }
  }
  return found;
}

/** What is said on the game of a row of a shop. */
export interface ShopRow {
  place: Edges;
  number: string;
  one: Unread;
  words: string;
  tone: Tone;
  /** How old what is shown there is, for a row that is remembered. */
  since: string | null;
  /** Said of a place that was empty when it was last seen. */
  past: string | null;
}

/** Whether the place can be past the list's end: it was empty when last seen, and nothing reads there now. An empty place in plain view is no unread row. */
const isPerhapsEmpty = ({ one, past }: ShopRow): boolean => past !== null && one.code !== "in_view" && !OF_A_ROW.some((name) => ["read", "not_known"].includes(factWord(one, name) ?? ""));

/** A row's line, whole and ever shorter, each with the reason. Where nothing says that an item is at a place that was empty, each says so. */
function formsOf(shopRow: ShopRow): string[] {
  const { number, one, words: why, since, past } = shopRow;
  const words = `${number}. ${why}${past === null ? "" : `; ${past}`}`;
  if (isPerhapsEmpty(shopRow)) return [cut(`${words} [row ${one.code}]`, LONGEST_LINE), cut(words, LONGEST_LINE), `${number}. perhaps past the list's end`];
  const long = since === null ? words : `${words}; ${since}`;
  const failed = OF_A_ROW.flatMap((name) => {
    const how = factWord(one, name);
    return how === "not_read" || how === "not_known" ? [`${name} ${CAME.get(how)}`] : [];
  });
  const reason = ROW.get(one.code);
  const shorter = reason && why.startsWith(reason) && failed.length > 0 ? `${number}. ${SHORT_ROW.get(one.code)}: ${failed.join(", ")}` : null;
  const forms = [`${cut(long, LONGEST_WORDS)} [row ${one.code}]`, long, words, ...(shorter !== null && lettersIn(shorter) < lettersIn(words) ? [shorter] : [])];
  return [...new Set(forms.map((text) => cut(text, LONGEST_LINE)))];
}

const shortest = (shopRow: ShopRow): string => `${shopRow.number}. ${isPerhapsEmpty(shopRow) ? "no item?" : SHORT_ROW.get(shopRow.one.code) ?? "not read"}`;

/** The first of these that there is. */
function firstOf<One, Found>(all: readonly One[], find: (one: One) => Found | null): Found | null {
  for (const one of all) {
    const found = find(one);
    if (found !== null) return found;
  }
  return null;
}

/**
 * The words of the rows of a shop, each level with its row and over nothing of `others`: left of the shop's window, since the item details open on the right, else right of it. A line is shortened before it
 * changes sides, as long as it keeps its reason. Then comes the short word alone, and at last the row's number, which a remembered row has already.
 */
export function rowsBeside(rows: readonly ShopRow[], window: Edges, state: State, others: readonly Edges[]): Item[] {
  const unit = state.scale;
  const [size, end] = [10 * unit * state.text_size, pictureEnd(state)];
  // At the largest text size a line is lower than a row, so no two lines meet
  const [height, small] = [size * LINE, 8 * unit];
  type Spot = readonly [x: number, right: boolean];
  const sides: Spot[] = [[window[0] - GAP * unit, true], [window[2] + GAP * unit, false]];
  return rows.flatMap((shopRow) => {
    const { place, tone } = shopRow;
    const [, top, , bottom] = place;
    const middle = (top + bottom - height) / 2;
    const levels = height < bottom - top ? [middle, top, bottom - height] : [middle];
    const near = others.filter((one) => one[1] < Math.max(bottom, middle + height) && one[3] > Math.min(top, middle));
    const standing = (text: string, [x, right]: Spot, y: number, large: number, taken: readonly Edges[]): Label | null => (free(rect(x, y, text, large, right), end, taken) ? label(x, y, text, tone, large, right) : null);
    const level = (text: string, side: Spot): Label | null => firstOf(levels, (y) => standing(text, side, y, size, near));
    const numberAlone = (): Label | null => {
      if (shopRow.since !== null) return null;
      const y = Math.max(0, Math.min(top + unit, end[1] - small * LINE));
      return firstOf([[place[0] - unit, true], ...sides, [place[2] + unit, false]] as Spot[], (spot) => standing(shopRow.number, spot, y, small, others));
    };
    const forms = formsOf(shopRow);
    const found = firstOf(sides, (side) => firstOf(forms, (text) => level(text, side))) ?? firstOf(sides, (side) => level(shortest(shopRow), side)) ?? numberAlone();
    return found ? [found] : [];
  });
}
