// Whether a plugin's guard still lives: which questions count, and when a new guard decides. The test has the clock, and plays the guards.
import { expect, test } from "vitest";
import { Watch, type Asked } from "../../src/reader/plugins/watch.js";

class Played implements Asked {
  asked = 0;
  lived = 0;
  /** It answers each question at once. */
  answers = true;
  constructor(readonly name: string, private readonly told: (one: Played) => void) {}
  ask(): void { this.asked += 1; if (this.answers) this.told(this); }
  lives(): void { this.lived += 1; }
}

function made(...names: string[]) {
  let now = 0, waits: { at: number; does: () => void } | null = null;
  const clock = { now: () => now, after: (milliseconds: number, does: () => void) => { const mine = (waits = { at: now + milliseconds, does }); return () => { if (waits === mine) waits = null; }; } };
  const guards: { asked: number; answers: () => void; fails: () => void; over: boolean }[] = [], ended: [number, ...[string, number][]][] = [];
  const watch: Watch<Played> = new Watch<Played>(clock, (answers, fails) => {
    const guard = { asked: 0, answers, fails, over: false };
    guards.push(guard);
    return { ask: () => { guard.asked += 1; }, lives: () => undefined, end: () => { guard.over = true; } };
  }, (silent) => ended.push([now, ...silent.map(({ one, since }): [string, number] => [one.name, since])]));
  const all = names.map((name) => new Played(name, (one) => watch.answered(one, true)));
  all.forEach((one) => watch.add(one));
  /** The next look, so many milliseconds late. */
  const look = (late = 0) => { const { at, does } = waits!; [now, waits] = [at + late, null]; does(); };
  return { watch, all, guards, ended, look, looks: (count: number, late = 0) => { for (let n = 0; n < count; n += 1) look(late); }, waits: () => waits !== null, later: (milliseconds: number) => { now += milliseconds; } };
}

test("each is asked once a second, and one that answers is said to live once for each second", () => {
  const { all: [one], looks, guards } = made("one");
  looks(5);
  expect([one!.asked, one!.lived, guards]).toEqual([5, 4, []]);
});

test("after two questions without an answer a new guard is started, and when it answers three times the silent ones have ended, all at once and at their last answers", () => {
  const { all: [one, two, three], looks, look, guards, ended, waits } = made("one", "two", "three");
  looks(3);
  one!.answers = two!.answers = false;
  looks(2); // the first of the two is the one that is not answered
  expect(guards).toHaveLength(0);
  look();
  expect(guards).toMatchObject([{ asked: 1, over: false }]);
  const before = one!.asked;
  guards[0]!.answers();
  guards[0]!.answers();
  expect([ended, guards[0]!.asked, one!.asked - before]).toEqual([[], 3, 2]);
  guards[0]!.answers();
  expect([ended, guards[0]!.over]).toEqual([[[6000, ["one", 3000], ["two", 3000]]], true]);
  const asked = one!.asked;
  looks(5);
  expect([one!.asked, three!.lived, guards.length, waits()]).toEqual([asked, 10, 1, true]);
});

test("nothing has happened when all silent ones answer before the new guard has answered three times", () => {
  const { all: [one, two], looks, guards, ended, watch } = made("one", "two");
  one!.answers = two!.answers = false;
  looks(3);
  guards[0]!.answers();
  guards[0]!.answers();
  watch.answered(one!, false); // to an older question: it lives all the same
  expect(guards[0]!.over).toBe(false);
  watch.answered(two!, true);
  expect(guards[0]!.over).toBe(true);
  guards[0]!.answers();
  expect(ended).toEqual([]);
  looks(1);
  expect(guards).toHaveLength(1); // the count begins anew
  looks(1);
  expect(guards).toHaveLength(2);
});

test("only the one that stayed silent has ended", () => {
  const { all: [one, two], looks, guards, ended, watch } = made("one", "two");
  one!.answers = two!.answers = false;
  looks(3);
  watch.answered(one!, false);
  for (let n = 0; n < 3; n += 1) guards[0]!.answers();
  expect(ended).toEqual([[3000, ["two", 3000]]]);
});

test("a look that comes more than half a second late does not count, and the count goes on after it", () => {
  const { all: [one], look, looks, guards } = made("one");
  one!.answers = false;
  look();
  look(500);
  looks(5, 501);
  expect([guards.length, one!.lived]).toEqual([0, 0]);
  look();
  expect(guards).toHaveLength(1);
});

test("after 30 seconds without an answer the new guard is started however late the looks are, and it still has to answer", () => {
  const { all: [one], looks, guards, ended } = made("one");
  one!.answers = false;
  looks(2, 13_000); // 28 seconds
  expect(guards).toHaveLength(0);
  looks(1, 13_000);
  expect([guards.length, ended]).toEqual([1, []]);
});

test("a new guard that does not answer has another take its place, after 3 looks, then 6, 12, 24 and 30", () => {
  const { all: [one], looks, guards, ended } = made("one");
  one!.answers = false;
  looks(3);
  const lasted: number[] = [];
  for (let n = 1; n < 7; n += 1) {
    let count = 0;
    while (guards.length === n && count < 100) { looks(1); count += 1; }
    lasted.push(count);
    expect(guards.map(({ over }) => over)).toEqual([...Array(n).fill(true), false]);
  }
  expect([lasted, ended]).toEqual([[4, 7, 13, 25, 31, 31], []]); // each has that many looks, and the next one starts another
  guards[0]!.answers(); // too late
  for (let n = 0; n < 3; n += 1) guards.at(-1)!.answers();
  expect(ended).toHaveLength(1);
});

test("one that could not be started is tried again with the next look", () => {
  const { all: [one], looks, guards } = made("one");
  one!.answers = false;
  looks(3);
  guards[0]!.fails();
  expect(guards).toHaveLength(1);
  looks(1);
  expect(guards).toHaveLength(2);
});

test("one that falls silent later is not judged by a new guard that has answered already", () => {
  const { all: [one, two], looks, guards, ended } = made("one", "two");
  one!.answers = false;
  looks(2);
  two!.answers = false;
  looks(1);
  guards[0]!.answers();
  looks(2); // two is silent now
  guards[0]!.answers();
  guards[0]!.answers();
  expect(ended.map(([, ...all]) => all.map(([name]) => name))).toEqual([["one"]]);
  looks(1);
  expect(guards).toHaveLength(2);
});

test("one that is taken away is asked no more, and without any nobody looks", () => {
  const { all: [one, two], looks, guards, watch, waits } = made("one", "two");
  one!.answers = false;
  looks(3);
  watch.remove(one!);
  expect([guards[0]!.over, waits()]).toEqual([true, true]);
  watch.remove(two!);
  expect(waits()).toBe(false);
  watch.add(two!);
  expect(waits()).toBe(true);
});
