// @vitest-environment node
// The reader's loop with a made-up clock and a made-up LeafPeek: its pace, a slow computer, errors and the end. No test waits for real time.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Broke, RESTARTS } from "../../src/reader/broke.js";
import { tellLines } from "../../src/reader/lines.js";
import type { TakenPixels } from "../../src/reader/covering.js";
import type { FromReader, NotHanded } from "../../src/reader/messages.js";
import { type Core, Reading, type Step, WAITS } from "../../src/reader/reading.js";
import type { Surface } from "../../src/share/share.js";

const TICK = 10; // milliseconds
const PIXELS: TakenPixels = { width: 1, height: 1, covered: new Uint8ClampedArray(4), nearlyWhole: new Uint8ClampedArray(4), found: true };

interface Picture { at: number; displayWidth: number; displayHeight: number; close: ReturnType<typeof vi.fn> }

/** A share whose pictures come every `every` milliseconds, and a LeafPeek that takes `reads` for each. */
function made({ every = 100, reads = 60 } = {}) {
  let blocked = 0; // time that passed while LeafPeek read: nothing else ran in the worker then
  vi.spyOn(performance, "now").mockImplementation(() => Date.now() + blocked);
  const told: FromReader[] = [], looks: { at: number; picture: Picture | null }[] = [], given: Picture[] = [];
  const set = { every, reads, perSecond: 2, throws: null as Error | null, refused: null as string | null, error: null as string | null, view: null as string | null, waits: false, nothing: false, covers: 0,
    fetching: Promise.resolve() as Promise<void> }; // what the browser needs until a picture's pixels are there
  const step = (): Step => ({ view: set.waits ? null : set.view, refused: null, error: null, per_second: set.perSecond, ...(set.waits && { waits: true }) });
  const look = (picture: Picture | null): Step => {
    looks.push({ at: performance.now(), picture });
    blocked += set.reads;
    if (set.throws) throw set.throws;
    return { ...step(), refused: picture ? set.refused : null, error: set.error };
  };
  const core = {
    sharedFrom: vi.fn(), picture: vi.fn(async (picture: unknown) => (await set.fetching, () => look(picture as Picture))), again: vi.fn(() => look(null)), step: vi.fn(step), handle: vi.fn(step), shareOver: vi.fn(), begin: vi.fn(step), look: vi.fn(step), goodbye: vi.fn((): Promise<void> | null => null), close: vi.fn(),
    view: vi.fn((): Step => ({ view: set.view, refused: null, error: null, per_second: set.perSecond })),
    covered: vi.fn((): TakenPixels | null => {
      blocked += set.covers;
      return set.nothing ? null : { ...PIXELS };
    }),
    send: vi.fn((_message: unknown): string | null => null),
    hand: vi.fn((_plugin: string, _data: string): NotHanded | null => null),
  };
  const stepped = vi.fn();
  const reading = new Reading((message) => told.push(message), stepped);
  let source!: ReadableStreamDefaultController<unknown>, next = 0;
  const cancelled = vi.fn();
  const share = (surface?: Surface) => {
    next = performance.now();
    reading.follow(new ReadableStream<unknown>({ start: (controller) => void (source = controller), cancel: cancelled }) as ReadableStream<VideoFrame>, "Google Chrome 159 on Win32", surface);
  };
  const run = async (milliseconds: number) => {
    const end = performance.now() + milliseconds;
    while (performance.now() < end) {
      for (; set.every > 0 && !cancelled.mock.calls.length && next <= performance.now(); next += set.every) {
        const picture = { at: next, displayWidth: 2732, displayHeight: 1592, close: vi.fn() };
        given.push(picture);
        source.enqueue(picture);
      }
      await vi.advanceTimersByTimeAsync(TICK);
    }
  };
  const pass = (milliseconds: number) => void (blocked += milliseconds);
  const of = <T extends FromReader["type"]>(type: T) => told.filter((message): message is Extract<FromReader, { type: T }> => message.type === type);
  return { reading, stepped, core: core as unknown as Core & typeof core, set, told, looks, given, share, run, pass, of, cancelled, source: () => source };
}

const between = (looks: { at: number }[]) => looks.slice(1).map(({ at }, n) => at - looks[n].at);
const mean = (list: number[]) => list.reduce((sum, one) => sum + one, 0) / list.length;

beforeEach(() => void vi.useFakeTimers());
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

const quietConsole = () => ({ error: vi.spyOn(console, "error").mockImplementation(() => undefined), log: vi.spyOn(console, "log").mockImplementation(() => undefined) });

describe("the pace", () => {
  it.each([1, 2, 3, 5])("reads %i a second in the mean when the player chose so, with a picture every 100 ms", async (perSecond) => {
    quietConsole();
    const game = made();
    game.set.perSecond = perSecond;
    game.reading.start(game.core);
    game.share();
    await game.run(20_000);
    const kept = mean(between(game.looks)) * perSecond;
    expect(kept).toBeGreaterThan(900);
    expect(kept).toBeLessThan(1100);
    expect(game.looks.every(({ picture }) => picture !== null)).toBe(true);
    expect(game.of("look").at(-1)!.perSecond).toBeCloseTo(perSecond, 0);
  });

  it("takes the newest picture each 1.2 seconds when reading takes 800 ms, and says after a minute that the computer is slow", async () => {
    quietConsole();
    const game = made({ reads: 800 });
    game.reading.start(game.core);
    game.share();
    await game.run(59_000);
    expect(game.of("look").every(({ slow }) => slow === null)).toBe(true);
    await game.run(4000);
    expect(game.of("look").at(-1)!.slow).toBe("fewer");
    for (const gap of between(game.looks.slice(2))) expect(Math.abs(gap - 1200)).toBeLessThanOrEqual(120);
    for (const { at, picture } of game.looks) expect(at - picture!.at).toBeLessThanOrEqual(100 + TICK);
    expect(game.given.filter(({ close }) => close.mock.calls.length !== 1).length).toBeLessThanOrEqual(1); // all but the one that waits
  });

  it("reads a new picture, and not one that waited, after a reading that took much longer than the others", async () => {
    const game = made({ reads: 250 });
    game.reading.start(game.core);
    game.share();
    for (const reads of [900, 1400, 600]) {
      await game.run(3000);
      const before = game.looks.length;
      game.set.reads = reads;
      while (game.looks.length === before) await game.run(TICK);
      game.set.reads = 250;
    }
    await game.run(3000);
    for (const { at, picture } of game.looks) expect(at - picture!.at).toBeLessThanOrEqual(100 + TICK);
  });

  it("still says so when a picture is quick at times, and when the window stands still for some seconds", async () => {
    quietConsole();
    const game = made({ reads: 800 });
    game.reading.start(game.core);
    game.share();
    for (let round = 0; round < 6; round += 1) {
      await game.run(7000);
      game.set.reads = 100;
      const before = game.looks.length;
      while (game.looks.length === before) await game.run(TICK);
      game.set.reads = 800;
      await game.run(5000);
      [game.set.every, game.set.reads] = [0, 20]; // the last picture again is quick to read
      await game.run(6000);
      [game.set.every, game.set.reads] = [100, 800];
    }
    expect(game.of("look").at(-1)!.slow).toBe("fewer");
  });

  it("gives no picture again while new ones come, however slow the computer", async () => {
    quietConsole();
    const game = made({ reads: 3000 });
    game.reading.start(game.core);
    game.share();
    await game.run(40_000);
    expect(game.looks.length).toBeGreaterThan(7);
    expect(game.looks.every(({ picture }) => picture !== null)).toBe(true);
  });

  it("reads a last picture that came too early as soon as it is due", async () => {
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(1200); // one was read at 1000, and the next is due at 1500
    const before = game.looks.length, last = game.given.at(-1);
    game.set.every = 0;
    await game.run(400);
    expect(game.looks.slice(before).map(({ picture }) => picture)).toEqual([last]);
  });

  it("says that a computer is too slow under one picture in two seconds, and nothing when the player chose few", async () => {
    quietConsole();
    const slow = made({ reads: 1500 });
    slow.reading.start(slow.core);
    slow.share();
    await slow.run(66_000);
    expect(slow.of("look").at(-1)!.slow).toBe("too slow");
    const few = made({ reads: 500 });
    few.set.perSecond = 1;
    few.reading.start(few.core);
    few.share();
    await few.run(66_000);
    expect(few.of("look").at(-1)!.slow).toBeNull();
  });

  it("follows a changed setting from the next picture on", async () => {
    const game = made();
    game.reading.start(game.core);
    game.set.perSecond = 1;
    game.share();
    await game.run(3050);
    game.set.perSecond = 5;
    game.reading.send(1, { type: "setting" });
    const before = game.looks.length;
    await game.run(1000);
    expect(game.looks.length - before).toBeGreaterThanOrEqual(5);
  });

  it.each([2, 3])("is kept by arriving pictures alone, at %i a second, when the browser holds the timers back", async (perSecond) => {
    const game = made();
    game.set.perSecond = perSecond;
    game.reading.start(game.core);
    vi.stubGlobal("setTimeout", () => 0);
    game.share();
    await game.run(10_000);
    expect(Math.abs(mean(between(game.looks)) * perSecond - 1000)).toBeLessThanOrEqual(100);
  });

  it("reads the last picture of a window that stopped changing once, and then gives it again each second", async () => {
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(1040);
    game.set.every = 0;
    await game.run(4000);
    const last = game.looks.filter(({ picture }) => picture !== null).at(-1)!;
    expect(last.picture).toBe(game.given.at(-1));
    const again = game.looks.slice(game.looks.indexOf(last));
    expect(again.length).toBeGreaterThanOrEqual(4);
    for (const gap of between(again)) expect(Math.abs(gap - 1000)).toBeLessThanOrEqual(100);
    expect(game.of("look").at(-1)).toMatchObject({ again: true, slow: null, width: 2732, height: 1592, problem: null });
    game.set.every = 100; // it changes again: nothing is made up for
    const before = game.looks.length;
    await game.run(3000);
    for (const gap of between(game.looks.slice(before)).slice(1)) expect(gap).toBeGreaterThanOrEqual(400);
  });
});

describe("what the page is told", () => {
  it("gets a view only when there is one, and the answer to each message", async () => {
    const game = made();
    game.reading.start(game.core);
    expect([game.told[0].type, game.of("view").length]).toEqual(["ready", 0]);
    game.set.view = '{"plugins": []}';
    game.reading.send(1, { type: "click" });
    game.set.view = null;
    game.core.send.mockReturnValueOnce("there is no plugin 'x'");
    game.reading.send(2, { type: "click" });
    expect(game.of("answer")).toEqual([{ type: "answer", ask: 1, reason: null }, { type: "answer", ask: 2, reason: "there is no plugin 'x'" }]);
    expect(game.of("view")).toEqual([{ type: "view", view: '{"plugins": []}' }]);
    expect(game.core.send.mock.calls).toEqual([[{ type: "click" }], [{ type: "click" }]]);
    expect([game.core.handle.mock.calls.length, game.core.step.mock.calls.length]).toEqual([1, 1]); // a click is handled without looking for a picture
  });

  it("hands a plugin what the page has for it, draws at once and tells the page; nothing is drawn when it did not get it, and the page is told why", async () => {
    const game = made();
    game.reading.hand(1, "x", "1"); // LeafPeek is not there yet
    game.reading.start(game.core);
    const told = game.told.length;
    game.set.view = '{"plugins": []}';
    game.reading.hand(2, "x", "2");
    game.core.hand.mockReturnValueOnce("not running").mockReturnValueOnce("names");
    game.reading.hand(3, "x", "3");
    game.reading.hand(4, "x", "4");
    expect(game.core.hand.mock.calls).toEqual([["x", "2"], ["x", "3"], ["x", "4"]]);
    expect(game.of("handed")).toEqual([[1, "not running"], [2, null], [3, "not running"], [4, "names"]].map(([ask, why]) => ({ type: "handed", ask, why })));
    expect([game.core.handle.mock.calls.length, game.told.slice(told).filter(({ type }) => type !== "handed")]).toEqual([1, [{ type: "view", view: '{"plugins": []}' }]]);
  });

  it("answers a message also when LeafPeek broke over it", async () => {
    const { error } = quietConsole();
    const game = made();
    game.reading.start(game.core);
    game.core.send.mockImplementationOnce(() => {
      throw new Error("Traceback\nKeyError: 'plugin'");
    });
    game.reading.send(7, { type: "click" });
    expect(game.of("answer")).toEqual([{ type: "answer", ask: 7, reason: "KeyError: 'plugin'" }]);
    expect(error).toHaveBeenCalledTimes(1);
  });

  it("makes a step each second without a share, so that ages and notices go on", async () => {
    const game = made();
    game.reading.start(game.core);
    await vi.advanceTimersByTimeAsync(3000);
    expect(game.core.step.mock.calls.length).toBe(4);
    expect(game.of("look")).toEqual([]);
  });

  it("writes one line a minute, with the longest gap and whether the page was hidden", async () => {
    const { log } = quietConsole();
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(30_000);
    game.reading.setHidden(true);
    game.set.every = 0;
    await game.run(1500);
    game.set.every = 100;
    game.reading.setHidden(false);
    await game.run(91_000);
    const lines = log.mock.calls.map(([line]) => String(line));
    expect(lines.length).toBe(2);
    expect(lines[0]).toMatch(/^\d\d:\d\d:\d\d LeafPeek looked 1[12]\d times in 6[01] seconds, (1\.9|2\.0)\d a second\. The longest gap was (9|10)\d\d ms, a look usually took 60 ms, and the page was hidden, at least for a while\.$/);
    expect(lines[1]).toMatch(/The longest gap was 5\d\d ms, .* in front\.$/);
  });
});

describe("a share before LeafPeek is there", () => {
  it("throws older pictures away, reads the newest, and does not count the time to load", async () => {
    const { log } = quietConsole();
    const game = made();
    game.share("window");
    await game.run(70_000);
    expect(game.given.filter(({ close }) => close.mock.calls.length === 0).length).toBe(1);
    game.core.step.mockImplementationOnce(() => {
      game.pass(1500); // the first step starts the plugins
      return { view: null, refused: null, error: null, per_second: 2 };
    });
    game.reading.start(game.core);
    expect(game.core.sharedFrom.mock.calls).toEqual([["Google Chrome 159 on Win32", "window"]]);
    await game.run(3000);
    expect(game.looks[0].at - game.looks[0].picture!.at).toBeLessThanOrEqual(100 + TICK); // none from before that step
    expect(game.of("look").at(-1)!.perSecond).toBeGreaterThan(1.9);
    expect(log.mock.calls).toEqual([]);
  });
});

describe("a reader that checks", () => {
  it("begins when the page says so, and then reads a new picture, none that waited meanwhile", async () => {
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(2000);
    expect(game.core.begin).not.toHaveBeenCalled();
    game.core.begin.mockImplementationOnce(() => {
      game.pass(1500); // the plugins start
      return { view: '{"plugins": []}', refused: null, error: null, per_second: 2 };
    });
    const before = game.looks.length;
    game.reading.begin();
    expect(game.of("view")).toEqual([{ type: "view", view: '{"plugins": []}' }]);
    await game.run(2000);
    expect(game.looks.length).toBeGreaterThan(before + 2);
    for (const { at, picture } of game.looks.slice(before)) expect(at - picture!.at).toBeLessThanOrEqual(100 + TICK);
    expect(game.core.begin).toHaveBeenCalledTimes(1);
  });

  it("keeps the word to begin until LeafPeek is there", () => {
    const game = made();
    game.reading.begin();
    expect(game.core.begin).not.toHaveBeenCalled();
    game.reading.start(game.core);
    expect(game.core.begin).toHaveBeenCalledTimes(1);
  });
});

describe("a reader that looks at what is kept", () => {
  it("has LeafPeek look as soon as it is there, tells the page what it shows, and goes on by steps alone", async () => {
    const game = made({ every: 0 });
    game.core.look.mockImplementationOnce(() => ({ view: '{"plugins": [1]}', refused: null, error: null, per_second: 2 }));
    game.reading.start(game.core, undefined, false, true);
    expect(game.told).toEqual([{ type: "ready" }, { type: "view", view: '{"plugins": [1]}' }]);
    await game.run(5000);
    expect([game.core.look.mock.calls.length, game.core.begin.mock.calls.length, game.looks]).toEqual([1, 0, []]);
    expect(game.core.step.mock.calls.length).toBeGreaterThanOrEqual(4);
  });

  it("is not what any other reader does", async () => {
    for (const checking of [false, true]) {
      const game = made({ every: 0 });
      game.reading.start(game.core, undefined, checking);
      await game.run(2000);
      if (checking) game.reading.begin();
      expect(game.core.look).not.toHaveBeenCalled();
    }
  });
});

describe("the lines", () => {
  it("go to the console as before, and to the page as text", () => {
    const to = { log: vi.fn(), warn: vi.fn(), error: vi.fn() }, { log, error } = to, told: FromReader[] = [];
    const broken = new Error("no room");
    tellLines(to, (message) => told.push(message));
    to.log("all is well");
    to.error("LeafPeek's reader has failed.", broken);
    expect([log.mock.calls, error.mock.calls]).toEqual([[["all is well"]], [["LeafPeek's reader has failed.", broken]]]);
    expect(told).toEqual([{ type: "line", how: "log", text: "all is well" }, { type: "line", how: "error", text: `LeafPeek's reader has failed. ${broken.stack}` }]);
    expect(broken.stack).toContain("no room");
  });
});

describe("errors and the end", () => {
  it("tells why one picture was not read, closes it, and reads the next", async () => {
    const { error } = quietConsole();
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(600);
    game.set.throws = new Error("Traceback\n  File x\nMemoryError: no room");
    await game.run(500);
    game.set.throws = null;
    const wrong = game.of("look").filter(({ problem }) => problem !== null);
    expect(wrong.map(({ problem }) => problem)).toEqual(["MemoryError: no room"]);
    expect(error).toHaveBeenCalledTimes(1);
    await game.run(1000);
    expect(game.of("look").at(-1)!.problem).toBeNull();
    expect(game.looks.every(({ picture }) => picture!.close.mock.calls.length === 1)).toBe(true);
    expect(game.of("failed")).toEqual([]);
  });

  it("keeps the word that a picture was refused until a new one is read, and never fails for it", async () => {
    const game = made();
    game.reading.start(game.core);
    game.set.refused = "too large";
    game.share();
    await game.run(5000);
    game.set.every = 0;
    await game.run(3000);
    expect(game.of("look").length).toBeGreaterThan(10);
    expect(game.of("look").every(({ problem }) => problem === "too large")).toBe(true);
    expect(game.of("look").at(-1)!.again).toBe(true);
    game.set.refused = null;
    game.set.every = 100;
    await game.run(1000);
    expect(game.of("look").at(-1)!.problem).toBeNull();
    expect(game.of("failed")).toEqual([]);
  });

  it("tells an error that LeafPeek caught while it read for as long as it lasts, and never ends for it", async () => {
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(600);
    game.set.error = "ValueError: no such letter";
    const before = game.of("look").length;
    while (game.of("look").length < before + 20) await game.run(TICK);
    expect(game.of("look").slice(before).every(({ problem }) => problem === "ValueError: no such letter")).toBe(true);
    game.set.error = null;
    await game.run(600);
    expect(game.of("look").at(-1)!.problem).toBeNull();
    expect(game.of("failed")).toEqual([]);
  });

  it("takes a caught error away also when the same picture could be read the next time", async () => {
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(600);
    game.set.error = "OSError: the disk is full";
    await game.run(1000);
    game.set.every = 0;
    await game.run(1500);
    expect(game.of("look").at(-1)).toMatchObject({ again: true, problem: "OSError: the disk is full" });
    game.set.error = null;
    await game.run(1500);
    expect(game.of("look").at(-1)).toMatchObject({ again: true, problem: null });
  });

  it("does not fail for looks that throw with good ones between them", async () => {
    quietConsole();
    const game = made();
    game.reading.start(game.core);
    game.share();
    for (let round = 0; round < 4; round += 1) {
      for (const [error, looks] of [[new Error("odd"), 4], [null, 1]] as const) {
        game.set.throws = error;
        for (const until = game.looks.length + looks; game.looks.length < until;) await game.run(TICK);
      }
    }
    expect(game.of("failed")).toEqual([]);
  });

  it("fails when five looks in a row throw, and does nothing more", async () => {
    quietConsole();
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(600);
    game.set.throws = new Error("Pyodide already fatally failed");
    await game.run(6000);
    expect(game.of("failed")).toEqual([{ type: "failed", why: "Pyodide already fatally failed" }]);
    expect(game.told.at(-1)!.type).toBe("failed"); // no `ended` after it
    expect(game.cancelled).toHaveBeenCalled();
    const looks = game.looks.length, steps = game.core.step.mock.calls.length;
    game.reading.send(1, {});
    await vi.advanceTimersByTimeAsync(5000);
    expect([game.looks.length, game.core.step.mock.calls.length, game.core.send.mock.calls.length]).toEqual([looks, steps, 0]);
  });

  it("tells the end of a share once, forgets its picture, and reads another share", async () => {
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(1000);
    game.source().close();
    await vi.advanceTimersByTimeAsync(0);
    expect(game.of("ended")).toEqual([{ type: "ended", error: null }]);
    expect(game.core.shareOver).toHaveBeenCalledTimes(1);
    const looks = game.looks.length;
    await vi.advanceTimersByTimeAsync(3000);
    expect(game.looks.length).toBe(looks);
    expect(game.core.step.mock.calls.length).toBeGreaterThanOrEqual(3);
    game.share("monitor");
    await game.run(1000);
    expect(game.looks.length).toBeGreaterThan(looks);
    expect(game.core.sharedFrom.mock.calls).toEqual([["Google Chrome 159 on Win32", undefined], ["Google Chrome 159 on Win32", "monitor"]]); // one that says nothing hands on nothing
  });

  it("tells the error with which the pictures ended", async () => {
    const game = made();
    game.reading.start(game.core);
    game.share();
    game.source().error(new Error("the browser gave up"));
    await vi.advanceTimersByTimeAsync(0);
    expect(game.of("ended")).toEqual([{ type: "ended", error: "the browser gave up" }]);
  });
});

describe("while the browser still copies a picture", () => {
  /** A reader in the middle of fetching its first picture. `go` lets the browser finish, or fail. */
  async function fetching() {
    quietConsole();
    const game = made();
    let go!: (error?: Error) => void;
    game.set.fetching = new Promise((settle, fail) => (go = (error) => (error ? fail(error) : settle())));
    game.reading.start(game.core);
    game.share("window");
    while (!game.core.picture.mock.calls.length) await game.run(TICK);
    return { ...game, first: game.core.picture.mock.calls[0][0] as unknown as Picture, go: async (error?: Error) => (go(error), game.set.fetching = Promise.resolve(), await vi.advanceTimersByTimeAsync(0)) };
  }
  const closedOnce = (pictures: Picture[]) => pictures.map(({ close }) => close.mock.calls.length);

  it("a click is handled at once, no other look begins, and the look goes on afterwards", async () => {
    const game = await fetching();
    game.reading.send(1, {});
    expect(game.of("answer")).toEqual([{ type: "answer", ask: 1, reason: null }]);
    expect(game.core.handle).toHaveBeenCalledOnce();
    await game.run(3000);
    expect([game.core.picture.mock.calls.length, game.looks.length, game.of("look").length, game.first.close.mock.calls.length]).toEqual([1, 0, 0, 0]);
    await game.go();
    expect(game.looks.map(({ picture }) => picture)).toEqual([game.first]);
    expect(game.first.close).toHaveBeenCalledOnce();
    await game.run(4000); // the reader rests half as long as the look took
    expect(game.looks.length).toBeGreaterThan(3); // and the next ones are read as ever
    expect(game.looks[1].at - game.looks[1].picture!.at).toBeLessThanOrEqual(100 + 2 * TICK);
  });

  it("the share's end drops the picture, and the next share is read", async () => {
    const game = await fetching();
    game.source().close();
    await game.run(TICK);
    expect(game.of("ended")).toEqual([{ type: "ended", error: null }]);
    expect(game.core.shareOver).toHaveBeenCalledOnce();
    await game.go();
    expect([game.looks.length, game.of("look").length, ...closedOnce([game.first])]).toEqual([0, 0, 1]);
    game.share("window");
    await game.run(1000);
    expect(game.looks.length).toBeGreaterThan(0);
    expect(game.looks.every(({ picture }) => picture !== game.first)).toBe(true);
  });

  it("the reader's end drops the picture", async () => {
    const game = await fetching();
    expect(await game.reading.finish()).toBe("ended");
    await game.go();
    await game.run(3000);
    expect([game.looks.length, game.of("look").length]).toEqual([0, 0]);
    expect(closedOnce(game.given.slice(0, 1))).toEqual([1]);
  });

  it("a program made anew over a click does not get the old one's picture, and reads the next", async () => {
    const game = await fetching(), looks: unknown[] = [];
    const next = { ...game.core, picture: vi.fn(async (picture: unknown) => () => (looks.push(picture), game.core.step())) };
    game.reading.start(game.core, { rescue: vi.fn(), make: () => next as unknown as Core, last: async () => null });
    game.core.send.mockImplementationOnce(() => { throw new Broke("", "unreachable"); });
    game.reading.send(1, {});
    expect(game.of("restarted")).toHaveLength(1);
    await game.go();
    expect([game.looks.length, ...closedOnce([game.first])]).toEqual([0, 1]);
    await game.run(1000);
    expect(looks.length).toBeGreaterThan(0);
    expect(looks).not.toContain(game.first);
  });

  it("a picture that cannot be fetched is told and closed, and the next one is read", async () => {
    const game = await fetching();
    await game.go(new Error("a made-up reason"));
    expect(game.of("look")).toMatchObject([{ problem: "a made-up reason" }]);
    expect(closedOnce([game.first])).toEqual([1]);
    await game.run(1000);
    expect(game.looks.length).toBeGreaterThan(0);
    expect(game.of("look").at(-1)!.problem).toBeNull();
  });

  it("a picture that came meanwhile is read in its turn, also when no other one follows", async () => {
    const game = await fetching();
    await game.run(200);
    game.set.every = 0; // the window stands still from now on
    const last = game.given.at(-1)!;
    expect(last).not.toBe(game.first);
    await game.go();
    await game.run(1000);
    expect(game.looks.map(({ picture }) => picture).slice(0, 2)).toEqual([game.first, last]);
    expect(closedOnce(game.given).every((times) => times === 1)).toBe(true);
  });

  it("a picture that the page asked for and that becomes due meanwhile begins no second look", async () => {
    const game = await fetching();
    await game.go();
    await game.run(1000);
    let go!: () => void;
    game.set.fetching = new Promise((settle) => (go = settle));
    game.reading.picture(7, 1); // its countdown ends during the next copy
    const before = game.core.picture.mock.calls.length;
    game.set.every = 100;
    while (game.core.picture.mock.calls.length === before) await game.run(TICK);
    await game.run(3000);
    expect([game.core.picture.mock.calls.length, game.core.covered.mock.calls.length]).toEqual([before + 1, 0]);
    game.set.fetching = Promise.resolve();
    go();
    await game.run(4000); // the reader rests half as long as the look took
    expect(game.of("picture")).toMatchObject([{ ask: 7, picture: PIXELS }]);
  });

  it("a picture that the page asks for comes after it, and is a newer one", async () => {
    const game = await fetching();
    game.reading.picture(7, 0);
    await game.run(1000);
    expect(game.of("picture")).toEqual([]);
    await game.go();
    await game.run(1000);
    expect(game.of("picture")).toMatchObject([{ ask: 7, picture: PIXELS }]);
    expect(game.looks[0].picture).toBe(game.first);
    const kinds = game.told.map(({ type }) => type);
    expect(kinds.slice(0, kinds.indexOf("picture")).filter((type) => type === "look")).toHaveLength(2);
  });
});

describe("a program that breaks off", () => {
  const broke = () => new Broke("a.rs:1:2", "unreachable");
  function breakable(checking = false, looking = false) {
    const said = quietConsole(), game = made();
    const recovery = { rescue: vi.fn(), make: vi.fn((_checking: boolean): Core => game.core), last: vi.fn(async (): Promise<string | null> => null) };
    game.reading.start(game.core, recovery, checking, looking);
    return { ...game, said, recovery };
  }

  it("is made anew over a picture, is told of the share and of what the page had handed over, and reads the next one", async () => {
    const game = breakable(), order: string[] = [];
    game.share("window");
    game.reading.hand(1, "party", "[1]");
    game.reading.hand(2, "party", "[2]");
    game.reading.hand(5, "turned_off", "[5]");
    game.core.hand.mockReturnValueOnce("names").mockReturnValueOnce("not running").mockReturnValueOnce("not running");
    game.reading.hand(3, "stood_in", "[3]"); // kept for LeafPeek's own, which can get its place back
    game.reading.hand(4, "nobody", "[4]");
    game.reading.hand(6, "turned_off", "null"); // the party is over while it is off, and must not come back with the program
    await game.run(600);
    game.recovery.rescue.mockImplementation(() => void order.push("rescue"));
    game.recovery.make.mockImplementation(() => { order.push("make"); game.set.throws = null; return game.core; });
    for (const call of ["sharedFrom", "step", "hand"] as const) game.core[call].mockClear();
    game.set.throws = broke();
    const before = game.looks.length;
    await game.run(1200);
    expect(order).toEqual(["rescue", "make"]);
    expect(game.recovery.make).toHaveBeenCalledWith(false);
    expect(game.core.sharedFrom.mock.calls).toEqual([["Google Chrome 159 on Win32", "window"]]);
    expect(game.core.step).toHaveBeenCalled();
    expect(game.core.hand.mock.calls).toEqual([["party", "[2]"], ["stood_in", "[3]"]]);
    expect(game.of("restarted")).toHaveLength(1);
    expect(game.of("look").map(({ problem }) => problem)).toContain("LeafPeek broke at a.rs:1:2.");
    expect(game.of("look").at(-1)!.problem).toBeNull();
    expect(game.looks.length).toBeGreaterThan(before + 1);
    expect([game.of("failed"), game.recovery.last.mock.calls]).toEqual([[], []]);
  });

  it("is made anew over a click, which is answered once and not given to it again", async () => {
    const game = breakable();
    game.core.send.mockImplementationOnce(() => { throw broke(); });
    game.reading.send(7, { type: "click" });
    expect(game.of("answer")).toEqual([{ type: "answer", ask: 7, reason: "LeafPeek broke at a.rs:1:2." }]);
    expect([game.of("restarted").length, game.core.send.mock.calls.length]).toEqual([1, 1]);
  });

  it("still checks when it checked, and no longer once the page let it begin", () => {
    const game = breakable(true), breaks = () => {
      game.core.send.mockImplementationOnce(() => { throw broke(); });
      game.reading.send(1, {});
    };
    breaks();
    game.reading.begin();
    breaks();
    expect(game.recovery.make.mock.calls).toEqual([[true], [false]]);
  });

  it("that looked goes on looking: nothing else starts in the one made anew", () => {
    const game = breakable(false, true), calls: string[] = [];
    for (const call of ["look", "step", "begin"] as const) game.core[call].mockClear().mockImplementation(() => { calls.push(call); return { view: null, refused: null, error: null, per_second: 2 }; });
    for (const ask of [1, 2]) {
      game.core.send.mockImplementationOnce(() => { throw broke(); });
      game.reading.send(ask, {});
    }
    expect(game.recovery.make.mock.calls).toEqual([[true], [true]]);
    expect(calls).toEqual(["look", "step", "look", "step"]);
    expect(game.of("restarted")).toHaveLength(2);
  });

  it("ends when it breaks for the fourth time within five minutes, and tells the page once the last save is made", async () => {
    const game = breakable();
    let made!: (why: string | null) => void;
    game.recovery.last.mockImplementation(() => new Promise((settle) => (made = settle)));
    game.set.throws = broke();
    game.share();
    await game.run(10_000);
    expect([game.recovery.make.mock.calls.length, game.recovery.rescue.mock.calls.length, game.of("restarted").length]).toEqual([3, 4, 3]);
    expect(game.of("failed")).toEqual([]);
    made(null);
    await vi.advanceTimersByTimeAsync(0);
    expect(game.of("failed")).toEqual([{ type: "failed", why: "LeafPeek broke at a.rs:1:2." }]);
  });

  it("goes on for as long as it breaks seldom", async () => {
    const game = breakable();
    for (let time = 0; time < 9; time += 1) {
      game.core.send.mockImplementationOnce(() => { throw broke(); });
      game.reading.send(time, {});
      game.pass(RESTARTS.within / 3 + 1);
    }
    expect([game.of("restarted").length, game.of("failed")]).toEqual([9, []]);
  });

  it("ends when it breaks at each start too, also when the last save is refused or never ends", async () => {
    for (const [last, why] of [[async () => "the disk is full", "the disk is full"], [() => new Promise<null>(() => undefined), "the browser has not finished it"]] as const) {
      const game = breakable();
      game.recovery.last.mockImplementation(last);
      game.recovery.make.mockImplementation(() => { throw broke(); });
      game.core.send.mockImplementationOnce(() => { throw broke(); });
      game.reading.send(1, {});
      await vi.advanceTimersByTimeAsync(10_000);
      expect(game.recovery.make).toHaveBeenCalledTimes(3);
      expect(game.of("failed")).toEqual([{ type: "failed", why: `LeafPeek broke at a.rs:1:2. The last save could not be made: ${why}.` }]);
    }
  });

  it("has its files taken out also when it breaks at its end", async () => {
    const game = breakable();
    game.core.close.mockImplementationOnce(() => { throw broke(); });
    expect(await game.reading.finish()).toBe("broke");
    expect([game.recovery.rescue.mock.calls.length, game.recovery.make.mock.calls.length]).toEqual([1, 0]);
  });

  it.each(["step", "handle", "picture"] as const)("is made anew also when it breaks over the save that follows a %s", async (after) => {
    const game = breakable();
    game.share();
    await game.run(100);
    let when = 0;
    const step = (): Step => {
      when = 1;
      return { view: null, refused: null, error: null, per_second: 2 };
    };
    if (after === "picture") game.core.picture.mockImplementationOnce(async () => step);
    else game.core[after].mockImplementationOnce(step);
    game.stepped.mockImplementation(() => { if (when === 1) { when = 2; throw broke(); } });
    if (after === "handle") game.reading.send(1, {});
    if (after === "step") {
      game.set.every = 0;
      game.source().close();
    }
    await game.run(3000);
    expect([when, game.recovery.rescue.mock.calls.length, game.recovery.make.mock.calls.length, game.of("restarted").length, game.of("failed")]).toEqual([2, 1, 1, 1, []]);
  });
});

describe("a picture for somebody else", () => {
  /** A game that is read since a while, in a window that is shared alone. */
  async function read(how?: Parameters<typeof made>[0]) {
    quietConsole();
    const game = made(how);
    game.reading.start(game.core);
    game.share("window");
    await game.run(1200);
    return game;
  }
  const none = (ask: number, why: string) => ({ type: "picture", ask, picture: null, why });

  it.each(["monitor", "browser", "unknown", undefined] as const)("is refused at once when the kind of share is %s", async (surface) => {
    const game = made();
    game.reading.start(game.core);
    game.share(surface);
    await game.run(1000);
    game.reading.picture(1, 0);
    expect(game.of("picture")).toEqual([none(1, "not a window")]);
    await game.run(1000);
    expect([game.of("picture").length, game.core.covered.mock.calls.length]).toEqual([1, 0]);
  });

  it("is refused when nothing is shared", async () => {
    const game = made();
    game.reading.start(game.core);
    game.reading.picture(1, 0);
    expect(game.of("picture")).toEqual([none(1, "share over")]);
  });

  it("comes after the countdown and the rest, by arriving pictures alone, when the browser holds the timers back", async () => {
    for (const seconds of [2, 3.33]) {
      const game = await read({ reads: 60 });
      vi.stubGlobal("setTimeout", () => 0);
      const asked = performance.now();
      game.reading.picture(1, seconds);
      while (game.of("picture").length === 0) await game.run(TICK);
      const { at, picture } = game.looks.at(-1)!;
      expect(at).toBeGreaterThanOrEqual(asked + 1000 * seconds);
      expect(at).toBeLessThanOrEqual(asked + 1000 * seconds + 130 + TICK); // the next picture, or the one after the rest
      expect(at - picture!.at).toBeLessThanOrEqual(100 + TICK);
      expect(game.of("picture")).toEqual([{ type: "picture", ask: 1, picture: PIXELS }]);
      vi.unstubAllGlobals();
    }
  });

  it("does not wait for the next turn of the pace", async () => {
    const game = await read();
    game.set.perSecond = 1;
    game.reading.send(1, {});
    const before = game.looks.length;
    while (game.looks.length === before) await game.run(TICK); // the next turn is a second away
    const asked = performance.now();
    game.reading.picture(1, 0);
    while (game.of("picture").length === 0) await game.run(TICK);
    expect(performance.now() - asked).toBeLessThan(200);
  });

  it("is the last one that was read when the window stands still, and then nothing is read for it", async () => {
    const game = await read();
    game.set.every = 0;
    await game.run(700);
    const asked = performance.now(), looks = game.looks.filter(({ picture }) => picture).length;
    game.reading.picture(1, 1.5);
    await game.run(1500 - TICK);
    expect(game.of("picture")).toEqual([]);
    await game.run(200);
    expect(game.of("picture")).toEqual([{ type: "picture", ask: 1, picture: PIXELS }]);
    expect(performance.now() - asked).toBeLessThanOrEqual(1700 + 2 * TICK);
    expect(game.looks.filter(({ picture }) => picture).length).toBe(looks);
  });

  it("is the newest of those that came during a long look, with the end of the countdown in it", async () => {
    const game = await read();
    const before = game.looks.length, next = game.looks.at(-1)!.at + 500;
    game.set.reads = 450;
    game.reading.picture(1, (next + 200 - performance.now()) / 1000);
    while (game.looks.length === before) await game.run(TICK);
    const long = game.looks.at(-1)!;
    expect(game.of("picture")).toEqual([]);
    game.set.reads = 60;
    while (game.of("picture").length === 0) await game.run(TICK);
    const taken = game.looks.at(-1)!, waited = game.given.filter(({ at }) => at > long.at && at <= taken.at);
    expect(game.looks.length).toBe(before + 2);
    expect(waited.length).toBeGreaterThanOrEqual(3);
    expect(taken.picture).toBe(waited.at(-1));
  });

  it("is told right after the view and the look of the same picture, and no other message holds pixels", async () => {
    const game = await read();
    game.set.view = '{"values": 1}';
    game.reading.picture(1, 0);
    while (game.of("picture").length === 0) await game.run(TICK);
    const at = game.told.findIndex(({ type }) => type === "picture");
    expect(game.told.slice(at - 2, at + 1).map(({ type }) => type)).toEqual(["view", "look", "picture"]);
    await game.run(3000);
    const holds = (what: unknown): boolean => ArrayBuffer.isView(what) || what instanceof ArrayBuffer || (typeof what === "object" && what !== null && Object.values(what).some(holds));
    expect(game.told.filter(holds)).toEqual([game.told[at]]);
  });

  it("does not come after the page has cancelled, and only the last one that was asked for comes", async () => {
    const game = await read();
    game.reading.picture(1, 1);
    await game.run(500);
    game.reading.noPicture(7); // another one
    game.reading.noPicture(1);
    game.reading.noPicture(1);
    await game.run(2000);
    expect(game.of("picture")).toEqual([none(1, "cancelled")]);
    game.reading.picture(2, 1);
    game.reading.picture(3, 0.5);
    await game.run(2000);
    expect(game.of("picture").slice(1)).toEqual([none(2, "cancelled"), { type: "picture", ask: 3, picture: PIXELS }]);
    expect(game.core.covered).toHaveBeenCalledTimes(1);
  });

  it("does not come when the share, or the reader, ends during the countdown", async () => {
    for (const end of [(game: Awaited<ReturnType<typeof read>>) => game.source().close(), (game: Awaited<ReturnType<typeof read>>) => void game.reading.finish()]) {
      const game = await read();
      game.reading.picture(1, 2);
      end(game);
      await vi.advanceTimersByTimeAsync(5000);
      expect(game.of("picture")).toEqual([none(1, "share over")]);
      expect(game.core.covered).not.toHaveBeenCalled();
    }
  });

  it("is none when LeafPeek has none, as after a refused picture, and when reading it or covering it broke", async () => {
    const game = await read();
    const ask = async (n: number) => {
      game.reading.picture(n, 0);
      while (game.of("picture").length < n) await game.run(TICK);
      return game.of("picture").at(-1);
    };
    game.set.nothing = true;
    expect(await ask(1)).toEqual(none(1, "none"));
    game.set.nothing = false;
    game.core.covered.mockImplementationOnce(() => { throw new Error("it broke"); });
    expect(await ask(2)).toEqual(none(2, "none"));
    expect(await ask(3)).toMatchObject({ picture: PIXELS });
  });

  it("is none while the reader still loads, and comes when it has loaded by then", async () => {
    quietConsole();
    const game = made();
    game.share("window");
    game.reading.picture(1, 0.5);
    await game.run(1000);
    expect(game.of("picture")).toEqual([none(1, "none")]);
    game.reading.picture(2, 2);
    game.reading.start(game.core);
    await game.run(3000);
    expect(game.of("picture").at(-1)).toEqual({ type: "picture", ask: 2, picture: PIXELS });
  });

  it("lets the computer rest for the time that it took too, so that the next picture read is a new one", async () => {
    const game = await read();
    game.set.covers = 900;
    game.reading.picture(1, 0);
    while (game.of("picture").length === 0) await game.run(TICK);
    const before = game.looks.length;
    await game.run(3000);
    for (const { at, picture } of game.looks.slice(before)) expect(at - picture!.at).toBeLessThanOrEqual(100 + TICK);
  });
});

describe("keeping", () => {
  it("each step is followed by a word to whoever saves, with a share and without one", async () => {
    quietConsole();
    const game = made({ every: 0 });
    game.reading.start(game.core);
    expect(game.stepped).toHaveBeenCalledTimes(1);
    await game.run(3000);
    expect(game.stepped.mock.calls.length).toBeGreaterThanOrEqual(3); // the host's own steps
    game.set.every = 100;
    game.share();
    const before = game.stepped.mock.calls.length, looks = game.looks.length;
    await game.run(5000);
    expect(game.stepped.mock.calls.length - before).toBeGreaterThanOrEqual(game.looks.length - looks);
    game.reading.send(1, {});
    expect(game.core.handle).toHaveBeenCalled();
  });

  it("finishing says that LeafPeek ended well", async () => {
    const game = made();
    game.reading.start(game.core);
    expect(await game.reading.finish()).toBe("ended");
  });

  it("waits for the plugins before LeafPeek itself ends, and reads nothing more meanwhile", async () => {
    const game = made();
    game.reading.start(game.core);
    game.share();
    await game.run(1000);
    let over!: () => void;
    game.core.goodbye.mockReturnValue(new Promise((settle) => (over = settle)));
    const end = game.reading.finish(), looks = game.looks.length;
    await game.run(1000);
    expect([game.looks.length, game.core.close.mock.calls.length]).toEqual([looks, 0]);
    over();
    expect([await end, game.core.close.mock.calls.length]).toEqual(["ended", 1]);
  });

  it("takes the files out of a LeafPeek that breaks while its plugins save", async () => {
    quietConsole();
    const game = made(), recovery = { rescue: vi.fn(), make: vi.fn(), last: vi.fn() };
    game.reading.start(game.core, recovery);
    game.core.goodbye.mockReturnValue(Promise.reject(new Broke("a.rs:1:2", "")));
    expect(await game.reading.finish()).toBe("broke");
    expect([recovery.rescue.mock.calls.length, game.core.close.mock.calls.length]).toEqual([1, 0]);
  });

  it("finishing ends the share and LeafPeek, once, and nothing runs afterwards", async () => {
    quietConsole();
    const game = made();
    expect(await game.reading.finish()).toBe("did not run"); // it still loads
    game.reading.start(game.core);
    game.share();
    await game.run(1000);
    game.core.close.mockImplementation(() => { throw new Error("a plugin's error"); });
    expect(await game.reading.finish()).toBe("broke");
    expect([game.cancelled.mock.calls.length, game.of("ended")]).toEqual([1, [{ type: "ended", error: null }]]);
    const looks = game.looks.length, steps = game.core.step.mock.calls.length;
    await game.run(5000);
    game.reading.send(1, {});
    game.reading.begin();
    expect(await game.reading.finish()).toBe("did not run");
    expect([game.core.close.mock.calls.length, game.looks.length, game.core.step.mock.calls.length, game.core.send.mock.calls.length, game.core.begin.mock.calls.length]).toEqual([1, looks, steps, 0, 0]);
  });
});

describe("plugins that run shut in", () => {
  /** A LeafPeek whose steps wait for them, right after its first one. */
  async function waiting() {
    const game = made({ every: 0 });
    game.reading.start(game.core);
    await game.run(20);
    Object.assign(game.set, { waits: true, view: "with what had come by then" });
    game.told.length = 0;
    return game;
  }
  const answer = (view: string | null, waits = false): Step => ({ view, refused: null, error: null, per_second: 2, ...(waits && { waits }) });
  const views = (game: ReturnType<typeof made>) => game.of("view").map(({ view }) => view);

  it("the view is told once, as soon as they have all answered", async () => {
    const game = await waiting();
    game.reading.send(1, {});
    expect(views(game)).toEqual([]);
    await game.run(20);
    game.reading.heard(game.core, () => null); // a line for a log
    game.reading.heard(game.core, () => answer("with all"));
    expect(views(game)).toEqual(["with all"]);
    await game.run(200);
    expect([views(game).length, game.core.view.mock.calls.length]).toEqual([1, 0]);
  });

  it("the view is asked for after 50 ms, counted from the first step that waits, when one never answers", async () => {
    expect(WAITS).toBe(50);
    const game = await waiting();
    game.reading.send(1, {});
    await game.run(30);
    game.reading.send(2, {}); // does not begin the time anew
    await game.run(10);
    expect(views(game)).toEqual([]);
    await game.run(10);
    expect(views(game)).toEqual(["with what had come by then"]);
    await game.run(500);
    expect([views(game).length, game.core.view.mock.calls.length]).toEqual([1, 1]);
  });

  it("without them no view waits, and nothing more is asked of LeafPeek", async () => {
    const game = made();
    game.set.view = "a view";
    game.reading.start(game.core);
    game.share("window");
    await game.run(3000);
    expect(views(game).length).toBe(game.looks.length + 1);
    expect(game.core.view).not.toHaveBeenCalled();
  });

  it("what comes for a LeafPeek that is no more is dropped: one that ended, or in whose place another one was made", async () => {
    quietConsole();
    const game = await waiting(), next = { ...game.core }, asks = vi.fn(() => answer("of the old one"));
    game.reading.start(game.core, { rescue: vi.fn(), make: () => next, last: async () => null });
    game.reading.send(1, {}); // a view waits
    game.set.waits = false;
    game.set.view = "of the new one";
    game.reading.heard(game.core, () => { throw new Broke("", "unreachable"); });
    expect(game.of("restarted")).toHaveLength(1);
    game.reading.heard(game.core, asks);
    await game.run(60);
    expect([asks.mock.calls.length, game.core.view.mock.calls.length]).toEqual([0, 0]);
    expect(views(game).every((view) => view === "of the new one")).toBe(true);
    game.set.waits = true;
    game.reading.send(2, {});
    game.reading.finish();
    game.told.length = 0;
    game.reading.heard(next, asks);
    await game.run(200);
    expect([asks.mock.calls.length, game.told]).toEqual([0, []]);
  });

  it("another LeafPeek has 50 ms of its own for its first view, whatever was left to the old one", async () => {
    quietConsole();
    const game = await waiting(), next = { ...game.core, view: vi.fn(() => answer("of the new one")) };
    game.reading.start(game.core, { rescue: vi.fn(), make: () => next, last: async () => null });
    await game.run(30);
    game.reading.heard(game.core, () => { throw new Broke("", "unreachable"); });
    await game.run(40);
    expect(next.view).not.toHaveBeenCalled();
    await game.run(10);
    expect([next.view.mock.calls.length, game.core.view.mock.calls.length]).toEqual([1, 0]);
    expect(views(game).at(-1)).toBe("of the new one");
  });

  it("a plugin that says something does not hide that every look throws", async () => {
    quietConsole();
    const game = made();
    game.set.throws = new Error("made up");
    game.reading.start(game.core);
    game.share("window");
    for (let n = 0; n < 40 && game.of("failed").length === 0; n += 1) {
      await game.run(100);
      game.reading.heard(game.core, () => null);
    }
    expect(game.of("failed")).toHaveLength(1);
  });

  it("a picture for somebody else comes after the view that belongs to it", async () => {
    const game = made();
    Object.assign(game.set, { waits: true, view: "of the picture" });
    game.reading.start(game.core);
    game.share("window");
    await game.run(1000);
    game.told.length = 0;
    game.set.view = "of this very picture";
    game.reading.picture(7, 0);
    await game.run(300);
    const at = game.told.findIndex(({ type }) => type === "picture");
    expect(game.told[at]).toMatchObject({ ask: 7, picture: PIXELS });
    expect(game.told.slice(0, at)).toContainEqual({ type: "view", view: "of this very picture" });
  });

  it("a view that cannot be made keeps no picture waiting", async () => {
    quietConsole();
    const game = made();
    Object.assign(game.set, { waits: true, view: "x" });
    game.reading.start(game.core);
    game.share("window");
    await game.run(1000);
    game.core.view.mockImplementation(() => { throw new Error("made up"); });
    game.reading.picture(7, 0);
    await game.run(300);
    expect(game.of("picture")).toHaveLength(1);
  });
});
