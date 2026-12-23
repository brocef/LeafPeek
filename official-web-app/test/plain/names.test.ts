// Which names one may sign in with (local development only).
import { afterEach, expect, it, vi } from "vitest";
import { nameFrom } from "../../shared/names.ts";
import { signInByName } from "../../shared/sign-in.ts";
import { GOOD } from "../settings.ts";

afterEach(() => { vi.unstubAllEnvs(); });

it.each([
  ["alex", "alex"], ["Alex", "alex"], ["  ALEX ", "alex"], ["a", "a"], ["7", "7"], ["a-b_c-1", "a-b_c-1"], ["x".repeat(20), "x".repeat(20)],
  ["100000000000000000", "100000000000000000"],
])("%j is the name %j", (typed, name) => {
  expect(nameFrom(typed)).toBe(name);
});

it.each([
  "", "   ", "x".repeat(21), "a b", "a\tb", "a\nb", "a\0", "alex@discord.invalid", "a.b", "a%", "a'b", "<b>", "é", "аlex", // the first letter is Cyrillic
  "ａlex", "ſam", "\u212Aim", "İ", "a\u200Bb", "\u202Ealex", "alex\u0301", "😀",
])("%j is none", (typed) => {
  expect(nameFrom(typed)).toBeUndefined();
});

it("no name at all is none", () => {
  expect(nameFrom(null)).toBeUndefined();
});

it("without the setting nobody signs in with a name, also if something asked for it", async () => {
  for (const [name, value] of Object.entries({ ...GOOD, LEAFPEEK_NAME_SIGN_IN: "" })) vi.stubEnv(name, value);
  await expect(signInByName(new Headers(), "alex")).rejects.toThrow("nobody signs in with a name alone here");
});
