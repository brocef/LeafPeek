// A party of Party Quester: the rules that the page and the server share (docs/design.md, "Parties"). Everything that a page sends is read here before the database is asked, which would write a row that it
// refuses into its log.

/** The plugin that this is for, by its name in LeafPeek. */
export const PLUGIN = "party_quester";

export const PARTY = {
  members: 4,
  /** For how long a party lasts, and after how much silence a member is out. */
  minutes: 90, silent: 15,
  /** Requests of one account on a day, and of all accounts in this many days. From `noNew` on no new party is made, so that those going on can end. */
  accountADay: 1000, site: 150_000, noNew: 135_000, days: 30,
  /** Characters of a name. */
  name: 20,
  most: 9999,
  /** Seconds: a number that is older counts as this old. */
  oldest: 86_400,
  /** Milliseconds that the server gives a request. */
  time: 1500,
} as const;

/** The quest's items, by the game's ids: Glowing Dust, Coupon and Pass, in the plugin's order. */
export const ITEMS = [4001024, 4001001, 4001002] as const;

/** An item's number, or that there is none: then `count` is null and the rest says nothing. `age` is in whole seconds. */
export type Count = { item: number; count: number | null; age: number | null; how: "read" | "typed" | null; at_least: boolean };

/** What the server says of a party to its members. */
export type Party = {
  members: { name: string; you: boolean; counts: Count[] }[];
  /** Whether the code still lets somebody in, and whether this player made the party and can close that. */
  open: boolean;
  maker: boolean;
  /** In how many seconds it is over. */
  ends_in: number;
};

/** The answer of each address but "leave". `code` comes with a party that was just made. Without a party `refused` says why nobody could join. */
export type PartyAnswer = { party: Party; code?: string } | { party: null; refused?: "unknown" | "full" };

const LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"; // without I and O, 0 and 1: 32 of them, so that each byte gives one without favouring any

/** A code out of this many random bytes: 8. */
export const codeFrom = (bytes: Uint8Array): string => Array.from(bytes.subarray(0, 8), (byte) => LETTERS[byte % 32]).join("");
/** As it is shown. */
export const codeText = (code: string): string => `${code.slice(0, 4)}-${code.slice(4)}`;
/** The code that somebody typed, in any case and with spaces or dashes; undefined for what cannot be one. */
export function readCode(typed: string): string | undefined {
  const code = typed.slice(0, 40).toUpperCase().replace(/[\s\p{Pd}]/gu, "");
  return code.length === 8 && [...code].every((letter) => LETTERS.includes(letter)) ? code : undefined;
}

/** Control characters, line breaks, those that nobody sees, those that turn the direction of writing, halves of letters, and what no font has. */
const UNSEEN = /[\p{C}\p{Zl}\p{Zp}\p{Default_Ignorable_Code_Point}\u2800]/gu;

/** A name as the others see it, or undefined when nothing is left of it or it is too long. */
export function readName(typed: string): string | undefined {
  if (typed.length > 200) return undefined;
  const name = typed.replace(UNSEEN, "").replace(/\s+/gu, " ").trim();
  return name !== "" && [...name].length <= PARTY.name ? name : undefined;
}

const isWhole = (value: unknown, most: number): value is number => Number.isInteger(value) && (value as number) >= 0 && (value as number) <= most;
const FIELDS = new Set(["item", "count", "age", "how", "at_least"]);

/** What a page said of the three items, in their order, or undefined when it is anything but exactly that: each item once, no other field, whole numbers within their limits. */
export function readCounts(sent: unknown): Count[] | undefined {
  if (!Array.isArray(sent) || sent.length !== ITEMS.length) return undefined;
  const found: Count[] = [];
  for (const item of ITEMS) {
    const one = sent.find((one) => one !== null && typeof one === "object" && (one as Count).item === item) as Count | undefined;
    if (!one || Object.keys(one).some((field) => !FIELDS.has(field))) return undefined;
    const { count, age, how, at_least } = one;
    if (count === null) found.push(noCount(item));
    else if (isWhole(count, PARTY.most) && isWhole(age, PARTY.oldest) && (how === "read" || how === "typed") && typeof at_least === "boolean") found.push({ item, count, age, how, at_least });
    else return undefined;
  }
  return found;
}

export const noCount = (item: number): Count => ({ item, count: null, age: null, how: null, at_least: false });
