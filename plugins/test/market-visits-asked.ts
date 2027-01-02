// Turns the questions of an answer book on visits, and on looks at shops without a name, into calls of the Market Analyzer, and what it says into the book's form. It is the counterpart of rust/market/src/proof.rs and
// proof/visited.rs, whose order of fields it has. The questions are those of the book `market-visits-now`, and those by chance of `cargo dev market-questions visits`.
import { type OneLook, Looks } from "../market_analyzer/looks.js";
import { type Row, type Sale, type Look, lookOf, rowText } from "../market_analyzer/rows.js";
import type { Sight } from "../market_analyzer/slot-sales.js";
import { Counted } from "../market_analyzer/small.js";
import { type Moment, type Visit, own } from "../market_analyzer/visit.js";
import { type Context, type Shop, type VisitRecord, Visits, compare, soldSince, stockOf } from "../market_analyzer/visits.js";
import { compareTexts } from "../market_analyzer/ordered.js";
import type { Book, Fields, Line, Playing } from "./market-book.js";
import { bySpot, checksStep, sorted, toldChecks, toldSpot } from "./market-checks-asked.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { type InBook, type Json, rowFrom, sightFrom, toldKind, toldList, toldPicture, toldRow, toldWaiting } from "./market-listed-asked.js";

/** What a function or a step of the book is given. Each answer below says itself which form it takes. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Given = any;

// --- Out of the book ---

type CountedInBook = readonly (readonly [row: InBook, times: number])[];
type ShopInBook = readonly [seller: string, server: string | null];
interface RecordInBook { rows: CountedInBook; sight: Parameters<typeof sightFrom>[0]; by_places: boolean }

const countedFrom = (rows: CountedInBook): Counted<Row> => new Counted<Row>(rowText, rows.map(([row, times]) => [rowFrom(row), times]));
const shopsFrom = (shops: readonly ShopInBook[]): Shop[] => shops.map(([seller, server]) => ({ seller, server }));
const recordFrom = (record: RecordInBook | null): VisitRecord | null => record && { rows: countedFrom(record.rows), sight: sightFrom(record.sight), byPlaces: record.by_places };
export const momentFrom = ({ now, picture }: Given): Moment => ({ now, picture: picture ?? null });
export const contextFrom = ({ server, channel, map, character }: Given): Context => ({ server: server ?? null, channel: channel ?? null, map: map ?? null, character: character ?? null });
export const shopFrom = (value: unknown): Look | null => (typeof value === "object" && value !== null ? lookOf(value) : null);

// --- Into the book's form ---

const toldCounted = (rows: Counted<Row>): Json => rows.entries().map(([row, times]) => [toldRow(row), times]);
const toldSales = (sales: readonly Sale[]): Json => sales.map(({ name, id, category, each, items, time }) => [name, id, category, each, items, time]);
const toldSight = ({ places, pages }: Sight): Json => ({ places: [...places].map(([number, place]) => [number, place && [...toldKind(place.kind), place.count, place.sold, place.whole]]), pages });

/** What a stored visit saw, as `market-store` tells it. */
export const toldRecord = (record: VisitRecord | null): Json => record && { rows: toldCounted(record.rows), ...(toldSight(record.sight) as Record<string, Json>), by_places: record.byPlaces };

/** All that a visit says, and all that it keeps. */
function toldVisit(visit: Visit): Record<string, Json> {
  return {
    seller: visit.seller, title: visit.title, server: visit.server, channel: visit.channel, map: visit.map, started: visit.started, seen: visit.seen,
    rows: toldCounted(visit.rows),
    unsure: [...visit.unsure].sort((one, other) => compareTexts(one.name, other.name) || one.each - other.each).map(({ name, each }) => [name, each]),
    written: Number.isFinite(visit.written) ? visit.written : null,
    player: visit.player,
    top: toldPicture(visit.top), held: toldWaiting(visit.held), earlier: toldWaiting(visit.earlier),
    last: toldCounted(visit.last),
    stacks: visit.stacks.map(({ first, newest }) => [toldRow(first), toldRow(newest)]),
    order: visit.order.map(toldRow),
    together: visit.together.entries().map(([kind, times]) => [toldKind(kind), times]),
    parted: visit.parted, compared: visit.compared, began: visit.began, length: visit.length, taken: visit.taken, recorded: visit.recorded, stocking: visit.stocking, opened: visit.opened,
    orange: visit.orange, missed: visit.missed, unread: visit.unread,
    stocked: bySpot(visit.stocked, toldRow),
    listed: toldList(visit.listed),
    certain: toldPicture(visit.certain),
    sold: toldSales(visit.seenSold()),
    watched: visit.watched.pages.map(([at, taken, read]) => [at, toldPicture(taken), toldPicture(read)]),
    places: [...visit.places()].map(([number, [spot, row, counted]]) => [number, toldSpot(spot), row && toldRow(row), counted]),
    sight: toldSight(visit.sight()),
    checks: toldChecks(visit.checks),
  };
}

const toldLook = ({ title, server, channel, map, started, seen, rows, number }: OneLook): Record<string, Json> => ({ title, server, channel, map, started, seen, rows: toldCounted(rows), number });

// --- Runs ---

/** Things by the number under which the book first tells of them. */
export class Numbered<T> {
  readonly #all: T[] = [];

  numberOf(one: T): number {
    const at = this.#all.indexOf(one);
    return at < 0 ? this.#all.push(one) - 1 : at;
  }

  at(number: number): T | undefined { return this.#all[number]; }

  /** The one that a step names. */
  get(number: number): T {
    const one = this.#all[number];
    if (one === undefined) throw new Error(`nothing has the number ${number}`);
    return one;
  }
}

/** A run `visits`. */
export function visitsRun(): Playing {
  const visits = new Visits(LEAFPEEK), all = new Numbered<Visit>();
  const open = (): number | null => visits.open && all.numberOf(visits.open);
  const does: Readonly<Record<string, (line: Given) => readonly Visit[] | void>> = {
    still: (line) => visits.still(momentFrom(line)),
    told: ({ stocked }) => visits.told(shopsFrom(stocked)),
    told_late: ({ stocked, waiting }) => visits.toldLate(shopsFrom(stocked), (waiting as number[]).map((number) => all.get(number))),
    place: ({ server, channel, since }) => visits.place(server, channel, since),
  };
  const set = (visit: Visit, { started, seen }: Given): Fields => {
    if (started !== undefined) visit.started = started;
    if (seen !== undefined) visit.seen = seen;
    return {};
  };
  return {
    step(line) {
      const { do: what, value, context, known, parted, visit: number, record } = line as Given, step = does[what];
      if (what === "see") {
        visits.parted = parted;
        const out = visits.see(shopFrom(value), contextFrom(context), momentFrom(line), () => known as string[]).map(([visit, ended]) => [all.numberOf(visit), ended]);
        return { out, open: open() };
      }
      if (step) {
        const found = (step(line) ?? []).map((visit) => all.numberOf(visit));
        open();
        return { found, stocked: sorted(visits.stocked.map(({ seller, server }) => [seller, server])) };
      }
      const visit = all.get(number);
      if (what === "set") return set(visit, line);
      if (what === "sold since") return { found: toldSales(soldSince(recordFrom(record), visit)) }; // no book has this one
      const gave = checksStep(visit.checks, line);
      if (!gave) throw new Error(`visits have no step ${String(what)}`);
      return gave;
    },
    told: (number) => { const visit = all.at(number); return visit && toldVisit(visit); },
  };
}

/** A run `looks`, which no book has. */
export function looksRun(): Playing {
  const looks = new Looks(), all = new Numbered<OneLook>();
  return {
    step(line) {
      const { do: what, value, context, look, number } = line as Given;
      let out: OneLook | null = null;
      if (what === "see") out = looks.see(shopFrom(value), contextFrom(context), momentFrom(line));
      else if (what === "end") out = looks.end();
      else if (what === "stored") all.get(look).number = number;
      else throw new Error(`looks have no step ${String(what)}`);
      return { out: out && all.numberOf(out), recorded: looks.isRecorded, title: looks.title };
    },
    told: (number) => { const look = all.at(number); return look && toldLook(look); },
  };
}

// --- Functions ---

/** What answers each function: of the book `market-visits-now` the first, and by chance all of them. */
export const ANSWERS: Readonly<Record<string, (given: Given) => Json>> = {
  compare: ({ previous, now, unsure }) => {
    const { sales, was } = compare(previous && countedFrom(previous), countedFrom(now), (unsure as [string, number][]).map(([name, each]) => ({ name, each })));
    return [toldSales(sales), was.entries().map(([{ name, each }, before]) => [name, each, before])];
  },
  // No book asks these
  own: ({ seller, player }) => own(seller, player),
  stock_of: ({ rows, name, each }) => stockOf(countedFrom(rows), { name, each }),
};

// --- What two programs on one file needed ---

/**
 * The book without what only two LeafPeeks on one database need, which the new version does not have: when the own shop was last known to be stocked (`shut`), when the first part of its evening began (`first`), and the runs in which the other one saw something sold before (the
 * step `seen before`). `shut`: how many answers had the first of these, and `first` the second. `without`: the names of those runs.
 */
export function ofOneProgram(book: Book): { book: Book; shut: number; first: number; without: string[] } {
  const isOfTwo = new Set<unknown>();
  let run: unknown, shut = 0, first = 0;
  for (const { line } of book.lines) {
    if (line.run !== undefined || line.function !== undefined) ({ run } = line);
    if (line.do === "seen before") isOfTwo.add(run);
  }
  const lines: Line[] = [];
  run = undefined;
  for (const { number, line } of book.lines) {
    if (line.run !== undefined || line.function !== undefined) ({ run } = line);
    if (run !== undefined && isOfTwo.has(run)) continue;
    const then = line.then as { visits?: Record<string, Fields> } | undefined;
    if (!then?.visits) lines.push({ number, line });
    else {
      const visits = Object.entries(then.visits).map(([visit, { shut: when, first: began, ...others }]) => { shut += when === undefined ? 0 : 1; first += began === undefined ? 0 : 1; return [visit, others] as const; });
      lines.push({ number, line: { ...line, then: { ...then, visits: Object.fromEntries(visits) } } });
    }
  }
  return { book: { name: book.name, lines }, shut, first, without: [...isOfTwo].map(String) };
}
