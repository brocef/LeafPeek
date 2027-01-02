// The checks of a shop's earlier visits: which row now is a piece whose stats were read then, so that it asks for no hover again (`takenOver`). Nothing here knows the database, and nothing draws. After
// rust/market/src/later.rs.
//
// Kept is what was seen, never what was concluded. Each earlier visit says what its own slots showed and what was hovered in it, and is compared directly with the shop now: the fewest changes that explain the difference
// count (`ways`). A check on a wrong piece is worse than a hover too many, so where a row can be one of two pieces it gets no check. A visit in between can only speak against a check, and so does what the open visit itself
// showed before something in it changed (`Checks.sights`). The reasons and the measurements are in docs/design.md, "Checks of equipment".
//
// Every time here is the computer's.
import { type Asks, type Check, type Checks, type Key, type Stat, needsHover, sameCheck, sameKey, sameStats, showsTheSame, shownKind } from "./checks.js";
import { Keyed } from "./ordered.js";
import { type Kind, PAGE, kindText, sameKind } from "./slot-sales.js";
import { type Spot, sameSpot, spotText } from "./spot.js";

/** Where a row can come from when it is no slot of then: put up since, or a slot that was not in sight. */
const NEW = 0;
const UNSEEN = -1;
/** `Earlier.pages`: no shop has so few, so its numbers agree with no other visit's. */
export const NOT_STORED = 0;
/** More changes than any list has rows. */
const TOO_MANY = 1_000_000;

/** One piece, in every visit that has it: its item, price and bundle, when it was read, its stats and the enhancements left. */
export interface Piece {
  readonly kind: Kind;
  readonly read: number;
  readonly stats: readonly Stat[];
  readonly slots: number;
}

export const pieceIn = (check: Check): Piece => ({ kind: shownKind(check), read: check.read, stats: check.stats, slots: check.slots });

/** The time as a text by itself: JSON has no number without an end, which a damaged record can hold. */
const pieceText = ({ kind, read, stats, slots }: Piece): string => JSON.stringify([kind.name, kind.price, kind.bundle, String(read), stats, slots]);

export const samePiece = (one: Piece, other: Piece): boolean => one.read === other.read && one.slots === other.slots && sameKind(one.kind, other.kind) && sameStats(one.stats, other.stats);

/** Some pieces, each once. */
export class Pieces {
  readonly #its = new Keyed<Piece, null>(pieceText);

  constructor(pieces: Iterable<Piece> = []) { for (const piece of pieces) this.add(piece); }

  static of(checks: readonly Check[]): Pieces { return new Pieces(checks.map(pieceIn)); }

  add(piece: Piece): void { this.#its.set(piece, null); }

  has(piece: Piece): boolean { return this.#its.has(piece); }

  all(): readonly Piece[] { return this.#its.keys(); }

  /** Whether both have the same pieces, in whatever order. */
  equals(other: Pieces): boolean { return this.#its.size === other.#its.size && this.all().every((piece) => other.has(piece)); }
}

/** What a visit saw in one slot. */
export interface Shown {
  /** The row and whether it was sold; null: in sight, and not read. */
  readonly what: Key | null;
  /** Whether the slot's number is; else it is counted as if the shop had two pages (`7?`). */
  readonly certain: boolean;
  /** The one made by a hover there, never one that was only taken over. */
  readonly check: Check | null;
}

/** What slots show, by their numbers and in their order: make one with `bySlot`. */
export type Slots = ReadonlyMap<number, Shown>;

/** These, in the order of their numbers. Of two with one number the last counts. */
export const bySlot = <T>(entries: Iterable<readonly [slot: number, its: T]>): ReadonlyMap<number, T> => new Map([...new Map(entries)].sort(([one], [other]) => one - other));

/** What one earlier visit saw. */
export interface Earlier {
  /** None in a visit from before slots were stored. */
  readonly slots: Slots;
  /** The checks whose slot is not known. */
  readonly loose: readonly Check[];
  /** How many rows of each kind; asked only where no slot was read. */
  readonly listings: Keyed<Kind, number>;
  /** The checks that ended in it. */
  readonly ended: Pieces;
  /** Those it had as sold, also where it only took them over. */
  readonly sold: Pieces;
  /** How many pages its numbers were counted with, null while not known; `NOT_STORED` in a visit of an older LeafPeek that needed it. */
  readonly pages: number | null;
  /** False when its title was not read: it may be of another shop, so it can only speak against a check. */
  readonly gives: boolean;
}

/** An earlier visit of which nothing but this is known. */
export const earlierWith = (known: Partial<Earlier>): Earlier =>
  ({ slots: new Map(), loose: [], listings: new Keyed<Kind, number>(kindText), ended: new Pieces(), sold: new Pieces(), pages: null, gives: true, ...known });

const sameShown = (one: Shown, other: Shown): boolean =>
  one.certain === other.certain && (one.what && other.what ? sameKey(one.what, other.what) : one.what === other.what) && (one.check && other.check ? sameCheck(one.check, other.check) : one.check === other.check);

const sameSlots = (one: Slots, other: Slots): boolean =>
  one.size === other.size && [...one].every(([slot, shown]) => {
    const its = other.get(slot);
    return its !== undefined && sameShown(shown, its);
  });

export const sameEarlier = (one: Earlier, other: Earlier): boolean =>
  one === other || (one.pages === other.pages && one.gives === other.gives && sameSlots(one.slots, other.slots) &&
    one.loose.length === other.loose.length && one.loose.every((check, at) => sameCheck(check, other.loose[at]!)) &&
    one.listings.size === other.listings.size && one.listings.entries().every(([kind, rows]) => other.listings.get(kind) === rows) &&
    one.ended.equals(other.ended) && one.sold.equals(other.sold));

const sameVisits = (one: readonly Earlier[], other: readonly Earlier[]): boolean => one === other || (one.length === other.length && one.every((visit, at) => sameEarlier(visit, other[at]!)));

/** What the checks taken over were worked out from. */
export interface Asked {
  readonly shown: Slots;
  /** The list's last slot. */
  readonly total: number | null;
  /** The visit's own checks. */
  readonly own: Pieces;
}

const sameAsked = (one: Asked, other: Asked): boolean => one.total === other.total && sameSlots(one.shown, other.shown) && one.own.equals(other.own);

/** What `seenThen` was asked. */
export interface Question {
  readonly asked: Asked;
  readonly pages: number | null;
  readonly slot: number;
  readonly sights: number;
  readonly earlier: readonly Earlier[];
}

const sameQuestion = (one: Question, other: Question): boolean =>
  one.pages === other.pages && one.slot === other.slot && one.sights === other.sights && sameAsked(one.asked, other.asked) && sameVisits(one.earlier, other.earlier);

/** Whether a row cannot be the piece it was then: another item or price, for sale after it was sold, or two hovers that read other numbers. A slot not seen or not read says nothing. */
export function changed(then: Shown | null | undefined, now: Shown | null | undefined): boolean {
  if (!then?.what || !now?.what) return false;
  if (!sameKind(then.what.kind, now.what.kind) || (then.what.sold && !now.what.sold)) return true;
  return then.check !== null && now.check !== null && !showsTheSame(then.check, now.check);
}

/** Changes by rows and by how many of them were taken out. */
class Table {
  readonly #cells: number[];

  constructor(length: number, readonly width: number) { this.#cells = Array<number>(Math.max(0, (length + 1) * (width + 1))).fill(TOO_MANY); }

  at(row: number, out: number): number { return this.#cells[row * (this.width + 1) + out] ?? TOO_MANY; }

  set(row: number, out: number, changes: number): void {
    const place = row * (this.width + 1) + out;
    if (place in this.#cells) this.#cells[place] = changes;
  }
}

/** For each slot now the slots it can come from. */
export type Origins = ReadonlyMap<number, ReadonlySet<number>>;

const lastOf = (slots: ReadonlyMap<number, unknown>): number => (slots.size === 0 ? 0 : Math.max(...slots.keys()));

/**
 * The fewest changes between two lists, and for each slot now the slots it can come from in a way with so few (`NEW`: put up since). null when they are more than `most`. A row taken out, which moves those below it up, is a
 * change, and so is each of `changed`; a sale and a row put up after the last one are none. `total`: the last slot now, or null while the list's end was not seen.
 */
export function ways(before: Slots, now: Slots, total: number | null, most: number): readonly [changes: number, origins: Origins] | null {
  const length = lastOf(before), end = total || Math.max(lastOf(now), length);
  const cost = (then: number, slot: number): number => Number(changed(before.get(then), now.get(slot)));
  if (length <= end && [...now.keys()].every((slot) => cost(slot, slot) === 0)) return [0, new Map([...now.keys()].map((slot) => [slot, new Set([slot <= length ? slot : NEW])]))];
  if (length - end > most) return null;
  // A row moves up by one for each row taken out above it: with `out` of them, row i of then stands in slot i - out. So the table is only as wide as the rows taken out, and it is made wider until it holds as many as the
  // changes found
  let width = Math.min(most, Math.max(length - end, 2));
  let first: Table, whole: number[], fewest: number;
  for (;;) {
    first = new Table(length, width); // the fewest changes in the rows up to i, `out` of them taken out
    first.set(0, 0, 0);
    for (let i = 1; i <= length; i += 1) {
      for (let out = 0; out <= Math.min(i, width); out += 1) {
        const stays = i - out >= 1 && i - out <= end ? first.at(i - 1, out) + cost(i, i - out) : TOO_MANY;
        const goes = out > 0 ? first.at(i - 1, out - 1) + 1 : TOO_MANY;
        first.set(i, out, Math.min(stays, goes));
      }
    }
    whole = [];
    for (let out = 0; out <= width; out += 1) whole.push(length - out <= end ? first.at(length, out) : TOO_MANY);
    fewest = whole.length > 0 ? Math.min(...whole) : TOO_MANY;
    if (fewest <= width || width >= most) break;
    width = Math.min(most, 2 * width);
  }
  if (fewest > most) return null;
  const rest = new Table(length, width); // the fewest changes in the rows after i, with `out` taken out up to it
  for (let out = 0; out <= width; out += 1) rest.set(length, out, length - out <= end ? 0 : TOO_MANY);
  for (let i = length - 1; i >= 0; i -= 1) {
    for (let out = 0; out <= Math.min(i, width); out += 1) {
      const stays = i + 1 - out <= end ? rest.at(i + 1, out) + cost(i + 1, i + 1 - out) : TOO_MANY;
      const goes = out < width ? rest.at(i + 1, out + 1) + 1 : TOO_MANY;
      rest.set(i, out, Math.min(stays, goes));
    }
  }
  const found = new Map([...now.keys()].map((slot) => [slot, new Set<number>()]));
  for (let i = 1; i <= length; i += 1) {
    for (let out = 0; out <= Math.min(i - 1, width); out += 1) if (first.at(i - 1, out) + cost(i, i - out) + rest.at(i, out) === fewest) found.get(i - out)?.add(i);
  }
  for (const [out, changes] of whole.entries()) if (changes === fewest) for (const [slot, from] of found) if (slot > length - out) from.add(NEW);
  return [fewest, found];
}

const pagesOf = (slots: Slots): number => Math.trunc((lastOf(slots) + PAGE - 1) / PAGE);

/** A slot whose row was read. */
type Read = Shown & { readonly what: Key };
const readIn = (slots: Slots): ReadonlyMap<number, Read> => new Map([...slots].filter((entry): entry is [number, Read] => entry[1].what !== null));

/** Whether the visit saw the list's end: a last page that is not full was in sight, so nothing stood after it. */
const sawTheEnd = (slots: Slots): boolean => lastOf(slots) % PAGE > 0;

/** Whether every slot of the list was read, up to its last one, and stands at a certain number. */
function isWhole(slots: Slots, last: number | null): boolean {
  const read = readIn(slots);
  return last === read.size && [...read.values()].every(({ certain }) => certain);
}

/** How many rows of a kind the shop shows. */
const alike = (slots: Slots, kind: Kind): number => [...slots.values()].filter(({ what }) => what && sameKind(what.kind, kind)).length;

/**
 * `origins` where the two visits counted other numbers of pages: every row past the first page can be any. One of the first page can come from where the first pages alone say, and from where all slots say, by the numbers
 * they have: a later page can show that rows moved up. Where all slots together say nothing, it must be the only one of its kind in both visits too.
 */
function firstPage(earlier: Slots, now: Slots, total: number | null): Origins {
  const first = (slots: Slots): Slots => new Map([...slots].filter(([slot]) => slot <= PAGE));
  const [firstThen, firstNow] = [first(earlier), first(now)];
  const came = firstThen.size === 0 || firstNow.size === 0 ? null : originsByNumber(firstThen, firstNow, null);
  const every = originsByNumber(earlier, now, total);
  const from = (slot: number, { what }: Shown): ReadonlySet<number> => {
    const isAlone = (): boolean => !what || (alike(earlier, what.kind) <= 1 && alike(now, what.kind) === 1);
    const its = slot <= PAGE && (every !== null || isAlone()) ? came?.get(slot) : undefined;
    return new Set(its ? [...its, ...(every?.get(slot) ?? [])] : [...earlier.keys(), UNSEEN]);
  };
  return new Map([...now].map(([slot, shown]) => [slot, from(slot, shown)]));
}

/**
 * For each slot now, the slots of an earlier visit it can come from, by the numbers that visit gave them (`NEW`, `UNSEEN`). null when more than a third of the rows known have changed: the shop was set up anew, and slots say
 * nothing.
 *
 * `pages`: how many the shop has now, as far as known. The number is the fewest that fit the bar's places seen, so it can be too low, and then every number past the first page is. Where that visit counted with another one, a
 * row past the first page can be any other (`firstPage`).
 */
export function origins(earlier: Earlier, now: Slots, total: number | null, pages: number | null): Origins | null {
  const counted = earlier.pages;
  if (counted !== null && counted !== 1 && counted !== pages && (pages !== null || counted === NOT_STORED)) return firstPage(earlier.slots, now, total);
  return originsByNumber(earlier.slots, now, total);
}

/**
 * `origins` where both visits counted with as many pages, or nobody knows better. A last page whose number is not certain (`7?`) is tried as each page it can be. The fewest changes decide, rows put up counted too, and of
 * places that are equally good every origin is given.
 */
function originsByNumber(earlier: Slots, now: Slots, known: number | null): Origins | null {
  const isGuessed = (slots: Slots): boolean => [...slots.values()].some(({ certain }) => !certain);
  const upTo = (pages: number): number[] => Array.from({ length: Math.max(pages, 2) }, (_, page) => PAGE * page);
  // How much further down that page stands, then and now
  let places: (readonly [then: number, now: number])[];
  if (isGuessed(earlier)) places = isGuessed(now) ? [[0, 0], [0, PAGE], [PAGE, 0]] : upTo(pagesOf(now)).map((further) => [further, 0]);
  else places = isGuessed(now) ? upTo(pagesOf(earlier)).map((further) => [0, further]) : [[0, 0]];
  const most = Math.floor(Math.min(readIn(earlier).size, readIn(now).size) / 3);
  const total = known || null;
  /** So many rows were taken out or put up at least. */
  const apart = ([then, its]: readonly [number, number]): number => (total === null ? 0 : Math.abs(lastOf(earlier) + then - total - its));
  places.sort((one, other) => apart(one) - apart(other));
  const at = (slot: number, { certain }: Shown, further: number): number => (certain ? slot : slot + further);
  const found: { changes: number; numbers: ReadonlyMap<number, number>; further: number; from: Origins }[] = [];
  for (const place of places) {
    if (found.some(({ changes }) => apart(place) > changes)) break; // no place from here on can be better
    const [then, further] = place;
    const numbers = new Map([...earlier].map(([slot, shown]) => [at(slot, shown, then), slot]));
    const before = bySlot([...earlier].map(([slot, shown]) => [at(slot, shown, then), shown]));
    const rows = bySlot([...now].map(([slot, shown]) => [at(slot, shown, further), shown]));
    const end = total === null ? null : total + further, way = ways(before, rows, end, most);
    if (way) found.push({ changes: way[0] + Math.max((end ?? lastOf(rows)) - lastOf(numbers), 0), numbers, further, from: way[1] });
  }
  if (found.length === 0) return null;
  const best = Math.min(...found.map(({ changes }) => changes));
  const came = new Map([...now.keys()].map((slot) => [slot, new Set<number>()]));
  for (const { changes, numbers, further, from } of found) {
    if (changes !== best) continue;
    for (const [slot, shown] of now) for (const its of from.get(at(slot, shown, further)) ?? []) came.get(slot)?.add(its === NEW ? NEW : numbers.get(its) ?? UNSEEN);
  }
  return came;
}

/**
 * The row of an earlier visit that stands in a slot now, which can come from these slots of then (`origins`); and whether that visit speaks against any check there: nobody can say which piece it is, or it was not there yet.
 * `read`: the rows it read. `end`: whether it saw the list's end.
 */
function rowThen(places: ReadonlySet<number>, read: ReadonlyMap<number, Read>, end: boolean): readonly [row: Read | null, isAgainst: boolean] {
  const [first] = [...places].flatMap((place) => read.get(place) ?? []);
  if (first) return places.size === 1 ? [first, false] : [null, true];
  return [null, end && places.size === 1 && places.has(NEW)];
}

/** What one earlier visit says of these slots now: those it speaks against, for which no older visit is asked, and the checks it has for others. */
function says(earlier: Earlier, now: Slots, total: number | null, pages: number | null, slots: readonly number[]): readonly [closed: ReadonlySet<number>, checks: readonly (readonly [slot: number, check: Check])[]] {
  if (earlier.slots.size === 0 && earlier.listings.size === 0) return [new Set(slots), []]; // it saw the shop empty. One of which nothing read looks the same, which costs a hover only
  const read = readIn(earlier.slots), isUnread = read.size === 0;
  const had = (kind: Kind): number => (isUnread ? earlier.listings.get(kind) ?? 0 : alike(earlier.slots, kind));
  const hasName = (name: string): boolean => (isUnread ? earlier.listings.keys().some((kind) => kind.name === name) : [...read.values()].some(({ what }) => what.kind.name === name));
  const came = isUnread ? null : origins(earlier, now, total, pages);
  const end = sawTheEnd(earlier.slots), every = end && isWhole(earlier.slots, lastOf(earlier.slots));
  // A check without a slot can be of a piece on a page not seen. A visit from before slots were stored cannot say which it saw
  const isSure = isWhole(now, total) && (every || earlier.slots.size === 0);
  const closed = new Set<number>(), checks: [number, Check][] = [];
  for (const slot of slots) {
    const shown = now.get(slot);
    if (!shown?.what) continue;
    const { kind, sold } = shown.what, isOnly = had(kind) === 1 && alike(now, kind) === 1;
    let piece: Read | null = null; // the row then that this one is
    const from = came?.get(slot);
    if (from) {
      const [its, isAgainst] = rowThen(from, read, end);
      piece = its;
      if (isAgainst) closed.add(slot);
    } else if (had(kind) === 0 && (every || hasName(kind.name))) closed.add(slot); // not there, or at another price
    else if (isOnly) piece = [...read.values()].find(({ what }) => sameKind(what.kind, kind)) ?? null;
    if (changed(piece, shown)) closed.add(slot);
    if (closed.has(slot)) continue;
    if (piece?.check) checks.push([slot, piece.check]);
    if (isOnly && isSure) {
      const [check, another] = earlier.loose.filter((its) => sameKind(shownKind(its), kind));
      if (check && !another && (sold || !check.sold)) checks.push([slot, check]); // of two, nobody can say which is this one
    }
  }
  // A row hovered there asks: an older check can be of the piece that stood there before
  return earlier.gives ? [closed, checks] : [new Set([...closed, ...checks.map(([slot]) => slot)]), []];
}

/**
 * The checks of the earlier visits, the newest first, by the slot now in which their piece stands, each `sold` as it is now. `total`: the last slot now, or null while the list's end was not seen. `pages`: how many the shop
 * has now, null while not known. `own`: this visit's own checks, those that ended too, which are never taken over. One that a visit has as sold is given to no row for sale, however old it is and wherever the visits say that
 * it stood.
 */
export function takenOver(earlier: readonly Earlier[], now: Slots, total: number | null, own: Pieces, pages: number | null, equipment: Asks["equipment"]): ReadonlyMap<number, Check> {
  const given = new Map<number, Check>();
  const hasCheck = (visit: Earlier): boolean => [...visit.slots.values()].some(({ check }) => check !== null);
  // Those older than the oldest check have nothing to look for, and nothing to speak against
  const asked = earlier.slice(0, earlier.reduce((last, visit, at) => (visit.loose.length > 0 || hasCheck(visit) ? at + 1 : last), 0));
  let waiting = [...now].filter(([, { what, check }]) => check === null && what !== null && needsHover(what.kind.name, equipment)).map(([slot]) => slot);
  const leftOut = new Pieces(own.all()), sold = new Pieces(), known: Earlier[] = [];
  for (const visit of asked) {
    if (waiting.length === 0) break;
    for (const piece of visit.ended.all()) leftOut.add(piece);
    for (const piece of visit.sold.all()) sold.add(piece);
    if (visit.loose.length === 0 && !hasCheck(visit) && readIn(visit.slots).size > 0) {
      if (known.some((one) => one.pages === visit.pages && sameSlots(one.slots, visit.slots))) continue; // it shows what a newer one showed, and that one has said all it can
      known.push(visit);
    }
    const [against, checks] = says(visit, now, total, pages, waiting), closed = new Set(against);
    for (const [slot, check] of checks) {
      if (given.has(slot)) continue;
      const isSold = now.get(slot)?.what?.sold === true, piece = pieceIn(check);
      if (leftOut.has(piece) || (sold.has(piece) && !isSold)) {
        closed.add(slot); // another piece stands there now, and an older check is of one before it
        continue;
      }
      leftOut.add(piece);
      given.set(slot, { ...check, sold: isSold });
    }
    waiting = waiting.filter((slot) => !given.has(slot) && !closed.has(slot));
  }
  return given;
}

/** The row that the newest earlier visit which says anything of this slot showed there, sold or not. null where it leaves open which one that is. */
function lastShown(earlier: readonly Earlier[], now: Slots, total: number | null, pages: number | null, slot: number): Kind | null {
  for (const visit of earlier) {
    const read = readIn(visit.slots);
    if (read.size === 0) {
      if (visit.slots.size === 0 && visit.listings.size === 0) return null; // it saw the shop empty
      continue;
    }
    const from = origins(visit, now, total, pages)?.get(slot);
    if (!from) return null;
    const [piece, isAgainst] = rowThen(from, read, sawTheEnd(visit.slots));
    if (piece) return piece.what.kind;
    if (isAgainst) return null;
  }
  return null;
}

/** What this visit's slots show, with the checks made in it, and where each stands. */
function shownBy(checks: Checks): readonly [shown: Slots, spots: ReadonlyMap<number, Spot>] {
  const slots = checks.slots();
  return [new Map(slots.map(({ number, row, certain, check }) => [number, { what: row && { kind: shownKind(row), sold: row.sold }, certain, check }])), new Map(slots.map(({ number, spot }) => [number, spot]))];
}

/**
 * The check of an earlier visit that the piece in this slot gets once its row reads, if that is still the row last seen there: for a slot in sight whose row this visit has not read, and for what is told alone. `fits`:
 * whether a check has what the description says, which is what tests that guess. All else is decided as `follow` decides it, and nothing is kept but the answer, since it is asked with every picture.
 */
export function seenThen(checks: Checks, spot: Spot, fits: (check: Check) => boolean): Check | null {
  const [shown, spots] = shownBy(checks);
  const slot = [...spots].find(([, at]) => sameSpot(at, spot))?.[0];
  if (slot === undefined || shown.get(slot)?.what !== null) return null;
  const question: Question = { asked: { shown, total: checks.lastSlot(), own: Pieces.of(checks.own()) }, pages: checks.pages, slot, sights: checks.sights.length, earlier: checks.earlier };
  if (!checks.guess || !sameQuestion(checks.guess.question, question)) checks.guess = { question, answer: guessed(checks, question) };
  const { answer } = checks.guess;
  return answer && fits(answer) ? answer : null;
}

/** The answer to a new question of `seenThen`. */
function guessed(checks: Checks, { asked: { shown, total, own }, pages, slot }: Question): Check | null {
  const kind = lastShown(checks.earlier, shown, total, pages, slot), its = shown.get(slot);
  if (!kind || !its) return null;
  const now = new Map(shown).set(slot, { ...its, what: { kind, sold: false } });
  const found = takenOver(checks.earlier, now, total, own, pages, checks.asks.equipment).get(slot);
  return found && !checks.sights.some(({ earlier }) => says(earlier, now, total, pages, [slot])[0].has(slot)) ? found : null;
}

/**
 * Keeps what this visit's slots showed before, once what they show now does not say it any more: a slot shows another piece or is not known now, or a row stands after what was the last one. Places of the bar are compared and
 * not numbers, which change when the number of pages becomes known.
 */
function keepSight(checks: Checks, shown: Slots, spots: ReadonlyMap<number, Spot>): void {
  if (shown.size === 0 && !checks.isEmpty()) return; // nothing is known now, which is no empty shop
  const at = new Keyed<Spot, Shown>(spotText, [...shown].flatMap(([slot, one]) => { const spot = spots.get(slot); return spot ? [[spot, one] as const] : []; }));
  const before = checks.last;
  checks.last = { at, earlier: earlierWith({ slots: shown, pages: checks.pages, gives: false }) };
  if (!before) return;
  const last = before.at.keys().at(-1); // they come in the shop's order
  const after: Spot = last ? { page: last.page, row: last.row + 1 } : { page: "top", row: 0 };
  const isGone = ([spot, one]: readonly [Spot, Shown]): boolean => { const now = at.get(spot); return !now || changed(one, now); };
  const saysMore = before.at.entries().some(isGone) || (after.row < PAGE && at.has(after));
  if (saysMore && !checks.sights.some(({ earlier }) => sameEarlier(earlier, before.earlier))) checks.sights.push(before); // a place read a pixel off is the same slot
}

const sameSpots = (one: ReadonlyMap<number, Spot>, other: ReadonlyMap<number, Spot>): boolean => one.size === other.size && [...one].every(([slot, spot]) => sameSpot(spot, other.get(slot) ?? null));

/**
 * Gives a visit's checks those of the earlier visits, worked out anew when what its slots show or its own checks have changed. What the visit itself showed before speaks against them as a visit in between does; a check that
 * only this speaks against ends, since no later visit could tell.
 *
 * @param now the computer's clock
 */
export function follow(checks: Checks, now: number): void {
  const [shown, spots] = shownBy(checks);
  if (checks.certain()) {
    // A row that only one picture had as sold can be misread: until the second one it counts as for sale, which a sale does not speak against
    const isOnce = (slot: number): boolean => { const spot = spots.get(slot); return spot !== undefined && checks.once.has(spot); };
    keepSight(checks, new Map([...shown].map(([slot, one]) => [slot, one.what && isOnce(slot) ? { ...one, what: { ...one.what, sold: false } } : one])), spots);
  }
  const asked: Asked = { shown, total: checks.lastSlot(), own: Pieces.of(checks.own()) };
  if (checks.asked && sameAsked(checks.asked.asked, asked) && sameSpots(checks.asked.spots, spots)) return;
  const before = checks.over.values();
  checks.over.clear();
  const given = takenOver(checks.earlier, shown, asked.total, asked.own, checks.pages, checks.asks.equipment);
  const slots = [...given.keys()], against = new Set<number>();
  if (given.size > 0) for (const { earlier } of checks.sights) for (const slot of says(earlier, shown, asked.total, checks.pages, slots)[0]) against.add(slot);
  for (const [slot, check] of given) {
    if (against.has(slot)) {
      checks.end(check, now);
      continue;
    }
    const spot = spots.get(slot);
    if (!spot) continue;
    const piece = pieceIn(check), same = before.filter((one) => samePiece(pieceIn(one), piece)).at(-1);
    checks.over.set(spot, { ...check, spot, soldHere: check.sold && same !== undefined && (same.soldHere || !same.sold) });
  }
  // With those that ended just now: asked again, the answer is the same
  checks.asked = { asked: { ...asked, own: Pieces.of(checks.own()) }, spots };
}
