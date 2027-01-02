// Which row of a player's shop a description is under. After rust/market/src/pairing.rs.

/** A point in the pixels of the places. */
export type Point = readonly [x: number, y: number];

/** Interface pixels: a point this near a row place's edge could be on the neighbour. */
const NEAR = 4;

/** One of the shop's row places, in the same pixels as the points: its rectangle, and the row there. */
export interface RowPlace {
  readonly x: number;
  readonly y: number;
  readonly width: number;
  readonly height: number;
  /** null when the row is not read now nor usable from the memory. */
  readonly name: string | null;
  readonly price: number | null;
  readonly sold: boolean;
  readonly equip: boolean;
}

/** A place whose row is not known. */
export const unreadPlace = ([x, y, width, height]: readonly [number, number, number, number]): RowPlace => ({ x, y, width, height, name: null, price: null, sold: false, equip: true });

/** What a place is for a description of a certain name. */
type Sort = "matching" | "sold match" | "other" | "unread" | "no row";

/** Whether a row's name is this one, whole or shortened. */
export const showsName = (shown: string, name: string): boolean => shown === name || (shown.endsWith("...") && name.startsWith(shown.slice(0, -3)));

function sortOf(place: RowPlace | undefined, name: string): Sort {
  if (!place) return "no row";
  if (place.name === null) return "unread";
  if (!place.equip || !showsName(place.name, name)) return "other";
  return place.sold ? "sold match" : "matching";
}

const isAcross = ({ x, width }: RowPlace, [at]: Point): boolean => x <= at && at < x + width;

export const holds = (place: RowPlace, point: Point): boolean => isAcross(place, point) && place.y <= point[1] && point[1] < place.y + place.height;

/** The place that holds the point, by its number; -1 when none does. */
const holding = (point: Point, places: readonly RowPlace[]): number => places.findIndex((place) => holds(place, point));

/**
 * The two row places a point near a row's boundary could be on, in its column: the one holding it and its neighbour across the edge it is within `NEAR` pixels of, or, for a point between two places, both of them. Otherwise
 * none.
 */
function near(point: Point, places: readonly RowPlace[]): number[] {
  const [, y] = point;
  const column = [...places.entries()].filter(([, place]) => isAcross(place, point)).sort(([, one], [, other]) => one.y - other.y);
  for (const [i, [number, place]] of column.entries()) {
    const above = column[i - 1], below = column[i + 1];
    if (place.y <= y && y < place.y + place.height) {
      if (above && y < place.y + NEAR) return [above[0], number];
      return below && y >= place.y + place.height - NEAR ? [number, below[0]] : [];
    }
    if (above && above[1].y + above[1].height <= y && y < place.y) return [above[0], number];
  }
  return [];
}

/** The row places that decide what `pair` says of a point, by their numbers; it asks nothing of the others. */
export const lookedAt = (point: Point, places: readonly RowPlace[]): number[] => [...near(point, places), ...[holding(point, places)].filter((number) => number >= 0)];

/**
 * The row, by its number, whose asking price the description of `name` is under, from the two points the pointer can be on (with and without the line that names the maker: the kit's `hoveredPoints`), or null when it cannot
 * be told for certain:
 *
 * - a row when both points are on it; when exactly one point is on a matching row and the other is on another row or on no row; or when both are on matching rows at the same asking price (the first point's is returned; the
 *   price is the same);
 * - null when either point is on a sold row of the name or on an unread place, when neither is on a matching row, when they are on matching rows at different prices, or when for either point the places within `NEAR` pixels of
 *   it are a matching row and a matching, sold matching or unread one.
 */
export function pair(points: readonly Point[], places: readonly RowPlace[], name: string): number | null {
  const matching: number[] = [];
  let isDoubtful = false;
  for (const point of points) {
    const sorts = near(point, places).map((number) => sortOf(places[number], name));
    if (sorts.includes("matching") && sorts.filter((sort) => sort === "matching" || sort === "sold match" || sort === "unread").length > 1) return null;
    const number = holding(point, places), sort = sortOf(places[number], name);
    if (sort === "sold match" || sort === "unread") isDoubtful = true;
    if (sort === "matching") matching.push(number);
  }
  const [first, second, third] = matching;
  if (isDoubtful || first === undefined || third !== undefined) return null;
  return second === undefined || places[first]?.price === places[second]?.price ? first : null;
}
