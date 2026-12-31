// The party that a page hands Party Quester (docs/bundled-plugins.md, "Party Quester"): what its members hold, as a table with a total.
//
// It comes from other players by way of whoever runs the page, so nothing in it is believed: what is not as it should be is passed over, and nothing here fails for it. It lies in memory alone.
import type { DrawnPart } from "@leafpeek/plugin-kit";
import { ago } from "./words.js";

export const MOST = 9999;
/** How many members, and letters of a name and of a sentence of the page's. */
const [MEMBERS, NAME, NOTE] = [4, 20, 200];
/** How many numbers of one member are looked at. */
const COUNTS = 10;
/** Letters of a name on the game, as many as the game's own names have. */
const SHORT = 12;
/** Seconds that a party can last, and that a number can be old. */
const LONGEST = 24 * 60 * 60;
/** Seconds up to which a number counts as new. */
const CURRENT = 60;
const LARGEST_ID = 2 ** 31;

/** One of a quest's items. */
export interface QuestItem {
  id: number;
  /** In the game. */
  name: string;
}

/** How many of an item a member holds, by what their LeafPeek says. */
export interface Count {
  count: number;
  /** Seconds. */
  age: number;
  typed: boolean;
  atLeast: boolean;
}

/** By the item's ID. */
export type Counts = ReadonlyMap<number, Count>;

/** A member, with what they hold. */
export interface Member {
  name: string;
  counts: Counts;
}

/** Writes a number with a comma after each thousand. */
type Grouped = (number: number) => string;

const fieldOf = (value: unknown, name: string): unknown => (typeof value === "object" && value !== null && Object.hasOwn(value, name) ? (value as Record<string, unknown>)[name] : undefined);
const listOf = (value: unknown): unknown[] | null => (Array.isArray(value) ? value : null);
/** A whole number from 0 to `most`, or null for anything else. */
const whole = (value: unknown, most: number): number | null => (typeof value === "number" && Number.isInteger(value) && value >= 0 && value <= most ? value : null);
const lettersOf = (text: string): string[] => [...text];

/** A text without line breaks and what nobody sees or what turns the direction of writing; nothing for what is no text. */
function plain(text: unknown, longest: number): string {
  if (typeof text !== "string") return "";
  // A letter takes one or two places in a text of JavaScript's. Cut first, so that a very long text is not taken apart
  const letters = lettersOf(text.slice(0, 8 * longest)).slice(0, 4 * longest);
  const shown = letters.filter((letter) => letter === " " || !/[\p{C}\p{Z}\p{Default_Ignorable_Code_Point}\u2800]/u.test(letter)).join("").trim();
  return lettersOf(shown).slice(0, longest).join("");
}

function memberOf(one: unknown): (Member & { you: boolean }) | null {
  const given = listOf(fieldOf(one, "counts"));
  if (!given) return null;
  const counts = new Map<number, Count>();
  for (const its of given.slice(0, COUNTS)) {
    const [item, count, age] = [whole(fieldOf(its, "item"), LARGEST_ID), whole(fieldOf(its, "count"), MOST), whole(fieldOf(its, "age"), LONGEST)];
    if (item !== null && count !== null && age !== null) counts.set(item, { count, age, typed: fieldOf(its, "how") === "typed", atLeast: fieldOf(its, "at_least") !== false });
  }
  return { name: plain(fieldOf(one, "name"), NAME) || "?", you: fieldOf(one, "you") === true, counts };
}

/** What the page handed over last. */
export class Handed {
  /** None without a party. */
  readonly #members: readonly (Member & { you: boolean })[];
  /** What the page has to say of it, or nothing. */
  readonly note: string;
  /** When it was handed over, and when the party is over. */
  readonly #at: number;
  readonly #until: number;

  /** `data`: as it came from the page. */
  constructor(data: unknown = null, now = 0) {
    const party = fieldOf(data, "party");
    const left = whole(fieldOf(party, "ends_in"), LONGEST);
    const members = left === null ? [] : (listOf(fieldOf(party, "members")) ?? []);
    this.#members = members.slice(0, MEMBERS).flatMap((one) => memberOf(one) ?? []);
    this.note = plain(fieldOf(data, "note"), NOTE);
    this.#at = now;
    this.#until = now + (this.#members.length > 0 ? (left ?? 0) : 0);
  }

  /** Each member's numbers as old as they are by now; none once the party is over. The player's own are those that LeafPeek has at this moment. */
  members(now: number, own: Counts): Member[] {
    if (now >= this.#until) return [];
    const old = Math.max(0, now - this.#at);
    const aged = (counts: Counts): Counts => new Map([...counts].map(([item, count]) => [item, { ...count, age: count.age + old }]));
    return this.#members.map(({ name, you, counts }) => ({ name, counts: you ? own : aged(counts) }));
  }
}

function said(count: Count | undefined, grouped: Grouped): string {
  if (!count) return "no number yet";
  const number = `${count.atLeast ? "at least " : ""}${grouped(count.count)}`;
  if (count.typed) return `${number}, typed ${ago(count.age)}`;
  return count.age > CURRENT ? `${number}, ${ago(count.age)}` : number;
}

/** `Ann`, `Ann and Ben`, `Ann, Ben and Cem`. */
const listed = (names: string[]): string => (names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names.join(""));

function short(name: string, narrow: boolean): string {
  const letters = lettersOf(name);
  return narrow && letters.length > SHORT + 1 ? `${letters.slice(0, SHORT).join("")}…` : name;
}

/** The sum, and all that speaks against it: a plain number only when every member has a new and certain one. */
function total(members: Member[], item: number, narrow: boolean, grouped: Grouped): string {
  const known = members.flatMap(({ counts }) => counts.get(item) ?? []);
  if (known.length === 0) return "no number yet";
  const sum = grouped(known.reduce((all, { count }) => all + count, 0));
  const old = known.some(({ age }) => age > CURRENT) ? ", not all of it new" : "";
  const without = members.filter(({ counts }) => !counts.has(item)).map(({ name }) => short(name, narrow));
  return `${known.some(({ atLeast }) => atLeast) ? "at least " : ""}${sum}${old}${without.length > 0 ? `, no number from ${listed(without)}` : ""}`;
}

/** Whether some of it can stand in two members' numbers, as after handing it over: when at least two of them have some. */
export const canCountTwice = (members: Member[], item: number): boolean => members.filter(({ counts }) => (counts.get(item)?.count ?? 0) > 0).length > 1;

/**
 * The members with a column for each item, and below it a total of each but `noTotal`. The totals are rows of text, since they can be long, and a table cuts what does not fit.
 *
 * `narrow`, for the card on the game: a table for each item, and long names cut, so that there is room for the numbers.
 */
export function table(members: Member[], items: readonly QuestItem[], { noTotal, narrow, grouped }: { noTotal: number; narrow: boolean; grouped: Grouped }): DrawnPart[] {
  if (members.length === 0) return [];
  const tables = narrow ? items.map((item) => [item]) : [items];
  return tables.flatMap((columns): DrawnPart[] => [
    {
      type: "table",
      columns: ["Member", ...columns.map(({ name }) => name)],
      rows: members.map(({ name, counts }) => ({ cells: [short(name, narrow), ...columns.map(({ id }) => said(counts.get(id), grouped))] })),
    },
    ...columns.filter(({ id }) => id !== noTotal).map(({ id, name }): DrawnPart => ({ type: "row", pieces: [{ text: `Total ${name}: ${total(members, id, narrow, grouped)}` }], wrap: true })),
  ]);
}
