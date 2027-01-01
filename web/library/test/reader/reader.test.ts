// The page's side of the reader, with a made-up worker.
import { afterEach, describe, expect, it, vi } from "vitest";
import { RESTARTED, RESTARTS } from "../../src/reader/broke.js";
import { OPENING } from "../../src/reader/keeping.js";
import type { FromReader, Keeping, ToReader } from "../../src/reader/messages.js";
import { BrowserReader, type ReaderOptions } from "../../src/reader/reader.js";

const LOOK = { width: 2732, height: 1592, took: 120, perSecond: 2, again: false, slow: null, problem: null };

function started(options?: ReaderOptions) {
  const worker = { postMessage: vi.fn((_message: ToReader, _handed?: Transferable[]) => undefined), terminate: vi.fn(), onmessage: null as unknown, onerror: null as unknown };
  const reader = new BrowserReader("/reader/1-0/worker.js", options, () => worker as unknown as Worker);
  const tell = (...messages: FromReader[]) => messages.forEach((data) => (worker.onmessage as (event: { data: FromReader }) => void)({ data }));
  const sent = <T extends ToReader["type"]>(type: T) => worker.postMessage.mock.calls.map(([message]) => message).filter((message): message is Extract<ToReader, { type: T }> => message.type === type);
  return { reader, worker, tell, sent, breaks: (message?: string) => (worker.onerror as (event: { message?: string }) => void)({ message }) };
}

function share() {
  let settle!: (by: "page" | "browser") => void;
  const ended = new Promise<"page" | "browser">((done) => (settle = done));
  return { pictures: new ReadableStream<VideoFrame>(), browser: "Google Chrome 159 on Win32", ended, stop: vi.fn(() => settle("page")), byTheBrowser: () => settle("browser") };
}

const settled = async (one: Promise<unknown>) => Promise.race([one.then(() => true, () => true), new Promise((done) => setTimeout(done, 0, false))]);

afterEach(() => void vi.restoreAllMocks());

describe("BrowserReader", () => {
  it("loads at once, says what it loads, and shows no view before a share", () => {
    const { reader, tell, sent } = started();
    const heard = vi.fn();
    reader.subscribe(heard);
    expect(sent("load")).toEqual([{ type: "load", checking: false }]);
    expect(sent("hidden")).toEqual([{ type: "hidden", hidden: false }]);
    tell({ type: "loading", part: "leafpeek" });
    expect(reader.current()).toEqual({ stage: "loading", loading: "leafpeek", why: null, sharing: false, keeping: null, leaving: false, look: null, restarted: false });
    tell({ type: "ready" }, { type: "view", view: '{"plugins": []}' });
    expect([reader.current().stage, reader.connection.current()]).toEqual(["ready", { view: null, state: "not_shared", failures: 0 }]);
    expect(heard).toHaveBeenCalledTimes(2);
  });

  it("with a part of the browser's storage says how it stands with that, and goes on loading meanwhile", () => {
    const { reader, tell, sent } = started({ keep: "a-part" });
    expect(sent("load")).toEqual([{ type: "load", checking: false, keep: "a-part" }]);
    expect(reader.current().keeping).toEqual(OPENING);
    tell({ type: "keeping", ...OPENING, state: "elsewhere" }, { type: "loading", part: "leafpeek" });
    expect(reader.current()).toMatchObject({ stage: "loading", loading: "leafpeek", keeping: { state: "elsewhere" } });
    tell({ type: "keeping", ...OPENING, state: "on" }, { type: "ready" });
    expect(reader.current()).toMatchObject({ stage: "ready", keeping: { state: "on" } });
  });

  it("hands a plugin what the page has for it, up to 4,000 bytes, while it is ready", () => {
    const { reader, tell, sent } = started();
    expect(reader.hand("x", 1)).toBe(false); // it still loads
    tell({ type: "ready" });
    expect([reader.hand("x", { a: "\u00e4" }), reader.hand("x", undefined), reader.hand("x", "a".repeat(3998))]).toEqual([true, true, true]);
    expect([reader.hand("x", "a".repeat(3999)), reader.hand("x", "\u00e4".repeat(2000))]).toEqual([false, false]);
    expect(sent("hand")).toEqual(['{"a":"\u00e4"}', "null", `"${"a".repeat(3998)}"`].map((data, n) => ({ type: "hand", ask: n + 1, plugin: "x", data })));
    void reader.finish();
    expect(reader.hand("x", 1)).toBe(false);
  });

  it("tells the page once whether the plugin has got it, and that nothing is running when the reader ends before", () => {
    const { reader, tell, sent } = started(), [first, second, third, late] = [vi.fn(), vi.fn(), vi.fn(), vi.fn()];
    expect(reader.hand("x", 0, late)).toBe(false);
    tell({ type: "ready" });
    for (const answered of [first, second, undefined, third]) expect(reader.hand("x", 1, answered)).toBe(true);
    const [one, two, three] = sent("hand").map(({ ask }) => ask);
    tell({ type: "handed", ask: two!, why: "names" }, { type: "handed", ask: one!, why: null }, { type: "handed", ask: three!, why: null }, { type: "handed", ask: two!, why: null });
    expect([first.mock.calls, second.mock.calls, third.mock.calls]).toEqual([[[null]], [["names"]], []]);
    reader.end();
    reader.end();
    expect([first.mock.calls.length, second.mock.calls.length, third.mock.calls, late.mock.calls]).toEqual([1, 1, [["not running"]], []]);
  });

  it("asks the page for its mark whenever the worker does, and not before", () => {
    let is: boolean | undefined = true;
    const marked = vi.fn(() => is), { tell, sent } = started({ keep: "a-part", marked });
    expect([marked.mock.calls.length, sent("load")]).toEqual([0, [{ type: "load", checking: false, keep: "a-part" }]]);
    for (is of [false, undefined]) tell({ type: "marked" });
    expect(sent("marked")).toEqual([{ type: "marked", is: false }, { type: "marked", is: undefined }]);
    const none = started({ keep: "a-part" });
    none.tell({ type: "marked" });
    expect(none.sent("marked")).toEqual([{ type: "marked", is: undefined }]); // a page without a mark
  });

  it("finishes: the last save is waited for, nothing is taken meanwhile, and then the reader has ended", async () => {
    const { reader, tell, sent, worker } = started({ keep: "a-part" });
    const window = share(), over = reader.read(window);
    tell({ type: "ready" });
    const finished = reader.finish();
    expect(reader.finish()).toBe(finished);
    expect(sent("finish")).toHaveLength(1);
    expect(await reader.connection.send({ turn: "x" })).toEqual({ taken: false, reason: "LeafPeek is not running." });
    tell({ type: "ended", error: null });
    expect(await over).toBeNull();
    const another = share();
    await expect(reader.read(another)).rejects.toThrow("LeafPeek is not running.");
    expect(another.stop).toHaveBeenCalled();
    expect([await settled(finished), worker.terminate.mock.calls.length]).toEqual([false, 0]);
    tell({ type: "finished", why: null });
    expect([await finished, worker.terminate.mock.calls.length, reader.current().stage]).toEqual([null, 1, "ended"]);
    expect(await reader.finish()).toBe("LeafPeek is not running.");
  });

  it("a last save that fails is told and can be tried again, and a reader that ends meanwhile settles it", async () => {
    const { reader, tell, sent, worker } = started({ keep: "a-part" });
    tell({ type: "ready" });
    const first = reader.finish();
    tell({ type: "finished", why: "the disk is full" });
    expect([await first, worker.terminate.mock.calls.length]).toEqual(["the disk is full", 0]);
    const second = reader.finish();
    expect(sent("finish")).toHaveLength(2);
    reader.end();
    expect(await second).toBe("LeafPeek is not running.");
  });

  it("with `waits` loads and leaves the part where it is, until `take` asks for it, once", () => {
    const { reader, sent } = started({ keep: "a-part", waits: true });
    expect(sent("load")).toEqual([{ type: "load", checking: false, keep: "a-part", waits: true }]);
    expect([reader.current().keeping, sent("take").length]).toEqual([{ ...OPENING, state: "waiting" }, 0]);
    reader.take(); // also while it loads
    expect(sent("take")).toEqual([{ type: "take" }]);
    expect(() => reader.take()).toThrow("LeafPeek does not wait to take over.");
    expect(() => started({ keep: "a-part" }).reader.take()).toThrow("LeafPeek does not wait to take over.");
    const over = started({ keep: "a-part", waits: true });
    over.reader.end();
    expect(() => over.reader.take()).toThrow("LeafPeek is not running.");
    expect(over.sent("take")).toEqual([]);
  });

  it("asked by another tab, it says so at once, takes nothing any more, and has ended once all is saved", async () => {
    const { reader, tell, sent, worker } = started({ keep: "a-part" });
    tell({ type: "ready" });
    const over = reader.read(share());
    expect(reader.current().leaving).toBe(false);
    tell({ type: "leaving" });
    expect(reader.current()).toMatchObject({ stage: "ready", leaving: true });
    expect(await reader.connection.send({ turn: "x" })).toEqual({ taken: false, reason: "LeafPeek is not running." });
    await expect(reader.read(share())).rejects.toThrow("LeafPeek is not running.");
    const finished = reader.finish(); // the same save, and not another one
    expect(sent("finish")).toEqual([]);
    tell({ type: "ended", error: null });
    expect(await over).toBeNull();
    expect([await settled(finished), worker.terminate.mock.calls.length]).toEqual([false, 0]);
    tell({ type: "finished", why: null });
    expect([await finished, worker.terminate.mock.calls.length, reader.current().stage]).toEqual([null, 1, "ended"]);
  });

  it("asked by another tab while it cannot save, it stays, and tries again when the page or a tab asks once more", async () => {
    const { reader, tell, sent, worker } = started({ keep: "a-part" });
    tell({ type: "ready" }, { type: "leaving" });
    const first = reader.finish();
    tell({ type: "finished", why: "the disk is full" });
    expect([await first, worker.terminate.mock.calls.length, reader.current().stage]).toEqual(["the disk is full", 0, "ready"]);
    const second = reader.finish();
    expect(sent("finish")).toHaveLength(1);
    tell({ type: "leaving" }); // another tab at the same moment: one save answers both
    expect(reader.finish()).toBe(second);
    tell({ type: "finished", why: null });
    expect([await second, reader.current().stage]).toEqual([null, "ended"]);
  });

  it("hands on the player's answer", () => {
    const { reader, sent } = started({ keep: "a-part" });
    reader.goOn("without the lost files");
    expect(sent("go_on")).toEqual([{ type: "go_on", answer: "without the lost files" }]);
  });

  it("hands on what kind of share it is, as it stands when the reading begins", () => {
    const { reader, sent } = started();
    let surface: "window" | "monitor" = "monitor";
    const window = { ...share(), source: () => ({ surface, scale: null }) };
    surface = "window";
    void reader.read(window);
    expect(sent("share")).toEqual([{ type: "share", pictures: window.pictures, browser: window.browser, surface: "window" }]);
  });

  it("gives the pages the view from the first share on, and keeps it after the end", async () => {
    const { reader, tell, sent, worker } = started();
    const changed = vi.fn();
    reader.connection.subscribe(changed);
    const window = share();
    const over = reader.read(window);
    expect(sent("share")).toEqual([{ type: "share", pictures: window.pictures, browser: window.browser }]);
    expect(worker.postMessage.mock.calls.at(-1)![1]).toEqual([window.pictures]);
    expect(reader.connection.current().state).toBe("connecting");
    tell({ type: "ready" });
    expect(reader.connection.current().state).toBe("connecting");
    tell({ type: "view", view: '{"plugins": []}' });
    const shown = reader.connection.current();
    expect(shown).toEqual({ view: { plugins: [] }, state: "connected", failures: 0 });
    tell({ type: "look", ...LOOK });
    expect(reader.current().look).toEqual(LOOK);
    expect(reader.connection.current()).toBe(shown); // a look alone draws no page again
    window.byTheBrowser();
    expect(await settled(over)).toBe(false); // the worker may still read the last picture
    tell({ type: "ended", error: null });
    expect(await over).toBeNull();
    expect([reader.current().sharing, reader.connection.current()]).toEqual([false, shown]);
    expect(changed).toHaveBeenCalledTimes(2);
  });

  it("stops the share when its pictures end with an error", async () => {
    const { reader, tell } = started();
    const window = share(), over = reader.read(window);
    tell({ type: "ready" }, { type: "ended", error: "the browser gave up" });
    expect(await over).toBe("the browser gave up");
    expect(window.stop).toHaveBeenCalled();
    expect(reader.current().stage).toBe("ready");
    const another = reader.read(share());
    tell({ type: "ended", error: null });
    expect(await another).toBeNull();
  });

  it("is settled only when the browser takes no more pictures either", async () => {
    const { reader, tell } = started();
    const window = share();
    window.stop.mockImplementation(() => undefined); // the browser takes its time
    const over = reader.read(window);
    tell({ type: "ready" }, { type: "ended", error: null });
    expect(await settled(over)).toBe(false);
    window.byTheBrowser();
    expect(await over).toBeNull();
  });

  it("stops a share that cannot be handed to the worker, and can read another one", async () => {
    const { reader, worker, tell } = started();
    const window = share();
    worker.postMessage.mockImplementationOnce(() => {
      throw new DOMException("the stream is locked", "DataCloneError");
    });
    await expect(reader.read(window)).rejects.toThrow("the stream is locked");
    expect(window.stop).toHaveBeenCalled();
    expect([reader.current().sharing, reader.connection.current().state]).toEqual([false, "not_shared"]);
    const another = reader.read(share());
    tell({ type: "ended", error: null });
    expect(await another).toBeNull();
  });

  it.each([
    ["the reader says that it failed", "LeafPeek broke", ({ tell }: ReturnType<typeof started>) => tell({ type: "failed", why: "LeafPeek broke" })],
    ["the worker breaks", "it broke", ({ breaks }: ReturnType<typeof started>) => breaks("it broke")],
    ["the worker's file is not there", "/reader/1-0/worker.js could not be loaded.", ({ breaks }: ReturnType<typeof started>) => breaks(undefined)],
    ["the page ends it", null, ({ reader }: ReturnType<typeof started>) => reader.end()],
  ])("settles everything when %s", async (_, why, breaking) => {
    const one = started(), { reader, tell, worker } = one;
    tell({ type: "ready" });
    const window = share(), over = reader.read(window), asked = reader.connection.send({ type: "click" });
    breaking(one);
    expect(await over).toBe(why);
    expect(window.stop).toHaveBeenCalled();
    expect(await asked).toEqual({ taken: false, reason: "LeafPeek is not running." });
    expect(worker.terminate).toHaveBeenCalledTimes(1);
    expect(reader.current()).toMatchObject({ stage: why === null ? "ended" : "failed", why, sharing: false });
    expect(reader.connection.current().state).toBe("lost");
    expect(await reader.connection.send({})).toEqual({ taken: false, reason: "LeafPeek is not running." });
    const late = share();
    await expect(reader.read(late)).rejects.toThrow("LeafPeek is not running.");
    expect(late.stop).toHaveBeenCalled();
    reader.end();
    expect(worker.terminate).toHaveBeenCalledTimes(1);
  });

  it("refuses a second share beside the first, and stops it", async () => {
    const { reader, tell } = started();
    const first = share(), second = share(), over = reader.read(first);
    await expect(reader.read(second)).rejects.toThrow("already reads a share");
    expect([first.stop.mock.calls.length, second.stop.mock.calls.length]).toEqual([0, 1]);
    tell({ type: "ended", error: null });
    expect(await over).toBeNull();
  });

  it("answers each message by its own number, and refuses one while it loads", async () => {
    const { reader, tell, sent } = started();
    expect(await reader.connection.send({})).toEqual({ taken: false, reason: "LeafPeek is still loading." });
    tell({ type: "ready" });
    const [one, two] = [reader.connection.send({ type: "click" }), reader.connection.send({ type: "input" })];
    const [first, second] = sent("send");
    expect([first.message, second.message]).toEqual([{ type: "click" }, { type: "input" }]);
    tell({ type: "answer", ask: second.ask, reason: "no such part" }, { type: "answer", ask: first.ask, reason: null });
    expect([await one, await two]).toEqual([{ taken: true }, { taken: false, reason: "no such part" }]);
  });

  it("begins once, and only when it was made to check", () => {
    const { reader, sent } = started({ checking: true });
    expect(sent("load")).toEqual([{ type: "load", checking: true }]);
    reader.begin(); // also while it loads
    expect(sent("begin").length).toBe(1);
    expect(() => reader.begin()).toThrow("LeafPeek is not checking.");
    const plain = started();
    expect(() => plain.reader.begin()).toThrow("LeafPeek is not checking.");
    expect([sent("begin").length, plain.sent("begin").length]).toEqual([1, 0]);
    const over = started({ checking: true });
    over.reader.end();
    expect(() => over.reader.begin()).toThrow("LeafPeek is not running.");
  });

  it("tells the player that LeafPeek has started again, before its own notices, for five minutes", async () => {
    const clock = vi.spyOn(performance, "now").mockReturnValue(1000), { reader, tell } = started();
    const look = { type: "look", width: 1, height: 1, took: 1, perSecond: 1, again: false, slow: null, problem: null } as const, own = { text: "its own", tone: "info" };
    const notices = () => (reader.connection.current().view as { notices: unknown[] }).notices;
    tell({ type: "ready" });
    void reader.read(share());
    tell({ type: "view", view: JSON.stringify({ level: 1, notices: [own] }) }, { type: "restarted" });
    expect(reader.current()).toMatchObject({ stage: "ready", restarted: true });
    expect(reader.connection.current().view).toEqual({ level: 1, notices: [{ text: RESTARTED, tone: "warning" }, own] });
    clock.mockReturnValue(1000 + RESTARTS.within - 1);
    tell(look, { type: "view", view: JSON.stringify({ level: 2, notices: [own] }) });
    expect(notices()).toHaveLength(2);
    clock.mockReturnValue(1000 + RESTARTS.within);
    tell(look);
    expect(reader.current().restarted).toBe(false);
    expect(reader.connection.current().view).toEqual({ level: 2, notices: [own] });
  });

  it("that only looks at what is kept shows it without a share, and never takes one", async () => {
    const { reader, tell, sent, worker } = started({ keep: "a-part", looking: true });
    expect(sent("load")).toEqual([{ type: "load", checking: false, keep: "a-part", looking: true }]);
    expect(reader.connection.current()).toEqual({ view: null, state: "not_shared", failures: 0 });
    tell({ type: "ready" });
    expect(reader.connection.current()).toEqual({ view: null, state: "not_shared", failures: 0 });
    const heard = vi.fn();
    reader.connection.subscribe(heard);
    tell({ type: "view", view: '{"level": 1}' });
    expect([reader.connection.current(), heard.mock.calls.length]).toEqual([{ view: { level: 1 }, state: "not_shared", failures: 0 }, 1]);

    const given = share();
    await expect(reader.read(given)).rejects.toThrow("This LeafPeek only looks at what is kept.");
    expect(given.stop).toHaveBeenCalledTimes(1);
    expect(() => reader.begin()).toThrow("LeafPeek is not checking.");
    expect([sent("share"), sent("begin"), reader.current().sharing, worker.terminate.mock.calls.length]).toEqual([[], [], false, 0]);
    expect(reader.connection.current().state).toBe("not_shared");

    // It answers what is typed, and ends like any other
    const typed = reader.connection.send({ type: "input" });
    tell({ type: "answer", ask: sent("send")[0].ask, reason: null });
    expect(await typed).toEqual({ taken: true });
    const last = reader.finish();
    tell({ type: "finished", why: null });
    expect([await last, reader.connection.current()]).toEqual([null, { view: null, state: "lost", failures: 0 }]); // else a page would draw the other plugins too
  });

  it.each([{ checking: true }, { keep: "a-part", waits: true }] as const)("cannot look and have %o too", (more) => {
    expect(() => started({ ...more, looking: true })).toThrow("A reader with `looking` has neither `checking` nor `waits`.");
  });

  it("that looks takes the sentence after a fault away by itself, five minutes after the last one", () => {
    vi.useFakeTimers();
    try {
      const { reader, tell } = started({ looking: true }), own = { text: "its own", tone: "info" };
      const says = () => [reader.current().restarted, (reader.connection.current().view as { notices: { text: string }[] }).notices.map(({ text }) => text)];
      tell({ type: "ready" }, { type: "view", view: JSON.stringify({ notices: [own] }) }, { type: "restarted" });
      expect(says()).toEqual([true, [RESTARTED, "its own"]]);
      vi.advanceTimersByTime(RESTARTS.within - 1000);
      tell({ type: "restarted" });
      vi.advanceTimersByTime(RESTARTS.within - 1);
      expect(says()).toEqual([true, [RESTARTED, "its own"]]);
      vi.advanceTimersByTime(1);
      expect(says()).toEqual([false, ["its own"]]);
      tell({ type: "restarted" });
      reader.end();
      expect(vi.getTimerCount()).toBe(0);
    } finally {
      vi.useRealTimers();
    }
  });

  it("that looks goes on saying what the player must act on, when only the sentence after a fault goes", () => {
    vi.useFakeTimers();
    try {
      const { reader, tell } = started({ keep: "a-part", looking: true });
      const notices = [{ text: "The records could not be read. They are set aside.", tone: "warning" }, { text: "another", tone: "error" }];
      const keeping: Keeping = { ...OPENING, state: "failing", why: "no room", heldBack: [{ what: "databases", plugin: "market_analyzer" }] };
      tell({ type: "ready" }, { type: "restarted" }, { type: "view", view: JSON.stringify({ notices }) }, { type: "keeping", ...keeping });
      vi.advanceTimersByTime(RESTARTS.within - 1);
      tell({ type: "restarted" }); // a second fault begins the time anew
      vi.advanceTimersByTime(RESTARTS.within - 1);
      const now = () => [reader.current().restarted, (reader.connection.current().view as { notices: unknown }).notices, reader.current().keeping];
      expect(now()).toEqual([true, [{ text: RESTARTED, tone: "warning" }, ...notices], keeping]);
      vi.advanceTimersByTime(1);
      expect(now()).toEqual([false, notices, keeping]);
      vi.advanceTimersByTime(RESTARTS.within * 3);
      expect(now()).toEqual([false, notices, keeping]);
    } finally {
      vi.useRealTimers();
    }
  });

  it("keeps the last 2,000 lines, each cut at 2,000 characters, also after it failed", () => {
    const { reader, tell } = started();
    const heard = vi.fn();
    reader.subscribe(heard);
    tell({ type: "line", how: "log", text: "the first" }, { type: "line", how: "error", text: `Traceback\n${"x".repeat(3000)}` });
    expect(reader.lines()).toEqual(["the first", "Traceback", "x".repeat(2000)]);
    expect(heard).not.toHaveBeenCalled();
    for (let n = 0; n < 1999; n += 1) tell({ type: "line", how: "log", text: `line ${n}` });
    tell({ type: "failed", why: "LeafPeek broke" });
    expect([reader.lines().length, reader.lines()[0], reader.lines()[1], reader.lines().at(-1)]).toEqual([2000, "x".repeat(2000), "line 0", "line 1998"]);
  });

  it("counts a silence only while a share is read by a reader that is there", () => {
    let now = 0;
    vi.spyOn(performance, "now").mockImplementation(() => now);
    const { reader, tell } = started();
    void reader.read(share());
    now = 30_000;
    expect(reader.silent()).toBe(0);
    tell({ type: "ready" });
    now = 55_000;
    expect(reader.silent()).toBe(25_000);
    expect(reader.current().stage).toBe("ready"); // nothing but the player ends it
    tell({ type: "look", ...LOOK });
    expect(reader.silent()).toBe(0);
    now = 90_000;
    tell({ type: "ended", error: null });
    now = 200_000;
    expect(reader.silent()).toBe(0);
  });

  it("tells the reader when the page is hidden, and no longer once it has ended", () => {
    const { reader, sent } = started();
    const hidden = vi.spyOn(document, "hidden", "get").mockReturnValue(true);
    document.dispatchEvent(new Event("visibilitychange"));
    expect(sent("hidden").at(-1)).toEqual({ type: "hidden", hidden: true });
    hidden.mockReturnValue(false);
    reader.end();
    document.dispatchEvent(new Event("visibilitychange"));
    expect(sent("hidden").length).toBe(2);
  });

  describe("takes a picture for somebody else", () => {
    const PIXELS = { width: 1, height: 1, covered: new Uint8ClampedArray(4), nearlyWhole: new Uint8ClampedArray(4), found: true };
    function reading() {
      const game = started();
      void game.reader.read({ ...share(), source: () => ({ surface: "window" as const, scale: 2 }) });
      game.tell({ type: "ready" });
      return game;
    }
    /** The page's clock alone goes on, as when the browser holds the timers of a hidden page back. */
    const later = (milliseconds: number) => {
      const now = performance.now() + milliseconds;
      return vi.spyOn(performance, "now").mockImplementation(() => now);
    };

    it("with the view and the look of the picture itself, which were told just before", async () => {
      const { reader, tell, sent } = reading();
      tell({ type: "view", view: '{"values": "old"}' }, { type: "look", ...LOOK });
      const asked = reader.takePicture({ after: 5 });
      expect(sent("picture")).toEqual([{ type: "picture", ask: 1, seconds: 5 }]);
      expect(await settled(asked)).toBe(false);
      tell({ type: "view", view: '{"values": "new"}' }, { type: "look", ...LOOK, took: 99 }, { type: "picture", ask: 1, picture: PIXELS }, { type: "view", view: '{"values": "newer"}' });
      expect(await asked).toEqual({ taken: true, ...PIXELS, view: { values: "new" }, look: { ...LOOK, took: 99 } });
    });

    it("or says why there is none", async () => {
      const { reader, tell } = reading();
      for (const [n, why] of (["share over", "not a window", "none", "cancelled"] as const).entries()) {
        const asked = reader.takePicture();
        tell({ type: "picture", ask: n + 1, picture: null, why });
        expect(await asked).toEqual({ taken: false, why });
      }
    });

    it("and none without a share, or when the reader does not run", async () => {
      const { reader, sent } = started();
      expect(await reader.takePicture()).toEqual({ taken: false, why: "share over" });
      reader.end();
      expect(await reader.takePicture()).toEqual({ taken: false, why: "not running" });
      expect(sent("picture")).toEqual([]);
    });

    it.each(["fails", "ends"])("and is settled when the reader %s meanwhile", async (how) => {
      const { reader, tell } = reading();
      const asked = reader.takePicture({ after: 30 });
      if (how === "fails") tell({ type: "failed", why: "LeafPeek broke" });
      else reader.end();
      expect(await asked).toEqual({ taken: false, why: "not running" });
    });

    it("until the page cancels it, and drops one that was on its way", async () => {
      const { reader, tell, sent } = reading();
      const stop = new AbortController(), asked = reader.takePicture({ after: 1, signal: stop.signal });
      stop.abort();
      expect(await asked).toEqual({ taken: false, why: "cancelled" });
      expect(sent("no_picture")).toEqual([{ type: "no_picture", ask: 1 }]);
      tell({ type: "picture", ask: 1, picture: PIXELS });
      expect(await reader.takePicture({ signal: stop.signal })).toEqual({ taken: false, why: "cancelled" });
      expect(sent("picture")).toHaveLength(1);
    });

    it("and says that none came 10 seconds after it was due, also to the reader", async () => {
      vi.useFakeTimers();
      try {
        const { reader, sent } = reading();
        let answer: unknown = null;
        void reader.takePicture({ after: 3 }).then((told) => (answer = told));
        await vi.advanceTimersByTimeAsync(12_900);
        expect(answer).toBeNull();
        await vi.advanceTimersByTimeAsync(200);
        expect([answer, sent("no_picture")]).toEqual([{ taken: false, why: "late" }, [{ type: "no_picture", ask: 1 }]]);
      } finally {
        vi.useRealTimers();
      }
    });

    it.each([[9900, true], [10_100, false]])("and %i ms after it was due goes by the clock, when its own timer was held back", async (after, taken) => {
      const { reader, tell } = reading();
      const asked = reader.takePicture();
      later(after);
      tell({ type: "picture", ask: 1, picture: PIXELS });
      expect(await asked).toMatchObject(taken ? { taken } : { taken, why: "late" });
      if (!taken) expect(await asked).not.toHaveProperty("covered");
    });
  });
});
