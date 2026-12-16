import { describe, expect, it } from "vitest";
import { readLook } from "../src/look/look.js";
import { realLook } from "./helpers.js";

describe("readLook", () => {
  it("finds each tone's mark in the real look.json", () => {
    const look = realLook();
    expect(look.good?.mark).toBe("✓");
    expect(look.bad?.mark).toBe("✕");
    expect(look.warning?.mark).toBe("!");
    expect(look.unknown?.mark).toBe("?");
    expect(look.good?.price_mark).toBe("▼");
    expect(look.neutral?.mark).toBeNull();
  });

  it("gives no mark, and never throws, for a look it cannot read", () => {
    expect(readLook({})).toEqual({});
    expect(readLook(null)).toEqual({});
    expect(readLook("look")).toEqual({});
    expect(readLook({ themes: { dark: { tones: { good: { colour: "x" } } } } })).toEqual({ good: { mark: null, price_mark: null } });
  });
});
