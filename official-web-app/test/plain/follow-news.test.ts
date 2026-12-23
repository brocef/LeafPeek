// When an open page asks for news, and what it does with them, with a clock that the test moves and made-up answers. The browser tests show the same
// in a real page.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { followNews } from "../../app/(player)/follow-news.ts";
import { newsHeader } from "../../shared/news.ts";

const ANN = "the-mark-of-Ann";
const BOB = "the-mark-of-Bob";
const VERSION = "0123456789ab";
const MINUTE = 60; // seconds
const DAY = 24 * 60 * MINUTE;
const RENEWAL = "/session/renew";
const NEWS = "/news";

type Asked = { path: string; signal: AbortSignal };
/** The server's answer when this account is signed in, or nobody. */
const says = (account: string | null, version = VERSION) => new Response(null, { status: account === null ? 401 : 204, headers: newsHeader({ account, version }) });

/** Another tab of the browser, which says for whom the server drew it. */
class Channel {
  static all: Channel[] = [];
  onmessage?: (event: { data: unknown }) => void;
  close = vi.fn();
  postMessage = vi.fn();
  readonly name: string;
  constructor(name: string) {
    this.name = name;
    Channel.all.push(this);
  }
}

let asked: Asked[];
let answer: () => Promise<Response>;
let page: EventTarget & { visibilityState: string };
let site: EventTarget;
const leave = vi.fn();
const versionIs = vi.fn();
const cover = vi.fn();
let stop: () => void;

const pass = (seconds: number) => vi.advanceTimersByTimeAsync(seconds * 1000);
const settled = () => pass(0);
const paths = () => asked.map(({ path }) => path);
const never = () => new Promise<Response>(() => undefined);

beforeEach(async () => {
  vi.useFakeTimers();
  [asked, answer, page, site] = [[], async () => says(ANN), Object.assign(new EventTarget(), { visibilityState: "visible" }), new EventTarget()];
  // As in a browser, a question that is given up fails.
  vi.stubGlobal("fetch", (path: string, { method, signal }: { method: string; signal: AbortSignal }) => {
    expect(method).toBe("POST");
    asked.push({ path, signal });
    return Promise.race([answer(), new Promise<never>((_, reject) => signal.addEventListener("abort", () => reject(signal.reason)))]);
  });
  vi.stubGlobal("document", page);
  vi.stubGlobal("addEventListener", site.addEventListener.bind(site));
  vi.stubGlobal("BroadcastChannel", Channel);
  Channel.all = [];
  for (const spy of [leave, versionIs, cover]) spy.mockReset();
  stop = followNews({ account: ANN, leave, versionIs, cover });
  await settled();
});
afterEach(() => {
  stop();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

function turn(visibilityState: "visible" | "hidden"): void {
  page.visibilityState = visibilityState;
  page.dispatchEvent(new Event("visibilitychange"));
}
/** Lets hours pass in which the page's own clock stands still: the browser froze the tab, or the computer slept. */
const sleep = (seconds: number) => vi.setSystemTime(Date.now() + seconds * 1000);

/** Fails unless the next question comes after just so many seconds. */
async function expectAskAfter(seconds: number, path = NEWS): Promise<void> {
  const before = asked.length;
  await vi.advanceTimersByTimeAsync(seconds * 1000 - 1);
  expect(asked).toHaveLength(before);
  await vi.advanceTimersByTimeAsync(1);
  expect(paths().slice(before)).toEqual([path]);
}
/** Fails if anything is asked any more. */
async function expectSilence(): Promise<void> {
  const before = asked.length;
  await pass(2 * DAY);
  turn("visible");
  site.dispatchEvent(new Event("online"));
  await settled();
  expect(asked).toHaveLength(before);
}

describe("a page asks", () => {
  it("when it opens, for a renewal, whose answer tells the news too: one request", () => {
    expect(paths()).toEqual([RENEWAL]);
    expect(versionIs.mock.calls).toEqual([[VERSION]]);
    expect(leave).not.toHaveBeenCalled();
    expect(cover).not.toHaveBeenCalledWith(true);
  });

  it("5 minutes after each answer", async () => {
    for (let turn = 0; turn < 4; turn += 1) await expectAskAfter(5 * MINUTE);
    answer = async () => { await new Promise((later) => { setTimeout(later, 4000); }); return says(ANN); };
    await expectAskAfter(5 * MINUTE);
    await expectAskAfter(4 + 5 * MINUTE); // from the answer, not from the question
  });

  it("for a renewal in the place of the news once a day has passed since the last one", async () => {
    await pass(3 * DAY - 1);
    const days = paths().map((path, at) => (path === RENEWAL ? at : -1)).filter((at) => at >= 0);
    expect(days).toEqual([0, DAY / 300, (2 * DAY) / 300]);
  });

  it("when the player comes back to the tab, and 5 minutes after that answer; not when they go", async () => {
    await pass(2 * MINUTE);
    turn("hidden");
    await settled();
    expect(asked).toHaveLength(1);
    await pass(MINUTE);
    turn("visible");
    expect(paths()).toEqual([RENEWAL, NEWS]);
    await settled();
    await expectAskAfter(5 * MINUTE);
  });

  it("when the browser is online again", async () => {
    site.dispatchEvent(new Event("online"));
    expect(paths()).toEqual([RENEWAL, NEWS]);
  });

  it("also while it is hidden", async () => {
    turn("hidden");
    await expectAskAfter(5 * MINUTE);
  });

  it("when another tab was drawn for somebody else, and does not take that tab's word", async () => {
    for (const data of [BOB, null]) {
      Channel.all[0]!.onmessage!({ data });
      await settled();
    }
    expect(paths()).toEqual([RENEWAL, NEWS, NEWS]);
    expect(leave).not.toHaveBeenCalled();
    Channel.all[0]!.onmessage!({ data: ANN });
    expect(asked).toHaveLength(3);
  });
});

describe("when there is no news", () => {
  it.each<[string, () => Promise<Response>]>([
    ["the database is away", async () => new Response(null, { status: 503 })],
    ["the proxy answers for a server that is down", async () => new Response("<h1>Bad Gateway</h1>", { status: 502 })],
    ["something else answers that nobody is let in", async () => new Response(null, { status: 401 })],
    ["the server cannot be reached", async () => { throw new TypeError("Failed to fetch"); }],
  ])("%s: the page stays, and asks after 1, 2, 4, 8, 16, 32, 60 and 60 seconds, and from 1 again after good news", async (_, away) => {
    answer = away;
    await expectAskAfter(5 * MINUTE);
    for (const seconds of [1, 2, 4, 8, 16, 32, 60]) await expectAskAfter(seconds);
    answer = async () => says(ANN);
    await expectAskAfter(60);
    answer = away;
    await expectAskAfter(5 * MINUTE);
    await expectAskAfter(1);
    expect(leave).not.toHaveBeenCalled();
    expect(cover).not.toHaveBeenCalledWith(true);
  });

  it("a question that has no answer is given up after 10 seconds, and asked again", async () => {
    answer = never;
    await expectAskAfter(5 * MINUTE);
    await expectAskAfter(10 + 1);
    await expectAskAfter(10 + 2);
    expect(asked.slice(1).map(({ signal }) => signal.aborted)).toEqual([true, true, false]);
  });

  it("the renewal of the page's opening stays due until it is answered", async () => {
    answer = async () => new Response(null, { status: 503 });
    const stopOther = followNews({ account: ANN, leave, versionIs, cover });
    await settled();
    asked.length = 0;
    await pass(1);
    answer = async () => says(ANN);
    await pass(2);
    stopOther();
    expect(paths()).toEqual([RENEWAL, RENEWAL]);
  });
});

describe("the page leaves, and asks nothing more, when the news", () => {
  it.each([["name another account", BOB], ["say that nobody is signed in", null]])("%s", async (_, account) => {
    answer = async () => says(account, "ba9876543210");
    await expectAskAfter(5 * MINUTE);
    expect(leave).toHaveBeenCalledTimes(1);
    expect(versionIs.mock.calls).toEqual([[VERSION]]); // that of the answer before
    await expectSilence();
    expect(leave).toHaveBeenCalledTimes(1);
  });
});

it("tells the version of each answer, and stays", async () => {
  answer = async () => says(ANN, "ba9876543210");
  await pass(5 * MINUTE);
  expect(versionIs.mock.calls).toEqual([[VERSION], ["ba9876543210"]]);
  expect(leave).not.toHaveBeenCalled();
});

it("a new question takes the place of one that is under way, whose late answer counts for nothing", async () => {
  const late = Promise.withResolvers<Response>();
  answer = () => late.promise;
  await pass(5 * MINUTE);
  answer = async () => says(ANN);
  turn("visible");
  expect(asked[1]!.signal.aborted).toBe(true);
  late.resolve(says(null));
  await settled();
  expect(leave).not.toHaveBeenCalled();
  await expectAskAfter(5 * MINUTE); // and only one clock runs
});

describe("a page that comes back after hours in which it stood still", () => {
  beforeEach(() => {
    turn("hidden");
    sleep(8 * 60 * MINUTE);
    cover.mockClear();
  });

  it("is covered at once, asks at once, and is shown once the news name its account", async () => {
    turn("visible");
    expect(cover.mock.calls).toEqual([[true]]); // in the same moment, before the browser draws
    expect(paths()).toEqual([RENEWAL, NEWS]);
    await settled();
    expect(cover.mock.calls).toEqual([[true], [false]]);
    expect(leave).not.toHaveBeenCalled();
  });

  it("stays covered while it leaves for another account", async () => {
    answer = async () => says(BOB);
    turn("visible");
    await settled();
    expect(leave).toHaveBeenCalledTimes(1);
    expect(cover.mock.calls).toEqual([[true]]);
  });

  it("stays covered while the network comes back, and is shown once the news name its account", async () => {
    answer = async () => { throw new TypeError("Failed to fetch"); };
    turn("visible");
    await pass(2);
    expect(cover.mock.calls).toEqual([[true]]);
    answer = async () => says(ANN);
    await pass(1); // its third question
    expect(cover.mock.calls).toEqual([[true], [false]]);
  });

  it("is shown without a network too, once 10 seconds have passed", async () => {
    answer = async () => { throw new TypeError("Failed to fetch"); };
    turn("visible");
    await pass(9);
    expect(cover.mock.calls).toEqual([[true]]);
    await pass(6); // questions after 1, 3, 7 and 15 seconds
    expect(cover.mock.calls).toEqual([[true], [false]]);
  });

  it("is shown after 10 seconds when nobody can say, and is not covered at each later return while the server is away", async () => {
    answer = never;
    turn("visible");
    await pass(10);
    expect(cover.mock.calls).toEqual([[true], [false]]);
    turn("hidden");
    await pass(2 * MINUTE);
    cover.mockClear();
    turn("visible");
    expect(cover).not.toHaveBeenCalledWith(true);
    expect(leave).not.toHaveBeenCalled();
  });
});

it.each([["answered", async () => says(ANN)], ["given up", async () => { throw new TypeError("Failed to fetch"); }]])("a question from before the hours, which is %s only when the page comes back, does not count: the page is covered", async (_, ends) => {
  const old = Promise.withResolvers<Response>();
  answer = () => old.promise;
  await pass(5 * MINUTE);
  turn("hidden");
  sleep(8 * 60 * MINUTE);
  old.resolve(ends());
  await settled();
  cover.mockClear();
  turn("visible");
  expect(cover.mock.calls[0]).toEqual([true]);
});

it.each([[4, false], [5.5, false], [9.9, false], [10.1, true]])("a page that asked nothing for %d minutes is covered at its return: %s", async (minutes, is) => {
  turn("hidden");
  sleep(minutes * MINUTE);
  turn("visible");
  await settled();
  expect(cover.mock.calls.some(([covered]) => covered)).toBe(is);
});

it("asks nothing more, and hears nothing, once the page is gone, also when an answer is still to come", async () => {
  const late = Promise.withResolvers<Response>();
  answer = () => late.promise;
  await pass(5 * MINUTE);
  stop();
  expect(Channel.all[0]!.close).toHaveBeenCalled();
  late.resolve(says(null));
  await expectSilence();
  expect(leave).not.toHaveBeenCalled();
});
