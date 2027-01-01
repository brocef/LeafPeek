import { afterEach, expect, it, vi } from "vitest";
import { log } from "../../shared/log.ts";

afterEach(() => { vi.restoreAllMocks(); });

/** What log() writes to the program's output. */
function written(...call: Parameters<typeof log>): string {
  const lines: string[] = [];
  vi.spyOn(process.stdout, "write").mockImplementation((text) => { lines.push(String(text)); return true; });
  log(...call);
  vi.restoreAllMocks();
  return lines.join("");
}

it("writes one line with the time, what happened and the facts", () => {
  expect(written("migration applied", { migration: 1 })).toMatch(/^\d{4}-\d\d-\d\dT[\d:.]+Z migration applied migration=1\n$/);
});

it("writes why a sign-in was refused, when it is one of our own words", () => {
  expect(written("a sign-in was refused", { reason: "expired" })).toMatch(/ a sign-in was refused reason=expired\n$/);
  expect(written("a sign-in was refused", { reason: "MARKER MARKER" as "expired" })).not.toContain("MARKER");
});

it("writes what became of something that was to be saved, when it is a plain word", () => {
  expect(written("development mode was asked to save something", { outcome: "saved" })).toMatch(/ something outcome=saved\n$/);
  expect(written("development mode was asked to save something", { outcome: "MARKER MARKER" })).not.toContain("MARKER");
});

it("writes an error's name and code, and nothing else of it", () => {
  const error = Object.assign(new TypeError("MARKER in the message", { cause: new Error("MARKER in the cause") }), {
    code: "23505", detail: "Key (value)=(MARKER) already exists.", where: "MARKER", query: "MARKER", stack: "MARKER",
  });
  const line = written("a question failed", { error });
  expect(line).toContain("error=TypeError code=23505");
  expect(line).not.toContain("MARKER");
});

it("writes no name or code that is not a plain word", () => {
  const error = Object.assign(new Error("x"), { name: "MARKER\nMARKER", code: "MARKER MARKER" });
  for (const odd of [error, "MARKER thrown as text", null, { code: { MARKER: 1 } }]) {
    const line = written("a question failed", { error: odd });
    expect(line).not.toContain("MARKER");
    expect(line.match(/\n/g)).toHaveLength(1);
  }
});

it("leaves out a fact it does not know", () => {
  const facts = { migration: 2, cookie: "MARKER" };
  expect(written("migration applied", facts)).not.toContain("MARKER");
});
