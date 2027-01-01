// The rules are those of rust/helpers/src/shop_slots.rs, whose head says why; rust/books/helpers.jsonl holds both to the same answers.
import type { State } from "../messages.js";
import type { PlayerShop, PlayerShopRow } from "../values.js";
import { ANSWERS } from "../fields.js";
import { aWhole, kindOf } from "../words.js";
import { aState, lookedAtFor, rounded, shopInSight } from "./common.js";
import { SHOP_WINDOW } from "./shop-window.js";

/** Which page of a shop's list is in sight, as the scroll bar shows it: its ends, or its `scroll_position` between them. */
export type ShopPage = "top" | "bottom" | number;

/** A row of the list as the picture shows it: its page, and its place there from 0. */
export interface ShopSpot {
  page: ShopPage;
  row: number;
}

/** A row's true place in the shop. */
export interface ShopSlot {
  /** From 1. */
  number: number;
  /** False where it is only likely. */
  certain: boolean;
}

const { rows: ROWS, scrollEnd: SCROLL_END } = SHOP_WINDOW;

/** The page that the bar shows; null when it does not read. @internal */
export function shownPage({ first_row_visible: first = null, last_row_visible: last = null, scroll_position: position = null }: PlayerShop): ShopPage | null {
  if (first === null || last === null) return null;
  return first ? "top" : last ? "bottom" : position;
}

/** The page, from 0, whose thumb stands there in a list of so many; null when none does. `pages` is more than 1. */
function stands(position: number, pages: number): number | null {
  const last = pages - 1;
  const page = rounded((position * last) / SCROLL_END);
  return Math.abs((page * SCROLL_END) / last - position) <= 1 ? page : null;
}

/** The true place of a row in a shop with so many pages, or null when the page is not known. For a spot that you kept, once the number of pages is known. */
export function slotOf(spot: ShopSpot | null, pages: number | null): ShopSlot | null {
  if (spot === null) return null;
  if (typeof spot !== "object" || !("page" in spot) || !("row" in spot)) throw new TypeError(`slotOf takes a spot first, as ShopSlots.spot(at) gives it, and not ${typeof spot === "object" ? "another object" : kindOf(spot)}`);
  if (pages !== null) aWhole(pages, "the number of pages, which slotOf takes second,", 0);
  const known = pages !== null && pages > 1 ? pages : null;
  const slot = (page: number, certain: boolean): ShopSlot => ANSWERS.slot.alone({ number: ROWS * page + spot.row + 1, certain });
  if (spot.page === "top") return slot(0, true);
  if (spot.page === "bottom") return slot((known ?? 2) - 1, known !== null);
  const page = known === null ? null : stands(spot.page, known);
  return page === null ? null : slot(page, true);
}

/** What stays the same in a row while it is in the shop: its count falls, and it can become sold. @internal */
export const whatOf = ({ name, price, per_bundle }: PlayerShopRow): string => JSON.stringify([name, price, per_bundle]);

/** The rows that read, by their places from 0, each as `whatOf` has it. @internal */
export type ReadRows = ReadonlyMap<number, string>;

/** @internal */
export function readRows(rows: readonly (PlayerShopRow | null)[]): Map<number, string> {
  return new Map(rows.flatMap((row, at): [number, string][] => (row ? [[at, whatOf(row)]] : [])));
}

/** How many there are of each. @internal */
export function counted(kinds: Iterable<string>): Map<string, number> {
  const counts = new Map<string, number>();
  for (const kind of kinds) counts.set(kind, (counts.get(kind) ?? 0) + 1);
  return counts;
}

/** The rows that no other row of the page is like. */
const alone = (rows: ReadRows): Set<string> => new Set([...counted(rows.values())].filter(([, count]) => count === 1).map(([kind]) => kind));

/** Whether both are known and are not the same. @internal */
export const differ = (one: string | null, other: string | null): boolean => one !== null && other !== null && one !== other;

/**
 * The true place of each row in the player's shop that is open: 7 to 12 on its second page, not 1 to 6 again. The scroll bar turns whole pages and does not say how many there are, so
 * a number can be only likely until more of the shop was seen. Give it every state, also those without a shop.
 */
export class ShopSlots {
  #number = 0;
  #pages: number | null = null;
  #page: ShopPage | null = null;
  #read = false;
  #length = 0;
  /** When the shop last taken in was read. */
  #seen: number | null = null;
  #seller: string | null = null;
  #title: string | null = null;
  /** What each page showed. */
  #rows = new Map<ShopPage, ReadRows>();
  /** And how many rows it had: the fewest and the most. */
  #counts = new Map<ShopPage, [fewest: number, most: number]>();
  /** Where the thumb stood between its ends. */
  #between = new Set<number>();

  /** Grows each time all was forgotten: what you keep by page is of another list when this has changed. */
  get number(): number { return this.#number; }
  /** How many pages the shop has; null while not known. */
  get pages(): number | null { return this.#pages; }
  /** The page in the last picture; null when not known. */
  get page(): ShopPage | null { return this.#page; }
  /** Whether the scroll bar was read in that picture. If not, the page is the one before, as far as the rows agree. */
  get read(): boolean { return this.#read; }
  /** How many of that picture's rows can be rows of the list. The others are empty places below its end. */
  get length(): number { return this.#length; }

  /** Another one that knows the same. What either is given from then on changes nothing in the other. For a plugin with `every_picture`: give a copy the picture between two looks, and throw it away. */
  copy(): ShopSlots {
    const other = new ShopSlots();
    other.#number = this.#number;
    other.#pages = this.#pages;
    other.#page = this.#page;
    other.#read = this.#read;
    other.#length = this.#length;
    other.#seen = this.#seen;
    other.#seller = this.#seller;
    other.#title = this.#title;
    // What they hold is put in the place of the one before, and never changed itself
    other.#rows = new Map(this.#rows);
    other.#counts = new Map(this.#counts);
    other.#between = new Set(this.#between);
    return other;
  }

  /** Begins anew. */
  forget(): void {
    this.#number += 1;
    this.#pages = null;
    this.#page = null;
    this.#read = false;
    this.#length = 0;
    this.#seller = null;
    this.#title = null;
    this.#rows.clear();
    this.#counts.clear();
    this.#between.clear();
  }

  /** Takes in a state. Without a shop in sight all is forgotten. */
  follow(state: State): void {
    const shop = shopInSight("ShopSlots", aState(state, "ShopSlots.follow"));
    if (!shop) {
      if (this.#seen !== null) this.forget();
      this.#seen = null;
      return;
    }
    const looked = lookedAtFor("ShopSlots", state, "player_shop");
    if (looked === this.#seen) return;
    this.#seen = looked;
    this.take(shop);
  }

  /** Takes in one `player_shop` alone. `follow` does it for you. */
  take(shop: PlayerShop): void {
    if (!Array.isArray(shop?.rows)) throw new TypeError(`ShopSlots.take takes the value of a player_shop, with its rows, and not ${shop && typeof shop === "object" ? "another object" : kindOf(shop)}`);
    const [seller, title] = [shop.seller || null, shop.title || null];
    if (differ(this.#seller, seller) || differ(this.#title, title)) this.forget();
    const read = readRows(shop.rows);
    const fewest = Math.max(-1, ...read.keys(), (shop.text_in_view ?? []).lastIndexOf(true)) + 1;
    const most = shop.rows.length;
    const bar = shownPage(shop);
    this.#read = bar !== null;
    if (bar !== null) this.#turn(bar, shop, read, fewest, most);
    else if (this.#page !== null) {
      const had = this.#rows.get(this.#page);
      const stayed = read.size > 0 && had !== undefined && [...read.keys()].every((at) => had.has(at)) && this.#alike(this.#page, read, fewest, most);
      if (!stayed) this.#page = null;
    }
    this.#length = this.#page === null ? most : Math.min(most, this.#counts.get(this.#page)?.[1] ?? most);
    this.#seller = seller ?? this.#seller;
    this.#title = title ?? this.#title;
  }

  /** The bar was read, and shows this page. */
  #turn(page: ShopPage, shop: PlayerShop, read: ReadRows, fewest: number, most: number): void {
    if (!this.#alike(page, read, fewest, most) || this.#another(page, read, most - read.size)) {
      const [seller, title] = [this.#seller, this.#title];
      this.forget();
      this.#read = true;
      this.#seller = seller;
      this.#title = title;
    }
    this.#page = page;
    const [few, many] = this.#counts.get(page) ?? [fewest, most];
    this.#counts.set(page, [Math.max(few, fewest), Math.min(many, most)]);
    this.#rows.set(page, new Map([...(this.#rows.get(page) ?? []), ...read]));
    const whole = shop.first_row_visible === true && shop.last_row_visible === true;
    if (whole) this.#between.clear();
    else if (typeof page === "number") this.#between.add(page);
    this.#pages = whole ? 1 : this.#count();
  }

  /** Whether this can be the page as it was: the same rows where both were read, and as many as it can have. */
  #alike(page: ShopPage, read: ReadRows, fewest: number, most: number): boolean {
    const [few, many] = this.#counts.get(page) ?? [fewest, most];
    const before = this.#rows.get(page);
    return few <= most && fewest <= many && [...read].every(([at, kind]) => (before?.get(at) ?? kind) === kind);
  }

  /**
   * Whether the list has another length now: the bar stands where no page of the known list stands, or a page not seen before has mostly the rows of another one, since the bar moved
   * and not the page. Only rows that are the only one of their kind on their page say that, since a shop can be full of alike ones. And most rows of that other page must be there too,
   * or be among the `unread` ones: a last page with one row, like one of a full page, is a page of its own.
   */
  #another(page: ShopPage, read: ReadRows, unread: number): boolean {
    if (typeof page === "number" && this.#pages !== null && (this.#pages < 3 || stands(page, this.#pages) === null)) return true;
    if (this.#rows.has(page)) return false;
    const [own, now] = [alone(read), counted(read.values())];
    return [...this.#rows.values()].some((rows) => {
      const common = [...counted(rows.values())].reduce((all, [kind, count]) => all + Math.min(count, now.get(kind) ?? 0), 0);
      const both = [...alone(rows)].filter((kind) => own.has(kind)).length;
      return 2 * both > own.size && 2 * (common + unread) > rows.size;
    });
  }

  /** The fewest pages that have one at every place seen between the ends. */
  #count(): number | null {
    if (this.#between.size === 0) return null;
    for (let pages = 3; pages < SCROLL_END; pages += 1) {
      // A thumb at the very top that is said to be between the ends, page 0, fits no count
      if ([...this.#between].every((position) => (stands(position, pages) ?? 0) !== 0)) return pages;
    }
    return null;
  }

  /** Where a row of the last picture stands, by its place in `rows` from 0; null while the page is not known. Keep it, and ask `slotOf` for its number later. */
  spot(row: number): ShopSpot | null {
    aWhole(row, "the row, from 0, that ShopSlots takes", 0);
    return this.#page === null ? null : ANSWERS.spot.alone({ page: this.#page, row });
  }

  /** The number to show for a row of the last picture: "7", "7?" when it is only likely, "?+1" when the page is not known. */
  rowText(row: number): string {
    const slot = slotOf(this.spot(row), this.#pages);
    return slot ? `${slot.number}${slot.certain ? "" : "?"}` : `?+${row + 1}`;
  }

  /** The page to show: "page 2 of 3", "page 2? of 2?" while a longer list is possible, "page 1 of ?", "page unknown". */
  pageText(): string {
    const slot = slotOf(this.spot(0), this.#pages);
    if (!slot) return "page unknown";
    const page = Math.floor((slot.number - 1) / ROWS) + 1;
    const pages = this.#pages ?? (this.#page === "bottom" ? `${page}?` : "?");
    return `page ${page}${slot.certain ? "" : "?"} of ${pages}`;
  }
}
