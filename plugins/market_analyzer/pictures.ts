// The own shop's list as pictures show it, place by place, and how two pictures of it differ. After rust/market/src/pictures.rs.
import { type Look, type Row, kindOf, ofOneKind, showsAs } from "./rows.js";
import { type Kind, sameKind } from "./slot-sales.js";
import { ROWS } from "./spot.js";

/** The rows of one picture place by place, null where a place is not read. */
export type Picture = readonly (Row | null)[];

/** In a picture's place: known to be empty, past the last row of a list in sight whole. No row that was read is like it, since each has a price. */
export const PAST_END: Row = { name: "", id: null, category: "", price: 0, perBundle: 1, count: 0, sold: false };

export const isPastEnd = ({ price }: Row): boolean => price === 0;

/**
 * The places of a picture that shows the list's first row. When it shows the last one too, the list is in sight whole, and the places after its rows were read as empty. Otherwise nothing is said of them.
 */
export const placesOf = ({ rows, lastRowVisible }: Look): Picture => (lastRowVisible === true && rows.length < ROWS ? [...rows, ...Array<Row>(ROWS - rows.length).fill(PAST_END)] : rows);

/**
 * How a picture at the top of a list differs from the last. "in place": every place the same item at the same price and bundle, and as many places, but a count or sold mark differs. "otherwise": another item, price or bundle
 * at a place, or another number of places.
 */
export type Change = "same" | "in place" | "otherwise";

/**
 * How a picture showing the list's first row differs from an earlier one, over the places read in both. Nothing before is the same, and a row put in at an empty place past the end changes nothing that was there.
 */
export function changeOf(before: Picture | null, now: Picture): Change {
  if (!before) return "same";
  if (before.length !== now.length) return "otherwise";
  let found: Change = "same";
  for (const [at, old] of before.entries()) {
    const row = now[at];
    if (!old || !row || isPastEnd(old)) continue;
    if (!ofOneKind(old, row)) return "otherwise";
    if (!showsAs(old, row)) found = "in place";
  }
  return found;
}

/** Whether two places do not contradict: nothing was read in the first, or both show the same. */
const unreadOrSame = (old: Row | null, now: Row): boolean => !old || showsAs(old, now);

/**
 * Whether rows taken out of the list, with the rows below them moved up, explain every place that shows something else than before. A place not read, then or now, rules nothing out. A change is explained only by a row known
 * to have been below, or, in the last places in view, by a row from below the view: one of an item, price and bundle of which the visit saw `several` rows.
 */
export function rowsMovedUp(before: Picture, now: Picture, several: readonly Kind[]): boolean {
  const { length } = before;
  const isExplained = (at: number, first: number, gone: number): boolean => {
    const row = now[at], old = before[at] ?? null;
    if (!row) return true;
    if (at < first) return unreadOrSame(old, row);
    // What came here was below the view
    if (at + gone >= length) return unreadOrSame(old, row) || (old !== null && several.some((kind) => sameKind(kind, kindOf(old))));
    const was = before[at + gone];
    return was ? showsAs(was, row) : unreadOrSame(old, row);
  };
  for (let first = 0; first < length; first += 1) {
    // At the last place, one row gone
    for (let gone = 1; gone < Math.max(length - first, 2); gone += 1) if (before.every((_, at) => isExplained(at, first, gone))) return true;
  }
  return false;
}

/**
 * Whether a picture at the top reads anything the top view does not hold: a place showing other than the view, a place the view has never taken, or another number of places. A place it does not read is no news.
 */
export function isNews(top: Picture | null, now: Picture): boolean {
  if (!top || top.length !== now.length) return true;
  return now.some((row, at) => {
    const old = top[at];
    return row !== null && (!old || !showsAs(old, row));
  });
}

/**
 * The top view as two pictures in a row at the top, `held` and then `now`, leave it, or null when they do not agree.
 *
 * A place read in both takes that reading, and the two must show the same there. A place read in only one keeps what the view holds; but if the view holds a row there and that one picture shows otherwise, the change is not
 * confirmed (null), since a change must be read in both. So a change seen in one picture with another place covered, and another change seen in the next with the first place covered, is not one change seen twice; and a place
 * never read before takes its first reading only when two pictures in a row show it. With no view, or another number of places than it, no place is known: only places read in both are taken.
 */
export function confirmed(top: Picture | null, held: Picture, now: Picture): Picture | null {
  if (held.length !== now.length) return null;
  const view: (Row | null)[] = [];
  for (const [at, old] of held.entries()) {
    const row = now[at] ?? null, before = top?.length === now.length ? top[at] ?? null : null;
    if (old && row) {
      if (!showsAs(old, row)) return null;
      view.push(row);
    } else {
      const read = old ?? row;
      if (read && before && !showsAs(read, before)) return null;
      view.push(before);
    }
  }
  return view;
}

/** The places that both pictures have. Two that are put together should have as many; of others the longer one is cut, as in Rust, so that a place which one of them does not have is never told as read, nor as news. */
const shared = (picture: Picture, other: Picture): Picture => picture.slice(0, other.length);

/** The picture, with what `other` reads at the places that it does not. */
export const filled = (picture: Picture, other: Picture): Picture => shared(picture, other).map((row, at) => row ?? other[at] ?? null);

/** Rows read and not confirmed yet, place by place, each with the time since when it was read so. There are never fewer times than rows. */
export class Waiting {
  private constructor(readonly rows: Picture, readonly since: readonly number[]) {}

  static of(picture: Picture, now: number): Waiting { return new Waiting(picture, picture.map(() => now)); }

  /** With what `older` reads at the places that this one does not. A row that both read alike is as old as in `older`. */
  over(older: Waiting | null): Waiting {
    if (!older) return this;
    const keeps = (at: number): boolean => {
      const row = this.rows[at], old = older.rows[at];
      return !row || (!!old && showsAs(old, row));
    };
    const rows = filled(this.rows, older.rows);
    return new Waiting(rows, this.since.slice(0, rows.length).map((since, at) => (keeps(at) ? older.since[at] ?? since : since)));
  }

  /** Only what lies at the places that the picture reads. */
  at(picture: Picture): Waiting { return new Waiting(shared(this.rows, picture).map((row, at) => (picture[at] ? row : null)), this.since); }

  /** Only what lies at the places that the picture does not read, or null when that is no news for the view. */
  without(picture: Picture, top: Picture | null): Waiting | null {
    const rest = shared(this.rows, picture).map((row, at) => (picture[at] ? null : row));
    return rest.some((row) => row !== null) && isNews(top, rest) ? new Waiting(rest, this.since) : null;
  }

  /** When the first of the changes between two views was read: of the rows that the old one knew, or of all when their number is another. */
  began(top: Picture, view: Picture): number {
    const differs = (at: number): boolean => {
      const old = top[at], row = view[at];
      return !!old && !!row && !isPastEnd(old) && !showsAs(old, row);
    };
    const changed = top.length === view.length ? this.since.filter((_, at) => differs(at)) : [];
    const times = changed.length > 0 ? changed : this.since;
    return times.length > 0 ? Math.min(...times) : 0;
  }
}
