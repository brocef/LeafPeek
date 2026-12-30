// What a setting takes, in the words of `Setting::allowed` (rust/host/src/settings/mod.rs), and the page's own check of a field.
import { describe, expect, it } from "vitest";
import { allowed, check, TOO_LARGE } from "../../src/pages/allowed.js";
import type { Declaration } from "../../src/read/view.js";

function declared(type: Declaration["type"], minimum: number | null = null, maximum: number | null = null): Declaration {
  return { name: "x", type, default: null, description: "", minimum, maximum, no_limit: null, restart: false, choices: null };
}

const PACE: Declaration = { ...declared("integer", 1, 20), no_limit: -1 };

describe("allowed", () => {
  it("writes each form as LeafPeek's program does", () => {
    expect(allowed(declared("integer", 0, 30))).toBe("a whole number from 0 to 30"); // rust/host/src/settings/mod.rs gives the same
    expect(allowed(declared("number", 0.5))).toBe("a number of at least 0.5");
    expect(allowed(declared("integer", null, 9))).toBe("a whole number of at most 9");
    expect(allowed(declared("number"))).toBe("a number");
    expect(allowed(declared("integer"))).toBe("a whole number");
    expect(allowed(declared("number", 0.6, 2.5))).toBe("a number from 0.6 to 2.5");
    expect(allowed(declared("number", 2.0, 10))).toBe("a number from 2 to 10");
    expect(allowed(declared("boolean"))).toBe("true or false");
    expect(allowed(declared("text"))).toBe("text");
    expect(allowed(PACE)).toBe("a whole number from 1 to 20, or -1 for no limit"); // rust/host/tests/settings_files.rs checks this one
  });
});

describe("check", () => {
  it("takes a whole number within the limits, and a minus", () => {
    expect(check(declared("integer", -5, 30), "7")).toEqual({ value: 7 });
    expect(check(declared("integer", -5, 30), "-3")).toEqual({ value: -3 });
    expect(check(declared("integer", 0, 30), " 12 ")).toEqual({ value: 12 });
  });

  it("gives 0 for -0, which JSON sends as 0, so the view's 0 is the value sent", () => {
    for (const [type, text] of [["integer", "-0"], ["number", "-0"], ["number", "-0.0"], ["number", "-0e5"]] as const) {
      const found = check(declared(type, 0, 30), text);
      expect("value" in found && Object.is(found.value, 0)).toBe(true);
    }
  });

  it("refuses a whole number outside the limits, or text that is not one, in the words of allowed", () => {
    for (const text of ["99", "-1", "1.5", "1e3", "", "x", "+3"]) {
      expect(check(declared("integer", 0, 30), text)).toEqual({ problem: "Must be a whole number from 0 to 30" });
    }
  });

  it("takes a decimal number within the limits, and refuses one outside or not finite", () => {
    expect(check(declared("number", 0.6, 2.5), "1.25")).toEqual({ value: 1.25 });
    expect(check(declared("number", 0.6, 2.5), ".75")).toEqual({ value: 0.75 });
    expect(check(declared("number", 0.6, 2.5), "2")).toEqual({ value: 2 });
    for (const text of ["3", "0.5", "1e400", "abc", "", "Infinity"]) {
      expect(check(declared("number", 0.6, 2.5), text)).toEqual({ problem: "Must be a number from 0.6 to 2.5" });
    }
  });

  it("does not send a whole number JavaScript cannot hold exactly, whatever the limits", () => {
    for (const minimum of [null, 0, -100]) {
      expect(check(declared("integer", minimum, null), "9007199254740992")).toEqual({ problem: TOO_LARGE });
      expect(check(declared("integer", null, null), "-9007199254740992")).toEqual({ problem: TOO_LARGE });
    }
    expect(check(declared("integer"), "9007199254740991")).toEqual({ value: 9007199254740991 });
    expect(TOO_LARGE).toBe("Too large for this page; change it in the settings file.");
  });

  it("leaves a limit that is not a safe integer to the host", () => {
    expect(check(declared("integer", 1e20, null), "5")).toEqual({ value: 5 });
    expect(check(declared("number", null, -1e300), "5")).toEqual({ value: 5 });
  });

  it("takes the number that means no limit, and the words for it, and nothing else outside the limits", () => {
    for (const text of ["-1", " -1 ", "no limit", "No limit "]) expect(check(PACE, text)).toEqual({ value: -1 });
    for (const [text, value] of [["1", 1], ["20", 20]] as const) expect(check(PACE, text)).toEqual({ value });
    for (const text of ["0", "-2", "21", "1.5", "", "limit"]) {
      expect(check(PACE, text)).toEqual({ problem: "Must be a whole number from 1 to 20, or -1 for no limit" });
    }
    expect(check(declared("integer", 1, 20), "no limit")).toEqual({ problem: "Must be a whole number from 1 to 20" });
  });

  it("takes any text for a text setting", () => {
    expect(check(declared("text"), " a folder ")).toEqual({ value: " a folder " });
  });
});
