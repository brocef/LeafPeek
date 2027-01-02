// Which pieces of an item one shop has sold, each once, however many of its visits saw it (`sales`). The store asks it, for the web page and for market prices alike. Nothing here knows the database, and nothing draws. After
// rust/market/src/sold.rs.
//
// The rule: the fewest sales that explain all that was seen. Two things tell of one. A visit that shows more sold rows of one price and bundle than are known saw a sale, whether or not anybody hovered it. And a check is one
// piece in every visit that has it: it sold after it was last seen for sale, and by the first visit that saw it sold.
import { Keyed } from "./ordered.js";

/** The rows of a full page. */
const PAGE = 6;

/** A price and its bundle: an item's sold rows alike in both are only counted. */
export interface Priced {
  readonly price: number;
  readonly bundle: number;
}

const pricedText = ({ price, bundle }: Priced): string => `${price} ${bundle}`;
const comparePriced = (one: Priced, other: Priced): number => one.price - other.price || one.bundle - other.bundle;

/** What makes a check one piece in all visits of a shop. */
export interface Piece {
  readonly priced: Priced;
  /** As the database holds them. */
  readonly stats: string;
  /** The slots left. */
  readonly left: number;
  /** When it was read, by the computer's clock. */
  readonly read: number;
}

const pieceText = ({ priced, stats, left, read }: Piece): string => `${pricedText(priced)} ${left} ${read} ${stats}`;
const looksAs = (one: Piece, other: Piece): boolean => one.stats === other.stats && one.left === other.left;
/** Whether two are alike in all but the time of reading. */
const isAlike = (one: Piece, other: Piece): boolean => comparePriced(one.priced, other.priced) === 0 && looksAs(one, other);

/** How a check stands in one visit. */
export interface Stands {
  readonly sold: boolean;
  readonly ended: boolean;
}

/** What one visit saw of the item, and how much of the shop's list. It is filled by who reads the visits, and never changed here. */
export class Seen {
  /** How many sold rows. */
  readonly sold = new Keyed<Priced, number>(pricedText);
  readonly checks = new Keyed<Piece, Stands>(pieceText);
  /** The last slot in sight; 0 in a visit from before slots were stored. */
  last = 0;
  /** How many slots were read. */
  read = 0;
  /** Whether every slot's number is certain. */
  certain = true;
  /** The item's rows whose slot is certain, and whether each was sold. */
  readonly slots = new Map<number, { readonly priced: Priced; readonly sold: boolean }>();
  /** The slot of each check, where it is certain. */
  readonly places = new Keyed<Piece, number>(pieceText);
}

/** It read every slot in sight, and there was one. */
const allRead = ({ last, read }: Seen): boolean => last > 0 && last === read;

/** A piece was sold after the first of these visits, and by the second. -1 is before all of them. */
type Between = readonly [after: number, by: number];

/**
 * Whether the visits before or after each one say that the shop had three pages or more then: the nearest that tells showed a certain slot past the first page. In a shop of two pages none is, since its last page is never
 * certain (`7?`).
 */
function long(visits: readonly Seen[]): boolean[] {
  const found = visits.map(() => false);
  const go = (order: Iterable<number>): void => {
    let three = false;
    for (const at of order) {
      const seen = visits[at]!;
      found[at] ||= three;
      if (seen.certain && (seen.last > PAGE || (allRead(seen) && seen.last < PAGE))) three = seen.last > PAGE;
    }
  };
  go(visits.keys());
  go([...visits.keys()].reverse());
  return found;
}

/**
 * Whether each visit shows that sold rows it does not have were cleared: it read its whole list, to a last page that is certain and not full, or as far down as any visit before it, since rows only ever move up. A last page
 * that is not certain counts as the second, unless the shop had more.
 */
function whole(visits: readonly Seen[]): boolean[] {
  const three = long(visits);
  // The pages of the longest list that the rows known were seen in. A visit that says nothing of its slots can have had any number.
  let deepest = 0;
  return visits.map((seen, at) => {
    const pages = Math.ceil(seen.last / PAGE);
    const isWhole = allRead(seen) && (seen.certain || !three[at]) && (pages >= deepest || (seen.certain && seen.last % PAGE > 0));
    deepest = isWhole ? pages : Math.max(deepest, seen.last !== 0 || seen.sold.size === 0 ? pages : Infinity);
    return isWhole;
  });
}

/** What stands in a slot, as far as a visit tells: one of the item's rows, something else, or null when it does not tell. */
type There = { readonly priced: Priced; readonly sold: boolean } | "something else" | null;

function there(seen: Seen, slot: number, isNow: boolean): There {
  const its = seen.slots.get(slot);
  if (its) return its;
  const isRead = seen.last === seen.read && (seen.certain || slot <= PAGE);
  return isRead && (slot <= seen.last || (isNow && seen.certain && seen.last % PAGE > 0)) ? "something else" : null;
}

/**
 * Whether the item's rows stand in the slots they had then, as far as both visits tell: a piece can have sold since, and rows can have been put up after the last one.
 */
function inPlace(then: Seen, now: Seen): boolean {
  return [...new Set([...then.slots.keys(), ...now.slots.keys()])].every((slot) => {
    const [old, its] = [there(then, slot, false), there(now, slot, true)];
    if (old === null || its === null) return true;
    if (old === "something else" || its === "something else") return old === its;
    return comparePriced(old.priced, its.priced) === 0 && (its.sold || !old.sold);
  });
}

/**
 * When each checked piece was sold. Where the check's slot is certain, the visits before it say more: that slot shows the piece as long as the rows stand where they stood.
 *
 * A check that ended is no sale: the piece went, or another hover in its slot read something else. A row that was sold already when it was hovered is a piece seen before where an earlier visit has a sold one with the same
 * stats and slots left.
 */
function between(visits: readonly Seen[]): Keyed<Piece, Between> {
  const seen = new Keyed<Piece, { readonly number: number; readonly sold: boolean }[]>(pieceText), ended = new Keyed<Piece, null>(pieceText);
  for (const [number, visit] of visits.entries()) {
    for (const [piece, stands] of visit.checks.entries()) {
      const rows = seen.get(piece) ?? [];
      rows.push({ number, sold: stands.sold });
      seen.set(piece, rows);
      if (stands.ended) ended.set(piece, null);
    }
  }
  const first = seen.entries().flatMap(([piece, rows]) => {
    const by = rows.find(({ sold }) => sold)?.number;
    return by === undefined || ended.has(piece) ? [] : [{ piece, rows, by }];
  });
  const found = new Keyed<Piece, Between>(pieceText);
  for (const { piece, rows, by } of first) {
    if (rows[0]?.sold && first.some((other) => other.by < by && isAlike(other.piece, piece))) continue;
    const after = Math.max(-1, ...rows.filter(({ number, sold }) => number < by && !sold).map(({ number }) => number));
    found.set(piece, followedBack(visits, piece, [after, by]));
  }
  return found;
}

/** Goes back from the visit that has the piece as sold, as long as its slot shows it. */
function followedBack(visits: readonly Seen[], piece: Piece, [after, by]: Between): Between {
  const here = visits[by], slot = here?.places.get(piece);
  if (!here || slot === undefined) return [after, by];
  for (let number = by - 1; number > after; number -= 1) {
    const then = visits[number]!;
    // A hover there read something else: another piece
    if (then.places.entries().some(([one, at]) => at === slot && !looksAs(one, piece) && then.checks.get(one)?.ended === false)) break;
    if (!inPlace(then, here)) break;
    const its = then.slots.get(slot);
    if (its?.sold === false) return [number, by];
    if (its) by = number;
  }
  return [after, by];
}

type Taken = readonly (readonly [piece: Piece, date: number])[];

/**
 * Which sale is which piece's: the newest that it can be. The pieces last seen for sale choose first, since the fewest are left to them; so as many pieces as can be get one.
 */
function taken(pieces: Keyed<Piece, Between> | undefined, dates: readonly number[]): Taken {
  const left = [...dates], found: [Piece, number][] = [];
  const order = [...(pieces?.entries() ?? [])].sort(([one, [after, by]], [other, [itsAfter, itsBy]]) => itsAfter - after || by - itsBy || one.read - other.read);
  for (const [piece, [after, by]] of order) {
    const newest = Math.max(-1, ...left.filter((at) => after < at && at <= by));
    if (newest < 0) continue;
    left.splice(left.indexOf(newest), 1);
    found.push([piece, newest]);
  }
  return found;
}

/** A sale, or several alike ones without a check that one visit saw sold together. */
export interface SoldTogether {
  /** The place of the visit that first saw it sold. */
  readonly visit: number;
  readonly priced: Priced;
  readonly piece: Piece | null;
  readonly rows: number;
}

/** Each piece sold in one shop, from all its visits, the oldest first. Those without a check that one visit saw sold together are one entry. */
export function sales(visits: readonly Seen[]): SoldTogether[] {
  const pieces = new Keyed<Priced, Keyed<Piece, Between>>(pricedText), areWhole = whole(visits), sold = between(visits).entries();
  const known = new Keyed<Priced, number>(pricedText); // the sold rows that can still stand in the shop
  const dates = new Keyed<Priced, number[]>(pricedText); // the visit that saw each sale
  for (const [number, seen] of visits.entries()) {
    const added = new Keyed<Priced, null>(pricedText);
    for (const [piece, its] of sold.filter(([, [, by]]) => by === number)) {
      pieces.set(piece.priced, (pieces.get(piece.priced) ?? new Keyed<Piece, Between>(pieceText)).set(piece, its));
      added.set(piece.priced, null);
    }
    const isWhole = areWhole[number]!;
    const every = new Keyed<Priced, null>(pricedText, [...seen.sold.keys(), ...added.keys(), ...(isWhole ? known.keys() : [])].map((priced) => [priced, null]));
    for (const priced of every.keys()) {
      const now = seen.sold.get(priced) ?? 0, before = known.get(priced) ?? 0, its = dates.get(priced) ?? [];
      for (let row = before; row < now; row += 1) its.push(number);
      // A piece that is none of the sales known is one more, though so many rows were not in sight at once: no later visit counts it again
      const own = pieces.get(priced), more = own && added.has(priced) ? own.size - taken(own, its).length : 0;
      for (let row = 0; row < more; row += 1) its.push(number);
      dates.set(priced, its);
      known.set(priced, isWhole ? now : Math.max(now, before) + more);
    }
  }
  const found: SoldTogether[] = [];
  for (const [priced, its] of dates.entries()) {
    const alone = new Map<number, number>();
    for (const visit of its) alone.set(visit, (alone.get(visit) ?? 0) + 1);
    for (const [piece, visit] of taken(pieces.get(priced), its)) {
      alone.set(visit, alone.get(visit)! - 1);
      found.push({ visit, priced, piece, rows: 1 });
    }
    for (const [visit, rows] of alone) if (rows > 0) found.push({ visit, priced, piece: null, rows });
  }
  // Those without a check come after the pieces
  return found.sort((one, other) => one.visit - other.visit || comparePriced(one.priced, other.priced) || (one.piece ? (other.piece ? one.piece.read - other.piece.read : -1) : other.piece ? 1 : 0));
}
