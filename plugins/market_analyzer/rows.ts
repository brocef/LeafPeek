// What a row of a player's shop shows, what one picture of the shop shows, and a sale. After rust/market/src/rows.rs.
//
// What is not known is null everywhere, and no field is left out: a field that is missing would be another thing than one that is null.
import { type Kind, sameKind } from "./slot-sales.js";
import { isWholeStack, pricedAs } from "./stacks.js";
import { type Page, pageOf } from "./stocking.js";

/** What a row of a player's shop shows. Rows that show the same are counted, not told apart. */
export interface Row {
  readonly name: string;
  readonly id: number | null;
  /** Empty when not known. */
  readonly category: string;
  /** For a bundle. */
  readonly price: number;
  /** As the row says; of a stack of throwing stars, how many it holds. */
  readonly perBundle: number;
  /** Bundles in stock. */
  readonly count: number;
  readonly sold: boolean;
}

/** How many the price is for, where one is what can be bought (stacks.ts). */
export const bundleOf = ({ id, perBundle }: Row): number => pricedAs(id, perBundle);

/** The price for one. */
export const eachOf = (row: Row): number => row.price / bundleOf(row);

/**
 * What stays the same in a row while it is in the shop: its name, its price and how many that is for. A stack of throwing stars that was sold can still say how many it held, or say 1 or another number.
 */
export const kindOf = (row: Row): Kind => ({ name: row.name, price: row.price, bundle: bundleOf(row) });

/** Whether both are of one kind. */
export const ofOneKind = (one: Row, other: Row): boolean => sameKind(kindOf(one), kindOf(other));

/** Whether both rows show the same. An item's number and category are not shown. */
export const showsAs = (one: Row, other: Row): boolean =>
  one.name === other.name && one.price === other.price && one.perBundle === other.perBundle && one.count === other.count && one.sold === other.sold;

/** Whether both are the same in everything. */
export const sameRow = (one: Row, other: Row): boolean => showsAs(one, other) && one.id === other.id && one.category === other.category;

/** A row as a text, the same for two that are the same in everything, for `Keyed` and `Counted`. */
export const rowText = ({ name, id, category, price, perBundle, count, sold }: Row): string => JSON.stringify([name, id, category, price, perBundle, count, sold]);

/** Whether less is left of the one than of the other, or as much. A sold one has the least, whatever its count says. */
export const noMoreLeft = (one: Row, other: Row): boolean => (one.sold === other.sold ? one.count <= other.count : one.sold);

/** Below 0 when less is left of the one than of the other, and 0 when it is as much. */
export const compareLeft = (one: Row, other: Row): number => (one.sold === other.sold ? one.count - other.count : one.sold ? -1 : 1);

/** How many a row for sale has in stock. A whole stack is one, whatever number stands on its picture. */
export const itemsOf = ({ id, count, perBundle }: Row): number => (isWholeStack(id) ? 1 : count * perBundle);

// What a field holds that can be damaged, or come from an older LeafPeek: null where it is not of this kind.
export const whole = (value: unknown): number | null => (Number.isSafeInteger(value) ? (value as number) : null);
export const text = (value: unknown): string | null => (typeof value === "string" ? value : null);
const truth = (value: unknown): boolean | null => (typeof value === "boolean" ? value : null);

/** An object whose fields are not known, such as a value of an older LeafPeek that lacks some. */
type Loose = Readonly<Record<string, unknown>>;
export const isLoose = (value: unknown): value is Loose => typeof value === "object" && value !== null;

/** A row of a `player_shop` value, or null when it is unreadable, lacks a field or says something that no row can. */
export function rowOf(value: unknown): Row | null {
  if (!isLoose(value)) return null;
  const [name, price, perBundle, count] = [text(value.name), whole(value.price), whole(value.per_bundle), whole(value.count)];
  if (name === null || price === null || perBundle === null || count === null || perBundle <= 0 || price <= 0 || count < 0) return null;
  return { name, id: whole(value.id), category: text(value.category) ?? "", price, perBundle, count, sold: truth(value.sold) ?? false };
}

export interface Sale {
  readonly name: string;
  readonly id: number | null;
  readonly category: string;
  readonly each: number;
  readonly items: number;
  /** When it was seen; null: since the visit before, so the sale has the time at which its own visit began. */
  readonly time: number | null;
}

/**
 * What the own shop's button "Open Store" says in a picture. "not asked": the value comes from a LeafPeek that does not know the button, as in an old recording. "stocking": the shop is still being stocked, when nobody can
 * buy.
 */
export type Button = "not asked" | "unread" | "open" | "stocking";

/** One picture of a player's shop, as far as the visits ask for it. */
export interface Look {
  /** null when it does not read; an empty text is none either. */
  readonly seller: string | null;
  readonly title: string | null;
  /** The visible rows, null for one that does not read. */
  readonly rows: readonly (Row | null)[];
  readonly firstRowVisible: boolean | null;
  readonly lastRowVisible: boolean | null;
  readonly scrollPosition: number | null;
  readonly button: Button;
  /** The button "BUY ITEM" is seen, which only another player's shop has. */
  readonly buyItem: boolean;
}

function buttonOf(open: unknown): Button {
  if (open === undefined) return "not asked";
  const isOpen = truth(open);
  return isOpen === null ? "unread" : isOpen ? "open" : "stocking";
}

/** What a `player_shop` value says. A field can be missing, as in a value of an older LeafPeek. */
export function lookOf(value: unknown): Look {
  const its = isLoose(value) ? value : {};
  return {
    seller: text(its.seller),
    title: text(its.title),
    rows: Array.isArray(its.rows) ? its.rows.map(rowOf) : [],
    firstRowVisible: truth(its.first_row_visible),
    lastRowVisible: truth(its.last_row_visible),
    scrollPosition: whole(its.scroll_position),
    button: buttonOf(its.own_open),
    buyItem: truth(its.buy_item) === true,
  };
}

/** The page that the picture shows; null when the scroll bar does not read. */
export const pageIn = (look: Look): Page | null => pageOf(look.firstRowVisible, look.lastRowVisible, look.scrollPosition);

/** The rows that read. */
export const readIn = (look: Look): Row[] => look.rows.filter((row) => row !== null);
