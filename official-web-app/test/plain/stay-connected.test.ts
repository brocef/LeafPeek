// What keeps a page's WebSocket open, and when it gives the page up (the spec's section 5, "The page's script"), with a clock that the
// test moves and made-up answers. The browser tests show the same in a real page.
import { afterEach, beforeEach, expect, it, onTestFinished, vi } from "vitest";
import { stayConnected } from "../../app/(player)/stay-connected.ts";

/** A made-up WebSocket of a browser. */
class Socket {
  static readonly all: Socket[] = [];
  onopen?: () => void;
  onclose?: (event: { code: number }) => void;
  close = vi.fn();
  readonly address: string;
  constructor(address: string) {
    this.address = address;
    Socket.all.push(this);
  }
}

let renewal: () => Promise<{ status: number }>;
const leave = vi.fn();
const renew = vi.fn((_path: string, _options: { method: string; signal: AbortSignal }) => renewal());
const settled = () => vi.advanceTimersByTimeAsync(0);
let stop: () => void;

beforeEach(async () => {
  vi.useFakeTimers();
  vi.stubGlobal("fetch", renew);
  vi.stubGlobal("WebSocket", Socket);
  vi.stubGlobal("location", { origin: "https://play.example" });
  Socket.all.length = 0;
  leave.mockClear();
  renew.mockClear();
  renewal = async () => ({ status: 204 });
  stop = stayConnected(undefined, leave);
  await settled();
});
afterEach(() => {
  stop();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

/** Fails unless the next try comes after just so many seconds. */
async function expectTryAfter(seconds: number): Promise<void> {
  const before = renew.mock.calls.length;
  await vi.advanceTimersByTimeAsync(seconds * 1000 - 1);
  expect(renew).toHaveBeenCalledTimes(before);
  await vi.advanceTimersByTimeAsync(1);
  expect(renew).toHaveBeenCalledTimes(before + 1);
}

it("renews the session, and then opens the WebSocket of the page's own address", () => {
  expect(renew.mock.calls).toEqual([["/session/renew", expect.objectContaining({ method: "POST" })]]);
  expect(Socket.all.map(({ address }) => address)).toEqual(["wss://play.example/ws"]);
  expect(leave).not.toHaveBeenCalled();
});

it("leaves the page when the session has ended, and tries nothing more", async () => {
  Socket.all[0]!.onclose!({ code: 4401 });
  expect(leave).toHaveBeenCalledTimes(1);
  await vi.advanceTimersByTimeAsync(120_000);
  expect(renew).toHaveBeenCalledTimes(1);
});

it("tries again after 1, 2, 4, 8, 16, 30 and 30 seconds, and from 1 again once it was open", async () => {
  for (const seconds of [1, 2, 4, 8, 16, 30, 30]) {
    Socket.all.at(-1)!.onclose!({ code: 1006 });
    await expectTryAfter(seconds);
  }
  Socket.all.at(-1)!.onopen!();
  Socket.all.at(-1)!.onclose!({ code: 1013 });
  await expectTryAfter(1);
  expect(leave).not.toHaveBeenCalled();
});

it("asks whether the session is still there before each new try, and leaves when it is not", async () => {
  renewal = async () => ({ status: 401 });
  Socket.all[0]!.onclose!({ code: 1006 });
  await vi.advanceTimersByTimeAsync(1000);
  expect(leave).toHaveBeenCalledTimes(1);
  expect(Socket.all).toHaveLength(1);
});

it.each([
  ["the database is away", async () => ({ status: 503 })],
  ["the server cannot be reached", async () => { throw new TypeError("Failed to fetch"); }],
])("stays on the page and tries later when %s", async (_, answer) => {
  renewal = answer;
  Socket.all[0]!.onclose!({ code: 1006 });
  await vi.advanceTimersByTimeAsync(1000);
  await expectTryAfter(2);
  expect(Socket.all).toHaveLength(1);
  expect(leave).not.toHaveBeenCalled();
});

it("gives up a renewal that has no answer after 30 seconds, and tries again", async () => {
  // The test's clock does not move the browser's own AbortSignal.timeout, so this one is made of a timer that it does move.
  const timeout = vi.spyOn(AbortSignal, "timeout").mockImplementation((milliseconds) => {
    const end = new AbortController();
    setTimeout(() => end.abort(new DOMException("too late", "TimeoutError")), milliseconds);
    return end.signal;
  });
  onTestFinished(() => timeout.mockRestore());
  renewal = () => new Promise((_, reject) => {
    const { signal } = renew.mock.lastCall![1];
    signal.addEventListener("abort", () => reject(signal.reason));
  });
  Socket.all[0]!.onclose!({ code: 1006 });
  await expectTryAfter(1); // this one has no answer
  await expectTryAfter(30 + 2); // the limit, and then the wait before the next try
  expect(leave).not.toHaveBeenCalled();
});

it("does nothing more once the page is gone", async () => {
  stop();
  expect(Socket.all[0]!.close).toHaveBeenCalled();
  Socket.all[0]!.onclose!({ code: 4401 });
  await vi.advanceTimersByTimeAsync(120_000);
  expect(renew).toHaveBeenCalledTimes(1);
  expect(leave).not.toHaveBeenCalled();
});

it("opens no WebSocket for a page that went away while the session was renewed", async () => {
  let answer = (_: { status: number }) => {};
  renewal = () => new Promise((resolve) => { answer = resolve; });
  const stopOther = stayConnected("ws://localhost:3001/ws", leave);
  stopOther();
  answer({ status: 401 });
  await settled();
  expect(Socket.all).toHaveLength(1);
  expect(leave).not.toHaveBeenCalled();
});

it("in development opens the WebSocket at the session program itself", async () => {
  const stopOther = stayConnected("ws://localhost:3001/ws", leave);
  await settled();
  stopOther();
  expect(Socket.all.at(-1)!.address).toBe("ws://localhost:3001/ws");
});
