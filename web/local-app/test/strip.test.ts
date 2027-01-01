// What the small page of the reader says is wrong.
import { describe, expect, it } from "vitest";
import type { ReaderState } from "@leafpeek/web/reader";
import { troubles, written } from "../reader/strip.js";

const LOOK = { width: 2732, height: 1592, took: 100, perSecond: 2, again: false, slow: null, problem: null };
const state = (change: Partial<ReaderState> = {}): ReaderState => ({ stage: "ready", loading: "leafpeek", why: null, sharing: true, keeping: null, leaving: false, restarted: false, look: LOOK, ...change });
const KEEPING: NonNullable<ReaderState["keeping"]> = { state: "on", why: null, lost: [], other: null, empty: false, heldBack: [], files: 1, bytes: 1, savedAt: null };
const DOUBLE = { scale: 2, status_bar: 1500 };

describe("the strip's sentences", () => {
  it("says nothing when all is well, and nothing of the game before the first look and after the share", () => {
    expect(troubles(state(), DOUBLE, 900)).toEqual([]);
    for (const now of ["on", "opening"] as const) expect(troubles(state({ keeping: { ...KEEPING, state: now } }), DOUBLE, 900)).toEqual([]);
    expect(troubles(state({ look: null }), null, 0)).toEqual([]);
    expect(troubles(state({ sharing: false }), null, 0)).toEqual([]);
  });

  it.each([
    ["normal size", state(), { scale: 1, status_bar: 700 }, 0, "normal size"],
    ["no status bar", state(), { scale: 2, status_bar: null }, 0, "sees no status bar"],
    ["a refused picture", state({ look: { ...LOOK, problem: "too large" } }), null, 0, "The last picture was not read: too large"],
    ["a slow computer", state({ look: { ...LOOK, slow: "fewer" } }), DOUBLE, 0, "some gain messages can be missed"],
    ["silence", state(), DOUBLE, 25_400, "said nothing for 25 seconds"],
    ["a failed reader", state({ stage: "failed", why: "LeafPeek broke.", sharing: false }), DOUBLE, 0, "The reader has failed: LeafPeek broke. Start a new one."],
    ["another tab", state({ stage: "loading", sharing: false, keeping: { ...KEEPING, state: "elsewhere" } }), null, 0, "open in another tab"],
    ["damaged files", state({ stage: "loading", sharing: false, keeping: { ...KEEPING, state: "damaged", lost: ["a", "b"] } }), null, 0, "cannot read 2 files"],
    ["files of a newer LeafPeek", state({ stage: "loading", sharing: false, keeping: { ...KEEPING, state: "newer" } }), null, 0, "from a newer LeafPeek"],
    ["a save that failed", state({ keeping: { ...KEEPING, state: "failing", why: "The disk is full." } }), DOUBLE, 0, "The disk is full. It is tried again."],
    ["too much", state({ keeping: { ...KEEPING, state: "full", why: "60 MB" } }), DOUBLE, 0, "too much to keep: 60 MB"],
    ["nothing kept", state({ keeping: { ...KEEPING, state: "off", why: "private window" } }), DOUBLE, 0, "Nothing new is kept in this browser: private window"],
  ] as [string, ReaderState, unknown, number, string][])("tells of %s, in one sentence", (_, now, view, silent, words) => {
    const found = troubles(now, view, silent);
    expect(found.length).toBe(1);
    expect(found[0]).toContain(words);
  });
});

it("lists what each plugin writes on the game, and leaves out one that writes nothing", () => {
  const plugins = [{ title: "Debugger", shapes: [{ shape: "outline" }, { shape: "label", text: "Victoria Road: Kerning City" }, { shape: "text", text: "41" }] }, { title: "Another", shapes: [{ shape: "outline" }] }];
  expect(written({ plugins })).toEqual([["Debugger", ["Victoria Road: Kerning City", "41"]]]);
  expect(written(null)).toEqual([]);
});
