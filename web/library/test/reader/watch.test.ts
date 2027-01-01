// Whether a plugin's guard still lives: which questions count, and when a new guard decides. The test has the clock, and plays the guards.
import { expect, test } from "vitest";
import { Watch, type Asked } from "../../src/reader/plugins/watch.js";

class Played implements Asked {
  asked = 0;
  lived = 0;
  /** It answers each question at once. */
  answers = true;
  constructor(readonly name: string, private readonly told: (one: Played) => void, readonly unstarted: (is: boolean) => void) {}
  ask(): void { this.asked += 1; if (this.answers) this.told(this); }
  lives(): void { this.lived += 1; }
}

function made(...names: string[]) {
  let now = 0, waits: { at: number; does: () => void } | null = null;
  const clock = { now: () => now, after: (milliseconds: number, does: () => void) => { const mine = (waits = { at: now + milliseconds, does }); return () => { if (waits === mine) waits = null; }; } };
  const guards: { asked: number; answers: () => void; fails: (why: string) => void; over: boolean }[] = [], ended: [number, ...[string, number][]][] = [], lost: [number, string[], string][] = [], unstarted: [number, string, boolean][] = [];
  const watch: Watch<Played> = new Watch<Played>(clock, (answers, fails) => {
    const guard = { asked: 0, answers, fails, over: false };
    guards.push(guard);
    return { ask: () => { guard.asked += 1; }, lives: () => undefined, end: () => { guard.over = true; } };
  }, (silent) => ended.push([now, ...silent.map(({ one, since }): [string, number] => [one.name, since])]), (ones, why) => lost.push([now, ones.map(({ name }) => name), why]));
  const all = names.map((name) => new Played(name, (one) => watch.answered(one, true), (is) => unstarted.push([now, name, is])));
  all.forEach((one) => watch.add(one));
  /** The next look, so many milliseconds late. */
  const look = (late = 0) => { const { at, does } = waits!; [now, waits] = [at + late, null]; does(); };
  return { watch, all, guards, ended, lost, unstarted, look, looks: (count: number, late = 0) => { for (let n = 0; n < count; n += 1) look(late); }, waits: () => waits !== null, later: (milliseconds: number) => { now += milliseconds; } };
}

test("each is asked once a second, and one that answers is said to live once for each second", () => {
  const { all: [one], looks, guards } = made("one");
  looks(5);
  expect([one!.asked, one!.lived, guards]).toEqual([5, 4, []]);
});

test("after two questions without an answer a new guard is started, and when it answers three times, a second apart, the silent ones have ended, all at once and at their last answers", () => {
  const { all: [one, two, three], looks, look, guards, ended, waits } = made("one", "two", "three");
  looks(3);
  one!.answers = two!.answers = false;
  looks(2); // the first of the two is the one that is not answered
  expect(guards).toHaveLength(0);
  look();
  expect(guards).toMatchObject([{ asked: 1, over: false }]);
  for (const asked of [1, 2]) {
    guards[0]!.answers();
    guards[0]!.answers(); // twice to one question
    expect(guards[0]!.asked).toBe(asked);
    look();
    expect([guards[0]!.asked, one!.asked, ended]).toEqual([asked + 1, 6 + asked, []]);
  }
  guards[0]!.answers();
  expect([ended, guards[0]!.over]).toEqual([[[8000, ["one", 5000], ["two", 5000]]], true]);
  const asked = one!.asked;
  looks(5);
  expect([one!.asked, three!.lived, guards.length, waits()]).toEqual([asked, 12, 1, true]);
});

test("an old guard that is slow by itself, beside a quick new one, has until the last of the three seconds", () => {
  const { all: [one], look, looks, guards, ended, watch } = made("one");
  one!.answers = false;
  looks(3);
  guards[0]!.answers(); // at once, each time
  look();
  guards[0]!.answers();
  look();
  watch.answered(one!, false); // 4 seconds late
  guards[0]!.answers();
  expect([ended, guards[0]!.over]).toEqual([[], true]);
});

test("nothing has happened when all silent ones answer before the new guard has answered three times", () => {
  const { all: [one, two], look, looks, guards, ended, watch } = made("one", "two");
  one!.answers = two!.answers = false;
  looks(3);
  guards[0]!.answers();
  look();
  guards[0]!.answers();
  watch.answered(one!, false); // to an older question: it lives all the same
  expect(guards[0]!.over).toBe(false);
  watch.answered(two!, true);
  expect(guards[0]!.over).toBe(true);
  guards[0]!.answers();
  expect(ended).toEqual([]);
  looks(1);
  expect(guards).toHaveLength(1); // the count begins anew
  looks(2);
  expect(guards).toHaveLength(2);
});

test("only the one that stayed silent has ended", () => {
  const { all: [one, two], looks, guards, ended, watch } = made("one", "two");
  one!.answers = two!.answers = false;
  looks(3);
  watch.answered(one!, false);
  one!.answers = true;
  for (let n = 0; n < 3; n += 1) { if (n > 0) looks(1); guards[0]!.answers(); }
  expect(ended).toEqual([[5000, ["two", 5000]]]);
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

/** A plugin that owes an answer is ended after ten of its guard's (rust/web/src/shut_in.rs), and one from a file stays off then. So time asleep must not count. */
test("while the computer sleeps no second counts, neither in one long sleep nor in many short ones", () => {
  const { all: [one], look, looks, guards, ended } = made("one");
  looks(3);
  const before = one!.lived;
  look(8 * 3_600_000);
  expect(one!.lived).toBe(before);
  look();
  expect(one!.lived).toBe(before + 1);
  looks(20, 60_000);
  expect(one!.lived).toBe(before + 1);
  look();
  expect([one!.lived, guards, ended]).toEqual([before + 2, [], []]);
});

test("after 30 seconds without an answer the new guard is started however late the looks are, and it still has to answer", () => {
  const { all: [one], looks, guards, ended } = made("one");
  one!.answers = false;
  looks(2, 13_000); // 28 seconds
  expect(guards).toHaveLength(0);
  looks(1, 13_000);
  expect([guards.length, ended]).toEqual([1, []]);
});

test("a new guard that does not answer has another take its place, after 3 looks, then 6, 12, 24 and 30, and after ten the plugin is given up", () => {
  const { all: [one], look, looks, guards, ended, lost } = made("one");
  look();
  one!.answers = false;
  looks(3);
  const lasted: number[] = [];
  for (let n = 1; n < 10; n += 1) {
    let count = 0;
    while (guards.length === n && count < 100) { looks(1); count += 1; }
    lasted.push(count);
    expect(guards.map(({ over }) => over)).toEqual([...Array(n).fill(true), false]);
  }
  expect([lasted, ended, lost]).toEqual([[4, 7, 13, 25, 31, 31, 31, 31, 31], [], []]); // each has that many looks, and the next one starts another
  looks(30);
  expect([lost, guards.length, guards[9]!.over]).toEqual([[[238_000, ["one"], ""]], 10, true]);
});

test("one whose guard has never answered is given up after five new guards, and each that answers gives it all its time again", () => {
  const { all: [one, two], looks, guards, lost, watch, waits } = made("one", "two");
  one!.answers = false;
  looks(3 + 80 - 1);
  expect([lost, guards.length]).toEqual([[[82_000, ["one"], ""]], 5]);
  two!.answers = false;
  looks(100);
  watch.answered(two!, false);
  looks(100);
  expect([lost.length, waits()]).toEqual([1, true]);
});

test("while every look comes late a new guard is replaced by the clock, and the plugin is given up in the end", () => {
  const { all: [one], look, looks, guards, lost } = made("one");
  look();
  one!.answers = false;
  for (let n = 0; n < 400 && lost.length === 0; n += 1) looks(1, 600);
  expect([guards.length, lost.length]).toEqual([10, 1]);
  expect(lost[0]![0]).toBeLessThan(6 * 60_000);
});

test("while every look comes late an end is found all the same", () => {
  const { all: [one], looks, guards, ended } = made("one");
  one!.answers = false;
  looks(19, 600);
  for (let n = 0; n < 3; n += 1) { guards[0]!.answers(); if (n < 2) looks(1, 600); }
  expect(ended).toHaveLength(1);
});

test("one that could not be started uses up its time, so that the site is not asked every second, and at the end its reason is told", () => {
  const { all: [one], look, looks, guards, lost } = made("one");
  look();
  one!.answers = false;
  looks(3);
  for (let n = 0; n < 600 && lost.length === 0; n += 1) {
    const newest = guards.at(-1)!;
    if (!newest.over) newest.fails("plugin-frame.html could not be loaded (404).");
    looks(1);
  }
  expect([guards.length, lost]).toEqual([5, [[83_000, ["one"], "plugin-frame.html could not be loaded (404)."]]]);
});

test("one that falls silent during the trial is judged with the others, and the new guard answers three times more for that", () => {
  const { all: [one, two], look, looks, guards, ended } = made("one", "two");
  one!.answers = false;
  looks(2);
  two!.answers = false;
  look();
  for (let answers = 0; answers < 4; answers += 1) {
    guards[0]!.answers();
    look(); // with the second one two is silent
    expect(ended).toEqual([]);
  }
  guards[0]!.answers();
  expect([ended, guards.length]).toEqual([[[7000, ["one", 7000], ["two", 5000]]], 1]);
});

test("one that has answered since the trial began, and falls silent then, does not put it off", () => {
  const { all: [one, two], look, looks, guards, ended } = made("one", "two");
  one!.answers = false;
  looks(3);
  two!.answers = false; // it has answered the question of the look that began the trial
  look();
  look(); // the new guard is slow, and has not answered yet when two falls silent
  guards[0]!.answers();
  look();
  guards[0]!.answers();
  look();
  guards[0]!.answers();
  expect(ended.map(([, ...all]) => all.map(([name]) => name))).toEqual([["one"]]);
});

/** Plugins whose guards answer after so many milliseconds each, on a clock that goes on by itself. `until`: when the guard of each ends, if it does.
 * `still`: from when to when it stands still, and then it answers all. */
function going(ones: { after: number; until?: number; still?: [number, number] }[], seconds: number) {
  let now = 0;
  const waits: { at: number; does: () => void }[] = [], ended: [number, number[]][] = [];
  const after = (milliseconds: number, does: () => void) => { const one = { at: now + milliseconds, does }; waits.push(one); return () => { waits.splice(waits.indexOf(one) >>> 0, 1); }; };
  const watch: Watch<Asked & { number: number }> = new Watch<Asked & { number: number }>({ now: () => now, after }, (answers) => ({ ask: () => void after(5, answers), lives: () => undefined, end: () => undefined }), (silent) => ended.push([now, silent.map(({ one }) => one.number)]), () => undefined);
  ones.forEach(({ after: slow, until = Infinity, still: [from, to] = [0, 0] }, number) => {
    let asked = 0;
    const one = { number, lives: () => undefined, ask: () => { const mine = (asked += 1); after(now + slow >= from && now < to ? to - now + slow : slow, () => { if (now < until) watch.answered(one, mine === asked); }); } };
    watch.add(one);
  });
  for (;;) {
    const next = waits.reduce<{ at: number; does: () => void } | null>((first, one) => (first && first.at <= one.at ? first : one), null);
    if (!next || next.at > seconds * 1000) return ended;
    waits.splice(waits.indexOf(next), 1);
    now = next.at;
    next.does();
  }
}

test("those that end together are told together, at whatever moment of a second that is", () => {
  const apart: [number, unknown][] = [], took: number[] = [];
  for (let moment = 0; moment < 1000; moment += 1) {
    const until = 5000 + moment, ended = going([{ after: 2, until }, { after: 6, until }, { after: 40, until }], 20);
    if (ended.length !== 1 || ended[0]![1].length !== 3) apart.push([moment, ended]);
    took.push(ended.at(-1)![0] - until);
  }
  expect(apart).toEqual([]);
  expect(Math.max(...took)).toBeLessThan(6000);
});

test("one that lives stays alive beside others that have ended, though it stands still for 3.5 seconds just then or a while after", () => {
  const wrong: [number, number][] = [];
  for (let moment = 0; moment < 1000; moment += 25) for (let later = 0; later <= 3000; later += 100) {
    const until = 5000 + moment, still: [number, number] = [until + later, until + later + 3500];
    if (going([{ after: 2, until }, { after: 6, until }, { after: 40, still }], 30).flatMap(([, ones]) => ones).includes(2)) wrong.push([moment, later]);
  }
  expect(wrong).toEqual([]);
});

test("however many fall silent one after another, those that ended first are told at most two seconds later than without them", () => {
  const later: number[] = [], told = (ones: { after: number; until?: number }[]) => going(ones, 60).find(([, numbers]) => numbers.includes(0))![0];
  for (let moment = 0; moment < 1000; moment += 25) for (const apart of [20, 100, 250, 1000]) {
    const first = { after: 2, until: 5000 + moment }, others = Array.from({ length: 30 }, (_, n) => ({ after: 3 + n, until: first.until + (n + 1) * apart }));
    later.push(told([first, ...others]) - told([first, ...others.map(({ after }) => ({ after }))]));
  }
  expect(Math.max(...later)).toBeGreaterThan(900); // it happens
  expect(Math.max(...later)).toBeLessThanOrEqual(2000);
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

test("a frame that has loaded and not said that it runs does not seem to start after five looks, which is told once, and once when it runs after all", () => {
  const { all: [one, two], look, looks, unstarted, watch } = made("one", "two"); // two runs
  one!.answers = false;
  watch.loaded(one!);
  looks(4);
  expect(unstarted).toEqual([]);
  look();
  expect(unstarted).toEqual([[5000, "one", true]]);
  watch.loaded(one!);
  looks(10);
  watch.runs(one!);
  watch.runs(one!);
  one!.answers = true;
  looks(20);
  expect(unstarted).toEqual([[5000, "one", true], [15_000, "one", false]]);
});

test("looks that come late do not count against a frame", () => {
  const { all: [one], look, looks, unstarted, watch } = made("one");
  one!.answers = false;
  watch.loaded(one!);
  looks(4);
  looks(4, 501);
  expect(unstarted).toEqual([]);
  look();
  expect(unstarted).toHaveLength(1);
});

test("a frame of which the browser says nothing has fifteen looks, and five from when it has loaded", () => {
  const { all: [one, two], looks, unstarted, watch } = made("one", "two");
  one!.answers = two!.answers = false;
  looks(12);
  watch.loaded(two!);
  looks(3);
  expect(unstarted).toEqual([[15_000, "one", true]]);
  looks(2);
  expect(unstarted).toEqual([[15_000, "one", true], [17_000, "two", true]]);
});

test("a frame that runs is not said to be unstarted, whatever its guard does, and neither is one whose guard has answered", () => {
  const { all: [one, two], look, unstarted, lost, waits, watch } = made("one", "two");
  one!.answers = two!.answers = false;
  for (const its of [one!, two!]) watch.loaded(its);
  watch.runs(one!);
  watch.answered(two!, false); // and the page's word is still on its way
  for (let n = 0; n < 400 && waits(); n += 1) look();
  expect([unstarted, lost.length]).toEqual([[], 2]);
});

test("that a frame does not seem to start ends nothing sooner, and one that is taken away is not told of", () => {
  const told = (loads: boolean) => {
    const { all: [one, gone], look, looks, unstarted, guards, lost, waits, watch } = made("one", "gone");
    one!.answers = gone!.answers = false;
    if (loads) for (const its of [one!, gone!]) watch.loaded(its);
    looks(4);
    watch.remove(gone!);
    for (let n = 0; n < 100 && waits(); n += 1) look();
    return [unstarted, [lost, guards.length]];
  };
  const [first, without] = told(false), [second, withIt] = told(true);
  expect([first, second]).toEqual([[[15_000, "one", true]], [[5000, "one", true]]]);
  expect(withIt).toEqual(without);
  expect(without).toEqual([[[82_000, ["one"], ""]], 5]); // as before there was such a word
});

test("of two that do not seem to start, one that is taken away over the word on the other is not told of", () => {
  const { all: [one, two], looks, watch } = made("one", "two"), told: string[] = [];
  for (const its of [one!, two!]) Object.assign(its, { answers: false, unstarted: () => { told.push(its.name); watch.remove(two!); } });
  looks(20);
  expect(told).toEqual(["one"]);
});
