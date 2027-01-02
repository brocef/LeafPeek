// Turns the questions of an answer book on checks of equipment and on price groups into calls of the Market Analyzer, and what it says into the book's form. It is the counterpart of rust/market/src/proof.rs and
// proof/checked.rs, whose order of fields it has. The questions are those of the book `market-visits-now`, and those by chance of `cargo dev market-questions checks`.
import type { EquipmentTable, ShopPage } from "@leafpeek/plugin-kit";
import { type Check, Checks, type Key, type Known, type Sight, type Stat, moves, needsHover, sameCheck, samePage, showsTheSame } from "../market_analyzer/checks.js";
import { type Group, average, compareGroups, full, groupOf, isAverage, misfit, named, pieceOf, sameGroup, short, variation } from "../market_analyzer/groups.js";
import { type Earlier, type Origins, type Piece, Pieces, type Shown, type Slots, bySlot, changed, follow, origins, pieceIn, sameEarlier, samePiece, seenThen, takenOver, ways } from "../market_analyzer/later.js";
import { Keyed, compareTexts } from "../market_analyzer/ordered.js";
import { type Row, rowText } from "../market_analyzer/rows.js";
import { type Kind, kindText } from "../market_analyzer/slot-sales.js";
import { Counted } from "../market_analyzer/small.js";
import { type Spot, comparePages } from "../market_analyzer/spot.js";
import type { Fields, Playing } from "./market-book.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { type InBook, type Json, type KindInBook, pictureFrom, rowFrom, sightFrom, sign, toldKind, toldRow } from "./market-listed-asked.js";

/** What a function or a step of the book is given. Each answer below says itself which form it takes. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Given = any;

// --- Out of the book ---

type SpotInBook = readonly [page: string, row: number];
type KeyInBook = readonly [...KindInBook, sold: boolean];
type CheckInBook = readonly [
  name: string, id: number | null, price: number, perBundle: number, stats: readonly Stat[], slots: number, improved: number | null, gender: string | null, type: string | null, read: number, sold: boolean,
  ended: number | null, spot: SpotInBook | null, soldHere: boolean,
];
type PieceInBook = readonly [...KindInBook, read: number, stats: readonly Stat[], slots: number];
type ShownInBook = readonly [what: KeyInBook | null, certain: boolean, check: CheckInBook | null];
type SlotInBook = readonly [slot: number, ...ShownInBook];
type GroupInBook = readonly [name: string, kind: number, totals: Group["totals"], left: number];
interface EarlierInBook { slots: SlotInBook[]; loose: CheckInBook[]; listings: (readonly [...KindInBook, rows: number])[]; ended: PieceInBook[]; sold: PieceInBook[]; pages: number | null; gives: boolean }

const pageFrom = (page: string): ShopPage => (page === "top" || page === "bottom" ? page : Number(page));
const spotFrom = (spot: SpotInBook | null | undefined): Spot | null => (spot ? { page: pageFrom(spot[0]), row: spot[1] } : null);
const keyFrom = ([name, price, bundle, sold]: KeyInBook): Key => ({ kind: { name, price, bundle }, sold });
const pieceFrom = ([name, price, bundle, read, stats, slots]: PieceInBook): Piece => ({ kind: { name, price, bundle }, read, stats, slots });
const groupFrom = ([name, kind, totals, left]: GroupInBook): Group => ({ name, kind, totals, left });
const shownFrom = ([what, certain, check]: ShownInBook): Shown => ({ what: what && keyFrom(what), certain, check: check && checkFrom(check) });
const slotsFrom = (slots: readonly SlotInBook[]): Slots => bySlot(slots.map(([slot, ...shown]) => [slot, shownFrom(shown)]));

const checkFrom = ([name, id, price, perBundle, stats, slots, improved, gender, typeShown, read, sold, ended, spot, soldHere]: CheckInBook): Check =>
  ({ name, id, price, perBundle, stats, slots, improved, gender, typeShown, read, sold, ended, spot: spotFrom(spot), soldHere });

const earlierFrom = ({ slots, loose, listings, ended, sold, pages, gives }: EarlierInBook): Earlier => ({
  slots: slotsFrom(slots), loose: loose.map(checkFrom), listings: new Keyed<Kind, number>(kindText, listings.map(([name, price, bundle, rows]) => [{ name, price, bundle }, rows])),
  ended: new Pieces(ended.map(pieceFrom)), sold: new Pieces(sold.map(pieceFrom)), pages, gives,
});

// --- Into the book's form ---

/** As the book has a list whose order says nothing: by the texts of its entries. In them a letter beyond ASCII is written as its number, and a number without an end stands without quotation marks. */
export const sorted = (them: readonly Json[]): Json => {
  const text = (one: Json): string =>
    JSON.stringify(one, (_, its: unknown) => (typeof its === "number" && !Number.isFinite(its) ? `\0${its}` : its)).replace(/"\\u0000(-?Infinity)"/g, "$1").replace(/[^\0-\x7f]/g, (unit) => `\\u${unit.charCodeAt(0).toString(16).padStart(4, "0")}`);
  return [...them].sort((one, other) => compareTexts(text(one), text(other)));
};
const toldPage = (page: ShopPage): string => String(page);
export const toldSpot = (spot: Spot | null): Json => spot && [toldPage(spot.page), spot.row];
const toldKey = ({ kind, sold }: Key): readonly Json[] => [...toldKind(kind), sold];
export const toldCheck = (check: Check | null): Json => check && [
  check.name, check.id, check.price, check.perBundle, check.stats, check.slots, check.improved, check.gender, check.typeShown, check.read, check.sold, check.ended, toldSpot(check.spot), check.soldHere,
];
const toldShown = ({ what, certain, check }: Shown): readonly Json[] => [what && toldKey(what), certain, toldCheck(check)];
const toldPieces = (pieces: Pieces): Json => sorted(pieces.all().map(({ kind, read, stats, slots }) => [...toldKind(kind), read, stats, slots]));
const toldGroup = (group: Group | null): Json => group && [group.name, group.kind, group.totals, group.left];
const toldOrigins = (found: Origins): Json => [...found].map(([slot, from]) => [slot, [...from].sort((one, other) => one - other)]);
export const bySpot = <V>(them: Keyed<Spot, V>, form: (one: V) => Json): Json => them.entries().map(([spot, one]) => [toldSpot(spot), form(one)]);
const byPage = <V>(them: ReadonlyMap<ShopPage, V>, form: (one: V) => Json): Json => [...them].sort(([one], [other]) => comparePages(one, other)).map(([page, one]) => [toldPage(page), form(one)]);
const maybeRow = (row: Row | null): Json => row && toldRow(row);

export const toldEarlier = ({ slots, loose, listings, ended, sold, pages, gives }: Earlier): Json => ({
  slots: [...slots].map(([slot, shown]) => [slot, ...toldShown(shown)]), loose: loose.map(toldCheck), listings: listings.entries().map(([kind, rows]) => [...toldKind(kind), rows]), ended: toldPieces(ended), sold: toldPieces(sold),
  pages, gives,
});
const toldSight = ({ at, earlier }: Sight): Json => [bySpot(at, toldShown), toldEarlier(earlier)];

const toldKnown = ({ held, tried, seen, rows, gone, last, firm }: Known): { readonly [name: string]: Json } => ({
  held: held.map(toldCheck),
  tried: sorted(tried.map(([spot, key]) => [toldSpot(spot), ...toldKey(key)])),
  seen: bySpot(seen, toldKey),
  rows: bySpot(rows, ({ row, when }) => [maybeRow(row), when]),
  gone: sorted(gone.map(toldCheck)),
  last: bySpot(last, toldRow),
  firm: bySpot(firm, ({ row, counted }) => [toldRow(row), counted]),
});

/** All that the checks of a visit say, and all that they keep. */
export function toldChecks(checks: Checks): Record<string, Json> {
  const slots = checks.slots();
  return {
    ...toldKnown(checks.now),
    sure: toldKnown(checks.sure),
    first: byPage(checks.first, (when) => when),
    sold_at: sorted(checks.soldAt.entries().map(([{ page, row }, when]) => [toldPage(page), row, when])),
    once: sorted(checks.once.keys().map(toldSpot)),
    page: checks.page === null ? null : toldPage(checks.page),
    lengths: byPage(checks.lengths, (length) => length),
    maybe: byPage(checks.maybe, (gone) => [...gone].sort((one, other) => one - other)),
    pages: checks.pages, top_gone: checks.topGone, many: checks.many, count: checks.count, number: checks.number, apart: checks.apart, bar: checks.bar,
    over: bySpot(checks.over, toldCheck),
    sights: checks.sights.map(toldSight),
    others: checks.others,
    last_sight: checks.last && toldSight(checks.last),
    slots: slots.map(({ number, certain, row, when, check }) => [number, certain, maybeRow(row), when, toldCheck(check)]),
    last_slot: checks.lastSlot(),
    surely: [...checks.firm()].map(([number, [spot, firm]]) => [number, toldSpot(spot), firm && [toldRow(firm.row), firm.counted]]),
    states: slots.flatMap(({ row, spot }) => (row ? [[toldRow(row), checks.state(row, spot), toldCheck(checks.held(row, spot)), toldCheck(checks.held(row, null))]] : [])),
  };
}

// --- Runs ---

/** What the fields of the object do not say: asked with these rows, places, names and another sight. */
function asked(checks: Checks, { rows, spots, names, sight }: Given): Json {
  const places = (spots as (SpotInBook | null)[]).map(spotFrom), read = pictureFrom(rows).filter((row) => row !== null);
  return {
    all: checks.all().map(toldCheck),
    numbers: checks.all().map((check) => checks.slot(check)),
    own: checks.own().length,
    certain: checks.certain(),
    empty: checks.isEmpty(),
    one_named: (names as string[]).map((name) => checks.oneNamed((its) => its === name)),
    held: read.flatMap((row) => places.map((spot) => [checks.state(row, spot), toldCheck(checks.held(row, spot))])),
    last_read: bySpot(checks.lastRead(), ({ row, when }) => [toldRow(row), when]),
    doubtful: [...checks.doubtful(sightFrom(sight))].sort(comparePages).map(toldPage),
  };
}

/** What each step asks of the checks of a visit: those of a run `checks`, and those of a visit in a run `visits`. */
const STEPS: Readonly<Record<string, (its: Checks, line: Given) => Fields | void>> = {
  earlier: (its, { earlier, asked: isAsked }) => {
    its.earlier = (earlier as EarlierInBook[]).map(earlierFrom);
    if (!isAsked) its.asked = null;
  },
  "ask again": (its) => { its.asked = null; },
  look: (its, { rows, whole, spots, now, page, pages, number, followed, taken }) =>
    its.see({ rows: pictureFrom(rows), whole, spots: (spots as (SpotInBook | null)[]).map(spotFrom), now, page: page === null ? null : pageFrom(page), pages, number, followed, taken }),
  add: (its, { check }) => its.add(checkFrom(check)),
  tried: (its, { row, spot }) => its.tried(rowFrom(row), spotFrom(spot)),
  follow: (its, { now }) => follow(its, now),
  seen_then: (its, { spot, fits }) => ({ found: toldCheck(seenThen(its, spotFrom(spot)!, () => fits ?? true)) }),
  // No book has these
  ask: (its, line) => ({ found: asked(its, line) }),
  opened: (its) => its.opened(),
  hold: (its, { rows }) => its.hold((rows as [SpotInBook, InBook][]).map(([spot, row]) => [spotFrom(spot)!, rowFrom(row)])),
  together: (its) => its.together(),
  "top now": (its, { rows, in_place }) => its.topNow(pictureFrom(rows), in_place),
  before: (its, { listed, began }) => its.before(new Counted<Row>(rowText, (listed as [InBook, number][]).map(([row, times]) => [rowFrom(row), times])), began),
};

/** Does a step with these checks, and gives what came of it; null where checks have no such step. */
export function checksStep(checks: Checks, line: Fields): Fields | null {
  const step = STEPS[String(line.do)];
  return step ? step(checks, line) ?? {} : null;
}

/** A run `checks`. The book tells of the checks as visit 0. After "next part" that is the new part, and visit 1 the one before it. */
export function checksRun(): Playing {
  let checks = new Checks(LEAFPEEK), part: Checks | null = null;
  return {
    step(line) {
      const { do: what, began, counts } = line as Given;
      if (what === "next part") [part, checks] = [checks, checks.nextPart()];
      else if (what === "part from") checks.partFrom(part!, began, counts);
      else {
        const its = line.part === true ? part : checks, gave = its && checksStep(its, line);
        if (!gave) throw new Error(`checks have no step ${String(what)}`);
        return gave;
      }
      return {};
    },
    told: (visit) => { const its = visit === 0 ? checks : visit === 1 ? part : null; return its ? { ...toldChecks(its) } : undefined; },
  };
}

// --- Functions ---

/** In the order in which they are found. */
const toldMoves = ({ before, length, rows, maybe }: Given): number[][][] =>
  moves(new Map((before as [number, ...KeyInBook][]).map(([k, ...key]) => [k, keyFrom(key)])), length, pictureFrom(rows), new Set(maybe as number[])).map((way) => [...way].map(([k, now]) => [k, now]));

/** What answers each function: of the book `market-visits-now` the first thirteen, and by chance all of them. */
export const answers = (equipment: EquipmentTable): Readonly<Record<string, (given: Given) => Json>> => ({
  same_page: ({ now, then }) => samePage(pictureFrom(now), pictureFrom(then)),
  moves: (given) => {
    const order = (one: readonly number[][], other: readonly number[][]): number => {
      for (const [at, [k = 0, now = 0]] of one.entries()) {
        const its = other[at];
        if (!its) return 1;
        if (k !== its[0] || now !== its[1]) return k - its[0]! || now - its[1]!;
      }
      return one.length - other.length;
    };
    return toldMoves(given).sort(order);
  },
  changed: ({ then, now }) => changed(then && shownFrom(then), now && shownFrom(now)),
  ways: ({ before, now, total, most }) => { const found = ways(slotsFrom(before), slotsFrom(now), total, most); return found && [found[0], toldOrigins(found[1])]; },
  origins: ({ earlier, now, total, pages }) => { const found = origins(earlierFrom(earlier), slotsFrom(now), total, pages); return found && toldOrigins(found); },
  taken_over: ({ earlier, now, total, own, pages }) => {
    const found = takenOver((earlier as EarlierInBook[]).map(earlierFrom), slotsFrom(now), total, new Pieces((own as PieceInBook[]).map(pieceFrom)), pages, equipment);
    return [...bySlot(found)].map(([slot, check]) => [slot, toldCheck(check)]);
  },
  misfit: ({ record, stats, left }) => misfit(equipment.byId(record)!, stats, left),
  group_of: ({ name, check }) => toldGroup(groupOf(name, checkFrom(check), equipment)),
  average: ({ name, kind }) => toldGroup(average(name, kind, equipment)),
  named: ({ group }) => named(groupFrom(group), equipment),
  short: ({ group }) => short(groupFrom(group), equipment),
  full: ({ group }) => full(groupFrom(group), equipment),
  needing_a_hover: ({ names }) => (names as string[]).filter((name) => needsHover(name, equipment)),
  // No book asks these
  moves_in_order: toldMoves, // the book has the ways of `moves` sorted
  two_checks: ({ one: first, other: second }) => {
    const [one, other] = [checkFrom(first), checkFrom(second)], isSame = samePiece(pieceIn(one), pieceIn(other));
    if (Pieces.of([one]).has(pieceIn(other)) !== isSame) throw new Error("samePiece and Pieces say different things");
    return [showsTheSame(one, other), sameCheck(one, other), isSame];
  },
  two_visits: ({ one: first, other: second }) => {
    const [one, other] = [earlierFrom(first), earlierFrom(second)];
    return [sameEarlier(one, other), one.ended.equals(other.ended), one.sold.equals(other.sold)];
  },
  piece: ({ name, check }) => pieceOf(name, checkFrom(check), equipment)?.id ?? null,
  variation: ({ standards }) => (standards as number[]).map(variation),
  groups: ({ groups }) => {
    const all = (groups as GroupInBook[]).map(groupFrom);
    return [all.map((group) => isAverage(group, equipment)), all.map((one) => all.map((other) => [sign(compareGroups(one, other, equipment)), sameGroup(one, other)]))];
  },
});

// Step 4b asks in the same form
export { type CheckInBook, type SpotInBook, checkFrom, pageFrom, spotFrom };
