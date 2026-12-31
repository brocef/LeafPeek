import { expect, test } from "vitest";
import { BETWEEN_STEPS, BetweenSteps, LEFT_OUT } from "../../src/reader/plugins/between-steps.js";

const LONG = 1_000_000, drawing = (letter: string) => `{"type":"draw","data":"${letter.repeat(LONG - 25)}"}`, line = `{"type":"log","line":"${"x".repeat(LONG - 25)}"}`;

test("of a flood of drawings those beyond the limit wait, and the next step gets the newest alone", () => {
  const says = new BetweenSteps(), passed = Array.from({ length: 40 }, (_, n) => says.takes(drawing(String(n % 10)))).filter((text) => text !== null);
  expect(passed.length).toBe(Math.floor(BETWEEN_STEPS / drawing("0").length));
  expect(says.next() === drawing("9")).toBe(true);
  expect(says.next()).toBeNull();
  expect(says.takes(drawing("a")) === drawing("a")).toBe(true); // and the count begins anew
  expect(says.takes('{"type":"bye"}')).toBe('{"type":"bye"}');
});

test("a short drawing goes through, and the long one before it never comes after it; a short line leaves it where it is", () => {
  const says = new BetweenSteps();
  for (let n = 0; n < 9; n += 1) says.takes(drawing("a"));
  says.takes('{"type":"log","line":"x"}');
  expect(says.waits).toBe(true);
  expect(says.takes('{"type":"draw"}')).toBe('{"type":"draw"}');
  expect([says.waits, says.next()]).toEqual([false, null]);
});

test("of a flood of lines each beyond the limit is still counted, by a short one in its place", () => {
  const says = new BetweenSteps(), given = Array.from({ length: 20 }, () => says.takes(line));
  expect([given.filter((text) => text === line).length, given.filter((text) => text === LEFT_OUT).length]).toEqual([8, 12]);
  expect(says.next()).toBeNull();
});
