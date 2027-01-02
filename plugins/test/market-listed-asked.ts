// Turns the questions of an answer book on a shop's list into calls of the Market Analyzer, and what it says into the book's form. It is the counterpart of rust/market/src/proof.rs and proof/listed.rs, whose order of fields
// it has. The questions are those of the book `market-visits-now`, and those by chance of `cargo dev market-questions`.
import type { ItemsTable } from "@leafpeek/plugin-kit";
import { Counts, type Times } from "../market_analyzer/counts.js";
import { Dates, type Visited, sameShop } from "../market_analyzer/dates.js";
import { type Field, compareFields, divided } from "../market_analyzer/field.js";
import { type ByName, type Name, Names, idOf } from "../market_analyzer/names.js";
import { compareTexts } from "../market_analyzer/ordered.js";
import { type Point, type RowPlace, lookedAt, pair, showsName, unreadPlace } from "../market_analyzer/pairing.js";
import { type Picture, Waiting, changeOf, confirmed, filled, isNews, placesOf, rowsMovedUp } from "../market_analyzer/pictures.js";
import { type Row, bundleOf, compareLeft, eachOf, itemsOf, kindOf, lookOf, noMoreLeft, ofOneKind, pageIn, readIn, rowText, sameRow, showsAs } from "../market_analyzer/rows.js";
import { leftOut, sellersShop, titledShop } from "../market_analyzer/shops.js";
import { type ByKind, type Kind, type Place, type Sight, canBeRows, canBeSlot, mostSold, soldBetween, storedPages } from "../market_analyzer/slot-sales.js";
import { Counted } from "../market_analyzer/small.js";
import { type Piece, Seen, sales } from "../market_analyzer/sold.js";
import { SpotPrices } from "../market_analyzer/spot-price.js";
import { isWholeStack } from "../market_analyzer/stacks.js";
import { Listed, type Listings, type Page } from "../market_analyzer/stocking.js";
import { Worlds, countsFor } from "../market_analyzer/worlds.js";

export type Json = null | boolean | number | string | readonly Json[] | { readonly [name: string]: Json };
/** What a function of the book is given. Each answer below says itself which form it takes. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Given = any;

// --- Out of the book ---

export type InBook = readonly [name: string, id: number | null, category: string, price: number, perBundle: number, count: number, sold: boolean];
export type KindInBook = readonly [name: string, price: number, bundle: number];
type PlaceInBook = readonly [...KindInBook, count: number | null, sold: boolean, whole: boolean];
type SoldInBook = readonly [name: string, each: number, items: number];
type PieceInBook = readonly [price: number, bundle: number, stats: string, left: number, read: number];

export const rowFrom = ([name, id, category, price, perBundle, count, sold]: InBook): Row => ({ name, id, category, price, perBundle, count, sold });
export const pictureFrom = (rows: readonly (InBook | null)[]): Picture => rows.map((row) => row && rowFrom(row));
const someFrom = (rows: readonly (InBook | null)[] | null): Picture | null => rows && pictureFrom(rows);
export const kindFrom = ([name, price, bundle]: KindInBook): Kind => ({ name, price, bundle });

export const sightFrom = ({ places, pages }: { places: readonly (readonly [number, PlaceInBook | null])[]; pages: number | null }): Sight => ({
  places: new Map(places.map(([number, its]): [number, Place | null] => [number, its && { kind: kindFrom([its[0], its[1], its[2]]), count: its[3], sold: its[4], whole: its[5] }])),
  pages,
});

const pieceFrom = ([price, bundle, stats, left, read]: PieceInBook): Piece => ({ priced: { price, bundle }, stats, left, read });

interface SeenInBook {
  sold: readonly (readonly [number, number, number])[];
  checks: readonly (readonly [PieceInBook, sold: boolean, ended: boolean])[];
  places: readonly (readonly [check: number, slot: number])[];
  slots: readonly (readonly [slot: number, price: number, bundle: number, sold: boolean])[];
  last: number;
  read: number;
  certain: boolean;
}

function seenFrom({ sold, checks, places, slots, last, read, certain }: SeenInBook): Seen {
  const seen = Object.assign(new Seen(), { last, read, certain });
  for (const [price, bundle, rows] of sold) seen.sold.set({ price, bundle }, rows);
  for (const [piece, isSold, ended] of checks) seen.checks.set(pieceFrom(piece), { sold: isSold, ended });
  for (const [check, slot] of places) seen.places.set(pieceFrom(checks[check]![0]), slot);
  for (const [slot, price, bundle, isSold] of slots) seen.slots.set(slot, { priced: { price, bundle }, sold: isSold });
  return seen;
}

const visitedFrom = (visits: readonly (readonly [number: number, title: string | null, map: string | null, started: number, seen: number])[]): Visited[] =>
  visits.map(([number, title, map, started, seen]) => ({ number, title, map, started, seen }));

const countsFrom = (sold: readonly SoldInBook[]): Counts => {
  const found = new Counts();
  for (const [name, each, items] of sold) found.add({ name, each }, items);
  return found;
};

type NameInBook = readonly [name: string, low: Field, high: Field, category: Field, seen: number, records: number, rows: number];
const byNameFrom = (names: readonly NameInBook[]): ByName => new Map(names.map(([name, low, high, category, seen, records, rows]): [string, Name] => [name, { low, high, category, seen, records, rows }]));

// --- Into the book's form ---

export const toldRow = ({ name, id, category, price, perBundle, count, sold }: Row): Json => [name, id, category, price, perBundle, count, sold];
export const toldPicture = (picture: Picture | null): Json => picture && picture.map((row) => row && toldRow(row));
const toldPage = (page: Page | null): Json => page && [page.first, page.last, page.position];
export const toldKind = ({ name, price, bundle }: Kind): readonly [string, number, number] => [name, price, bundle];
const toldByKind = (sold: ByKind | null): Json => sold && sold.map(([kind, times]) => [...toldKind(kind), times]);
export const toldWaiting = (waiting: Waiting | null): Json => waiting && { rows: toldPicture(waiting.rows), since: waiting.since };
const toldTimes = (times: readonly Times[]): Json => times.map(([{ name, each }, items]) => [name, each, items]);
const toldCounts = (counts: Counts | null): Json => counts && toldTimes(counts.entries());
const toldCounted = (counted: Counted<string>): Json => counted.entries().map(([one, times]) => [one, times]);
export const sign = (order: number): number => Math.sign(order) + 0;

/** All that the list of the own shop says. */
export function toldList(listed: Listed): Record<string, Json> {
  const listings = (rows: Listings | null): Json => rows && rows.map((listing) => listing && [toldRow(listing.row), listing.twice]);
  return {
    rows: listings(listed.rows),
    pages: listed.pages.map(([position, rows]) => [position, listings(rows)]),
    page: toldPage(listed.page),
    ends: listed.ends,
    between: listed.between,
    known: toldPicture(listed.known()),
    certain: listed.certain(),
  };
}

// --- Functions ---

const CHANGES = { same: "same", "in place": "changed in place", otherwise: "changed otherwise" } as const;

function aboutCounts({ one: first, other: second, text }: Given): Json {
  const [one, other] = [countsFrom(first), countsFrom(second)];
  const sold = Counts.sold([...one.entries(), ...other.entries()].map(([{ name, each }, items]) => ({ name, id: null, category: "", each, items, time: null })));
  return {
    sold: toldCounts(sold),
    most: toldCounts(one.most(other)),
    and: toldCounts(one.and(other)),
    less: toldCounts(one.less(other)),
    left: toldCounts(one.left()),
    sorted: toldTimes(one.sorted()),
    equal: one.equals(other),
    empty: one.left().isEmpty,
    again: toldCounts(Counts.read(one.written())),
    read: toldCounts(Counts.read(text)),
  };
}

const asText = (text: string): string => text;

function aboutCounted({ steps }: Given): Json {
  const counted = new Counted(asText);
  let before = new Counted(asText);
  return (steps as [string, string, number][]).map(([what, one, times]) => {
    if (what === "add") counted.add(one, times);
    else if (what === "set") counted.set(one, times);
    else if (what === "at least") counted.atLeast(one, times);
    else if (what === "retain") counted.retain((_, count) => count >= times);
    else if (what === "without") counted.retain((other) => other !== one);
    else if (what === "keep") before = new Counted(asText, counted.entries());
    else counted.clear();
    const elements = Counted.of(asText, counted.elements());
    return [toldCounted(counted), toldCounted(counted.common(before)), toldCounted(elements), counted.equals(before), elements.equals(counted)];
  });
}

function aboutNames({ older, newest, visits, apart, writes }: Given): Json {
  const numbered = (them: [number, NameInBook[]][]): [number, ByName][] => them.map(([number, names]) => [number, byNameFrom(names)]);
  const names = new Names(byNameFrom(older), new Map(numbered(newest)), visits, apart);
  const told = (): Json => [
    names.visits, names.records, names.rows, [...names.every()].map(([name, its]) => [name, idOf(its), its.low, its.high, its.category, its.seen, its.records, its.rows]),
  ];
  const first = told();
  return [first, ...numbered(writes).map(([visit, its]): Json => [names.write(visit, its), told()])];
}

function aboutWorlds({ visits, asked }: Given): Json {
  const worlds = new Worlds(visits);
  const answers = (asked as [string | null, string, string | null][]).map(([world, seller, server]): Json => {
    const known = worlds.of(seller);
    return [worlds.within(world, seller, server), countsFor(server, known), known];
  });
  return [worlds.newest, worlds.every, answers];
}

function aboutLook({ value }: Given): Json {
  const look = lookOf(value);
  return {
    seller: look.seller, title: look.title, rows: toldPicture(look.rows), read: readIn(look).length, page: toldPage(pageIn(look)), places: toldPicture(placesOf(look)), button: look.button, buy_item: look.buyItem,
  };
}

function aboutTwoRows({ one: first, other: second }: Given): Json {
  const [one, other] = [rowFrom(first), rowFrom(second)], left = sign(compareLeft(one, other));
  // Two functions tell of the same, and so does the row's text
  if (noMoreLeft(one, other) !== left <= 0) throw new Error("noMoreLeft and compareLeft say different things");
  if (sameRow(one, other) !== (rowText(one) === rowText(other))) throw new Error("sameRow and rowText say different things");
  return [ofOneKind(one, other), showsAs(one, other), sameRow(one, other), left];
}

function aboutWaiting({ one: first, other: second, top, view, now, before }: Given): Json {
  const [one, other, above, seen] = [first, second, top, view].map(pictureFrom) as [Picture, Picture, Picture, Picture];
  const newer = Waiting.of(one, now), both = newer.over(Waiting.of(other, before));
  return {
    over: toldWaiting(both), alone: toldWaiting(newer.over(null)), at: toldWaiting(both.at(seen)), without: toldWaiting(both.without(seen, above)), without_a_view: toldWaiting(both.without(seen, null)),
    began: both.began(above, seen), filled: toldPicture(filled(one, other)),
  };
}

type FullPlace = readonly [x: number, y: number, width: number, height: number, name: string | null, price: number | null, sold: boolean, equip: boolean];

/** What answers each function: by the book `market-visits` the first nine, and by chance all of them. */
export const answers = (items: ItemsTable): Readonly<Record<string, (given: Given) => Json>> => ({
  change: ({ before, now }) => CHANGES[changeOf(someFrom(before), pictureFrom(now))],
  confirmed: ({ top, held, now }) => toldPicture(confirmed(someFrom(top), pictureFrom(held), pictureFrom(now))),
  news: ({ top, now }) => isNews(someFrom(top), pictureFrom(now)),
  rows_moved_up: ({ before, now, several }) => rowsMovedUp(pictureFrom(before), pictureFrom(now), (several as KindInBook[]).map(kindFrom)),
  sold_between: ({ then, now }) => toldByKind(soldBetween(sightFrom(then), sightFrom(now))),
  most_sold: ({ then, beside }) => toldByKind(mostSold(sightFrom(then), sightFrom(beside))),
  pair: ({ points, places, name }) => {
    const all = (places as FullPlace[]).map(([x, y, width, height, its, price, sold, equip]): RowPlace => ({ x, y, width, height, name: its, price, sold, equip }));
    const found = pair(points, all, name);
    return found === null ? null : (places as Json[])[found]!;
  },
  dates: ({ visits, now }) => {
    const all = visitedFrom(visits);
    const its = new Dates(all, now);
    return [all.map(({ number, started }) => its.right(number, started)), sameShop(all, "Made-up wares", null, now, its)];
  },
  pieces_sold: ({ visits }) =>
    sales((visits as SeenInBook[]).map(seenFrom)).map(({ visit, priced, piece, rows }) => [visit, priced.price, priced.bundle, piece && [piece.priced.price, piece.priced.bundle, piece.stats, piece.left, piece.read], rows]),
  // No book asks these
  row: ({ row }) => {
    const its = rowFrom(row);
    if (kindOf(its).bundle !== bundleOf(its)) throw new Error("a row's kind has another bundle than the row");
    return [toldKind(kindOf(its)), eachOf(its), itemsOf(its), isWholeStack(its.id), !its.sold, its.count];
  },
  two_rows: aboutTwoRows,
  look: aboutLook,
  same_shop: ({ visits, now, title, map }) => {
    const all = visitedFrom(visits), its = new Dates(all, now);
    return [sameShop(all, title, map, now, its), its.right(5, now)];
  },
  counts: aboutCounts,
  counted: aboutCounted,
  names: aboutNames,
  worlds: aboutWorlds,
  shops: ({ seller, title, asked }) => {
    const out = leftOut(seller, title);
    return (asked as [string, string][]).map(([of, name]) => out.includes(of === "seller" ? sellersShop(name) : titledShop(name)));
  },
  waiting: aboutWaiting,
  looked_at: ({ points, places }) => (points as Point[]).map((point) => lookedAt(point, (places as FullPlace[]).map(([x, y, width, height]) => unreadPlace([x, y, width, height])))),
  unread_place: ({ place }) => {
    const { name, price, sold, equip } = unreadPlace(place);
    return [name, price, sold, equip];
  },
  shows: ({ name, shown }) => (shown as string[]).map((one) => showsName(one, name)),
  spot_price: ({ name, prices }) => {
    const spots = SpotPrices.of(name, items);
    return (prices as number[]).map((each) => spots.has(each));
  },
  texts: ({ texts }) => [...(texts as string[])].sort(compareTexts),
  fields: ({ fields }) => (fields as Field[]).map((one) => (fields as Field[]).map((other) => sign(compareFields(one, other)))),
  divided: ({ one, other }) => divided(one, other),
  limits: ({ number }) => [canBeSlot(number), canBeRows(number), storedPages(number), storedPages(null)],
});
