// The mark beside the data (app/(player)/mark-of-data.ts), with a made-up storage. The reader deletes something only when the mark is surely gone, so a browser that refuses to say must not look like that.
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { markIsThere, marks, setMark, takeMark } from "../../app/(player)/mark-of-data.ts";

let held: Record<string, string>;
beforeEach(() => {
  held = {};
  vi.stubGlobal("localStorage", new Proxy(held, { get: (_, name) => ({ getItem: (key: string) => held[key] ?? null, setItem: (key: string, value: string) => { held[key] = value; }, removeItem: (key: string) => { delete held[key]; } })[name as string] }));
});
afterEach(() => { vi.unstubAllGlobals(); });

it("is there from the time when it is set until it is taken", () => {
  expect(markIsThere("a")).toBe(false);
  setMark("a");
  expect([markIsThere("a"), markIsThere("b"), marks()]).toEqual([true, false, ["a"]]);
  takeMark("a");
  expect([markIsThere("a"), marks()]).toEqual([false, []]);
});

it("is not known when the browser refuses its storage", () => {
  vi.stubGlobal("localStorage", undefined);
  expect([markIsThere("a"), marks()]).toEqual([undefined, []]);
  expect(() => { setMark("a"); takeMark("a"); }).not.toThrow();
});
