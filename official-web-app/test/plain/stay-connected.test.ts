// What keeps a page's WebSocket open, and when it gives the page up (the spec's section 5, "The page's script"), with a clock that the
// test moves and made-up answers. The browser tests show the same in a real page.
import { afterEach, beforeEach, describe, expect, it, onTestFinished, vi } from "vitest";
import { stayConnected } from "../../app/(player)/stay-connected.ts";
import { writeMessage } from "../../shared/messages.ts";

const ANN = "the-mark-of-Ann";
const DAY = 24 * 60 * 60; // seconds

/** A made-up WebSocket of a browser. */
class Socket {
  static readonly all: Socket[] = [];
  onopen?: () => void;
  onclose?: (event: { code: number }) => void;
  onmessage?: (event: { data: unknown }) => void;
  close = vi.fn();
  readonly address: string;
  constructor(address: string) {
    this.address = address;
    Socket.all.push(this);
  }
}

type Answer = { status: number; headers: Headers };
/** The server's answer to a renewal, which names the account of the browser's cookie. */
const answer = (status: number, account?: string): Answer => ({ status, headers: new Headers(account === undefined ? {} : { "leafpeek-account": account }) });
const welcome = (version: string, account = ANN) => ({ data: writeMessage({ type: "welcome", version, account }) });

let renewal: () => Promise<Answer>;
const leave = vi.fn();
const versionIs = vi.fn();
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
  versionIs.mockClear();
  renew.mockClear();
  renewal = async () => answer(204, ANN);
  stop = stayConnected({ address: undefined, account: ANN, leave, versionIs });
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
  renewal = async () => answer(401);
  Socket.all[0]!.onclose!({ code: 1006 });
  await vi.advanceTimersByTimeAsync(1000);
  expect(leave).toHaveBeenCalledTimes(1);
  expect(Socket.all).toHaveLength(1);
});

it.each([
  ["the database is away", async () => answer(503)],
  ["the server cannot be reached", async () => { throw new TypeError("Failed to fetch"); }],
])("stays on the page and tries later when %s", async (_, given) => {
  renewal = given;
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
  let give = (_: Answer) => {};
  renewal = () => new Promise((resolve) => { give = resolve; });
  const stopOther = stayConnected({ address: undefined, account: ANN, leave, versionIs });
  stopOther();
  give(answer(401));
  await settled();
  expect(Socket.all).toHaveLength(1);
  expect(leave).not.toHaveBeenCalled();
});

it("in development opens the WebSocket at the session program itself", async () => {
  const stopOther = stayConnected({ address: "ws://localhost:3001/ws", account: ANN, leave, versionIs });
  await settled();
  stopOther();
  expect(Socket.all.at(-1)!.address).toBe("ws://localhost:3001/ws");
});

it.each([["another account", "the-mark-of-Bob"], ["no account", undefined]])("leaves when a renewal names %s, and opens no WebSocket", async (_, account) => {
  renewal = async () => answer(204, account);
  Socket.all[0]!.onclose!({ code: 1006 });
  await vi.advanceTimersByTimeAsync(1000);
  expect(leave).toHaveBeenCalledTimes(1);
  expect(Socket.all).toHaveLength(1);
  await vi.advanceTimersByTimeAsync(120_000);
  expect(renew).toHaveBeenCalledTimes(2);
});

it("closes the WebSocket and leaves when the welcome names another account, whose version it does not tell", async () => {
  Socket.all[0]!.onopen!();
  Socket.all[0]!.onmessage!(welcome("0123456789ab", "the-mark-of-Bob"));
  expect(Socket.all[0]!.close).toHaveBeenCalled();
  expect(leave).toHaveBeenCalledTimes(1);
  expect(versionIs).not.toHaveBeenCalled();
});

it("tells the version of each welcome, and stays", async () => {
  Socket.all[0]!.onmessage!(welcome("0123456789ab"));
  Socket.all[0]!.onclose!({ code: 1001 });
  await vi.advanceTimersByTimeAsync(1000);
  Socket.all[1]!.onmessage!(welcome("ba9876543210"));
  expect(versionIs.mock.calls).toEqual([["0123456789ab"], ["ba9876543210"]]);
  expect(leave).not.toHaveBeenCalled();
});

it.each([['{"type":"later"}'], [""], ["{"], [new ArrayBuffer(1)]])("passes over a message that it does not know: %j", (data) => {
  Socket.all[0]!.onmessage!({ data });
  expect(versionIs).not.toHaveBeenCalled();
  expect(leave).not.toHaveBeenCalled();
  expect(Socket.all[0]!.close).not.toHaveBeenCalled();
});

describe("while it is connected", () => {
  beforeEach(() => Socket.all[0]!.onopen!());

  it("renews the session every 24 hours, on the same WebSocket", async () => {
    for (let day = 0; day < 8; day += 1) await expectTryAfter(DAY);
    expect(Socket.all).toHaveLength(1);
    expect(leave).not.toHaveBeenCalled();
  });

  it.each([["names another account", () => answer(204, "the-mark-of-Bob")], ["says that nobody is signed in", () => answer(401)]])("leaves when that renewal %s", async (_, given) => {
    renewal = async () => given();
    await expectTryAfter(DAY);
    expect(leave).toHaveBeenCalledTimes(1);
    expect(Socket.all[0]!.close).toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(2 * DAY * 1000);
    expect(renew).toHaveBeenCalledTimes(2);
  });

  it("stays when that renewal has no good answer, and tries again a day later", async () => {
    renewal = async () => answer(503);
    await expectTryAfter(DAY);
    renewal = async () => { throw new TypeError("Failed to fetch"); };
    await expectTryAfter(DAY);
    await expectTryAfter(DAY);
    expect(Socket.all).toHaveLength(1);
    expect(leave).not.toHaveBeenCalled();
  });

  it("counts the day anew from each connecting, and never has two such clocks", async () => {
    await vi.advanceTimersByTimeAsync((DAY - 1) * 1000);
    Socket.all[0]!.onclose!({ code: 1006 });
    await expectTryAfter(1); // before the new WebSocket
    Socket.all[1]!.onopen!();
    await expectTryAfter(DAY);
    await expectTryAfter(DAY);
  });

  it("counts no day for a WebSocket that closed while the day's renewal was under way", async () => {
    let give = (_: Answer) => {};
    renewal = () => new Promise((resolve) => { give = resolve; });
    await expectTryAfter(DAY);
    const giveOld = give;
    Socket.all[0]!.onclose!({ code: 1006 });
    renewal = async () => answer(204, ANN);
    await expectTryAfter(1);
    Socket.all[1]!.onopen!();
    giveOld(answer(204, ANN));
    await expectTryAfter(DAY);
    await vi.advanceTimersByTimeAsync(1000);
    expect(renew).toHaveBeenCalledTimes(4);
  });
});
