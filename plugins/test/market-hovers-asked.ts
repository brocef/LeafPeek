// Turns the questions of an answer book on hovers and on the item under the mouse into calls of the Market Analyzer, and what it says into the book's form. It is the counterpart of rust/market/src/proof.rs and
// proof/hovered.rs, whose order of fields it has. The questions are those of the book `market-visits-now`, and those by chance of `cargo dev market-questions hovers`.
import type { ShopPage, Unread } from "@leafpeek/plugin-kit";
import { Checks, type Stat } from "../market_analyzer/checks.js";
import { type At, type ListNow, type Numbers, type OnRows, type Open, Places, type Sight, type Tie, type Why, agrees, canBeCalled, fits, isRead, needsCheck, numbersOf, sameNumbers, sameSight } from "../market_analyzer/hovers.js";
import type { Spot } from "../market_analyzer/spot.js";
import { type Code, type Item, type Made, type RowAt, type SeenItem, UnderMouse, codesOf, everyCode, isNameCovered, notRead, numbersUnread, statsText, unreadBox } from "../market_analyzer/under-mouse.js";
import type { Playing } from "./market-book.js";
import { type CheckInBook, type SpotInBook, checkFrom, pageFrom, spotFrom, toldSpot } from "./market-checks-asked.js";
import { LEAFPEEK } from "./market-leafpeek.js";
import { type InBook, type Json, pictureFrom, rowFrom, toldKind, toldRow } from "./market-listed-asked.js";

/** What a function or a step of the book is given. Each answer below says itself which form it takes. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Given = any;

// --- Out of the book ---

type NumbersInBook = readonly [name: string | null, improved: number | null, gender: string | null, type: string | null, stats: readonly Stat[] | null, slots: number | null];
type OnRowsInBook = readonly [rows: readonly number[], page: string | null];
type AtInBook = readonly [row: InBook | null, spot: SpotInBook | null];
type MadeInBook = readonly [numbers: NumbersInBook, at: AtInBook];
type UnreadInBook = readonly [reader: string, part: string, code: string, facts: Unread["facts"]];

const numbersFrom = ([name, improved, gender, typeShown, stats, slots]: NumbersInBook): Numbers => ({ name, improved, gender, typeShown, stats, slots });
const onRowsFrom = ([rows, page]: OnRowsInBook): OnRows => ({ rows: new Set([...rows].sort((one, other) => one - other)), page: page === null ? null : pageFrom(page) });
const atFrom = (at: AtInBook | null): RowAt | null => at && { row: at[0] && rowFrom(at[0]), spot: spotFrom(at[1]) };
const madeFrom = (made: MadeInBook | null): Made | null => made && { numbers: numbersFrom(made[0]), at: atFrom(made[1])! };
const unreadFrom = (unread: readonly UnreadInBook[]): Unread[] => unread.map(([reader, part, code, facts]) => ({ reader, part, code, facts, place: null }));
const listFrom = ([number, page, read]: readonly [number, string | null, boolean]): ListNow => ({ number, page: page === null ? null : pageFrom(page), read });

/** A box without a place, as in a book of before the places were kept, stands where no other does. */
const sightFrom = ({ points, top, places, numbers, at_edge, exact, place }: Given): Sight => ({ points, top, places, numbers: numbersFrom(numbers), atEdge: at_edge, exact, place: place ?? [-Infinity, 0] });
const openFrom = (open: Given): Open => (open === null ? null : typeof open === "string" ? "not seen" : sightFrom(open));

const seenFrom = ({ numbers, rows, why, sure, at, waits, parts, codes, every, made }: Given): SeenItem =>
  ({ numbers: numbersFrom(numbers), on: onRowsFrom(rows), why: why as Why | null, sure, at: atFrom(at), waits, parts, codes: codes as Code[], every: every as Code[], made: madeFrom(made) });

// --- Into the book's form ---

const toldPage = (page: ShopPage | null): Json => page === null ? null : String(page);
const toldNumbers = ({ name, improved, gender, typeShown, stats, slots }: Numbers): Json => [name, improved, gender, typeShown, stats, slots];
const toldAt = (at: RowAt | At<Spot | null> | null): Json => at && [at.row && toldRow(at.row), toldSpot(at.spot)];
const toldItem = (item: Item | null): Json => item && [toldNumbers(item.numbers), [[...item.on.rows], toldPage(item.on.page)]];

/** What all hovers of the list say after a step. */
function toldHovers(places: Places, ties: readonly Tie[]): Record<string, Json> {
  const shown = places.shown(), seen = places.seen();
  return {
    ties: ties.map(({ spot, row, numbers, fits: isFit }) => [toldSpot(spot), toldRow(row), toldNumbers(numbers), isFit]),
    why: places.why, found: toldAt(places.found), sure: places.sure, untold: places.untold, page: toldPage(places.page), shown: toldItem(shown), seen: seen && { ...seen },
    one_row: toldAt(places.oneRow()), unfit_row: toldAt(places.unfitRow()), unread_slot: toldSpot(places.unreadSlot()), concerned: places.concerned().map(toldAt), perhaps_turned: places.perhapsTurned(),
    waits: shown !== null && places.waits(shown.numbers, shown.on),
  };
}

/** What is said of the item under the mouse after a step, and what is kept of it. */
function toldUnder(under: UnderMouse, now: number): Record<string, Json> {
  const { against, made, unreadBox: box } = under;
  return {
    lines: under.lines(now), line: under.line(now), tells: under.tells(), why: under.why, at: toldAt(under.at), last: toldItem(under.item), closed: under.closed, made: made && [toldNumbers(made.numbers), toldAt(made.at)],
    partly: under.partly, against: against && [against.name, toldSpot(against.spot), [[...toldKind(against.check.kind), against.check.read, against.check.stats, against.check.slots]]],
    box: box && [box.why, box.pictures], before: toldItem(under.before),
  };
}

// --- Runs ---

/** A run `hovers`. */
export function hoversRun(): Playing {
  const places = new Places(LEAFPEEK);
  return {
    step(line: Given) {
      const { do: what, slots, now, rows, open, in_view, plain, spots, hovers } = line;
      if (what === "forget hovers") places.forget(listFrom(slots));
      else if (what === "look over") {
        // In the order in which the question has them, which says nothing
        return toldHovers(places, places.look(listFrom(slots), { now, rows: pictureFrom(rows), open: openFrom(open), inView: in_view && new Set<number>(in_view), plain: new Set<number>(plain) }));
      } else if (what === "ask hovers") {
        // No book has this
        return {
          found: [
            (spots as SpotInBook[]).map((spot) => { const row = places.rowAt(spotFrom(spot)!); return row && toldRow(row); }),
            (hovers as [NumbersInBook, OnRowsInBook][]).map(([numbers, on]) => places.waits(numbersFrom(numbers), onRowsFrom(on))),
          ],
        };
      } else throw new Error(`hovers have no step ${String(what)}`);
      return toldHovers(places, []);
    },
  };
}

/** A run `under`. */
export function underRun(): Playing {
  const under = new UnderMouse(LEAFPEEK);
  const does: Record<string, (line: Given, now: number) => void> = {
    "see under": ({ seen, holds }, now) => under.see(now, seenFrom(seen), holds),
    "follow under": ({ numbers, rows, spot }, now) => under.follow(now, { numbers: numbersFrom(numbers), on: onRowsFrom(rows) }, spotFrom(spot)),
    "speaks against": ({ numbers, spot, check }) => under.speaksAgainst(numbersFrom(numbers), spotFrom(spot)!, checkFrom(check)),
    "see box": ({ why }) => under.seeBox(why as Why),
    miss: ({ made, waits, holds, already }, now) => under.miss(now, { made: atFrom(made), waits, holds, already }),
    pause: (_, now) => under.pause(now),
    "forget under": () => under.forget(),
  };
  return {
    step(line: Given) {
      const now = line.now ?? 0;
      under.until = line.until;
      if (line.do === "ask under") {
        // No book has this
        const { checks, rows, numbers, spots } = line;
        return {
          found: [
            under.name(now), (checks as (CheckInBook | null)[]).map((check) => under.spokeAgainst(check && checkFrom(check))), (rows as AtInBook[]).map((at) => under.isToldOf(atFrom(at)!, now)),
            (numbers as NumbersInBook[]).map((its) => (spots as (SpotInBook | null)[]).map((spot) => under.isOf(numbersFrom(its), spotFrom(spot)))),
          ],
        };
      }
      const step = does[String(line.do)];
      if (!step) throw new Error(`nothing under the mouse has a step ${String(line.do)}`);
      step(line, now);
      return toldUnder(under, now);
    },
  };
}

// --- Functions ---

/** What answers each function: of the book `market-visits-now` the first five, and by chance all of them. */
export const ANSWERS: Readonly<Record<string, (given: Given) => Json>> = {
  stats_text: ({ stats, slots }) => statsText(stats, slots),
  not_read: ({ unread }) => notRead(numbersUnread(unreadFrom(unread))),
  every_code: ({ unread }) => everyCode(unreadFrom(unread)),
  unread_box: ({ unread }) => unreadBox(unreadFrom(unread)),
  name_covered: ({ unread }) => isNameCovered(unreadFrom(unread)),
  // No book asks these
  codes: ({ unread }) => codesOf(numbersUnread(unreadFrom(unread))),
  numbers: ({ value, names }) => {
    const numbers = numbersOf(value);
    return [toldNumbers(numbers), isRead(numbers), needsCheck(numbers, LEAFPEEK), (names as string[]).map((name) => [fits(numbers, name, LEAFPEEK), canBeCalled(numbers, name, LEAFPEEK)])];
  },
  agree: ({ numbers, checks }) => (checks as CheckInBook[]).map((check) => agrees(numbersFrom(numbers), checkFrom(check))),
  two_sights: ({ one: first, other: second }) => {
    const [one, other] = [sightFrom(first), sightFrom(second)];
    return [sameSight(one, other), sameNumbers(one.numbers, other.numbers)];
  },
  /** `oneNamed` of a visit's checks, asked as a hover asks it: after each picture of the shop. */
  one_named: ({ looks, numbers }) => {
    const checks = new Checks(LEAFPEEK), its = numbersFrom(numbers);
    return (looks as Given[]).map(({ rows, whole, spots, now, page, pages, number, followed, taken }) => {
      checks.see({ rows: pictureFrom(rows), whole, spots: (spots as (SpotInBook | null)[]).map(spotFrom), now, page: page === null ? null : pageFrom(page), pages, number, followed, taken });
      return checks.oneNamed((name) => canBeCalled(its, name, LEAFPEEK));
    });
  },
};
