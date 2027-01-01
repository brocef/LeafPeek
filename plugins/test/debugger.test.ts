// What the Debugger's answer books do not ask.
import { expect, test } from "vitest";
import { PANELS_OF_READERS } from "../../web/plugin-kit/src/panels.js";
import { shows } from "../debugger/areas.js";
import { justBefore } from "../debugger/between.js";
import { wide } from "../debugger/geometry.js";
import { fitting } from "../debugger/unread.js";
import { cut, fixed, lettersIn } from "../debugger/words.js";

/** A new reader of LeafPeek's has to be thought of: a label of its own, a group, or the place of another one. Of these two the area is enough. */
test("the Debugger knows how to show what each reader reads, but for two of which it has the box alone", () => {
  expect(Object.keys(PANELS_OF_READERS).filter((reader) => !shows(reader))).toEqual(["to_sell", "character_info"]);
});

test("a text that is cut to a width is as long as it can be", () => {
  /** As the Debugger in Rust did it: each length is tried, the longest first. */
  const tried = (text: string, size: number, room: number): string => {
    for (let longest = lettersIn(text); longest >= 24; longest -= 1) if (wide(cut(text, longest), size) <= room) return cut(text, longest);
    return text;
  };
  // The narrowest and the widest letters, each kind of text that the Debugger writes, and letters that are two units of a JavaScript text
  const texts = [
    "i".repeat(60), "W".repeat(60), "iW".repeat(40), "a. name: the known letters do not fit all of it", "b. lines 2 (STR), 3 (DEX) and 4 (Weapon Def.) of 7 found: label read, value not", "🍁".repeat(30), "a🍁 …".repeat(12),
    "short", "exactly twenty-four long",
  ];
  let isCut = 0;
  for (const text of texts) {
    for (const size of [7.5, 10, 20]) {
      const whole = wide(text, size);
      for (let room = 0; room <= whole + size; room += size / 4) {
        const found = fitting(text, size, room);
        expect(found, `${text} at ${size} in ${room}`).toBe(tried(text, size, room));
        isCut += Number(found !== text);
      }
    }
  }
  expect(isCut).toBeGreaterThan(500);
});

test("a number exactly in the middle is rounded to the even one", () => {
  expect([0.5, 1.5, 2.5, 1234.5, 0.49999999999999994, 2.5000000000000004, -0.5, -1.5].map((number) => fixed(number))).toEqual(["0", "2", "2", "1234", "0", "3", "-0", "-2"]);
  expect([0.25, 0.35, 0.75, 12.05, 3].map((number) => fixed(number, 1))).toEqual(["0.2", "0.3", "0.8", "12.1", "3.0"]);
});

test("the time just before another one is smaller, and nothing lies between them", () => {
  for (const time of [0, 1, 0.1, 1000.25, 1e9, 2 ** 52, -1, -1000.25]) {
    const before = justBefore(time);
    expect(before, String(time)).toBeLessThan(time);
    expect([before, time], String(time)).toContain((before + time) / 2);
  }
  expect([justBefore(0), justBefore(1), justBefore(-1)]).toEqual([-Number.MIN_VALUE, 1 - Number.EPSILON / 2, -1 - Number.EPSILON]);
});
