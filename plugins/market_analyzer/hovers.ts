// Which row of a player's shop the hovered description belongs to, so that what it says can be tied to that row's price (`Places`). After rust/market/src/hovers.rs. The rules have their numbers and reasons in docs/design.md,
// "Checks of equipment".
//
// A description covers the row it belongs to, so the row is often read only once the mouse is gone, and the list may have changed meanwhile. A row read only before the hover therefore never makes a tie: it must be read in
// the hover's own two pictures or soon after.
//
// Every time here is LeafPeek's: when a picture was taken, by `helpers.lookedAt`. checks.ts has the computer's clock, and neither is ever compared with the other.
//
// A hover that waits for its row and the one in the last picture can be the same object, and it alone is changed. Rows, sets and what two pictures did not show are never changed in place: new ones take their place.
import type { EquipmentTable, ItemsTable, ShopPage, ShopSlots } from "@leafpeek/plugin-kit";
import { type Check, type Stat, needsHover, sameStats, shownKind } from "./checks.js";
import { misfit } from "./groups.js";
import { type Point, type RowPlace, holds, lookedAt, pair, showsName, unreadPlace } from "./pairing.js";
import { type Row, isLoose, sameRow, text, whole } from "./rows.js";
import { sameKind } from "./slot-sales.js";
import type { Spot } from "./spot.js";

/** Seconds a hover waits for its row to be read. */
const WAIT = 3;
/** Interface pixels: a row that ends this far above the hovered one and the description is not covered by either. */
const ROOM = 24;
/** How far below the mouse a description's box begins, with and without the line naming the maker, where no edge has moved it (measured on the pictures of 2026-12-25). */
const BOX_BELOW = 23;
/** A row's text, in columns from the row's left: where it begins and ends. */
const [TEXT_BEGINS, TEXT_ENDS] = [37, 198];
/** Where only the box says where the mouse is, it does so to a pixel or two (`isOnText`). */
const BOX_OFF = 3;
/** This many columns before a row's end, the mouse is at its right end already: to send it there would do nothing. */
const NEAR_END = 8;
/** Where a row's text ends, in rows from the row's top. */
const TEXT_END = 33;
/** For the rounding of the times. */
const HAIR = 1e-6;
/** In how many pictures a description must stay after the list changed under it before that is told: while the player turns pages it goes sooner. */
const STAYS = 3;

/** Why the description in the last picture has made no check (`Places.why`), or that nothing is missing. under-mouse.ts has the words, and uses more of them. */
export const WHYS = [
  "kept", // its row has its check
  "row_covered", "page_unknown", "row_unsure", "edge", "mouse_moved", "stats_unread", "stats_unfit",
  // Why there can be none however long the mouse stays there
  "hold_the_end", "row_above", "window_over", "row_unreadable", "page_unreadable", "list_changed",
  // That nothing is missing, since the row was checked before this hover, or its piece in an earlier visit. Whoever has the checks finds these two
  "checked", "checked_earlier",
  // Reasons that the reader gives: the pointer's hand lies on the name, no name's beginning is found in a box that is open, and a shared picture shows the game's interface at its normal size, where no description reads
  "name_covered", "no_name", "too_small",
] as const;
export type Why = (typeof WHYS)[number];

/**
 * For a report alone, where nothing is told: one picture says nothing yet; no row in question can be the item's; and none reads, also without a description, while something may lie over it, as the player's own inventory does
 * whose piece it then mostly is.
 */
export const UNTOLD = ["one_picture", "no_row_can_be_it", "row_never_seen"] as const;
export type Untold = (typeof UNTOLD)[number];

/** Every reason that a report can have. LeafPeek refuses others: they are those of rust/telling/src/readings_file.rs. The last two are for a description of which nothing else is to be said. */
export const REASONS = [...WHYS, ...UNTOLD, "needs_no_check", "row_has_its_check"] as const;

/** What is asked of the kit. `leafpeek` itself has all of it. */
export interface Tables {
  readonly equipment: Pick<EquipmentTable, "of" | "kindOfType">;
  readonly items: Pick<ItemsTable, "allNamed">;
}

// --- What a description says ---

/** What a description says of the piece under the mouse. */
export interface Numbers {
  readonly name: string | null;
  readonly improved: number | null;
  readonly gender: string | null;
  /** The word after Type. */
  readonly typeShown: string | null;
  /** null when any number did not read. */
  readonly stats: readonly Stat[] | null;
  /** The enhancements left. */
  readonly slots: number | null;
}

const statOf = (value: unknown): Stat | null => {
  if (!isLoose(value)) return null;
  const [name, total, added] = [text(value.name), whole(value.total), whole(value.added)];
  return name === null || total === null || added === null ? null : [name, total, added];
};

/** The stats of a description's value; null when it has none, or one of them is none. */
function statsOf(value: unknown): readonly Stat[] | null {
  if (!Array.isArray(value)) return null;
  const stats = value.map(statOf).filter((stat) => stat !== null);
  return stats.length === value.length ? stats : null;
}

/** What one of the value `equipment_numbers` says. A field can be missing, as in a value of an older LeafPeek. */
export function numbersOf(value: unknown): Numbers {
  const its = isLoose(value) ? value : {};
  return { name: text(its.name), improved: whole(its.improved), gender: text(its.gender), typeShown: text(its.type), stats: statsOf(its.stats), slots: whole(its.enhancements) };
}

const sameStatsRead = (one: readonly Stat[] | null, other: readonly Stat[] | null): boolean => (one && other ? sameStats(one, other) : one === other);

/** Whether both descriptions say the same. */
export const sameNumbers = (one: Numbers, other: Numbers): boolean =>
  one.name === other.name && one.improved === other.improved && one.gender === other.gender && one.typeShown === other.typeShown && one.slots === other.slots && sameStatsRead(one.stats, other.stats);

/** The name, where it read. */
const namedIn = ({ name }: Numbers): string | null => name || null;

/** Whether every number read. */
export const isRead = ({ stats, slots }: Numbers): boolean => stats !== null && slots !== null;

/** Whether an item without stats has a piece's name too: Hero's Gladius is a sword and an Etc item, and some of the Cash Shop's hats are called as others are. */
function isOfAnother(name: string, { equipment, items }: Tables): boolean {
  const pieces = equipment.of(name);
  return items.allNamed(name).some(({ ids }) => ids.some((id) => !pieces.some((piece) => piece.id === id)));
}

/** Whether the numbers can be those of a piece of this name (rule 4). The kit refuses a gender that it does not know, so that is not asked of it. */
export function fits({ gender, typeShown, stats, slots }: Numbers, name: string, { equipment }: Tables): boolean {
  if (stats === null || slots === null) return false;
  return equipment.of(name, null, equipment.kindOfType(typeShown)).some((piece) => (gender === null || piece.gender === gender) && misfit(piece, stats, slots) === null);
}

/**
 * Whether they are of a piece that needs a check, as far as is known: one without a name shows it by its numbers, and one whose name another item has too by them or by the number behind the name.
 */
export function needsCheck(numbers: Numbers, tables: Tables): boolean {
  const name = namedIn(numbers), { improved } = numbers;
  if (name === null) return isRead(numbers);
  return needsHover(name, tables.equipment) && (isRead(numbers) || (improved !== null && improved !== 0) || !isOfAnother(name, tables));
}

/** Whether a row of this name can be the piece's, as far as the name says, or, where it did not read, the numbers. */
export function canBeCalled(numbers: Numbers, name: string, tables: Tables): boolean {
  const own = namedIn(numbers);
  return needsHover(name, tables.equipment) && (own === null ? fits(numbers, name, tables) : showsName(name, own));
}

/**
 * Whether nothing that read speaks against this check: the name, the stats, the enhancements left, the number behind the name and the gender. These last two are read with the name, and the number is null only where that did
 * not read, now or for the check: then neither says anything.
 */
export function agrees(numbers: Numbers, check: Check): boolean {
  const own = namedIn(numbers), { improved, gender, stats, slots } = numbers;
  return (own === null || showsName(check.name, own)) && (stats === null || sameStats(stats, check.stats)) && (slots === null || slots === check.slots) &&
    (improved === null || check.improved === null || (improved === check.improved && gender === check.gender));
}

// --- Rows by their places ---

type Rows = ReadonlyMap<number, Row>;
/** Places of rows, from the top of the page. Which one comes first is part of some answers, so they are always in order. */
type Some = ReadonlySet<number>;

const NONE: Some = new Set();
const inOrder = (them: Iterable<number>): Some => new Set([...them].sort((one, other) => one - other));
const either = (one: Some, other: Some): Some => inOrder([...one, ...other]);
const both = (one: Some, other: Some): Some => new Set([...one].filter((i) => other.has(i)));
const without = (one: Some, other: Some): Some => new Set([...one].filter((i) => !other.has(i)));
const isApart = (one: Some, other: Some): boolean => ![...one].some((i) => other.has(i));
const sameSome = (one: Some | null, other: Some | null): boolean => (one && other ? one.size === other.size && [...one].every((i) => other.has(i)) : one === other);
/** The only one of these, if there is just one. */
const only = (them: Some): number | null => (them.size === 1 ? [...them][0]! : null);

const sameRows = (one: Rows, other: Rows): boolean => one.size === other.size && [...one].every(([i, row]) => { const its = other.get(i); return its !== undefined && sameRow(row, its); });

/** Whether a place that both have shows another thing, with the bundle as it stands there. */
const differs = (one: Rows, other: Rows): boolean => [...one].some(([i, row]) => { const its = other.get(i); return its !== undefined && !sameKind(shownKind(its), shownKind(row)); });

// --- One description over the list ---

type Rectangle = readonly [x: number, y: number, width: number, height: number];

/** The hovered description in one picture, with the places of the shop's rows, all in interface pixels. */
export interface Sight {
  /** Where the mouse can be. */
  readonly points: readonly Point[];
  /** The description's top. */
  readonly top: number;
  readonly places: readonly Rectangle[];
  readonly numbers: Numbers;
  readonly atEdge: boolean;
  /** `points` is the one point where the mouse is, by its hand; the box's place at an edge then does not matter. */
  readonly exact: boolean;
  /** Where the box is: it says whether the mouse moved (`Places.why`), and ties nothing. Two sights are the same without it. */
  readonly place: Point;
}

const sameLists = (one: readonly (readonly number[])[], other: readonly (readonly number[])[]): boolean =>
  one.length === other.length && one.every((numbers, at) => numbers.every((number, k) => number === other[at]![k]));

export const sameSight = (one: Sight, other: Sight): boolean =>
  one.top === other.top && one.atEdge === other.atEdge && one.exact === other.exact && sameLists(one.points, other.points) && sameLists(one.places, other.places) && sameNumbers(one.numbers, other.numbers);

const isMoved = ({ place: [x, y] }: Sight, { place }: Sight): boolean => x !== place[0] || y !== place[1];

/** Whether the box may have been moved away from the mouse, and nothing else says where the mouse is. */
const isAtEdge = ({ atEdge, exact }: Sight): boolean => atEdge && !exact;

/**
 * Whether the mouse is certainly in the columns of the rows' text. A window with the item under the mouse, which reaches up to a row above, then lies over that row's text. The row goes on for one column after its text, and a
 * window for more than that beside its item, so that column counts too.
 */
function isOnText(sight: Sight): boolean {
  const [first] = sight.places;
  if (!first || isAtEdge(sight)) return false;
  const [left, , width] = first, [begins, ends] = sight.exact ? [TEXT_BEGINS, width] : [TEXT_BEGINS + BOX_OFF, TEXT_ENDS - BOX_OFF];
  return sight.points.every(([x]) => begins <= x - left && x - left < ends);
}

/** Whether the mouse is at the right end of the rows already, by its hand. */
function isAtTheEnd({ places: [first], points: [point], exact }: Sight): boolean {
  return exact && first !== undefined && point !== undefined && point[0] >= first[0] + first[2] - NEAR_END;
}

/** The row places that decide which row the mouse is on: `pair` looks at no other. */
function lookedIn({ points, places, exact }: Sight): Some {
  const all = places.map(unreadPlace);
  if (!exact) return inOrder(points.flatMap((point) => lookedAt(point, all)));
  const [point] = points;
  return new Set(point ? [...all.keys()].filter((i) => holds(all[i]!, point)) : []);
}

/** Where a row begins, from the top. A row without a place is above nothing and below nothing. */
const topOf = ({ places }: Sight, row: number): number => places[row]?.[1] ?? NaN;

/** Whether the description's own box certainly begins above the end of this row's text, as it does with the mouse in the top 10 pixels of the row. The row mostly reads all the same. */
function liesOver(sight: Sight, row: number): boolean {
  const [point] = sight.points;
  return sight.exact && !sight.atEdge && point !== undefined && point[1] + BOX_BELOW < topOf(sight, row) + TEXT_END;
}

// --- What pictures do not show ---

/** What one picture, or either of two, does not show. */
interface Hidden {
  /** The rows that do not read. */
  readonly unread: Some;
  /** The rows, read or not, whose text is not wholly in plain view (`text_in_view`); of two pictures also those that only one read. null: not known of any. */
  readonly dim: Some | null;
  /** The rows that read in a picture in which something lay over the end of their text. */
  readonly over: Some;
}

const sameHidden = (one: Hidden, other: Hidden): boolean => sameSome(one.unread, other.unread) && sameSome(one.dim, other.dim) && sameSome(one.over, other.over);

function andIn(one: Hidden, other: Hidden): Hidden {
  const unread = either(one.unread, other.unread), inOneAlone = without(unread, both(one.unread, other.unread));
  return { unread, dim: one.dim && other.dim && either(either(one.dim, other.dim), inOneAlone), over: either(one.over, other.over) };
}

/** A hover that belongs to one row. */
export interface Tie {
  /** null when the place of the list is not known. */
  readonly spot: Spot | null;
  readonly row: Row;
  readonly numbers: Numbers;
  /** False when its numbers did not read, or are not the item's. */
  readonly fits: boolean;
}

/** Which row a hover belongs to, as far as that is known: its place; that it is none of the rows here; and that nobody knows, or not yet. */
type Found = number | "no row" | "not certain" | "waiting";

/** The rows the mouse can be on, and their page. */
export interface OnRows {
  readonly rows: Some;
  readonly page: ShopPage | null;
}

export const sameOnRows = (one: OnRows, other: OnRows): boolean => one.page === other.page && sameSome(one.rows, other.rows);

/** What a hover begins with: its first picture. */
interface First {
  readonly sight: Sight;
  /** As `Places.page`. */
  readonly page: ShopPage | null;
  /** When it was last shown. */
  readonly last: number;
  /** The row places known here before its first picture. */
  readonly before: Some;
  /** The rows that read. */
  readonly read: Rows;
  readonly unread: Some;
  /** How many rows the page seemed to have. */
  readonly length: number;
  /** As `Hidden.dim`. */
  readonly dim: Some | null;
  /** The unread rows that nothing lay over. */
  readonly plain: Some;
}

/** One description at one place over the list, in the pictures that show it, and the rows read then or since. Exported for the tests alone. */
export class Hover {
  readonly sight: Sight;
  readonly page: ShopPage | null;
  readonly before: Some;
  readonly length: number;
  last: number;
  rows: Rows;
  /** In its last picture. */
  unread: Some;
  /** The rows read in its last picture. */
  latest: Rows;
  /** For each two pictures in a row, what either did not show: each such thing once, that of the last two at the end (`adds`). */
  pairs: readonly Hidden[] = [];
  /** The row it was tied to, and whether that was sold. */
  told: { readonly row: number; readonly sold: boolean } | null = null;
  /** Of its last picture. */
  dim: Some | null;
  /** The unread rows of its last two pictures that nothing lay over in either; of the one, where it has no more. */
  plain: Some;
  readonly #tables: Tables;

  constructor(tables: Tables, { sight, page, last, before, read, unread, length, dim, plain }: First) {
    this.#tables = tables;
    [this.sight, this.page, this.before, this.length] = [sight, page, before, length];
    [this.last, this.rows, this.latest, this.unread, this.dim, this.plain] = [last, read, read, unread, dim, plain];
  }

  equals(other: Hover): boolean {
    return this === other || (
      this.page === other.page && this.last === other.last && this.length === other.length && this.told?.row === other.told?.row && this.told?.sold === other.told?.sold && sameSight(this.sight, other.sight) &&
      sameSome(this.before, other.before) && sameSome(this.unread, other.unread) && sameSome(this.dim, other.dim) && sameSome(this.plain, other.plain) && sameRows(this.rows, other.rows) && sameRows(this.latest, other.latest) &&
      this.pairs.length === other.pairs.length && this.pairs.every((hidden, at) => sameHidden(hidden, other.pairs[at]!)));
  }

  looked(): Some { return lookedIn(this.sight); }

  canBe(row: Row): boolean { return canBeCalled(this.sight.numbers, row.name, this.#tables); }

  /** Rows that were read since, or again. */
  reads(read: Rows): void { this.rows = new Map([...this.rows, ...read]); }

  /**
   * The row places that the mouse can be on, for what is told of the hover. An edge only moves a box up and to the left, so the mouse is not above or left of where the box puts it.
   */
  inQuestion(): Some {
    if (!isAtEdge(this.sight)) return this.looked();
    const { points, places } = this.sight, left = Math.min(...points.map(([x]) => x)), top = Math.min(...points.map(([, y]) => y));
    return new Set([...places.entries()].filter(([, [x, y, width, height]]) => x + width > left && y + height > top).map(([i]) => i));
  }

  /** What the last picture did not show. */
  seen(): Hidden { return { unread: this.unread, dim: this.dim, over: this.dim ? without(this.dim, this.unread) : NONE }; }

  /** Another picture of it. */
  goesOn(now: number, read: Rows, unread: Some, dim: Some | null, plain: Some): void {
    const was = this.seen(), { latest } = this;
    // While the page is not known the list may have scrolled unseen, so a row counts only when it reads alike in both
    if (this.page === null) this.rows = new Map([...read].filter(([i]) => latest.has(i)));
    else this.reads(read);
    this.plain = both(this.plain, plain);
    [this.last, this.unread, this.dim, this.latest] = [now, unread, dim, read];
    this.adds(andIn(was, this.seen()));
  }

  /**
   * Takes in what either of the last two pictures did not show. Which one is the last, and whether there is one that something holds for, is all that is ever asked, so a mouse held still for an hour makes no long list.
   */
  adds(hidden: Hidden): void {
    const last = this.pairs.at(-1);
    if (!last || !sameHidden(last, hidden)) this.pairs = [...this.pairs.filter((one) => !sameHidden(one, hidden)), hidden];
  }

  /** What the last two pictures did not show, or the last alone where the mouse moved between them. What is told rests on both: a cover seen in every other picture is one. */
  lately(): Hidden { return this.pairs.at(-1) ?? this.seen(); }

  /**
   * Rule 6: in some two pictures nothing says that another window may lie over the list: no text of a row has something over its end (`windowShows`), and no row well above both the description and this row was unread. Such a
   * row does not count where a window under the mouse would show: neither picture reads it (else a row may have gone, and those below it moved up), the mouse is on the rows' text, every row it can be on reads, and from the
   * unread row down to it the text of each row is in plain view, but for the pointer's hand, and but for the hovered row where the description itself lies over it: a window begins well above its items, so it would show over
   * the row above. `atItsEnd`: as if the mouse were on the right end of this row, where it reads.
   */
  isClearAbove(row: number, atItsEnd = false): boolean {
    return this.pairs.length === 0 ? this.isClearIn(row, this.seen(), atItsEnd) : this.pairs.some((hidden) => this.isClearIn(row, hidden, atItsEnd));
  }

  isClearIn(row: number, hidden: Hidden, atItsEnd = false): boolean { return !this.#isCoverAbove(row, atItsEnd, hidden) && !this.windowShows(row, hidden); }

  #isCoverAbove(row: number, atItsEnd: boolean, { unread, dim }: Hidden): boolean {
    const { sight } = this, limit = Math.min(sight.top, topOf(sight, row)) - ROOM;
    const first = [...unread].find((i) => { const place = sight.places[i]; return place !== undefined && place[1] + place[3] < limit; });
    if (first === undefined) return false;
    const looked = this.looked();
    if (!dim || !(atItsEnd || (isOnText(sight) && isApart(looked, unread)))) return true;
    const end = atItsEnd ? row : Math.max(row, ...looked) + 1, itself = liesOver(sight, row);
    return [...dim].some((i) => first <= i && i < end && !(itself && i === row));
  }

  /**
   * Whether something lies over the end of a row that reads, at or above this one, where neither the description nor the pointer's hand is: another window, which can be the one with the item under the mouse. Where the hand is
   * not known, as in a browser's pictures, only rows well above are asked. Where an edge moved the box, it can begin 24 pixels above `top`, by the line naming the maker, which is not read: `ROOM` is as much.
   */
  windowShows(row: number, { over }: Hidden): boolean {
    const { sight } = this, { exact, atEdge, top } = sight;
    const limit = exact ? top - (atEdge ? ROOM : 0) : Math.min(top, topOf(sight, row)) - ROOM;
    const itself = exact && !atEdge && !liesOver(sight, row);
    return [...over].some((i) => (i < row && topOf(sight, i) + TEXT_END <= limit) || (itself && i === row));
  }

  /** The unread rows that nothing but the description lies over in the last two pictures. Where it lies over the row under the mouse, the row above says that no window does. */
  staysPlain(): Some {
    const { dim } = this.lately();
    return either(this.plain, new Set([...this.unread].filter((i) => i > 0 && dim !== null && !dim.has(i - 1) && liesOver(this.sight, i))));
  }

  /** The place of the row it belongs to (rules 3, 4 and 6); or why that is not known. */
  row(): Found {
    const { points, places, numbers, exact } = this.sight, looked = [...this.looked()], [first] = looked;
    if (first === undefined) return "no row";
    if (!looked.every((i) => this.rows.has(i))) return "waiting";
    const canBe = (i: number): boolean => this.canBe(this.rows.get(i)!);
    // Rows lie apart, so a pixel or two makes no other row of it
    if (exact) return canBe(first) && this.isClearAbove(first) ? first : "no row";
    // Every row is given as for sale, and by its place instead of its price: a sold row is a row like any other, and two alike rows are two
    const all = places.map((place, i): RowPlace => {
      const row = this.rows.get(i);
      return { ...unreadPlace(place), ...(row && { name: row.name, price: i, equip: needsHover(row.name, this.#tables.equipment) }) };
    });
    const own = namedIn(numbers), names = new Set(own === null ? looked.filter(canBe).map((i) => this.rows.get(i)!.name) : [own]);
    const [row, another] = [...names].map((name) => pair(points, all, name)).filter((found) => found !== null);
    if (row !== undefined && another === undefined) return this.isClearAbove(row) ? row : "no row";
    return looked.some(canBe) ? "not certain" : "no row";
  }

  /** The rows the mouse can be on, and their page. At an edge nothing says which. */
  onRows(): OnRows { return { rows: isAtEdge(this.sight) ? NONE : this.looked(), page: this.page }; }
}

/** Rule 5: whether the time of a row still missing is over. One known here before the hover has it from the last picture with a description of the list, so that rows can be hovered one after another. */
const isOver = (hover: Hover, now: number, listed: number): boolean =>
  [...hover.looked()].some((i) => !hover.rows.has(i) && now - (hover.before.has(i) ? Math.max(hover.last, listed) : hover.last) > WAIT + HAIR);

/** Whether the description has the name of a row known at its place, with no unread row well above. A window over the list seldom shows one that has. */
function isOfTheList(hover: Hover, known: Rows): boolean {
  const { numbers, places, points } = hover.sight, name = namedIn(numbers);
  if (name === null) return false;
  const isNamed = (i: number): boolean => { const row = known.get(i); return row !== undefined && showsName(row.name, name); };
  const named = [...places.keys()].filter((i) => points.some((point) => holds(unreadPlace(places[i]!), point)) && isNamed(i)), seen = hover.seen();
  return named.length > 0 && named.every((i) => hover.isClearIn(i, seen));
}

// --- All of them ---

/** What a picture of the shop says of a description: null when none is open. */
export type Open = Sight | "not seen" | null;

/** One new picture of the shop, for `Places.look`. */
export interface Picture {
  /** When it was taken, by LeafPeek's clock. */
  readonly now: number;
  readonly rows: readonly (Row | null)[];
  readonly open: Open;
  /** The rows, read or not, whose text is wholly in plain view, but for the pointer's hand; null where that is not known. */
  readonly inView: Some | null;
  /** Those that nothing lies over although they do not read. */
  readonly plain: Some;
}

/** Where the list is, by the kit's `ShopSlots`. */
export type ListNow = Readonly<Pick<ShopSlots, "number" | "page" | "read">>;

/** The page whose rows can be under the mouse, and the list it is of. */
interface Told { readonly list: number; readonly page: ShopPage | null }

/** The last description seen, with the page, the rows read and `Places.#toldPage` then. */
interface ShownThen { readonly sight: Sight; readonly page: ShopPage | null; readonly rows: Rows; readonly told: Told }

/** The last two of the pictures of a page. */
type LastTwo = Map<ShopPage, readonly Some[]>;

const keepTwo = <T>(list: readonly T[], one: T): readonly T[] => [...list, one].slice(-2);

/** A row, and where it stands. */
export interface At<Where = Spot> { readonly row: Row; readonly spot: Where }

/** What the last picture showed of the hover, for a report: rows by their number in sight, from 1. */
export interface Seen {
  readonly stats_read: boolean;
  readonly mouse: "hand" | "edge" | "box";
  readonly page: string | null;
  readonly rows_in_question: readonly number[];
  readonly rows_not_read: readonly number[];
  readonly rows_with_text_in_view: readonly number[];
}

/**
 * What was read on each page of the list, and the hovers that wait for their row. The kit's `ShopSlots` say which page is shown, and when the list may be another one; then all is forgotten (rule 5).
 */
export class Places {
  /** Why the description in the last picture has made no check, as far as that is known. */
  why: Why | null = null;
  /** The row it belongs to, and its slot. */
  found: At<Spot | null> | null = null;
  /** Whether these two speak of two pictures: one alone says nothing. */
  sure = false;
  /** Where `why` is null and no check was made. */
  untold: Untold | null = null;
  /** The page in the last picture, null when not known. */
  page: ShopPage | null = null;

  // `forget` leaves these six
  #shownThen: ShownThen | null = null;
  /** For how many pictures none was open since. */
  #without = 0;
  /** What a description says that was there before the rows changed under it. */
  #old: Numbers | null = null;
  /** In how many pictures it was seen since then. */
  #olds = 0;
  /** And whether a row did change then, or a page was turned; else only the bar began or ceased to read. */
  #changed = false;
  /** While `#old` is there: whether the page was turned, or only perhaps; null where it was not. */
  #turn: "turned" | "perhaps" | null = null;

  /** The number of the list (`ShopSlots.number`). */
  #list: number | null = null;
  /** The page when the bar was last read, and when that was. */
  #pageRead: ShopPage | null = null;
  #read = 0;
  #known = new Map<ShopPage, Rows>();
  /** The description in the last picture. */
  #hover: Hover | null = null;
  #waiting: readonly Hover[] = [];
  /** When a description of the list itself was last seen. */
  #listed = 0;
  // For what is told alone: what the last two pictures without a description did not read, by page, and whether they read the bar; how many rows the page had when it last did, and whether a picture since showed that it was
  // turned
  #bare: LastTwo = new Map();
  #bars: readonly boolean[] = [];
  /** The unread rows of the last picture that nothing lies over. */
  #inPlain = NONE;
  /** And those of the pictures in `#bare`. */
  #plain: LastTwo = new Map();
  #length = 0;
  #turned = false;
  readonly #tables: Tables;

  constructor(tables: Tables) { this.#tables = tables; }

  forget({ number }: Pick<ListNow, "number">): void {
    this.#sayNothing();
    [this.page, this.#list, this.#pageRead, this.#read, this.#hover, this.#waiting, this.#listed] = [null, number, null, 0, null, [], 0];
    [this.#known, this.#bare, this.#bars, this.#inPlain, this.#plain, this.#length, this.#turned] = [new Map(), new Map(), [], NONE, new Map(), 0, false];
  }

  #sayNothing(): void { [this.why, this.found, this.sure, this.untold] = [null, null, false, null]; }

  /** Takes in where the list is, and forgets what is no longer true. */
  #see(list: ListNow, now: number): void {
    if (this.#list !== list.number) this.forget(list);
    this.page = list.page;
    if (!list.read) return;
    // Turned: a hover since the bar was last read can be of either page
    if (this.#pageRead !== null && this.#pageRead !== this.page) this.#waiting = this.#waiting.filter(({ last }) => last <= this.#read);
    [this.#pageRead, this.#read] = [this.page, now];
  }

  /** Takes in one new picture of the shop, and gives the hovers that are now known to belong to a row. */
  look(list: ListNow, { now, rows, open, inView, plain }: Picture): Tie[] {
    // Before anything: a later description brings none back
    const listed = this.#listed;
    this.#waiting = this.#waiting.filter((hover) => !isOver(hover, now, listed));
    this.#see(list, now);
    this.#inPlain = plain;
    const read: Rows = new Map(rows.flatMap((row, i): [number, Row][] => (row ? [[i, row]] : []))), every = new Set(rows.keys());
    const unread = new Set([...every].filter((i) => !read.has(i))), dim = inView && without(every, inView);
    // The page is shorter than it seemed during a hover: covered empty places, or a row that nobody read went and those below it moved up
    const { page } = this, isTooLong = (hover: Hover): boolean => hover.page === page && hover.length > rows.length;
    this.#waiting = this.#waiting.filter((hover) => !isTooLong(hover));
    if (this.#hover && isTooLong(this.#hover)) this.#hover = null;
    // While the place of the list is not known, nothing read is kept, and a hover has only its own two pictures
    const before = page === null ? undefined : this.#known.get(page), known = new Map([...(before ?? []), ...read]);
    if (page !== null) this.#known.set(page, known);
    for (const hover of this.#waiting) if (hover.page === page) hover.reads(read);
    let last = this.#hover;
    this.#hover = null;
    this.#note(list, open, rows.length, read, unread);
    this.#follow(list, open, read);
    if (this.#old) last = null;
    if (open !== null && open !== "not seen") {
      // Else the list scrolled between the two
      const isSame = last !== null && sameSight(last.sight, open) && last.page === page && !differs(read, last.latest);
      const hover = isSame ? last! : new Hover(this.#tables, { sight: open, page, last: now, before: inOrder(before?.keys() ?? []), read, unread, length: rows.length, dim, plain });
      if (isSame) {
        hover.goesOn(now, read, unread, dim, plain);
        if (!this.#waiting.some((other) => other.equals(hover))) this.#waiting = [...this.#waiting, hover];
      }
      if (isOfTheList(hover, known)) this.#listed = now;
      this.#hover = hover;
    }
    const ties: Tie[] = [];
    this.#waiting = this.#waiting.filter((hover) => {
      // Rule 2: moved by the edge, the box does not say where the mouse is
      const found = isAtEdge(hover.sight) ? "no row" : hover.row();
      if (typeof found === "number") {
        const row = hover.rows.get(found), { numbers } = hover.sight;
        if (row && (hover.told?.row !== found || hover.told.sold !== row.sold)) {
          ties.push({ spot: hover.page === null ? null : { page: hover.page, row: found }, row, numbers, fits: fits(numbers, row.name, this.#tables) });
          hover.told = { row: found, sold: row.sold };
        }
      }
      return found === "waiting" && hover.page !== null;
    });
    this.#say(last);
    return ties;
  }

  /**
   * A page turned under the mouse leaves the old description for a moment: it belongs to no row until it is gone or says something else. One that was only not seen is not gone. A scroll bar that comes into view again with the
   * page that it showed last has turned none, if the box moved with the mouse and the row under it reads: so it is where the mouse goes to the right end of a row, and the box leaves the bar. Else it says nothing, as when a
   * window of the game closes. Where an edge has moved the box, the pointer can hide its dot, and it looks like none is open: such a one is gone after two pictures.
   */
  #follow(list: ListNow, open: Open, read: Rows): void {
    if (open === "not seen") return;
    if (open === null) {
      this.#without += 1;
      if (!this.#shownThen?.sight.atEdge || this.#without > 1) [this.#shownThen, this.#old, this.#turn] = [null, null, null];
      return;
    }
    const told = this.#toldPage(list), then = this.#shownThen, { page } = this;
    if (this.#old && !sameNumbers(this.#old, open.numbers)) [this.#old, this.#turn] = [null, null];
    else if (then && sameNumbers(then.sight.numbers, open.numbers)) {
      const isChanged = differs(read, then.rows), looked = [...lookedIn(open)], isTold = then.told.list === told.list && then.told.page === told.page;
      const cameOut = isMoved(then.sight, open) && looked.length > 0 && looked.every((i) => read.has(i)), bothKnown = then.page !== null && page !== null;
      if (!isChanged && cameOut && then.page === null && page !== null && isTold) {
        if (this.#turn === null && !this.#changed) this.#old = null;
      } else if (then.page !== page || isChanged) {
        this.#changed = isChanged || bothKnown || (this.#old !== null && this.#changed);
        // A bar that only began or ceased to read has turned no page. While it did not read, one can have been turned unseen
        if (bothKnown) this.#turn = "turned";
        else if (!isTold) this.#turn ??= "perhaps";
        [this.#old, this.#olds] = [open.numbers, 0];
      }
    }
    if (this.#old) this.#olds += 1;
    this.#shownThen = { sight: open, page, rows: read, told };
    this.#without = 0;
  }

  /** Keeps what `#say` asks for: what stays unread also with the mouse away, and whether the page is still the one of the bar's last reading. */
  #note(list: ListNow, open: Open, length: number, read: Rows, unread: Some): void {
    const { page } = this;
    if (open === null) {
      this.#bars = keepTwo(this.#bars, list.read);
      if (page !== null) {
        this.#bare.set(page, keepTwo(this.#bare.get(page) ?? [], unread));
        this.#plain.set(page, keepTwo(this.#plain.get(page) ?? [], this.#inPlain));
      }
    }
    if (list.read) [this.#length, this.#turned] = [length, false];
    else if (page === null && this.#pageRead !== null) this.#turned ||= length !== this.#length || differs(read, this.#known.get(this.#pageRead) ?? new Map());
  }

  /** The page whose rows can be under the mouse: the one shown, or, while that is not known, the one before, as far as no picture speaks against it. */
  #lastPage(): ShopPage | null { return this.page !== null || this.#turned ? this.page : this.#pageRead; }

  /** That page and the list it is of, to be compared with those of another picture. */
  #toldPage({ number }: ListNow): Told { return { list: number, page: this.#lastPage() }; }

  /** Whether the description in the last picture can be an old one, of another page, as far as `oneRow` knows. */
  perhapsTurned(): boolean { return this.#turn === "perhaps"; }

  /** Works out what can be said of the description in the last picture; `last` is the one in the picture before, unless that belongs to no row. It decides nothing. */
  #say(last: Hover | null): void {
    this.#sayNothing();
    const hover = this.#hover;
    if (!hover) return;
    const { numbers } = hover.sight, isOld = this.#old !== null;
    // The same item, though the mouse moved or the bar came into view
    const again = last !== null && last !== hover && sameNumbers(last.sight.numbers, numbers) ? last : null, moved = again && isMoved(again.sight, hover.sight) ? again : null;
    this.sure = hover.pairs.length > 0 || again !== null || isOld;
    if (!needsCheck(numbers, this.#tables)) return;
    // It belongs to no row until it is gone; for one picture the game shows it so itself
    const stays = isOld && this.#olds >= STAYS;
    if (stays && this.#canBeHere(hover)) this.why = this.#changed ? "list_changed" : this.#pageWhy();
    if (hover.pairs.length === 0 && !moved) {
      if (this.why === null) this.untold = stays ? "no_row_can_be_it" : "one_picture";
      return;
    }
    const found = isAtEdge(hover.sight) ? "no row" : hover.row();
    if (typeof found === "number") {
      const row = hover.rows.get(found);
      this.found = row ? { row, spot: hover.page === null ? null : { page: hover.page, row: found } } : null;
    }
    this.why = this.#whyOf(hover, found, moved ? both(hover.staysPlain(), moved.staysPlain()) : hover.staysPlain());
    if (moved && !this.#holdsAnywhere(this.why, hover, moved)) {
      this.why = (this.why !== null && this.why !== "edge") || (this.found !== null && hover.page !== null) ? "mouse_moved" : null;
    }
    if (this.why === null && this.found === null) this.untold = this.#canBeHere(hover) ? "row_never_seen" : "no_row_can_be_it";
  }

  /** Whether a reason holds wherever the mouse is on that row, since it has moved there from where `before` had it. */
  #holdsAnywhere(why: Why | null, hover: Hover, before: Hover): boolean {
    switch (why) {
      case "stats_unread": case "stats_unfit": case "hold_the_end": case "row_above": case "window_over": case "row_unreadable": case "page_unreadable": return true;
      case "edge": return isAtEdge(before.sight);
      case "row_covered": return this.waits(hover.sight.numbers, hover.onRows());
      default: return false;
    }
  }

  #knownOn(page: ShopPage | null): Rows | undefined { return page === null ? undefined : this.#known.get(page); }

  /** Whether a row at this place can be the item's, as the hover read it or as it was known before, as far as is known. */
  #canBe(hover: Hover, i: number): boolean {
    const row = hover.rows.get(i) ?? this.#knownOn(this.#lastPage())?.get(i);
    return !row || hover.canBe(row);
  }

  /** Whether a row in question can be the item's, as far as is known. */
  #canBeHere(hover: Hover): boolean { return [...hover.inQuestion()].some((i) => this.#canBe(hover, i)); }

  /** Why the page is not known: whether the bar did not read in the last two pictures without a description either. */
  #pageWhy(): Why { return this.#bars.length < 2 || this.#bars.includes(true) ? "page_unknown" : "page_unreadable"; }

  /** The rows that both of the last two pictures without a description have, of what was kept of this page; none when there were not two. */
  #inBoth(kept: LastTwo): Some {
    const page = this.#lastPage(), [one, two] = (page === null ? undefined : kept.get(page)) ?? [];
    return one && two ? both(one, two) : NONE;
  }

  /**
   * Why this hover makes no check, whatever is checked already (whoever has the checks knows that); null where no row in question can be the item's, as with a piece of the player's own inventory. What is wrong with the numbers
   * comes first: nothing done about the row would help then. Where the row, or the scroll bar, did not read in the last two pictures without a description either, it says so: to move the mouse away would do nothing. But of a
   * row that something may have covered then, or lies over now, it says nothing: mostly the player's own inventory lies over it, and the item is in there. `plain`: the unread rows that nothing lies over now.
   */
  #whyOf(hover: Hover, found: Found, plain: Some): Why | null {
    const { sight } = hover, { numbers } = sight, edge = isAtEdge(sight);
    const never = new Set([...this.#inBoth(this.#bare)].filter((i) => !hover.rows.has(i))), unreadable = both(both(never, this.#inBoth(this.#plain)), plain);
    const question = [...hover.inQuestion()], possible = question.filter((i) => (!never.has(i) || unreadable.has(i)) && this.#canBe(hover, i));
    if (possible.length === 0) return null;
    const asked = question.filter((i) => edge || hover.isClearAbove(i)), name = namedIn(numbers);
    if (!isRead(numbers)) return "stats_unread";
    if (name !== null && !fits(numbers, name, this.#tables)) return "stats_unfit";
    const left = possible.filter((i) => !never.has(i));
    if (left.length === 0) return "row_unreadable";
    const looked = hover.looked();
    if (!left.some((i) => asked.includes(i))) {
      const lately = hover.lately();
      if (left.every((i) => hover.windowShows(i, lately))) return "window_over";
      // Only where the hand is found: elsewhere, as in a browser's pictures, it is a cover like any other, and no place on the row would count
      const canMove = sight.exact && !isAtTheEnd(sight) && (!isOnText(sight) || !isApart(looked, hover.unread));
      return canMove && left.some((i) => hover.isClearAbove(i, true)) ? "hold_the_end" : "row_above";
    }
    if (edge) return "edge";
    if (found === "no row") return null;
    if (typeof found === "number") return hover.page === null ? this.#pageWhy() : null; // its check, if it has one, is of no slot
    const isPossible = (i: number): boolean => { const row = hover.rows.get(i); return row !== undefined && hover.canBe(row); };
    if (found === "not certain" || asked.some(isPossible)) return "row_unsure";
    if (!isApart(looked, never)) return isApart(looked, unreadable) ? null : "row_unsure";
    return hover.page === null ? this.#pageWhy() : "row_covered";
  }

  /** The description in the last picture, and the rows it can be of. */
  shown(): { readonly numbers: Numbers; readonly on: OnRows } | null { return this.#hover && { numbers: this.#hover.sight.numbers, on: this.#hover.onRows() }; }

  /** What the last picture showed of the hover, for a report. null without a description. */
  seen(): Seen | null {
    const hover = this.#hover;
    if (!hover) return null;
    const { sight, dim } = hover, numbered = (rows: Iterable<number>): number[] => [...rows].map((i) => i + 1);
    return {
      stats_read: isRead(sight.numbers), mouse: sight.exact ? "hand" : isAtEdge(sight) ? "edge" : "box", page: this.page === null ? null : String(this.page), rows_in_question: numbered(hover.inQuestion()),
      rows_not_read: numbered(hover.unread), rows_with_text_in_view: numbered([...sight.places.keys()].filter((i) => dim !== null && !dim.has(i))),
    };
  }

  /**
   * The one row that the description in the last picture can belong to, by all that was read on its page now or before, with its slot: for what is told alone. null where a row in question was never read, where two can be the
   * item's, where another window may lie there, or where the description is an old one (see `perhapsTurned` too). Where neither the name nor the numbers read, only a mouse on a single row says which it is.
   */
  oneRow(): At | null {
    const hover = this.#hover, page = this.#lastPage();
    if (!hover || page === null || this.#turn === "turned") return null;
    const { numbers } = hover.sight, hasName = namedIn(numbers) !== null, known = this.#known.get(page), rowAt = (i: number): Row | undefined => hover.latest.get(i) ?? known?.get(i);
    const asked = [...hover.inQuestion()], rows = asked.map(rowAt).filter((row) => row !== undefined);
    if (rows.length < asked.length || (hasName && !needsCheck(numbers, this.#tables))) return null;
    if (!hasName && !isRead(numbers) && hover.page === null) return null;
    const found = only(new Set(hasName || isRead(numbers) ? asked.filter((_, at) => hover.canBe(rows[at]!)) : asked));
    return found !== null && hover.isClearAbove(found) ? { row: rowAt(found)!, spot: { page, row: found } } : null;
  }

  /** The one place in question, for what is told alone. null as for `oneRow`, and where the page is not known. */
  #onePlace(): { readonly hover: Hover; readonly spot: Spot; readonly row: Row | undefined } | null {
    const hover = this.#hover;
    if (!hover || hover.page === null || this.#turn !== null) return null;
    const { page } = hover, found = only(hover.inQuestion());
    return found !== null && hover.isClearAbove(found) ? { hover, spot: { page, row: found }, row: this.#known.get(page)?.get(found) } : null;
  }

  /** The one row in question, with its slot, where the name did not read and the numbers are of no such piece: they speak against its check. */
  unfitRow(): At | null {
    const one = this.#onePlace();
    if (!one?.row) return null;
    const { hover, spot, row } = one, { numbers } = hover.sight;
    return namedIn(numbers) === null && isRead(numbers) && !hover.canBe(row) ? { row, spot } : null;
  }

  /** The one slot in question, where its row was never read here and the page is known: for what is told alone. */
  unreadSlot(): Spot | null {
    const one = this.#onePlace();
    return one && !one.row ? one.spot : null;
  }

  /** The row read last in this slot, or null. */
  rowAt({ page, row }: Spot): Row | null { return this.#known.get(page)?.get(row) ?? null; }

  /** Whether a hover with these numbers over these rows waits for one of them to be read. */
  waits(numbers: Numbers, on: OnRows): boolean { return this.#waiting.some((hover) => sameNumbers(hover.sight.numbers, numbers) && sameOnRows(hover.onRows(), on)); }

  /** The rows known here, with their slots, that the description in the last picture can belong to; while the page is not known, those of the one before. */
  concerned(): At[] {
    const hover = this.#hover, page = this.#lastPage(), known = this.#knownOn(page);
    if (!hover || page === null || !known) return [];
    return [...hover.inQuestion()].flatMap((i) => { const row = known.get(i); return row && hover.canBe(row) ? [{ row, spot: { page, row: i } }] : []; });
  }
}
