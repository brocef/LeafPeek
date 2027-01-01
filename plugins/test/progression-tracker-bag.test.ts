// The Progression Tracker's counting rule for one tab alone: it answers what the version in Rust does, for looks too that the whole plugin never makes.
import { readFileSync } from "node:fs";
import { describe, expect, test } from "vitest";
import { Bag, type Part, type Place } from "../progression_tracker/bag/index.js";
import { END, TOP } from "../progression_tracker/bag/places.js";
import { gone, Told } from "../progression_tracker/bag/told.js";

const read = (path: string): string => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");

/** What the book has for a place: null when it was not read, 0 for an empty one, "?" for a thing without a name, else the name and the count. */
type InBook = null | 0 | "?" | [name: string, count: number];
type Step =
  | ["look", time: number, part: Part | null, places: Record<string, InBook>]
  | ["told", time: number, name: string, count: number]
  | ["keep", name: string, gained: number, used: number, messages: number]
  | ["closed"]
  | ["forget", another?: boolean]
  | ["ending"];
interface Case { function: string; case: string; arguments: { tab: string; start: number; steps: Step[] }; answer: Record<string, unknown>[] }

const CASES = read("rust/books/tracker.jsonl").split("\n").filter((line) => line.startsWith('{"function":"tracker_bag"')).map((line) => JSON.parse(line) as Case);

/** As the books write a number with a fraction: by its bits. */
function fraction(number: number): { f64: string } {
  const bits = new DataView(new ArrayBuffer(8));
  bits.setFloat64(0, number);
  return { f64: bits.getBigUint64(0).toString(16).padStart(16, "0") };
}

const placeOf = (told: InBook): Place | null => (told === null ? null : told === 0 ? "empty" : told === "?" ? "unnamed" : { name: told[0], count: told[1] });

/** All that the bag says, in the book's form. */
const said = (bag: Bag): Map<string, unknown> => new Map<string, unknown>([
  ...bag.names().map((name) => [`=${name}`, [...bag.count(name), bag.checked(name), bag.toldOf(name)]] as const),
  ["looked", bag.looked().map(([part, at]) => [part, fraction(at)])], ["seen", bag.wasSeen()], ["unnamed", bag.unnamed], ["from_the_start", bag.fromTheStart()],
]);

/** What the bag says after each step, as far as that differs from the step before; null for what is gone. */
function answered({ tab, start, steps }: Case["arguments"]): Record<string, unknown>[] {
  const bag = new Bag(tab, start), places: (Place | null)[] = Array<null>(30).fill(null);
  let before = new Map<string, unknown>();
  return steps.map((step) => {
    if (step[0] === "look") {
      for (const [place, told] of Object.entries(step[3])) places[Number(place)] = placeOf(told);
      bag.look(step[1], step[2], places);
    } else if (step[0] === "told") bag.told(step[1], step[2], step[3]);
    else if (step[0] === "keep") bag.keep(step[1], step[2], step[3], step[4]);
    else if (step[0] === "closed") bag.closed();
    else if (step[0] === "forget") bag.forget(step[1] ?? false);
    else if (step[0] === "ending") bag.ending = true;
    else throw new Error(`a step that is not known: ${JSON.stringify(step)}`);
    const now = said(bag), old = before;
    before = now;
    return Object.fromEntries([...[...now].filter(([name, value]) => JSON.stringify(old.get(name)) !== JSON.stringify(value)), ...[...old.keys()].filter((name) => !now.has(name)).map((name) => [name, null] as const)]);
  });
}

describe("the book of the counting rule", () => {
  test("has 375 cases", () => expect(CASES).toHaveLength(375));

  test.each(CASES.map((one) => [one.case, one] as const))("%s", (_, { arguments: given, answer }) => expect(answered(given)).toStrictEqual(answer));
});

test("names are in the order of their letters' codes, whichever was met first", () => {
  const bag = new Bag("etc", 0);
  for (const name of ["a", "Z", "\u00e9", "B"]) bag.told(1, name, 1);
  expect(bag.names()).toEqual(["B", "Z", "a", "\u00e9"]);
});

test("a picture that the caller changes afterwards is still the one that was shown", () => {
  const bag = new Bag("etc", 0), places: (Place | null)[] = Array<Place>(30).fill("empty");
  bag.look(1, "whole", places);
  places[0] = { name: "Leaf", count: 3 };
  bag.look(2, "whole", places);
  expect([bag.names(), bag.looked()]).toEqual([[], []]); // a place counts from the second picture on that shows it so
  bag.look(3, "whole", places);
  expect(bag.names()).toEqual(["Leaf"]);
});

test("a gain that is seen in a part of the tab and in the tab that was joined from both is one gain", () => {
  const bag = new Bag("etc", 0), THINGS = ["Leaf", "Tree Branch", "Snail Shell", "Red Ribbon"];
  /** The top of a tab of 35 places, or its end. In the second row lie things that both have. */
  const shows = (time: number, part: Part, leaves: number): void => {
    const all: Place[] = Array.from({ length: 35 }, (_, place) => (THINGS[place - 5] ? { name: THINGS[place - 5]!, count: place === 5 ? leaves : 1 } : "empty"));
    for (const at of [time, time + 0.5]) bag.look(at, part, part === 15 ? all.slice(0, 30) : all.slice(5));
  };
  shows(0, 15, 1);
  shows(1, 166, 1);
  shows(5, 15, 1);
  shows(6, 15, 2);
  expect(bag.looked()).toEqual([[15, 6.5], [166, 1.5], ["whole", 6.5]]);
  expect([bag.count("Leaf"), bag.toldOf("Leaf")]).toEqual([[1, 0], 0]);
  bag.told(7, "Leaf", 1); // of the one that was seen
  expect(bag.count("Leaf")).toEqual([1, 0]);
  bag.told(7.2, "Leaf", 1); // and of the next, which no look has shown yet
  expect(bag.count("Leaf")).toEqual([2, 0]);
});

/** Seven rows, of which six are in sight. Once every row holds the same, the end fits under the top in five ways, and only one of them is right. */
test.each([[false, [0.25, 20.25]], [true, [0.25]]])("how many rows a tab has is known from then on, but not that of another character (%s)", (another, joined) => {
  const bag = new Bag("etc", 0), rowsOf = (name: (row: number, column: number) => string): Place[] => Array.from({ length: 35 }, (_, at) => ({ name: name(Math.floor(at / 5), at % 5), count: 1 }));
  const whole: number[] = [];
  const shows = (time: number, places: Place[]): void => {
    for (const [part, first, later] of [[TOP, 0, 0], [END, 5, 1]] as const) {
      for (const more of [0, 0.25]) bag.look(time + later + more, part, places.slice(first, first + 30));
      bag.closed();
    }
    whole.push(...bag.looked().filter(([part]) => part === "whole").map(([, at]) => at));
  };
  shows(0, rowsOf((row, column) => `${row} ${column}`));
  if (another) bag.forget(true);
  shows(20, rowsOf((_, column) => `${column}`));
  expect(whole).toEqual(joined.map((at) => at + 1));
});

/** Numbers that look like chance and are the same each time. */
function drawing(seed: number): (most: number) => number {
  return (most) => {
    seed = (Math.imul(seed, 1_664_525) + 1_013_904_223) >>> 0;
    return Math.floor((seed / 2 ** 32) * most);
  };
}

/** Messages in and out of order, some brought forward and some paid back, against a plain list of them. */
test("the running sums of messages are the sums", () => {
  const draw = drawing(1);
  let [brought, paid] = [0, 0];
  for (let round = 0; round < 400; round += 1) {
    const told = new Told(), plain: { time: number; count: number; again: number }[] = [];
    const later = (after: number, by: number) => plain.filter(({ time }) => after < time && time <= by).sort((one, other) => one.time - other.time);
    let now = 0;
    const same = (): void => {
      const [one, other] = [draw(1000) / 1000 * (now + 2) - 1, draw(1000) / 1000 * (now + 2) - 1], [after, by] = [Math.min(one, other), Math.max(one, other)];
      for (const [from, to] of [[after, by], [-Infinity, Infinity]] as const) {
        expect(told.between(from, to)).toEqual(later(from, to).reduce(([all, back], { count, again }) => [all + count, back + again], [0, 0]));
      }
      expect(told.between(by, after)).toEqual([0, 0]);
    };
    for (let number = draw(31); number > 0; number -= 1) {
      now += [0, 0.5, 1, 7][draw(4)]!;
      const time = Math.max(0, now - [0, 0, 0, 1, 2.5][draw(5)]!), count = draw(3) === 0 ? 15 : 1, again = draw(10) < 3 ? count : 0;
      told.add(time, count, again);
      plain.push({ time, count, again });
      if (draw(5) === 0) {
        const [to, most] = [now - 0.5 * (1 + draw(5)), 1 + draw(20)];
        let moved = 0;
        for (const one of later(to, now)) {
          const take = Math.min(one.count, most - moved), its = Math.min(one.again, take);
          moved += take;
          [one.count, one.again] = [one.count - take, one.again - its];
          plain.push({ time: to, count: take, again: its });
        }
        expect(told.bringForward(to, now, most)).toBe(moved);
        brought += moved;
      }
      if (draw(8) === 0) {
        // One went, and the first message of one that was no such yet tells of it
        const at = now - draw(4), its = later(at, now).find(({ count, again }) => count - again === 1);
        expect(told.payBack(gone(at, 1), now)).toBe(its ? 0 : 1);
        if (its) its.again += 1;
        paid += its ? 1 : 0;
      }
      same();
    }
  }
  expect([brought > 100, paid > 100]).toEqual([true, true]);
});
