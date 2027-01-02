// One visit to a player's shop, gathered from every picture of it. visits.ts turns what is seen into such visits, and tells the rules. After rust/market/src/visit.rs.
//
// Two clocks stand side by side here. `began` is LeafPeek's time, as pictures have it. Every other time is the computer's, which counts from 1970: when the visit started, when the shop was last seen, and all that the store
// keeps.
//
// A visit is one object that several places know at once: it is open, or waits to be written, or for its channel, and goes on changing meanwhile. So nobody copies one. The rows, lists and sales inside it are never changed in
// place.
import type { ShopPage } from "@leafpeek/plugin-kit";
import { type Asks, Checks, type Firm, samePage } from "./checks.js";
import type { Sold } from "./counts.js";
import { bySlot } from "./later.js";
import { Keyed } from "./ordered.js";
import { PAST_END, type Picture, type Waiting, filled, isPastEnd, rowsMovedUp } from "./pictures.js";
import { type Look, type Row, type Sale, compareLeft, eachOf, itemsOf, kindOf, noMoreLeft, ofOneKind, pageIn, rowText, sameRow, showsAs } from "./rows.js";
import { type Kind, type Place, type Sight, kindText } from "./slot-sales.js";
import { Counted } from "./small.js";
import { ROWS, SCROLL_END, type Spot, spotText } from "./spot.js";
import { isWholeStack } from "./stacks.js";
import { Listed, type Page } from "./stocking.js";

/** When a picture is taken in. */
export interface Moment {
  /** By the computer's clock. */
  readonly now: number;
  /** When the picture was taken, by LeafPeek's; null when none comes. */
  readonly picture: number | null;
}

const oneLetter = (name: string): string => name.replaceAll("I", "l");

/**
 * The player's own shop is told by its seller, who is the character's name (`player`, as `character_name_folded` gives it: every capital I is written as a lowercase l). null when either name is not known.
 */
export const own = (seller: string | null, player: string | null): boolean | null => (seller && player ? oneLetter(seller) === oneLetter(player) : null);

/** One row of the own shop's list, through the counts seen of it. */
export interface Stack {
  readonly first: Row;
  readonly newest: Row;
}

/** Whether a row can be an earlier one that some were sold from since, or nothing. From a whole stack only all can be: one with fewer is another. */
const isSoldFrom = (row: Row, was: Row): boolean => noMoreLeft(row, was) && (row.sold || row.count === was.count || !isWholeStack(row.id));

const unread = (): null[] => Array<null>(ROWS).fill(null);

/** How many there are of each row. */
export const countedRows = (rows: Iterable<Row> = []): Counted<Row> => Counted.of(rowText, rows);
const countedKinds = (kinds: Iterable<Kind> = []): Counted<Kind> => Counted.of(kindText, kinds);

/**
 * What is seen to be sold from the pages in sight, place by place, whatever is known of the other pages: a row whose count falls while its page stays as it is. Each count is taken once two pictures that read the row show it.
 */
export class Watched {
  readonly #sales = new Keyed<Kind, Sale>(kindText);
  /** By where the scroll bar stood: the rows taken so far, and those read last. */
  readonly #pages = new Map<number, readonly [taken: Picture, read: Picture]>();

  /** One for each item, price and bundle. */
  get sales(): readonly Sale[] { return this.#sales.values(); }
  get pages(): readonly (readonly [position: number, taken: Picture, read: Picture])[] { return [...this.#pages].map(([at, its]) => [at, ...its] as const).sort(([one], [other]) => one - other); }

  /**
   * @param now by the computer's clock
   * @param several the items, prices and bundles of which the shop has more than one row, so that one can have come in another's place
   * @param counts false while the whole list says what was sold: then the rows are only followed
   */
  take(picture: Picture, page: Page | null, now: number, several: readonly Kind[], counts: boolean): void {
    if (!page) return;
    const ends = page.last && picture.at(-1) !== null;
    const read: Picture = picture.length < ROWS ? [...picture, ...Array<Row | null>(ROWS - picture.length).fill(ends ? PAST_END : null)] : picture;
    const [known, last] = this.#pages.get(page.position) ?? [unread(), unread()];
    let before = known;
    const isAlike = (old: Row | null | undefined, row: Row): boolean => !!old && showsAs(old, row);
    const places = Math.min(read.length, known.length, last.length); // of lists that are not as long as each other the longer ones are cut, as in Rust
    let taken: Picture = read.slice(0, places).map((row, at) => (row && (isAlike(known[at], row) || isAlike(last[at], row)) ? row : null));
    const both = taken.flatMap((row, at): (readonly [old: Row, row: Row])[] => { const old = known[at]; return old && row ? [[old, row]] : []; });
    if (both.some(([old, row]) => !ofOneKind(old, row) || !noMoreLeft(row, old))) before = taken; // the page is another one now
    else if (both.some(([old, row]) => !showsAs(old, row))) {
      if (!rowsMovedUp(before, taken, several)) {
        if (counts) for (const [old, row] of both) this.add(old, row, now);
      } else if (!rowsMovedUp(before, filled(taken, before), several)) taken = unread(); // the places not read decide it
    }
    this.#pages.set(page.position, [filled(taken, before), filled(read, last)]);
  }

  /** What was sold when a row shows less than before. A whole stack is left to the comparison with the next part, since a sale of one needs a sold row beside it in its record. */
  add(old: Row, row: Row, now: number): void {
    const items = itemsOf(old) - (row.sold ? 0 : itemsOf(row));
    if (items <= 0 || old.sold || isWholeStack(old.id)) return;
    const kind = kindOf(old);
    this.#sales.set(kind, { name: old.name, id: old.id, category: old.category, each: eachOf(old), items: items + (this.#sales.get(kind)?.items ?? 0), time: now });
  }

  /** The row of a page as it was taken last. */
  row(position: number, row: number): Row | null { return this.#pages.get(position)?.[0][row] ?? null; }
}

/** What a slot surely showed last: where it is, its row, and whether the count is known. */
export type Surely = readonly [spot: Spot, row: Row | null, counted: boolean];

/** To the nearest whole number, and a half to the even one, as Rust does it. */
function evenly(number: number): number {
  const below = Math.floor(number), rest = number - below;
  return rest > 0.5 || (rest === 0.5 && below % 2 !== 0) ? below + 1 : below;
}

const sameRows = (one: readonly Row[], other: readonly Row[]): boolean => one.length === other.length && one.every((row, at) => sameRow(row, other[at]!));

/** The newest of these times; null where there is none. */
const newestOf = (times: readonly number[]): number | null => (times.length > 0 ? Math.max(...times) : null);

/** One shop window from when it opens to when it closes, or one part of the own shop's. */
export class Visit {
  title = "";
  server: string | null = null;
  channel: number | null = null;
  map: string | null = null;
  /** By the computer's clock, as `seen`. */
  started: number;
  seen: number;
  /** Each kind of row, as many times as most seen in one picture. */
  rows = countedRows();
  /**
   * Each item, with its price for one, of which this part of the own shop's visit holds more rows than any one picture showed: the player may have added to a stack, which then looks like two.
   */
  unsure: readonly Sold[] = [];
  /** Its record in the store, once written. */
  number: number | null = null;
  /** When it was last given to be written, by the computer's clock. */
  written = -Infinity;
  /** The character's name, as last known during the visit, with I and l as one letter. */
  player: string | null = null;
  /** The top view: the rows of the list's first places, each read alike in two pictures in a row. */
  top: Picture | null = null;
  /** A picture at the top with news for the view, until confirmed. */
  held: Waiting | null = null;
  /** What was read, and not confirmed, at the places that `held` does not read. */
  earlier: Waiting | null = null;
  /** The rows read in the visit's newest picture. */
  last = countedRows();
  /** The rows read alike in two pictures in a row, each known through its counts. */
  stacks: readonly Stack[] = [];
  /** Every row so read, as first seen: the order in which they are stored. */
  order: readonly Row[] = [];
  /** The most rows of an item, price and bundle that one picture showed. */
  together = countedKinds();
  /** Whether it is cut into parts while open, from the first picture that said so. */
  parted = false;
  /** False for a part begun by a change otherwise, which records no sales against the part before. */
  compared = true;
  /** The pieces of equipment read under the mouse. */
  checks: Checks;
  /** When the first picture of it was taken, by LeafPeek's clock, the pictures' own. */
  began: number | null = null;
  /** When the first of the own shop's parts that this one follows started, if there are any, by the computer's clock: it has places as they saw them. */
  first: number | null = null;
  /** How many rows the whole list had when this part of the own shop began, where that is known: the rows after these were put up since. */
  length: number | null = null;
  /** Whether the rows of the last picture were taken; not while the own shop's button does not read. */
  taken = true;
  /** False for the own shop while it is being stocked, or while its button has not read yet: nothing of it is written. */
  recorded = true;
  /** The own shop, not open yet. */
  stocking = false;
  /** The first part since the opening, which is not compared with the shop before it, and counts what is seen to be sold in it itself. */
  opened = false;
  /** Whether the button said once, and not twice yet, that a recorded shop is being stocked. */
  orange = false;
  /** The own shop, stocked before this visit as the store said only later: its opening was not seen. */
  missed = false;
  /** Since when the button does not read, by the computer's clock. */
  unread: number | null = null;
  /** The rows that the list had at the opening, each until its place reads as another item. */
  stocked = new Keyed<Spot, Row>(spotText);
  /** The whole list, while it is stocked and in the first part since the opening. */
  readonly listed = new Listed();
  /** In that part: the rows of the whole list, while all are known with their counts. */
  certain: readonly Row[] | null = null;
  /** And what was seen to be sold in it. */
  readonly watched = new Watched();

  /**
   * @param asks `leafpeek`
   * @param now by the computer's clock
   */
  constructor(readonly asks: Asks, readonly seller: string, now: number) {
    this.started = now;
    this.seen = now;
    this.checks = new Checks(asks);
  }

  /** Whether it is the player's own shop, worked out each time the visit is written, since the character's name may be read only after the visit began. */
  own(): boolean | null { return own(this.seller, this.player); }

  /** The shop was stocked and is open now: its record begins here, and nothing read before is compared with what comes. The hovers' checks stay. */
  opens(now: number): void {
    [this.stocking, this.recorded, this.opened, this.compared] = [false, true, true, true];
    [this.started, this.written] = [now, -Infinity]; // written at once, so that an end in the middle leaves a record to compare the next visit with
    this.stocked = new Keyed<Spot, Row>(spotText, this.checks.lastRead().entries().map(([spot, { row }]) => [spot, row]));
    this.checks.opened();
    [this.top, this.held, this.earlier] = [null, null, null];
    [this.rows, this.last, this.together] = [countedRows(), countedRows(), countedKinds()];
    [this.unsure, this.stacks, this.order] = [[], [], []];
    this.certain = null;
  }

  /** Takes in what a picture shows of the whole list, while the shop is stocked and in the first part since the opening. */
  follows(look: Look): void { if (this.stocking || this.opened) this.listed.take(look.rows, pageIn(look), this.stocking); }

  /** Counts what a picture of the first part since the opening shows to be sold: from the whole list, or else from the page in sight. */
  watches(look: Look, now: number): void {
    if (!this.opened) return;
    const stocked = countedKinds(this.stocked.values().map(kindOf));
    const several = [...stocked.entries(), ...this.together.entries()].filter(([, times]) => times > 1).map(([kind]) => kind);
    this.watched.take(look.rows, pageIn(look), now, several, this.certain === null);
    const rows = this.listed.known();
    if (!rows) this.certain = null;
    else if (this.listed.certain() && !(this.certain && sameRows(this.certain, rows))) this.#soldFromList(rows, now);
  }

  /** The whole list may show something else than before. The change is on one page, since a picture shows no more. */
  #soldFromList(shown: readonly Row[], now: number): void {
    const was = this.certain;
    this.certain = shown;
    if (!was || was.length !== shown.length || !was.every((old, at) => ofOneKind(old, shown[at]!))) return; // a row was taken out
    const rows = shown.map((row, at) => (isWholeStack(was[at]!.id) ? was[at]! : row)); // those are left to the next part (`Watched.add`)
    this.certain = rows;
    const changed = was.findIndex((old, at) => !sameRow(old, rows[at]!));
    if (changed < 0) return;
    const pageOf = (at: number): number => Math.floor(at / ROWS);
    if (rowsMovedUp(was, rows.map((row, at) => (pageOf(at) === pageOf(changed) ? row : null)), [])) {
      // Perhaps no sale: then the other pages are not as they were
      this.listed.forget();
      this.certain = null;
      return;
    }
    for (const [at, old] of was.entries()) this.watched.add(old, rows[at]!, now);
  }

  /** The top view that the next part begins with, at the counts down to which this part counted the sales itself: they would be counted once more. */
  counted(view: Picture): Picture {
    if (!this.opened) return view;
    return view.map((row, at) => {
      const its = this.certain ? this.certain[at] : this.watched.row(0, at);
      return row && its && ofOneKind(row, its) && !noMoreLeft(row, its) ? its : row;
    });
  }

  /** The sales of the first part since the opening: all that was seen to be sold in it. The next part is compared with what was left then (`places`). */
  seenSold(): readonly Sale[] { return this.watched.sales; }

  /**
   * What each slot surely showed last, by its number. In the first part since the opening each has the count down to which its sales were counted there, and while the whole list is known, all of it is. A stack of throwing
   * stars that was sold in it is still for sale: the next part counts it, since the record of the sale needs the sold row.
   */
  places(): ReadonlyMap<number, Surely> {
    const rows = this.#knownWhole();
    if (rows) {
      const last = Math.floor(Math.max(rows.length - 1, 0) / ROWS);
      const page = (number: number): ShopPage => (number === 0 ? "top" : number === last ? "bottom" : evenly((number * SCROLL_END) / last));
      return new Map(rows.map((row, at) => [at + 1, [{ page: page(Math.floor(at / ROWS)), row: at % ROWS }, row, true]]));
    }
    const surely = (spot: Spot, firm: Firm | null): Surely => (firm ? [spot, ...(this.opened ? this.#countedDown(spot, firm) : ([firm.row, firm.counted] as const))] : [spot, null, false]);
    return new Map([...this.checks.firm()].map(([number, [spot, firm]]) => [number, surely(spot, firm)]));
  }

  /** A slot's row in the first part since the opening. */
  #countedDown({ page, row: at }: Spot, { row: shown, counted: isCounted }: Firm): readonly [row: Row, counted: boolean] {
    let [row, counted] = [shown, isCounted];
    const known = this.watched.row(page === "top" ? 0 : page === "bottom" ? SCROLL_END : page, at);
    if (known && !isPastEnd(known) && ofOneKind(known, row) && (!counted || !noMoreLeft(row, known))) [row, counted] = [known, true];
    return [row.sold && isWholeStack(row.id) ? { ...row, sold: false } : row, counted];
  }

  /** The whole list, in the first part since the opening, while it is known. */
  #knownWhole(): readonly Row[] | null { return this.opened ? this.certain : null; }

  /**
   * The shop as the visit surely saw it last, by which it is compared with others (slot-sales.ts). No places when none is known.
   *
   * @param doubtful pages of which nothing is known, for this comparison
   */
  sight(doubtful: ReadonlySet<ShopPage> = new Set()): Sight {
    let { pages } = this.checks;
    const rows = this.#knownWhole();
    if (rows && !(ROWS < rows.length && rows.length <= 2 * ROWS)) pages = Math.max(Math.ceil(rows.length / ROWS), 1); // of two pages nobody knows that no other lies between them
    let found = [...this.places()].map(([number, [spot, row, counted]]): readonly [number, Surely] => [number, [spot, doubtful.has(spot.page) ? null : row, counted]]);
    const first = this.#lastTwice(new Map(found), pages);
    if (first !== null) {
      found = found.filter(([number]) => number <= ROWS || number > first).map(([number, its]) => [number <= ROWS ? number : number - first + ROWS, its]);
      pages = null;
    }
    const place = (row: Row, counted: boolean): Place => ({ kind: kindOf(row), count: counted ? row.count : null, sold: row.sold, whole: isWholeStack(row.id) });
    let places = found.map(([number, [, row, counted]]): readonly [number, Place | null] => [number, row && place(row, counted)]);
    const beforeLast = ROWS * ((pages || 2) - 1), last = places.filter(([number]) => number > beforeLast);
    if (last.length > 0 && last.every(([, its]) => its === null)) {
      // Nothing is known of the last page since a row may have gone: not how many rows it has, and not that it is still there
      places = places.filter(([number]) => number <= beforeLast);
      if (!places.some(([number, its]) => number > ROWS && its !== null)) pages = null; // a page between that was seen since would say that it is
    }
    return { places: bySlot(places.some(([, its]) => its !== null) ? places : []), pages };
  }

  /**
   * Where the last page begins, when it can be one that was seen between the others until then: 13 rows are 12 once one is taken out, and the second page is the last. Its rows then stand at the last places of a list of which
   * nobody knows the length.
   */
  #lastTwice(found: ReadonlyMap<number, Surely>, pages: number | null): number | null {
    if (pages === null || pages < 3 || this.#knownWhole()) return null;
    const read = this.checks.lastRead(), first = ROWS * (pages - 1);
    const pageAfter = (before: number): (Surely | null)[] => Array.from({ length: ROWS }, (_, at) => found.get(before + at + 1) ?? null);
    const last = pageAfter(first);
    if (last.includes(null) || last[0]?.[0].page !== "bottom") return null;
    const newest = (page: readonly (Surely | null)[]): number | null => newestOf(page.flatMap((its) => (its ? read.get(its[0])?.when ?? [] : [])));
    const rowsOf = (page: readonly (Surely | null)[]): (Row | null)[] => page.map((its) => its?.[1] ?? null);
    const when = newest(last);
    if (when === null) return null;
    for (let page = 1; page < pages - 1; page += 1) {
      const then = pageAfter(ROWS * page), seen = newest(then);
      if (seen !== null && seen < when && samePage(rowsOf(last), rowsOf(then))) return first;
    }
    return null;
  }

  /**
   * In the first part since the opening, lists the whole shop as it is now, where that is known. Else it lists each item of which the part did not surely read every row once more, 0 times and with none in stock. All were read
   * when the whole list is known and has no more of them than the part. So the price of a row that the shop opened with is known, though it was not read since, and no sale of the item is counted against this part (`compare`):
   * its other row, seen for the first time, would pass for the one that was read, sold from.
   */
  listStocked(): void {
    if (!this.opened) return;
    if (this.certain) {
      this.rows = countedRows(this.certain);
      return;
    }
    const there = this.listed.known(), shows = this.checks.lastRead();
    this.stocked.retain((spot, row) => { const shown = shows.get(spot); return !!shown && ofOneKind(shown.row, row); });
    const rows = new Keyed<Kind, Row>(kindText, this.stocked.values().map((row) => [kindOf(row), row])), read = countedKinds();
    for (const [row, times] of this.rows.entries()) {
      read.add(kindOf(row), times);
      if (times !== 0) rows.set(kindOf(row), row);
    }
    this.rows.retain((_, times) => times !== 0);
    const listed = there && countedKinds(there.map(kindOf));
    for (const [kind, row] of rows.entries()) if (!listed || listed.count(kind) > read.count(kind)) this.rows.set({ ...row, count: 0, sold: false }, 0);
  }

  add(rows: Counted<Row>): void { for (const [row, times] of rows.entries()) this.rows.atLeast(row, times); }

  /**
   * Gives the rows read in one picture to the stacks, the highest count first, each to another stack. A count no higher than a stack's newest is that stack, sold from; of several such stacks, the one with the least left. Any
   * other count is a stack of its own. If it is no higher than some stack's first count, it is that stack, seen again: the lower count taken for it meanwhile was another's.
   */
  matchStacks(rows: Counted<Row>): void {
    this.order = [...this.order, ...rows.keys().filter((row) => !this.order.some((one) => sameRow(one, row)))];
    const read = rows.elements();
    for (const [kind, times] of countedKinds(read.map(kindOf)).entries()) this.together.atLeast(kind, times);
    const stacks = [...this.stacks];
    let free = [...stacks.keys()];
    for (const row of read.sort((one, other) => compareLeft(other, one))) {
      /** Of the stacks that it can be, the first of those with the least left. */
      const least = (of: (stack: Stack) => Row): number | undefined => {
        const same = free.filter((number) => { const stack = stacks[number]!; return ofOneKind(stack.first, row) && isSoldFrom(row, of(stack)); });
        return same.sort((one, other) => compareLeft(stacks[one]!.newest, stacks[other]!.newest))[0];
      };
      let found = least(({ newest }) => newest);
      if (found === undefined) {
        found = least(({ first }) => first);
        if (found === undefined) found = stacks.push({ first: row, newest: row }) - 1;
        else {
          const { newest } = stacks[found]!;
          free.push(stacks.push({ first: newest, newest }) - 1); // this picture may show it too
        }
      }
      stacks[found] = { first: stacks[found]!.first, newest: row };
      free = free.filter((number) => number !== found);
    }
    this.stacks = stacks;
  }

  /** Lists each stack once, at its first count, which the next part's is compared with. */
  gather(): void {
    const held = countedRows(this.stacks.map(({ first }) => first));
    this.rows = new Counted(rowText, this.order.filter((row) => held.has(row)).map((row) => [row, held.count(row)]));
    this.unsure = this.kinds().entries().filter(([kind, times]) => times > this.together.count(kind)).map(([{ name, price, bundle }]) => ({ name, each: price / bundle }));
  }

  /** How many rows the part holds of each item, price and bundle. */
  kinds(): Counted<Kind> { return countedKinds(this.stacks.map(({ first }) => kindOf(first))); }
}
