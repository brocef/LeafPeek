import { readFileSync } from "node:fs";
import { expect, it } from "vitest";
import { administratorKey } from "../../container/key.ts";
import { DEVELOPMENT_KEY } from "../settings.ts";

it("makes the key of .env.development out of the secret in compose.dev.yaml, which opens the administrator's addresses in the tests with a sign-in program", () => {
  const [, secret] = readFileSync(new URL("../../compose.dev.yaml", import.meta.url), "utf8").match(/GOTRUE_JWT_SECRET: (\S+)/)!;
  expect(administratorKey(secret!)).toBe(DEVELOPMENT_KEY);
  expect(administratorKey(`${secret}x`)).not.toBe(DEVELOPMENT_KEY);
});
