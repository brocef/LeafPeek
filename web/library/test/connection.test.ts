// PollingConnection with a fake fetch that answers when the test says, and Vitest's fake timers.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PollingConnection } from "../src/connection/polling.js";

interface Asked {
  address: string;
  init: RequestInit | undefined;
  at: number;
  answer(status: number, body?: string): void;
  fail(): void;
}

/** A fetch whose every request waits until the test answers it (or its signal aborts it). */
function fakeFetch() {
  const asked: Asked[] = [];
  const fetch = vi.fn((address: string, init?: RequestInit) => new Promise<Response>((resolve, reject) => {
    init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
    asked.push({
      address, init, at: Date.now(),
      answer: (status, body = "") => resolve({ status, text: async () => body } as Response),
      fail: () => reject(new TypeError("network error")),
    });
  }));
  return { fetch: fetch as unknown as typeof globalThis.fetch, asked, open: () => asked.length };
}

const VIEW = JSON.stringify({ plugins: {} });
const tick = (ms: number) => vi.advanceTimersByTimeAsync(ms);

describe("PollingConnection", () => {
  beforeEach(() => {
    vi.useFakeTimers({ now: 0 });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("asks when it is made, 50 ms after a success and 1 second after a failure, never two at once", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    expect(asked.map((a) => a.address)).toEqual(["/view"]);
    await tick(100);
    expect(asked).toHaveLength(1); // still waiting for the first answer
    asked[0].answer(200, VIEW);
    await tick(49);
    expect(asked).toHaveLength(1);
    await tick(1);
    expect(asked).toHaveLength(2);
    expect(asked[1].at).toBe(150);
    asked[1].answer(500);
    await tick(999);
    expect(asked).toHaveLength(2);
    await tick(1);
    expect(asked).toHaveLength(3);
    connection.close();
  });

  it("counts a 2-second wait, a network error, a status of 500 and a body that is not an object as failures", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    asked[0].answer(200, VIEW);
    await tick(50);
    await tick(2000); // no answer: the request is cancelled
    expect(connection.current()).toMatchObject({ state: "reconnecting", failures: 1 });
    await tick(1000);
    asked[2].fail();
    await tick(0);
    expect(connection.current().failures).toBe(2);
    await tick(1000);
    asked[3].answer(500, VIEW);
    await tick(0);
    expect(connection.current().failures).toBe(3);
    await tick(1000);
    asked[4].answer(200, "[]");
    await tick(0);
    expect(connection.current()).toMatchObject({ state: "reconnecting", failures: 4 });
    await tick(1000);
    asked[5].answer(200, "not json");
    await tick(0);
    expect(connection.current().failures).toBe(5);
    connection.close();
  });

  it("is connecting before any answer, and lost at 3 seconds when it never had one", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    expect(connection.current()).toEqual({ view: null, state: "connecting", failures: 0 });
    asked[0].fail();
    await tick(0);
    expect(connection.current()).toMatchObject({ state: "connecting", failures: 1 });
    await tick(2999);
    expect(connection.current().state).toBe("connecting");
    await tick(1);
    expect(connection.current().state).toBe("lost");
    connection.close();
  });

  it("is reconnecting after a failure that follows a success, lost 10 seconds after the last success, and connected again on the next", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    asked[0].answer(200, VIEW);
    await tick(0);
    expect(connection.current()).toEqual({ view: { plugins: {} }, state: "connected", failures: 0 });
    await tick(50);
    asked[1].fail();
    await tick(0);
    expect(connection.current()).toMatchObject({ state: "reconnecting", failures: 1 });
    for (let n = 2; asked.length > n - 1 && Date.now() < 9000; n++) {
      await tick(1000);
      asked[n]?.fail();
      await tick(0);
    }
    expect(connection.current().state).toBe("reconnecting");
    expect(connection.current().failures).toBeGreaterThan(2);
    await tick(10_000 - Date.now());
    expect(connection.current().state).toBe("lost");
    await tick(1000);
    asked[asked.length - 1].answer(200, VIEW);
    await tick(0);
    expect(connection.current()).toMatchObject({ state: "connected", failures: 0 });
    connection.close();
  });

  it("does not call its listeners for a body equal to the last one", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    const listener = vi.fn();
    connection.subscribe(listener);
    asked[0].answer(200, VIEW);
    await tick(0);
    expect(listener).toHaveBeenCalledTimes(1);
    const first = connection.current();
    await tick(50);
    asked[1].answer(200, VIEW);
    await tick(0);
    expect(listener).toHaveBeenCalledTimes(1);
    expect(connection.current()).toBe(first);
    await tick(50);
    asked[2].answer(200, JSON.stringify({ plugins: { a: {} } }));
    await tick(0);
    expect(listener).toHaveBeenCalledTimes(2);
    connection.close();
  });

  it("asks every second instead of every 50 ms while the last view's text is over 300,000 bytes", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    const bytes = (text: string) => new TextEncoder().encode(text).length;
    /** A view whose text is exactly `size` bytes of UTF-8, mostly `letter`. */
    const sized = (size: number, letter = "a") => {
      let text = letter.repeat(Math.floor((size - bytes(JSON.stringify({ text: "" }))) / bytes(letter)));
      text += "a".repeat(size - bytes(JSON.stringify({ text })));
      return JSON.stringify({ text });
    };
    const bodies = [sized(300_000), sized(300_001), sized(300_001), sized(300_000, "가"), sized(300_001, "가"), VIEW];
    expect(bodies.map(bytes)).toEqual([300_000, 300_001, 300_001, 300_000, 300_001, VIEW.length]);
    expect(bodies[4].length).toBeLessThan(110_000); // in bytes of UTF-8, not letters
    const waits: number[] = [];
    for (const body of bodies) {
      const before = asked.length;
      const at = Date.now();
      asked[before - 1].answer(200, body);
      while (asked.length === before) await tick(50);
      waits.push(asked[asked.length - 1].at - at);
    }
    // over 300,000 bytes: 1 second, also for the same text again; back to 50 ms after a smaller view
    expect(waits).toEqual([50, 1000, 1000, 50, 1000, 50]);
    connection.close();
  });

  it("asks up to 20 times a second while the view changes, and 5 times once it was the same for 2 seconds", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    let shown = 0;
    /** The requests of a second, each answered at once; the view changes every `every` ms, or never. */
    const second = async (every: number) => {
      const before = asked.length, until = Date.now() + 1000;
      while (Date.now() < until) {
        if (Date.now() % every === 0) shown += 1;
        asked[asked.length - 1].answer(200, JSON.stringify({ shown }));
        await tick(0);
        const open = asked.length;
        while (asked.length === open && Date.now() < until) await tick(10);
      }
      return asked.length - before;
    };
    expect(await second(100)).toBe(20);
    expect(await second(1000)).toBe(20); // a view that changes once a second, as while somebody plays
    expect(await second(Infinity)).toBe(20);
    await second(Infinity);
    expect(await second(Infinity)).toBe(5);
    expect(await second(1000)).toBeGreaterThan(15); // and at once quicker again
    connection.close();
  });

  it("stops calling a listener once it unsubscribes", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    const listener = vi.fn();
    const stop = connection.subscribe(listener);
    stop();
    asked[0].answer(200, VIEW);
    await tick(0);
    expect(listener).not.toHaveBeenCalled();
    connection.close();
  });

  it("makes no request after close()", async () => {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch });
    asked[0].answer(200, VIEW);
    await tick(0);
    connection.close();
    await tick(20_000);
    expect(asked).toHaveLength(1);
  });

  it("asks nothing when its module loads, only when it is made", async () => {
    const fetch = vi.fn();
    vi.stubGlobal("fetch", fetch);
    await import("../src/connection/polling.js");
    expect(fetch).not.toHaveBeenCalled();
    vi.unstubAllGlobals();
  });
});

describe("PollingConnection.send", () => {
  beforeEach(() => {
    vi.useFakeTimers({ now: 0 });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  async function sent(reply: (asked: Asked) => void) {
    const { fetch, asked } = fakeFetch();
    const connection = new PollingConnection({ fetch, view: "/v", send: "/s" });
    const answer = connection.send({ type: "click", plugin: "p", id: "go" });
    reply(asked[1]);
    await tick(0);
    const found = await Promise.race([answer, tick(2000).then(() => answer)]);
    connection.close();
    return { found, asked: asked[1] };
  }

  it("posts the message as JSON to the send address", async () => {
    const { asked } = await sent((a) => a.answer(204));
    expect(asked.address).toBe("/s");
    expect(asked.init?.method).toBe("POST");
    expect(JSON.parse(String(asked.init?.body))).toEqual({ type: "click", plugin: "p", id: "go" });
  });

  it("200 and 204 are taken, and 300 is not", async () => {
    expect((await sent((a) => a.answer(200))).found).toEqual({ taken: true });
    expect((await sent((a) => a.answer(204))).found).toEqual({ taken: true });
    expect((await sent((a) => a.answer(300))).found).toEqual({ taken: false, reason: "LeafPeek did not answer." });
  });

  it("gives a 400's body as the reason", async () => {
    expect((await sent((a) => a.answer(400, "Not a whole number"))).found).toEqual({ taken: false, reason: "Not a whole number" });
  });

  it("says LeafPeek refused it for a 400 with an empty body", async () => {
    expect((await sent((a) => a.answer(400, ""))).found).toEqual({ taken: false, reason: "LeafPeek refused this." });
  });

  it("says LeafPeek did not answer for a 500, a network error and a 2-second wait", async () => {
    const none = { taken: false, reason: "LeafPeek did not answer." };
    expect((await sent((a) => a.answer(500, "boom"))).found).toEqual(none);
    expect((await sent((a) => a.fail())).found).toEqual(none);
    expect((await sent(() => undefined)).found).toEqual(none);
  });
});
