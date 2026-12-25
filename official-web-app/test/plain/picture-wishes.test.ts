// What is remembered of how a player wants pictures to be taken (app/(player)/picture-wishes.ts).
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { forgetWishes, keepWishes, partsWithWishes, wishesOf } from "../../app/(player)/picture-wishes.ts";

const FIRST = { seconds: 5, sound: true };
let kept: Record<string, string>;
beforeEach(() => {
  kept = {};
  vi.stubGlobal("localStorage", new Proxy(kept, { get: (_, name) => ({ getItem: (key: string) => kept[key] ?? null, setItem: (key: string, value: string) => { kept[key] = value; }, removeItem: (key: string) => { delete kept[key]; } })[name as string] }));
});
afterEach(() => void vi.unstubAllGlobals());

it("are 5 seconds and a sound at first, and then what the player chose, each player their own, until it is deleted", () => {
  expect(wishesOf("ann")).toEqual(FIRST);
  keepWishes("ann", { seconds: 12, sound: false });
  expect([wishesOf("ann"), wishesOf("bob"), partsWithWishes()]).toEqual([{ seconds: 12, sound: false }, FIRST, ["ann"]]);
  forgetWishes("ann");
  expect([wishesOf("ann"), partsWithWishes(), Object.keys(kept)]).toEqual([FIRST, [], []]);
});

it.each(["", "x", "null", "7", "[]", '{"seconds":"7"}', '{"seconds":null,"sound":1}'])("are the first ones when %j stands there", (text) => {
  kept["leafpeek-picture-ann"] = text;
  expect(wishesOf("ann")).toEqual(FIRST);
});

it.each([[31, 30], [-1, 0], [2.6, 3], [Number.NaN, 5]])("of %d seconds are kept as %d", (seconds, as) => {
  keepWishes("ann", { seconds, sound: true });
  expect(wishesOf("ann").seconds).toBe(as);
});

it("are the first ones when the browser refuses", () => {
  vi.stubGlobal("localStorage", undefined);
  keepWishes("ann", { seconds: 9, sound: false });
  forgetWishes("ann");
  expect([wishesOf("ann"), partsWithWishes()]).toEqual([FIRST, []]);
});
