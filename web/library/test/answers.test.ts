// What PollingConnection makes of each answer the page's server gives, from tests/web_cases/answers.json. The Python test
// (tests/test_web_answers.py) posts the same requests to the real server and checks it answers exactly these, so a change on
// either side fails one of the two (the local web app's spec, criterion 29).
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PollingConnection } from "../src/connection/polling.js";
import { REPOSITORY } from "./helpers.js";

interface Case {
  name: string;
  request: { method: string; path: string; body: string; origin: boolean };
  answer: { status: number; body?: string; json_object?: true };
  connection: { view: true } | { taken: true } | { taken: false; reason: string };
}

const CASES: Case[] = JSON.parse(readFileSync(join(REPOSITORY, "tests", "web_cases", "answers.json"), "utf-8")).cases;
const A_VIEW = JSON.stringify({ plugins: [] });

/** A fetch that answers every request with the case's status and body. */
function answering(found: Case) {
  const body = found.answer.json_object ? A_VIEW : found.answer.body ?? "";
  return vi.fn(async () => ({ status: found.answer.status, text: async () => body }) as Response) as unknown as typeof fetch;
}

describe("PollingConnection and the server's answers", () => {
  beforeEach(() => {
    vi.useFakeTimers({ now: 0 });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("reads the shared cases", () => {
    expect(CASES.length).toBe(5);
  });

  for (const found of CASES) {
    it(found.name, async () => {
      const connection = new PollingConnection({ fetch: answering(found) });
      if ("view" in found.connection) {
        await vi.advanceTimersByTimeAsync(0);
        expect(connection.current()).toEqual({ view: JSON.parse(A_VIEW), state: "connected", failures: 0 });
      } else {
        // The fake fetch answers whatever is sent; the request itself is the Python test's.
        expect(await connection.send({ type: "click", plugin: "debugger", id: "x" })).toEqual(found.connection);
      }
      connection.close();
    });
  }
});
