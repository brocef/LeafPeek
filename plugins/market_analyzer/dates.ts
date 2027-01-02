// Which of a seller's visits are of one shop, though the computer's clock can have been wrong for some. After rust/market/src/dates.rs.
//
// Every time here is the computer's, in seconds since 1970, and never LeafPeek's own.

/** Seconds between two visits of a seller, beyond which the shop counts as another one. */
export const LONGEST_GAP = 7 * 86_400;

/** A stored visit, as far as it says which shop it was. */
export interface Visited {
  readonly number: number;
  /** Its title and map as read. */
  readonly title: string | null;
  readonly map: string | null;
  /** When it began and when it was last seen. */
  readonly started: number;
  readonly seen: number;
}

/** The number of the moment now, which counts as a visit after all others. */
const NOW = Infinity;

/** The visits between two steps of the dates. */
interface Stretch {
  readonly first: number;
  last: number;
  /** The sum of all steps before it. */
  readonly off: number;
}

const isNear = (one: number, other: number): boolean => Math.abs(one - other) <= LONGEST_GAP;

/** An empty text says as little as none. */
const known = (text: string | null): string | null => text || null;

/**
 * What the dates of a seller's visits say of the time between them. They stand in the order they were written in. Where a date steps back, or more than `LONGEST_GAP` forward, nobody saw the shop for long or the clock was set.
 * The visits between two such steps are a stretch, and its `off` is the sum of all such steps before it. Two stretches whose sums differ by no more than `LONGEST_GAP` go by the same clock, and nobody was away for longer
 * between them: the steps from one to the other were the clock's. So a gap ends a shop only where no two such stretches stand on its two sides (`near`). A visit whose title was not read makes no stretch, since it can be
 * another shop's.
 */
export class Dates {
  readonly #stretches: Stretch[] = [];
  /** Each visit's sum when it began, by its number. */
  readonly #off = new Map<number, number>();

  /** @param visits all of the seller's, the last one first. `now` counts as a visit after them: so a last date that is too late is known for wrong */
  constructor(visits: readonly Visited[], now: number) {
    let off = 0, before: number | null = null;
    for (const { number, title, started, seen } of [...[...visits].reverse(), { number: NOW, title: "now", started: now, seen: now }]) {
      for (const date of [started, seen]) {
        // The clock can be set during a visit too
        const step: number = before === null ? 0 : date - before;
        const here: number = step >= 0 && step <= LONGEST_GAP ? off : off + step;
        if (!this.#off.has(number)) this.#off.set(number, here);
        if (!known(title)) break;
        const last = this.#stretches.at(-1);
        if (last?.off === here) last.last = number;
        else this.#stretches.push({ first: number, last: number, off: here });
        [off, before] = [here, date];
      }
    }
  }

  /** Whether two visits, one up to `number` and one from `later` on, show that there was no gap between these two, whatever their own dates say. */
  near(number: number, later: number): boolean {
    const after = this.#stretches.filter(({ last }) => last >= later);
    return this.#stretches.some(({ first, off }) => first <= number && after.some((other) => isNear(off, other.off)));
  }

  /**
   * When a visit began that is dated `started`. The clock was wrong where all visits that go by it stand between visits that go by another one: then it is the date by that other clock, as if nobody had been away when the
   * clock changed.
   */
  right(number: number, started: number): number {
    const off = this.#off.get(number);
    if (off === undefined) return started;
    const [begins, ends] = this.#reach(off) ?? [number, number];
    for (const other of [...this.#stretches].reverse()) {
      if (other.first >= number || isNear(other.off, off)) continue;
      const reach = this.#reach(other.off);
      if (reach && reach[0] < begins && reach[1] > ends) return started + other.off - off;
    }
    return started;
  }

  /** The first and the last visit that go by a clock, null where no visit with a title does. */
  #reach(off: number): readonly [first: number, last: number] | null {
    const same = this.#stretches.filter((stretch) => isNear(stretch.off, off)), [first] = same;
    return first ? [first.first, same.at(-1)!.last] : null;
  }
}

const differ = (one: string | null, other: string | null): boolean => one !== null && other !== null && one !== other;

/**
 * How many of a seller's visits, the last one first, are of the same shop still as one with this title and map that began then. Another title or map ends them, since the shop was set up anew then, and so does a gap of more
 * than `LONGEST_GAP` between two neighbouring ones, unless `dates` say that the clock was wrong. What was not read says nothing. A visit whose title was not read does not count for the gap.
 */
export function sameShop(visits: readonly Visited[], title: string | null, map: string | null, began: number, dates: Dates): number {
  let [itsTitle, itsMap, later] = [known(title), known(map), NOW]; // `later`: the number of the visit that began then
  for (const [many, visit] of visits.entries()) {
    const [one, other] = [known(visit.title), known(visit.map)];
    const isGap = began - visit.seen > LONGEST_GAP && !dates.near(visit.number, later);
    if (isGap || differ(itsTitle, one) || differ(itsMap, other)) return many;
    [itsTitle, itsMap] = [itsTitle ?? one, itsMap ?? other];
    if (one !== null) [began, later] = [visit.started, visit.number];
  }
  return visits.length;
}
