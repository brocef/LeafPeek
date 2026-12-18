// Asking for /look.json until LeafPeek answers.
import { describe, expect, it, vi } from "vitest";
import { fetchLook } from "../src/look.js";

const LOOK = { themes: { dark: { tones: { good: { mark: "✓" } } } } };

/** A clock whose timers run only when the test says. */
function fakeClock() {
  const waiting: (() => void)[] = [];
  return {
    clock: { setTimeout: (run: () => void) => waiting.push(run), clearTimeout: () => undefined },
    next: async () => {
      waiting.shift()?.();
      await new Promise((done) => setTimeout(done, 0));
    },
  };
}

function answering(...answers: ("refuse" | number | string)[]) {
  return vi.fn(async () => {
    const answer = answers.length > 1 ? answers.shift()! : answers[0];
    if (answer === "refuse") throw new TypeError("connection refused");
    if (typeof answer === "number") return { status: answer, text: async () => "" } as Response;
    return { status: 200, text: async () => answer } as Response;
  }) as unknown as typeof fetch;
}

describe("fetchLook", () => {
  it("gives the look at once when the first answer is good", async () => {
    const found = vi.fn();
    const { clock } = fakeClock();
    fetchLook(found, answering(JSON.stringify(LOOK)), clock);
    await new Promise((done) => setTimeout(done, 0));
    expect(found.mock.calls).toEqual([[{ good: { mark: "✓", price_mark: null } }]]);
  });

  it("gives no marks after 3 failures in a row, then the real look once one is answered", async () => {
    const found = vi.fn();
    const { clock, next } = fakeClock();
    fetchLook(found, answering("refuse", 404, "not json", JSON.stringify(LOOK)), clock);
    await new Promise((done) => setTimeout(done, 0));
    expect(found).not.toHaveBeenCalled();
    await next();
    expect(found).not.toHaveBeenCalled();
    await next();
    expect(found.mock.calls).toEqual([[{}]]);
    await next();
    expect(found.mock.calls).toEqual([[{}], [{ good: { mark: "✓", price_mark: null } }]]);
  });

  it("asks no more once stopped", async () => {
    const found = vi.fn();
    const { clock, next } = fakeClock();
    const fetcher = answering("refuse");
    const stop = fetchLook(found, fetcher, clock);
    await new Promise((done) => setTimeout(done, 0));
    stop();
    await next();
    expect(fetcher).toHaveBeenCalledTimes(1);
  });
});
