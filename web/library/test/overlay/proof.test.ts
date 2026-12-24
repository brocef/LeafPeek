// @vitest-environment node
// The proofs and the key, from the examples that the program's tests read too (criteria 4 and 23 of "The overlay beside the web app on the same computer").
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";
import { isWritten, prove, proved, random, secretOf } from "../../src/overlay/proof.js";
import { REPOSITORY } from "../helpers.js";

interface Example { address: string; port: number; secret: string; n: string; m: string; overlay: string; page: string; key: string }
const EXAMPLES: Example[] = JSON.parse(readFileSync(join(REPOSITORY, "tests", "overlay_link", "examples.json"), "utf-8")).examples;

it("makes the page's proof and the key, and knows the overlay's, as the program does", async () => {
  expect(EXAMPLES.length).toBeGreaterThan(3);
  for (const { secret: text, overlay, page, key, ...round } of EXAMPLES) {
    const secret = await secretOf(text);
    expect([await prove(secret, "page", round), await prove(secret, "key", round)]).toEqual([page, key]);
    expect(await proved(secret, round, overlay)).toBe(true);
  }
});

it("takes no proof that was made for something else", async () => {
  const [first, second] = EXAMPLES, secret = await secretOf(first.secret);
  expect([first.address, first.n, first.port === second.port]).toEqual([second.address, second.n, false]); // the second is the same for another port
  for (const wrong of [second.overlay, first.page, first.key, first.overlay.slice(1), `${first.overlay}=`, "", null, undefined, 7]) expect(await proved(secret, first, wrong)).toBe(false);
  for (const change of [{ address: "https://example.com" }, { port: 8774 }, { n: first.m }, { m: first.n }]) expect(await proved(secret, { ...first, ...change }, first.overlay)).toBe(false);
  expect(await proved(await secretOf(EXAMPLES[2].secret), first, first.overlay)).toBe(false);
});

it("gives other random bytes each time, and holds a secret that no script reads back", async () => {
  const some = new Set(Array.from({ length: 50 }, random));
  expect([some.size, [...some].every(isWritten)]).toEqual([50, true]);
  await expect(crypto.subtle.exportKey("raw", await secretOf(EXAMPLES[0].secret))).rejects.toThrow();
  for (const wrong of ["", "a".repeat(42), "a".repeat(44), `${"a".repeat(42)}+`, `${"a".repeat(43)}\n`, null, 5]) expect(isWritten(wrong)).toBe(false);
});
