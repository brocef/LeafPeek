// Checks: a piece of equipment's stats and remaining enhancements, read under the mouse in a player's shop. This module says which rows need one and how long one holds; `hovers` is to say which row a hover belongs to, and
// later.ts says which checks of earlier visits still count. After rust/market/src/checks.rs.
//
// Every time here is the computer's clock, which counts from 1970: when a picture was taken in, when a check was read and when it ended. LeafPeek's own times, which a picture has as well, never come here.
//
// Two checks are the same when they say the same, whatever object they are. Nothing that is kept is changed in place: a new check, row or sight takes its place. So lists and maps alone have to be copied.
import type { EquipmentTable, LeafPeek, ShopPage } from "@leafpeek/plugin-kit";
import { type Asked, type Earlier, type Question, type Shown, bySlot } from "./later.js";
import { Keyed } from "./ordered.js";
import { type Row, noMoreLeft, ofOneKind, showsAs } from "./rows.js";
import { type Kind, PAGE, type Place, type Sight as ListSight, sameKind } from "./slot-sales.js";
import type { Counted } from "./small.js";
import { type Spot, comparePages, isBefore, sameSpot, spotText } from "./spot.js";

/** What is asked of the kit. `leafpeek` itself has all of it. */
export interface Asks {
  readonly helpers: Pick<LeafPeek["helpers"], "slotOf">;
  readonly equipment: Pick<EquipmentTable, "of">;
}

/** A row and whether it was sold. */
export interface Key {
  readonly kind: Kind;
  readonly sold: boolean;
}

export const sameKey = (one: Key, other: Key): boolean => one.sold === other.sold && sameKind(one.kind, other.kind);

/** A stat's name, its total and what was added. */
export type Stat = readonly [name: string, total: number, added: number];

export const sameStats = (one: readonly Stat[], other: readonly Stat[]): boolean =>
  one.length === other.length && one.every(([name, total, added], at) => other[at]?.[0] === name && other[at]?.[1] === total && other[at]?.[2] === added);

/** What was read of a piece, and when. */
export interface Check {
  readonly name: string;
  readonly id: number | null;
  readonly price: number;
  readonly perBundle: number;
  readonly stats: readonly Stat[];
  /** The enhancements left. */
  readonly slots: number;
  readonly improved: number | null;
  /** As it was read, or stands in a record: it can be another text than the two that the kit knows. */
  readonly gender: string | null;
  /** The word after Type. */
  readonly typeShown: string | null;
  readonly read: number;
  /** The piece was sold, then or since. */
  readonly sold: boolean;
  /** When it stopped to hold. */
  readonly ended: number | null;
  /** The slot it was hovered in; null when the page was not known. */
  readonly spot: Spot | null;
  /** Whether it was still for sale earlier in this visit, or in this part of the own shop's; not stored. */
  readonly soldHere: boolean;
}

/** Whether both say the same of the piece. */
export const showsTheSame = (one: Check, other: Check): boolean => one.slots === other.slots && one.improved === other.improved && one.gender === other.gender && sameStats(one.stats, other.stats);

/** Whether both are the same in everything. */
export const sameCheck = (one: Check, other: Check): boolean =>
  one.name === other.name && one.id === other.id && one.price === other.price && one.perBundle === other.perBundle && showsTheSame(one, other) && one.typeShown === other.typeShown && one.read === other.read &&
  one.sold === other.sold && one.ended === other.ended && sameSpot(one.spot, other.spot) && one.soldHere === other.soldHere;

/** Whether a piece of this name can be scrolled, so that its price depends on what a row does not show. One without a number of slots in the table counts as scrollable. */
export const needsHover = (name: string, equipment: Asks["equipment"]): boolean => equipment.of(name).some((piece) => piece.slots !== 0);

/** A row's or a check's kind with its bundle as it stands there. `kindOf` in rows.ts takes a stack of throwing stars as one instead. */
export const shownKind = ({ name, price, perBundle }: Pick<Row, "name" | "price" | "perBundle">): Kind => ({ name, price, bundle: perBundle });

const isKind = (row: Row | Check, kind: Kind): boolean => row.price === kind.price && row.perBundle === kind.bundle && row.name === kind.name;
const isOf = (row: Row | Check, key: Key): boolean => row.sold === key.sold && isKind(row, key.kind);
const keyOf = (row: Row): Key => ({ kind: shownKind(row), sold: row.sold });

type MaybeRow = Row | null | undefined;

/** Whether a row can be the one that was seen before, perhaps sold from. One that did not read can be any. */
const canBe = (now: MaybeRow, then: MaybeRow): boolean => !now || !then || (ofOneKind(now, then) && (now.sold || !then.sold) && noMoreLeft(now, then));

const upTo = (count: number): number[] => Array.from({ length: count }, (_, at) => at);

/** Whether a full page can be the one that was seen before, as it was or with one row taken out on it or before it and the rows below moved up. */
export const samePage = (now: readonly (Row | null)[], then: readonly (Row | null)[]): boolean =>
  upTo(PAGE).some((gone) => upTo(PAGE - 1).every((k) => canBe(now[k], then[k < gone ? k : k + 1])));

/** Where each row that is still there stands now, below 0 on the page before. */
export type Way = ReadonlyMap<number, number>;

const bits = (number: number): number => { let count = 0; for (let rest = number; rest > 0; rest >>>= 1) count += rest & 1; return count; };

/**
 * Every way a page of `length` rows can have come from what it showed before (`before`, by place). No way when none fits: the page is another one. `maybe`: how many rows may have been taken out on an earlier page.
 */
export function moves(before: ReadonlyMap<number, Key>, length: number, rows: readonly (Row | null)[], maybe: ReadonlySet<number>): Way[] {
  const fits = (old: number, now: number): boolean => {
    const was = before.get(old), row = rows[now];
    return !was || !row || (isKind(row, was.kind) && (row.sold || !was.sold));
  };
  /** `gone` has a bit for each row that was taken out. */
  const without = (gone: number): Way => {
    const many = bits(gone);
    if (gone === (1 << many) - 1) return new Map(upTo(length).map((k) => [k, k - many]));
    return new Map(upTo(length).filter((k) => (gone & (1 << k)) === 0).map((k, at) => [k, at]));
  };
  const others = [...before.keys()].filter((k) => k >= rows.length || !fits(k, k));
  const ways: Way[] = [];
  // Nothing moved; one row can be another piece, or have a new price
  if (rows.length >= length && others.length < 2) ways.push(new Map(upTo(length).filter((k) => !others.includes(k)).map((k) => [k, k])));
  let taken: number[];
  if (ways.length > 0 && others.length === 0) taken = [...maybe].sort((one, other) => one - other).filter((gone) => gone < length).map((gone) => (1 << gone) - 1);
  else {
    // After a full page more rows can follow, and move up into it
    const can = (gone: number): boolean => {
      const left = length - bits(gone);
      return rows.length === left || (length === PAGE && rows.length > left && left > 0);
    };
    taken = upTo(1 << length).slice(1).filter(can);
  }
  return [...ways, ...taken.map(without).filter((way) => [...way].every(([k, now]) => fits(k, now)))];
}

/** What a slot showed in two pictures in a row. */
export interface Firm {
  readonly row: Row;
  /** False: the count can be old. */
  readonly counted: boolean;
}

/** A slot that was in sight and whose page is known. */
export interface Slot {
  readonly spot: Spot;
  readonly number: number;
  /** Whether the number is certain. */
  readonly certain: boolean;
  /** What it showed last; null: it was never read. */
  readonly row: Row | null;
  readonly when: number;
  /** The visit's own check that holds there. */
  readonly check: Check | null;
}

/** What a visit's slots showed: by place, and as an earlier visit has it. */
export interface Sight {
  readonly at: Keyed<Spot, Shown>;
  readonly earlier: Earlier;
}

const bySpot = <V>(entries: Iterable<readonly [Spot, V]> = []): Keyed<Spot, V> => new Keyed<Spot, V>(spotText, entries);

/** What is known of the slots. It is kept once more as it was when the bar was last read (`Checks.sure`). */
export class Known {
  /** The checks made by a hover in this visit. */
  held: Check[] = [];
  /** Hovered, and the numbers did not read or fit. */
  tried: (readonly [spot: Spot | null, key: Key])[] = [];
  /** What each slot showed last. */
  seen = bySpot<Key>();
  /** The whole row as last read, and when; null: in sight, and never read. */
  rows = bySpot<{ readonly row: Row | null; readonly when: number }>();
  /** Sold ones whose slot shows something else now: they stay as they are, for no slot. */
  gone: Check[] = [];
  /** Each slot's row as the last picture that read it had it. */
  last = bySpot<Row>();
  /** And as two pictures in a row last had it, by which sales are found (slot-sales.ts). */
  firm = bySpot<Firm>();

  copy(): Known {
    return Object.assign(new Known(), { held: [...this.held], tried: [...this.tried], seen: this.seen.copy(), rows: this.rows.copy(), gone: [...this.gone], last: this.last.copy(), firm: this.firm.copy() });
  }

  isGone(check: Check): boolean { return this.gone.some((one) => sameCheck(one, check)); }

  /** Keeps, for the sales, only these slots. */
  salesOnly(keep: (spot: Spot) => boolean): void {
    this.last.retain(keep);
    this.firm.retain(keep);
  }
}

/** One picture of the shop, for `Checks.see`. */
export interface Picture {
  readonly rows: readonly (Row | null)[];
  /** The list is in sight whole. */
  readonly whole: boolean;
  /** Each row's slot. */
  readonly spots: readonly (Spot | null)[];
  /** The computer's clock, and not the picture's own time. */
  readonly now: number;
  /** The page, when the bar was read. */
  readonly page: ShopPage | null;
  /** How many the shop has, when known. */
  readonly pages: number | null;
  /** Another one says that the list may be another (`ShopSlots.number`). */
  readonly number: number | null;
  /** Whether the shop was in sight ever since the picture before. */
  readonly followed: boolean;
  /** Whether the visit takes the rows: else no sale is found by them. */
  readonly taken: boolean;
}

/** Each row with its place. Of lists that are not as long as each other the longer one is cut, as in Rust. */
const withSpots = ({ rows, spots }: Pick<Picture, "rows" | "spots">): (readonly [Row | null, Spot | null])[] => rows.slice(0, spots.length).map((row, at) => [row, spots[at] ?? null]);

/**
 * The checks of one visit, each for the slot of the shop it was hovered in. Two rows alike in item and price are two pieces, since they are in different slots. A player's shop turns whole pages, so a slot stays where it is.
 * A check holds while its slot shows the same item, price and bundle, and goes with the piece when that sells. One whose page was not known when it was read is *loose*: it counts for a slot only once every page was seen and
 * that is the one slot with such a row.
 *
 * Beside these, the visit's own, stand those taken over from earlier visits (`follow` in later.ts). They are worked out anew whenever what the slots show changes, so one that no longer fits is gone without an end.
 *
 * A row counts as sold from the first picture that shows it so, since the shop can close or its row be cleared right after. But one picture can be misread: when the next one that reads the slot has the row for sale again,
 * nothing sold (`#takeBack`). The second picture makes it certain.
 *
 * A description can hide the scroll bar, and the page is then taken to be the one before. When the bar next shows another page, what was taken in since the bar was last read is undone, and the checks made since are kept as
 * loose ones: their page is not certain.
 */
export class Checks {
  now = new Known();
  sure = new Known();
  /** When each page first surely showed a row. */
  first = new Map<ShopPage, number>();
  /** When each slot was first seen to show its row as sold, hovered or not. */
  soldAt = bySpot<number>();
  /** The slots in sight whose row only one picture so far had as sold. */
  once = bySpot<null>();
  /** The page when the bar was last read. */
  page: ShopPage | null = null;
  /** How many rows each page had. */
  lengths = new Map<ShopPage, number>();
  /**
   * The pages that can show other rows now than when they were seen, and how many rows may have been taken out before each. Empty: a later page's rows moved up, so that a row can have gone from this one.
   */
  maybe = new Map<ShopPage, ReadonlySet<number>>();
  /** How many the shop has, when known. */
  pages: number | null = null;
  /** Whether a row may have gone from the first page since it was last seen: what the visit knows of it is then not how it was at the end. */
  topGone = false;
  /** Whether it was seen with more than one page since the visit, or this part of the own shop's, began. */
  many = false;
  /** How many pages it had when that was last known. */
  count: number | null = null;
  /** `ShopSlots.number`. */
  number: number | null = null;
  /** Whether the shop was out of sight since some page past the first was seen. */
  apart = false;
  /** Whether the bar was read in the last picture. */
  bar = false;
  /** What the shop's earlier visits saw, the newest first. Put another list in its place, and never change this one. */
  earlier: readonly Earlier[] = [];
  /** The title, map and world they were asked for with. */
  earlierOf: readonly [title: string, map: string | null, world: string | null] | null = null;
  /** The checks taken over from them, by the slot in which their piece stands now. */
  over = bySpot<Check>();
  /** What that was worked out from. */
  asked: { readonly asked: Asked; readonly spots: ReadonlyMap<number, Spot> } | null = null;
  /** What `seenThen` was last asked, and its answer. */
  guess: { readonly question: Question; readonly answer: Check | null } | null = null;
  /** What this visit's own slots showed before something in them changed: it speaks as an earlier visit does. */
  sights: Sight[] = [];
  /** So many of them, the first, can be of another list than the one in sight. */
  others = 0;
  /** And what they showed when the bar was last read. */
  last: Sight | null = null;
  /** What `together` kept. */
  #withTop: { readonly last: Keyed<Spot, Row>; readonly firm: Keyed<Spot, Firm>; readonly pages: number | null } = { last: bySpot(), firm: bySpot(), pages: null };

  /** @param asks `leafpeek` */
  constructor(readonly asks: Asks) {}

  /** Every check, those that ended and those taken over too. */
  all(): readonly Check[] { return [...this.now.held, ...this.over.values()]; }

  /** The checks made by a hover in this visit, or in the part of the own shop's visit before it, those that ended too. The list itself: whoever keeps it copies it. */
  own(): readonly Check[] { return this.now.held; }

  /** Whether the bar was read in the last picture; else its rows can be another page's. */
  certain(): boolean { return this.bar; }

  /** Whether the shop was last seen without a single row. */
  isEmpty(): boolean { return this.lengths.get("top") === 0; }

  /** Ends one taken over from an earlier visit, for good: it is stored so, and no later visit takes it over. */
  end(check: Check, now: number): void { this.now.held.push({ ...check, ended: now }); }

  #slotOf(spot: Spot, pages = this.pages): { readonly number: number; readonly certain: boolean } | null { return this.asks.helpers.slotOf(spot, pages); }

  #holds(check: Check): boolean { return check.ended === null && !this.now.isGone(check); }

  /** The checks that hold, by their places in `held`. */
  #live(which: (check: Check) => boolean = () => true): number[] { return this.now.held.flatMap((check, number) => (which(check) && this.#holds(check) ? [number] : [])); }

  /** The checks that hold in this slot, or, for null, the loose ones; of this key when it is given. */
  #at(spot: Spot | null, key: Key | null = null): number[] { return this.#live((check) => sameSpot(check.spot, spot) && (key === null || isOf(check, key))); }

  #change(number: number, change: Partial<Check>): void {
    const check = this.now.held[number];
    if (check) this.now.held[number] = { ...check, ...change };
  }

  /** The check stays as it is, for no slot. */
  #letGo(check: Check): void { if (!this.now.isGone(check)) this.now.gone.push(check); }

  /** Whether every slot of the shop was seen. */
  #everySlot(): boolean { return this.pages === this.lengths.size && this.now.seen.size === [...this.lengths.values()].reduce((all, length) => all + length, 0); }

  /** Whether every slot of the shop was seen, and just one has such a row. */
  #only(key: Key): boolean { return this.#everySlot() && this.now.seen.values().filter((shown) => sameKey(shown, key)).length === 1; }

  /** Whether every slot of the shop was seen, and just one has a row with such a name. */
  oneNamed(canBeIt: (name: string) => boolean): boolean { return this.#everySlot() && this.now.seen.values().filter(({ kind }) => canBeIt(kind.name)).length === 1; }

  /** Takes in the rows of a new picture. */
  see(picture: Picture): void {
    const { rows, whole, now, page, pages, number, followed, taken } = picture, its = withSpots(picture);
    if (page !== null && this.page !== null && this.page !== page) {
      const since = this.now.held.filter((check) => !this.sure.held.some((one) => one.read === check.read));
      this.now = this.sure.copy();
      this.now.held.push(...since.map((check) => ({ ...check, spot: null })));
    }
    this.#takeBack(picture);
    const shown = this.now.seen.copy(); // before `#followMoves`, which can forget the page
    this.pages = number === this.number ? pages ?? this.pages : pages;
    this.number = number;
    this.many ||= page !== null && pages !== 1;
    this.apart ||= !followed && [...this.lengths.keys()].some((one) => one !== "top");
    if (pages !== null) this.#takePages(pages, now);
    if (page !== null) this.#followMoves(page, rows, now);
    const firm = this.now.firm.copy();
    for (const [row, spot] of its) {
      if (!spot) continue;
      if (row) this.#takeRow(row, spot, now, shown, taken && page !== null); // while the page is not known, it can be another page's row
      else if (!this.now.rows.get(spot)?.row) this.now.rows.set(spot, { row: null, when: now });
    }
    if (page !== null && taken) {
      if (!this.first.has(page) && this.now.firm.keys().some((spot) => spot.page === page)) this.first.set(page, now);
      this.#doubtAfter(page, rows.length, firm);
      this.#doubtMoved(page, rows.length, firm);
    }
    if (whole) {
      this.now.salesOnly((spot) => spot.page === "top" && spot.row < rows.length); // nothing stands after the list's end
      const read = rows.filter((row) => row !== null);
      if (read.length === rows.length) {
        for (const at of this.#at(null)) {
          const check = this.now.held[at]!;
          if (!check.sold && !read.some((row) => isOf(check, keyOf(row)))) this.#change(at, { ended: now });
        }
      }
    }
    this.bar = page !== null;
    if (page !== null) {
      this.page = page;
      this.#keep();
    }
  }

  /** One row of a new picture, in its slot. `shown`: what the slots showed before the picture. `isSure`: whether it counts for the sales. */
  #takeRow(row: Row, spot: Spot, now: number, shown: Keyed<Spot, Key>, isSure: boolean): void {
    const key = keyOf(row), isNew = (seen: Key | undefined): boolean => !seen || !sameKey(seen, key);
    if (row.sold && isNew(this.now.seen.get(spot))) {
      this.soldAt.set(spot, now);
      if (isNew(shown.get(spot))) this.once.set(spot, null);
    }
    this.now.seen.set(spot, key);
    this.now.rows.set(spot, { row, when: now });
    if (isSure) this.#firmly(spot, row);
    this.now.tried = this.now.tried.filter(([at, tried]) => !sameSpot(at, spot) || sameKey(tried, key));
    for (const number of this.#at(spot)) {
      const check = this.now.held[number]!;
      if (isOf(check, key)) continue;
      if (isKind(check, key.kind) && !check.sold && row.sold) this.#change(number, { sold: true, soldHere: true });
      else if (check.sold) this.#letGo(check);
      else this.#change(number, { ended: now }); // another piece is there now
    }
  }

  /**
   * The shop has so many pages. More than thought, and each place seen between the ends is a page of so many too: it is the same list, so each row stays at its place. But not once the shop was out of sight since one of them
   * was seen: rows can have been put up then.
   */
  #takePages(pages: number, now: number): void {
    const before = this.count, between = [...this.lengths.keys()].filter((page) => typeof page === "number");
    const isGrown = before !== null && pages > before && between.length > 0;
    const isMore = !this.apart && isGrown && between.every((page) => this.#slotOf({ page, row: 0 }, pages) !== null);
    if ((before !== null && before !== pages && !isMore) || pages === 1) {
      // Past the first page, a place of the bar is another page now
      if (before !== null && pages < before && this.maybe.size === 0) this.maybe.set("top", new Set()); // a row was taken out, perhaps there
      this.#loosen([...this.lengths.keys()].filter((page) => page !== "top"), now, new Set());
      this.apart = false;
      this.others = this.sights.length + 1; // what `last` has can still become one
    } else if (isMore) this.sights = this.sights.map((sight, at) => (at < this.others ? sight : this.#numberedAnew(sight, before, pages)));
    this.count = pages;
  }

  /** What the visit showed before, with the numbers that its places have in a list of so many pages. */
  #numberedAnew(sight: Sight, count: number | null, pages: number): Sight {
    if (sight.earlier.pages !== count) return sight;
    const numbered: [number, Shown][] = [];
    for (const [spot, shown] of sight.at.entries()) {
      const slot = this.#slotOf(spot, pages);
      if (!slot) return sight;
      numbered.push([slot.number, shown]);
    }
    return { at: sight.at, earlier: { ...sight.earlier, slots: bySlot(numbered), pages } };
  }

  /**
   * Undoes the sales that one picture alone showed, where this one, the next that reads the slot, has the same row for sale. Not once another page was looked at or the page has another number of rows: the piece can have gone
   * then, and one alike can stand there.
   */
  #takeBack(picture: Picture): void {
    this.once.retain((spot) => picture.spots.some((one) => sameSpot(one, spot)));
    for (const [row, spot] of withSpots(picture)) {
      if (!row || !spot || !this.once.delete(spot) || row.sold) continue;
      const sold: Key = { kind: shownKind(row), sold: true }, seen = this.now.seen.get(spot);
      if (!seen || !sameKey(seen, sold) || (this.lengths.get(spot.page) ?? picture.rows.length) !== picture.rows.length) continue;
      for (const number of this.#at(spot, sold)) this.#change(number, { sold: false, soldHere: false });
      this.now.seen.set(spot, { ...sold, sold: false });
    }
  }

  /**
   * When a piece is taken out, the rows below it move up, on the later pages too. Each check goes along with its piece, and ends where nobody can say where that is.
   */
  #followMoves(page: ShopPage, rows: readonly (Row | null)[], now: number): void {
    const before = new Map(this.now.seen.entries().filter(([spot]) => spot.page === page).map(([spot, key]) => [spot.row, key]));
    const length = this.lengths.get(page) ?? rows.length, maybe = this.maybe.get(page) ?? new Set<number>();
    this.lengths.set(page, rows.length);
    this.maybe.delete(page);
    const ways = moves(before, length, rows, maybe), isGrown = page === "bottom" && rows.length > length;
    if (isGrown && rows.length < PAGE && this.#isAdded(before, rows)) return;
    if (before.size > 0 && (ways.length === 0 || isGrown)) {
      // Another page; the last one grows also by a list that became shorter. On the first page it is no other page, but pieces that went and came: `see` ends those whose slot shows another
      const isOther = ([k, key]: readonly [number, Key]): boolean => { const row = rows[k]; return row === undefined || (row !== null && !isOf(row, key)); };
      this.#loosen([page], now, new Set(page === "top" ? [...before].filter(isOther).map(([k]) => k) : []));
      this.lengths.set(page, rows.length);
      if (maybe.size === 0) this.#doubtBefore(page);
      return;
    }
    if (rows.length >= length && ways.every((way) => [...way].every(([k, at]) => k === at))) return; // nothing moved
    // So many rows went from the top of the page
    const left = ways.map((way) => upTo(length).find((k) => (way.get(k) ?? -1) >= 0) ?? length);
    if (left.some((many) => many !== 0 && !maybe.has(many))) this.#doubtBefore(page);
    const gone = new Set([...maybe, ...(length > rows.length ? [length - rows.length] : upTo(length))]);
    gone.delete(0);
    for (const other of this.#pagesAfter(page, this.now.seen.keys())) this.maybe.set(other, new Set([...(this.maybe.get(other) ?? []), ...gone]));
    if (this.pages !== 1) this.pages = null; // it can have one page fewer now
    /** Where the row of this place stands now, and null where nobody can say. */
    const to = (k: number): number | null => {
      const found = new Set(ways.map((way) => way.get(k) ?? null)), key = before.get(k);
      // The only one of its kind is itself, where it still can be there
      if (found.size > 1 && key && [...before.values()].filter(({ kind }) => sameKind(kind, key.kind)).length === 1) found.delete(null);
      const [place = null] = found;
      return found.size === 1 ? place : null;
    };
    for (const number of this.#live()) {
      const check = this.now.held[number]!;
      if (check.spot?.page !== page) continue;
      const place = check.spot.row < length ? to(check.spot.row) : null;
      if (place !== null && (place >= 0 || page !== "top")) this.#change(number, { spot: place >= 0 ? { page, row: place } : null }); // else on the page before: which row, nobody saw
      else if (check.sold) this.#letGo(check);
      else this.#change(number, { ended: now });
    }
    this.#forget(page);
  }

  /** The pages of these places that come after this one, in their order. */
  #pagesAfter(page: ShopPage, spots: readonly Spot[]): ShopPage[] { return [...new Set(spots.map((spot) => spot.page))].filter((other) => isBefore(page, other)).sort(comparePages); }

  /** Rows went from the top of this page, and nobody saw why: they can stand on the pages before it, which are not known until they are seen again. */
  #doubtBefore(page: ShopPage): void {
    for (const spot of this.now.rows.keys()) if (isBefore(spot.page, page) && !this.maybe.has(spot.page)) this.maybe.set(spot.page, new Set());
    this.#unknownBefore(page);
  }

  /** For the sales, the pages before this one are not known until they are looked at again. */
  #unknownBefore(page: ShopPage): void {
    this.now.salesOnly((spot) => !isBefore(spot.page, page));
    this.topGone ||= page !== "top";
  }

  /**
   * Whether rows were only added to the last page: every row seen there is read again in its place, and no other slot shows one like it. A page that is full now is never taken for it: a list that became shorter shows the page
   * before there, which is always full after one piece.
   */
  #isAdded(before: ReadonlyMap<number, Key>, rows: readonly (Row | null)[]): boolean {
    return [...before].every(([k, { kind, sold }]) => {
      const row = rows[k];
      return !!row && isKind(row, kind) && (row.sold || !sold) && rows.filter((one) => one && isKind(one, kind)).length === 1 &&
        !this.now.seen.entries().some(([spot, its]) => spot.page !== "bottom" && sameKind(its.kind, kind));
    });
  }

  #forget(page: ShopPage): void {
    const isOther = (spot: Spot): boolean => spot.page !== page;
    this.now.seen.retain(isOther);
    this.now.rows.retain(isOther);
    this.now.salesOnly(isOther);
    this.now.tried = this.now.tried.filter(([spot]) => spot === null || isOther(spot));
  }

  /**
   * These places of the bar show other slots now: their checks are kept, without a slot, `but` for these rows. One ends where another slot showed such a row: nobody could tell the two apart.
   */
  #loosen(pages: readonly ShopPage[], now: number, but: ReadonlySet<number>): void {
    for (const number of this.#live(({ spot }) => spot !== null && pages.includes(spot.page) && !but.has(spot.row))) {
      const check = this.now.held[number]!;
      if (this.now.seen.values().filter(({ kind }) => isKind(check, kind)).length < 2) this.#change(number, { spot: null });
      else if (check.sold) this.#letGo(check);
      else this.#change(number, { ended: now });
    }
    for (const page of pages) {
      this.#forget(page);
      this.lengths.delete(page);
      this.maybe.delete(page);
    }
  }

  /** While the bar is read, what is known is certain. */
  #keep(): void { if (this.bar) this.sure = this.now.copy(); }

  /** Hovered, but the numbers did not read, or are not the item's. */
  tried(row: Row, spot: Spot | null): void {
    const key = keyOf(row);
    if (!this.now.tried.some(([at, tried]) => sameSpot(at, spot) && sameKey(tried, key))) this.now.tried.push([spot, key]);
    this.#keep();
  }

  /** Takes in a check. One that reads something else in the same slot replaces the one before. A loose one with the same numbers is taken for the same piece, hovered again. */
  add(check: Check): void {
    this.#take(check);
    this.#keep();
  }

  #take(check: Check): void {
    const key: Key = { kind: shownKind(check), sold: check.sold }, { spot } = check, { held } = this.now;
    this.now.tried = this.now.tried.filter(([at, tried]) => !sameKey(tried, key) || (at !== null && !sameSpot(at, spot)));
    const isSame = (one: Check): boolean => isOf(one, key) && showsTheSame(one, check), isHere = (one: Check | undefined): boolean => !!one && (spot === null || sameSpot(one.spot, spot));
    const own = this.#live(isSame);
    if (own.some((number) => isHere(held[number])) || this.over.values().some((one) => isSame(one) && isHere(one))) return;
    const loose = own.find((number) => held[number]?.spot === null);
    if (spot) for (const number of [...this.#at(spot, key), ...(loose === undefined && this.#only(key) ? this.#at(null, key) : [])]) this.#change(number, { ended: check.read });
    if (loose === undefined) held.push(check);
    else this.#change(loose, { spot });
  }

  /** Whether what was read in some slot is of the row in this one. Where either is not known, only when no other row of the shop is alike. */
  #here(key: Key, spot: Spot | null): (at: Spot | null) => boolean {
    const isOnly = this.#only(key);
    return (at) => (at !== null && spot !== null ? sameSpot(at, spot) : isOnly);
  }

  /** The check of the piece in this slot, made in this visit or taken over; null where it counts as not checked. One of this very slot comes before a loose one, and then the one read last. */
  held(row: Row, spot: Spot | null): Check | null {
    const key = keyOf(row), isHere = this.#here(key, spot);
    let best: Check | null = null;
    for (const check of [...this.now.held.filter((one) => this.#holds(one)), ...this.over.values()]) {
      if (!isOf(check, key) || !isHere(check.spot)) continue;
      const isThis = sameSpot(check.spot, spot), wasThis = best !== null && sameSpot(best.spot, spot);
      if (best === null || (isThis === wasThis ? check.read > best.read : isThis)) best = check;
    }
    return best;
  }

  /** Whether the piece in this slot is checked; null when it is not, and was hovered in vain. */
  state(row: Row, spot: Spot | null): boolean | null {
    if (this.held(row, spot)) return true;
    const key = keyOf(row), isHere = this.#here(key, spot);
    return this.now.tried.some(([at, tried]) => sameKey(tried, key) && isHere(at)) ? null : false;
  }

  /** The number of the check's slot in the shop, from 1; null while it is not certain. */
  slot({ spot }: Check): number | null {
    const slot = spot && !this.maybe.has(spot.page) ? this.#slotOf(spot) : null;
    return slot?.certain ? slot.number : null;
  }

  /** The number of the list's last slot; null while its last page was not seen as it is now. At `7?` it is as likely as the others there. */
  lastSlot(): number | null {
    const page = this.pages === 1 ? "top" : "bottom", length = this.maybe.has(page) ? undefined : this.lengths.get(page);
    return length ? this.#slotOf({ page, row: length - 1 })?.number ?? null : null;
  }

  /**
   * Each slot that was in sight and whose page is known, by its number. Each number once: of two places of the bar that give the same, what was seen last. A page whose rows can have moved up since it was seen is left out
   * (`maybe`): nobody saw them where they stand now.
   */
  slots(): readonly Slot[] {
    const entries = this.now.rows.entries().filter(([spot]) => !this.maybe.has(spot.page)).sort(([, one], [, other]) => compareTimes(one.when, other.when));
    const newest = bySlot(entries.flatMap(([spot, its]) => { const slot = this.#slotOf(spot); return slot ? [[slot.number, { spot, certain: slot.certain, ...its }] as const] : []; }));
    return [...newest].map(([number, { spot, certain, row, when }]) => {
      const fits = (check: Check): boolean => sameSpot(check.spot, spot) && (!row || isOf(check, keyOf(row))) && this.#holds(check);
      return { spot, number, certain, row, when, check: this.now.held.find(fits) ?? null };
    });
  }

  /** What each slot showed when it was last read, and when: on a page that can have changed since, too. */
  lastRead(): Keyed<Spot, { readonly row: Row; readonly when: number }> { return bySpot(this.now.rows.entries().flatMap(([spot, { row, when }]) => (row ? [[spot, { row, when }] as const] : []))); }

  /** A row counts for the sales once two pictures in a row that read its slot had it alike: item, price, count and whether it is sold. */
  #firmly(spot: Spot, row: Row): void {
    const last = this.now.last.get(spot);
    if (last && showsAs(last, row)) this.now.firm.set(spot, { row, counted: true });
    this.now.last.set(spot, row);
  }

  /**
   * A row of this page that shows less than before can have been sold from. But where it and all after it show what the one below each could show now, the last one what the next page began with, a row may have been taken out
   * and these have moved up. Then the later pages are not known, for the sales, until they are looked at again: else a stack that moved would stand there too. `length`: how many rows the picture has.
   */
  #doubtAfter(page: ShopPage, length: number, before: Keyed<Spot, Firm>): void {
    const { firm } = this.now;
    const differs = ([spot, its]: readonly [Spot, Firm]): boolean => { const was = before.get(spot); return spot.page === page && was !== undefined && !showsAs(was.row, its.row); };
    const changed = firm.entries().filter(differs).map(([spot]) => spot.row), later = this.#pagesAfter(page, firm.keys()), [next] = later;
    if (changed.length === 0 || next === undefined || length < PAGE) return;
    // Else a page that nobody saw can lie between them, and any row can have come from it
    const first = { page: next, row: 0 }, here = this.#slotOf({ page, row: 0 }), there = this.#slotOf(first);
    const follows = here !== null && there !== null && here.certain && there.certain && there.number === here.number + PAGE;
    const after = [...firmPage(before, page).slice(1), follows ? before.get(first)?.row ?? null : null];
    // Not the picture's own rows: one of them can be misread. What changed above it can have been sold from where it stands
    const from = Math.max(...changed);
    if (firmPage(firm, page).every((row, k) => k < from || canBe(row, after[k]))) this.now.salesOnly((spot) => !later.includes(spot.page));
  }

  /**
   * The other way round: a full page that can be the one it was with every row moved up tells that a row went from a page before it. That page still counts as it was seen, with the row that is gone, so that it is not known
   * until it is looked at again. A page between that became the last one is compared with itself. Pages with fewer rows than before are `#followMoves`'. Several pages between are asked in the list's order.
   */
  #doubtMoved(page: ShopPage, length: number, before: Keyed<Spot, Firm>): void {
    if (page === "top" || length < PAGE) return;
    const between = page === "bottom" ? this.#pagesAfter("top", before.keys()).filter((at) => at !== "bottom") : [page], now = firmPage(this.now.firm, page);
    const isMoved = (was: ShopPage): boolean => {
      const then = firmPage(before, was), isOther = (row: Row | null, k: number): boolean => { const its = then[k]; return !!row && !!its && !showsAs(row, its); };
      return now.some(isOther) && now.slice(0, -1).every((row, k) => canBe(row, then[k + 1]));
    };
    const was = between.find(isMoved);
    if (was !== undefined) this.#unknownBefore(was);
  }

  /**
   * As `#doubtAfter`, for a page that this visit first surely read after a later one: what it showed before is known only from the visit that this one is compared with (`then`). The later pages that are not known for that
   * comparison. Where nobody knows what came right after the page, a row can only have moved up there if one of its kind is known somewhere else.
   */
  doubtful(then: ListSight): ReadonlySet<ShopPage> {
    const found = new Set<ShopPage>(), { firm } = this.now;
    for (const [page, first] of this.first) {
      const later = this.#pagesAfter(page, firm.keys());
      const readOf = (other: ShopPage): number => Math.max(...this.now.rows.entries().filter(([spot]) => spot.page === other).map(([, { when }]) => when));
      const older = later.filter((other) => this.now.rows.keys().some((spot) => spot.page === other) && readOf(other) < first);
      const slot = this.#slotOf({ page, row: 0 });
      if (!slot?.certain || older.length === 0 || (this.lengths.get(page) ?? 0) < PAGE) continue;
      const now = firmPage(firm, page), at = slot.number;
      // After the first page the numbers are certain only with the pages
      const was = upTo(PAGE + 1).map((k): Place | null => ((then.pages !== null && then.pages !== 0) || (page === "top" && k < PAGE) ? then.places.get(at + k) ?? null : null));
      const isOther = (row: Row | null, place: Place | null | undefined): boolean => !!row && !!place && (!isKind(row, place.kind) || row.sold !== place.sold || row.count !== place.count);
      const others = upTo(PAGE).filter((k) => isOther(now[k] ?? null, was[k])), changed = others.at(-1);
      if (changed === undefined) continue;
      const canHaveCome = (row: Row | null, place: Place | null | undefined): boolean => !row || !place || (isKind(row, place.kind) && (row.sold || (!place.sold && (place.count === null || row.count <= place.count))));
      if (!now.every((row, k) => k < changed || canHaveCome(row, was[k + 1]))) continue;
      const isElsewhere = (last: Row): boolean =>
        [...then.places].some(([number, place]) => number !== at + PAGE - 1 && place !== null && isKind(last, place.kind)) ||
        firm.entries().some(([spot, its]) => later.includes(spot.page) && isKind(last, shownKind(its.row)));
      const last = now[PAGE - 1], its = was[PAGE - 1];
      if (!last || !its || was[PAGE] || !isKind(last, its.kind) || isElsewhere(last)) for (const other of older) found.add(other);
    }
    return found;
  }

  /**
   * What each slot surely showed last, by its number, and where it is; null for one that was in sight without a row that two pictures had alike. The numbers of a last page that are not certain are those of a shop with two
   * pages.
   */
  firm(): ReadonlyMap<number, readonly [spot: Spot, firm: Firm | null]> {
    const when = bySpot<number>();
    for (const spot of [...this.now.firm.keys(), ...this.now.rows.keys()]) if (!this.maybe.has(spot.page)) when.set(spot, this.now.rows.get(spot)?.when ?? -Infinity);
    const spots = [...when.entries()].sort(([, one], [, other]) => compareTimes(one, other));
    return bySlot(spots.flatMap(([spot]) => { const slot = this.#slotOf(spot); return slot ? [[slot.number, [spot, this.now.firm.get(spot) ?? null] as const] as const] : []; })); // of two for one number the last
  }

  /** Takes over what is known for the sales as certain. */
  #keepSales(): void {
    this.sure.last = this.now.last.copy();
    this.sure.firm = this.now.firm.copy();
  }

  /** The own shop was stocked until now: a count read before can be old, so that only the item is known until it is read again. */
  opened(): void {
    this.now.last.clear();
    for (const [spot, { row }] of this.now.firm.entries()) this.now.firm.set(spot, { row, counted: false });
    this.#keepSales();
  }

  /** These slots surely show these rows, as the parts of the own shop's visit have them. */
  hold(rows: Iterable<readonly [Spot, Row]>): void {
    for (const [spot, row] of rows) this.now.firm.set(spot, { row, counted: true });
    this.sure.firm = this.now.firm.copy();
  }

  /** The first page is in sight whole, and as this part of the own shop's visit has it: what is known of the other pages now goes together with it. */
  together(): void { this.#withTop = { last: this.now.last.copy(), firm: this.now.firm.copy(), pages: this.pages }; }

  /**
   * Rows moved on the first page of the own shop, as was first read when this part `began`, and nobody saw what moved on the other pages. So the part before it (`part`) stands as it was when its first page was last in sight,
   * and this one knows of the other pages only what was read since: pages of before and after never stand as one list. Where the part before counts what it sees to be sold itself (`counts`), it did so on the pages as they are
   * now, and stands as they are: what it counted would else be counted again.
   *
   * @param began by the computer's clock
   */
  partFrom(part: Checks, began: number, counts: boolean): void {
    if (!counts) {
      const { last, firm, pages } = part.#withTop;
      part.now.last = last.copy();
      part.now.firm = firm.copy();
      part.pages = pages;
    }
    this.now.salesOnly((spot) => {
      const its = this.now.rows.get(spot);
      return spot.page === "top" || (its !== undefined && its.when >= began);
    });
    if (counts) {
      part.now.last = this.now.last.copy();
      part.now.firm = this.now.firm.copy();
      part.now.salesOnly((spot) => spot.page !== "top");
    }
  }

  /**
   * For the next part of the own shop's visit: its first page surely shows these rows, as two pictures had them. `inPlace`: each row stands where it stood. Else what was seen before at a place that did not read now can have
   * moved, and is not known there.
   */
  topNow(rows: readonly (Row | null)[], inPlace: boolean): void {
    const before = this.now.firm.copy();
    if (!inPlace) this.now.salesOnly((spot) => spot.page !== "top");
    this.hold(rows.flatMap((row, at) => (row ? [[{ page: "top", row: at }, row] as const] : [])));
    this.#doubtAfter("top", rows.length, before);
    this.#keepSales();
  }

  /**
   * For a part of the own shop's visit that is finished: it lists (`listed`) what sold in it as for sale, so the piece's check and its slot say so too, and the next part says sold. A check that no slot shows any more stays as
   * it is, since no later part would say that the piece sold. A row without a check is for sale here only when it was first seen sold once the next part `began`: of an earlier sale, on another page, the next part may see
   * nothing, when the piece was cleared before that page is seen again.
   *
   * @param began by the computer's clock
   */
  before(listed: Counted<Row>, began: number): void {
    const lists = (kind: Kind, sold: boolean): boolean => listed.keys().some((row) => row.sold === sold && isKind(row, kind));
    const rows = this.now.rows.copy();
    /** The check as it is for sale, where its sale is one that the next part tells. */
    const forSale = (check: Check): Check => {
      const its = check.sold && check.spot && !this.now.isGone(check) ? rows.get(check.spot) : undefined, kind = shownKind(check);
      if (!its?.row || !isOf(check, keyOf(its.row)) || !lists(kind, false) || (!check.soldHere && lists(kind, true))) return check;
      this.now.rows.set(check.spot!, { row: { ...its.row, sold: false }, when: its.when });
      return { ...check, sold: false, soldHere: false };
    };
    this.now.held = this.now.held.map(forSale);
    for (const [spot, check] of this.over.entries()) this.over.set(spot, forSale(check));
    for (const [spot, first] of this.soldAt.entries()) {
      const its = this.now.rows.get(spot);
      if (first >= began && its?.row) this.now.rows.set(spot, { row: { ...its.row, sold: false }, when: its.when });
    }
  }

  /**
   * For the next part of the own shop's visit: what holds, with the time it was read. What ended stays with the part it ended in. What the earlier visits saw is asked for again, since that part is one of them now.
   */
  nextPart(): Checks {
    const on = (checks: readonly Check[]): Check[] => checks.filter(({ ended }) => ended === null).map((check) => ({ ...check, soldHere: false }));
    const known = (its: Known): Known => Object.assign(its.copy(), { held: on(its.held), gone: on(its.gone) });
    return Object.assign(new Checks(this.asks), {
      now: known(this.now), sure: known(this.sure), page: this.page, pages: this.pages, count: this.count, number: this.number, many: this.pages !== 1,
      first: new Map(this.first), once: this.once.copy(), lengths: new Map(this.lengths), maybe: new Map(this.maybe),
    });
  }
}

const compareTimes = (one: number, other: number): number => (one < other ? -1 : one > other ? 1 : 0);

/** What two pictures had alike on a full page, place by place. */
const firmPage = (firm: Keyed<Spot, Firm>, page: ShopPage): (Row | null)[] => upTo(PAGE).map((row) => firm.get({ page, row })?.row ?? null);
