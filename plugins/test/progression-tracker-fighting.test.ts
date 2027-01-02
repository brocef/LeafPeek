// What is a sign of fighting for the Progression Tracker, and what a gain of EXP stands for after a time without a reading. What a session makes of the signs is in progression-tracker-time.test.ts.
import type { Event, State, Values } from "@leafpeek/plugin-kit";
import { event, state } from "@leafpeek/plugin-kit/testing";
import { describe, expect, test } from "vitest";
import { Fighting, type Sign } from "../progression_tracker/fighting.js";

const shown = (values: Partial<Values>, time: number, more = {}): State => state(values, { time, ...more }) as unknown as State;
const told = (...[kind, data, time]: Parameters<typeof event>): Event => (event(kind, data, time) as unknown as { event: Event }).event;
const gain = (time: number, amount: number | null = 40): Event => told("exp_progress", { amount, across_gap: false }, time);
const seenFrom = (values: Partial<Values>, time = 10): Fighting => {
  const fighting = new Fighting();
  expect(fighting.see(shown(values, time))).toBeNull();
  return fighting;
};
const at = (time: number, words: Sign["words"]): Sign => ({ at: time, from: time, readAt: time, words });

describe("a sign of fighting", () => {
  test("is a gain of EXP, and MP or HP that falls", () => {
    const fighting = seenFrom({ exp: 100, hp: 50, mp: 50 });
    expect(fighting.hear(gain(10.25))).toEqual(at(10.25, "EXP"));
    expect(fighting.see(shown({ exp: 140, hp: 50, mp: 50 }, 10.25))).toBeNull();
    expect(fighting.see(shown({ exp: 140, hp: 50, mp: 38 }, 10.5))).toEqual(at(10.5, "MP"));
    expect(fighting.see(shown({ exp: 140, hp: 49, mp: 38 }, 10.75))).toEqual(at(10.75, "HP"));
  });

  test("has the time at which the value was read", () => {
    const fighting = seenFrom({ mp: 50 });
    expect(fighting.see({ ...shown({}, 11), values: { mp: { value: 40, read_at: 10.9, visible: true } } } as unknown as State)).toEqual(at(10.9, "MP"));
  });

  test("is nothing else", () => {
    const fighting = seenFrom({ exp: 100, hp: 50, mp: 50, level: 12 });
    const events = [
      gain(11, -3), gain(11, 0), gain(11, null), told("died", { exp_lost: 3 }, 11), told("mesos_gained", { amount: 5 }, 11), told("game_window_found", {}, 11),
      told("capture_resumed", { reason: "minimized" }, 11),
    ];
    for (const one of events) expect(fighting.hear(one), one.kind).toBeNull();
    for (const values of [{ hp: 60, mp: 70 }, { exp: 90, hp: 60, mp: 70 }, {}, { exp: 90, hp: 60, mp: 70, level: 13 }]) expect(fighting.see(shown(values, 12))).toBeNull();
  });

  test("is no value of another character, nor one that is not read now", () => {
    const fighting = seenFrom({ exp: 100, hp: 50, mp: 50 });
    expect(fighting.hear(told("stint_started", {}, 11))).toBeNull();
    expect(fighting.see(shown({ exp: 5, hp: 9, mp: 9 }, 11))).toBeNull();
    expect(fighting.see({ ...shown({}, 12), values: { mp: { value: 3, read_at: 11.5, visible: false } } } as unknown as State)).toBeNull();
    expect(fighting.see(shown({ mp: 8 }, 13))).toEqual(at(13, "MP"));
  });

  test("is MP or HP that is lower after a time in which it did not read", () => {
    const fighting = seenFrom({ hp: 50, mp: 50 });
    for (let time = 11; time < 40; time += 1) expect(fighting.see(shown({}, time))).toBeNull();
    expect(fighting.see(shown({ hp: 50, mp: 20 }, 40))).toEqual(at(40, "MP"));
  });
});

describe("a gain of EXP", () => {
  /** EXP read at 10, and again only when it is told. */
  const after = (seconds: number): Sign | null => seenFrom({ exp: 100 }).hear(gain(10 + seconds));

  test("stands for the time since the EXP was last read, from more than 5 seconds to 90", () => {
    expect([0.25, 5].map(after)).toEqual([at(10.25, "EXP"), at(15, "EXP")]);
    expect([5.25, 60, 90].map(after)).toEqual([5.25, 60, 90].map((seconds) => ({ at: 10 + seconds, from: 10, readAt: 10, words: "EXP" })));
  });

  test("stands for its own moment after more, and it is known since when the EXP was not read", () => {
    expect([90.25, 30_000].map(after)).toEqual([90.25, 30_000].map((seconds) => ({ at: 10 + seconds, from: 10 + seconds, readAt: 10, words: "EXP" })));
  });

  test("stands for its own moment where the EXP was read unchanged shortly before, or never", () => {
    const fighting = seenFrom({ exp: 100 });
    fighting.see(shown({ exp: 100 }, 69.75));
    expect([fighting.hear(gain(70)), new Fighting().hear(gain(70))]).toEqual([at(70, "EXP"), at(70, "EXP")]);
  });

  const late: Sign = { at: 70, from: 10, readAt: 10, words: "EXP" };
  test("stands for the same when the state with the new EXP comes before the event, also some states before, and MP that fell in the same picture gives way", () => {
    const fighting = seenFrom({ exp: 100, mp: 50 });
    expect(fighting.see(shown({ exp: 140, mp: 40 }, 70))).toBeNull();
    for (const time of [70.25, 70.5]) expect(fighting.see(shown({ exp: 140, mp: 40 }, time))).toBeNull();
    expect(fighting.hear(gain(70))).toEqual(late);
    fighting.see(shown({ exp: 140, mp: 40 }, 71));
    expect(fighting.hear(gain(71.25))).toEqual(at(71.25, "EXP")); // the reading of then is used up
  });

  test("after a level-up too, where the EXP in the state is less than before", () => {
    const fighting = seenFrom({ exp: 100 });
    expect([fighting.see(shown({ exp: 7 }, 70)), fighting.hear(gain(70))]).toEqual([null, late]);
  });

  test("and for its own moment when it follows another whose state has not come, or came later than its event", () => {
    const fighting = seenFrom({ exp: 100, mp: 50 });
    expect([fighting.hear(gain(70)), fighting.hear(gain(70.25))]).toEqual([late, at(70.25, "EXP")]);
    expect(fighting.see(shown({ exp: 180, mp: 40 }, 70.75))).toEqual(at(70.75, "MP"));
    fighting.see(shown({ exp: 180, mp: 40 }, 80));
    expect(fighting.hear(gain(80.25))).toEqual(at(80.25, "EXP"));
  });

  test("and when the event comes first, after which the state says nothing new", () => {
    const fighting = seenFrom({ exp: 100, mp: 50 });
    expect(fighting.hear(gain(70))).toEqual(late);
    expect(fighting.see(shown({ exp: 140, mp: 40 }, 70))).toEqual(at(70, "MP"));
    expect(fighting.hear(gain(70.25))).toEqual(at(70.25, "EXP"));
  });
});
