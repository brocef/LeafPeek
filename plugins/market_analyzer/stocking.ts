// The whole list of the player's own shop, followed while it is stocked. After rust/market/src/stocking.rs.
//
// A player's shop turns whole pages, so at most six rows are in sight. `Listed` puts the pages together: a new row always goes to the list's end, and a row taken back moves all rows after it up by one. So a row that still
// stands at its place on a later page says that nothing before it was taken out, and the pages before are as they were seen last. Where what a picture shows has no such explanation, the list is not known until each of its
// pages was seen again. A count is believed only once two pictures that read the row show it.
import { type Row, noMoreLeft, ofOneKind, sameRow, showsAs } from "./rows.js";
import { ROWS, SCROLL_END } from "./spot.js";

/** Nobody puts up or takes back so many rows between two pictures. */
const AT_ONCE = 4;

/** The page that a picture shows, by the scroll bar. */
export interface Page {
  /** Whether it has the list's first row. */
  readonly first: boolean;
  /** And its last one. */
  readonly last: boolean;
  /** Where the bar's thumb stands. */
  readonly position: number;
}

/** null when the bar does not read. */
export function pageOf(first: boolean | null, last: boolean | null, position: number | null): Page | null {
  if (first === null || last === null) return null;
  const at = first ? 0 : last ? SCROLL_END : position;
  return at === null ? null : { first, last, position: at };
}

/** A row of the list, and whether two pictures that read it showed it alike. */
export interface Listing {
  readonly row: Row;
  readonly twice: boolean;
}

/** Rows of the list; null for one that never was read. */
export type Listings = readonly (Listing | null)[];
/** What a picture shows, place by place; null for a row that does not read. */
export type View = readonly (Row | null)[];

/** Whether the bar's thumb stands there on this page, from 0, of a list of so many. */
const stands = (position: number, page: number, pages: number): boolean => Math.abs((page * SCROLL_END) / (pages - 1) - position) <= 1;

/** The rows of a page that had so many. What does not read after them is perhaps an empty place that something covers, and is left out. */
const rowsOfPage = (picture: View, known: number): View => {
  let read = picture.length;
  while (read > 0 && picture[read - 1] === null) read -= 1;
  return picture.slice(0, Math.max(read, known));
};

/** Whether the list has a new last page: the one in sight until now was full, and too few rows are left for some of it to have been taken back. */
const isNextPage = (old: number, view: number, before: Page | null, page: Page): boolean => old === ROWS && view > 0 && view <= ROWS - AT_ONCE && before !== null && before.last && page.last && !page.first;

/** Whether a row can be the one that stood there. While the shop is stocked a row keeps its count; once it is open, some can only be sold. */
const fits = (was: Listing | null, row: Row | null, stocking: boolean): boolean => !was || !row || (ofOneKind(was.row, row) && (!was.twice || showsAs(was.row, row) || (!stocking && noMoreLeft(row, was.row))));

/** A place after a picture. While the shop is stocked, a row that does not read can be changed. */
function after(was: Listing | null, row: Row | null, stocking: boolean): Listing | null {
  if (!row) return was && { row: was.row, twice: was.twice && !stocking };
  return { row, twice: was !== null && showsAs(was.row, row) };
}

/** These rows with what the picture reads from place `at` on, or null when it shows others. */
function shown(rows: Listings, at: number, view: View, stocking: boolean): Listings | null {
  const now = rows.slice(at, at + ROWS);
  if (now.length !== view.length || !now.every((was, k) => fits(was, view[k] ?? null, stocking))) return null;
  return [...rows.slice(0, at), ...now.map((was, k) => after(was, view[k] ?? null, stocking)), ...rows.slice(at + ROWS)];
}

const sameListings = (one: Listings, other: Listings): boolean =>
  one.length === other.length && one.every((listing, k) => {
    const its = other[k] ?? null;
    return listing && its ? listing.twice === its.twice && sameRow(listing.row, its.row) : listing === its;
  });

/** Whether both are the same page, with the bar at the same place. */
export const samePage = (one: Page | null, other: Page): boolean => one !== null && one.first === other.first && one.last === other.last && one.position === other.position;

/** The list after a picture, or null when nobody can say, and how many rows the page in sight has. */
type Followed = readonly [rows: Listings | null, length: number];

/**
 * The rows of the whole list, from the first to the last. It can hold a row too many, where one of two that show the same was taken out and no page looks other than before; the item is then compared with nothing until both
 * would be seen.
 */
export class Listed {
  #rows: Listings | null = null;
  #pages = new Map<number, Listings>();
  #page: Page | null = null;
  #ends = true;
  #between = false;

  /** null while the list is not known. */
  get rows(): Listings | null { return this.#rows; }
  /** Until then, what each page showed, by where the thumb stood, from the top. */
  get pages(): readonly (readonly [position: number, rows: Listings])[] { return [...this.#pages].sort(([one], [other]) => one - other); }
  /** The page last seen. */
  get page(): Page | null { return this.#page; }
  /** Whether the last page was seen to end where the list does, with nothing covered after it. */
  get ends(): boolean { return this.#ends; }
  /** Whether the list can have a page between its first and its last one, though none was seen since the list was last known. */
  get between(): boolean { return this.#between; }

  /** The shop was out of sight: every page can have changed. */
  forget(): void {
    this.#rows = null;
    this.#pages.clear();
    this.#page = null;
  }

  /** All rows, or null while one is not known. */
  known(): readonly Row[] | null {
    if (!this.#ends || !this.#rows) return null;
    const rows = this.#rows.flatMap((listing) => listing?.row ?? []);
    return rows.length === this.#rows.length ? rows : null;
  }

  /** Whether all rows are known, with their counts. */
  certain(): boolean { return this.#ends && this.#rows !== null && this.#rows.every((listing) => listing?.twice === true); }

  /** Takes in one picture. */
  take(picture: View, page: Page | null, stocking: boolean): void {
    if (!page) return;
    let length = 0;
    if (this.#rows) {
      this.#between = this.#rows.length >= 2 * ROWS;
      [this.#rows, length] = this.#follow(this.#rows, picture, page, stocking);
      this.#pages.clear();
    }
    if (!this.#rows) length = this.#gather(picture, page, stocking);
    if (page.last && (stocking || length === picture.length)) this.#ends = length === picture.length; // nothing is put up in an open shop
    this.#page = page;
  }

  /** The list after this picture of one of its pages. */
  #follow(rows: Listings, picture: View, page: Page, stocking: boolean): Followed {
    const pages = Math.max(Math.ceil(rows.length / ROWS), 1);
    const at = this.#beginOf(page, pages);
    const added = (view: View): Listings => view.map((row) => after(null, row, stocking));
    if (at === null) {
      // There can be a page between the two, not seen until now
      const isNew = pages === 2 && picture.length === ROWS && stands(page.position, 1, 3);
      return isNew ? [[...rows.slice(0, ROWS), ...added(picture), ...rows.slice(ROWS)], ROWS] : [null, 0];
    }
    if (page.first && page.last !== (pages === 1)) return [null, 0];
    const old = rows.slice(at, at + ROWS), view = rowsOfPage(picture, old.length);
    const same = shown(rows, at, view, stocking);
    if (same) return [same, view.length];
    if (!page.last) {
      // Perhaps one row was taken back
      const ways = Array.from({ length: at + ROWS }, (_, gone) => shown(rows.filter((_listing, k) => k !== gone), at, view, stocking)).filter((way) => way !== null);
      const [first = null] = ways;
      return [first && ways.every((way) => sameListings(way, first)) ? first : null, view.length];
    }
    if (isNextPage(old.length, view.length, this.#page, page)) return [[...rows, ...added(view)], view.length];
    // The last page is gone, and this is the one before
    if (at > 0 && view.length === ROWS && old.length <= ROWS - AT_ONCE) return [shown(rows.slice(0, at), at - ROWS, view, stocking), view.length];
    return [this.#changed(rows, at, view, page, stocking), view.length];
  }

  /** With which row the page begins, in a list of so many pages; null when none of them stands there. */
  #beginOf(page: Page, pages: number): number | null {
    if (page.first) return 0;
    if (page.last) return (pages - 1) * ROWS;
    for (let n = 1; n < pages - 1; n += 1) if (stands(page.position, n, pages)) return n * ROWS;
    return null;
  }

  /** The list whose last page shows other rows than before, from place `at` on; null when more than that page can have changed. */
  #changed(rows: Listings, at: number, view: View, page: Page, stocking: boolean): Listings | null {
    const old = rows.slice(at, at + ROWS), both = Math.min(old.length, view.length);
    /** Whether this row still stands where it was, and no other one is like it: then nothing before it was taken out. */
    const isAlone = (k: number): boolean => {
      const [was = null, row = null] = [old[k], view[k]];
      if (!was || !row || !fits(was, row, stocking)) return false;
      return rows.filter((listing) => listing && ofOneKind(listing.row, row)).length === 1 && view.filter((other) => other && ofOneKind(other, row)).length === 1;
    };
    const places = Array.from({ length: both }, (_, k) => k);
    const other = places.find((k) => !fits(old[k] ?? null, view[k] ?? null, stocking)) ?? both;
    const again = samePage(this.#page, page); // the picture before showed this page too, so a row can only have been put up after the others
    if (!(page.first || (old.length < view.length + AT_ONCE && places.some(isAlone)) || (again && other === both && both < view.length))) return null;
    // On a page that is shorter now a row moved up from below the one taken out, so one that does not read is known only above a row that still stands in its place
    const stand = view.length >= old.length ? other : Math.max(0, ...places.filter((k) => k < other && isAlone(k)));
    return [...rows.slice(0, at), ...view.map((row, k) => after(k < other && (row || k < stand) ? old[k] ?? null : null, row, stocking))];
  }

  /**
   * Puts the list together from its pages, once each was seen, and says how many rows this one has. A list of which only the first and the last page were seen is taken to have no other, unless something said that it has.
   */
  #gather(picture: View, page: Page, stocking: boolean): number {
    let old = this.#pages.get(page.position) ?? [];
    const view = rowsOfPage(picture, old.length);
    if (!(page.first || page.last) || isNextPage(old.length, view.length, this.#page, page)) this.#between = true;
    if (view.length < old.length || !old.every((was, k) => fits(was, view[k] ?? null, stocking))) {
      // Rows went from this page, so the others can have changed
      this.#pages.clear();
      old = [];
    }
    this.#pages.set(page.position, view.map((row, k) => after(old[k] ?? null, row, stocking)));
    const isWhole = page.first && page.last;
    const pages = this.pages.filter(([position]) => !isWhole || position === page.position);
    if (!isWhole && (pages.length < (this.#between ? 3 : 2) || !pages.every(([position], n) => stands(position, n, pages.length)))) return view.length;
    if (pages.slice(0, -1).every(([, rows]) => rows.length === ROWS)) this.#rows = pages.flatMap(([, rows]) => rows);
    return view.length;
  }
}
