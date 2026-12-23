// The mark of an account. That each page and answer holds the right one, test/database/sign-out.test.ts shows.
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { markOf } from "../../shared/mark.ts";
import { GOOD } from "../settings.ts";

const ACCOUNT = "0b8f7a52-1f0e-4c59-9d43-6c1f0a3f7e21";

beforeEach(() => { for (const [name, value] of Object.entries(GOOD)) vi.stubEnv(name, value); });
afterEach(() => void vi.unstubAllEnvs());

it("is made with LEAFPEEK_SECRET: another secret gives another mark, and the same one always the same", () => {
  const mark = markOf(ACCOUNT);
  expect(mark).toMatch(/^[\w-]{22}$/);
  vi.stubEnv("LEAFPEEK_SECRET", "123456789abcdef0".repeat(4));
  expect(markOf(ACCOUNT)).not.toBe(mark);
  vi.stubEnv("LEAFPEEK_SECRET", GOOD.LEAFPEEK_SECRET);
  expect(markOf(ACCOUNT)).toBe(mark);
});
