// Which reader of a browser holds the data of one player (src/reader/hold.ts), with made-up locks and channels. tests/test_hold_in_browser.py asks a real browser.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { type Channel, heldElsewhere, Hold, type Locks, onTaken, whenFree } from "../../src/reader/hold.js";

type Asked = { name: string; shared: boolean; run: () => void };

/** Locks as a browser gives them: one holder of a name at a time, or many that share it, and the others in line. */
class MadeUpLocks {
  held: Asked[] = [];
  line: Asked[] = [];

  request = ((name: string, ...rest: unknown[]) => {
    const [options, callback] = (rest.length === 2 ? rest : [{}, rest[0]]) as [LockOptions, (lock: unknown) => unknown];
    if (options.ifAvailable && [...this.held, ...this.line].some((other) => other.name === name)) return Promise.resolve(callback(null)) as Promise<never>;
    return new Promise<never>((done, fail) => {
      const one: Asked = {
        name, shared: options.mode === "shared",
        run: () => void Promise.resolve(callback(one) as never).then(done, fail).then(() => {
          this.held = this.held.filter((other) => other !== one);
          this.next();
        }),
      };
      options.signal?.addEventListener("abort", () => {
        this.line = this.line.filter((other) => other !== one);
        fail(options.signal!.reason);
      });
      this.line.push(one);
      this.next();
    });
  }) as Locks["request"];

  query = async () => ({ held: this.held.map(({ name, shared }) => ({ name, mode: shared ? "shared" as const : "exclusive" as const })), pending: [] });

  private next(): void {
    for (const one of [...this.line]) {
      const [others, before] = [this.held, this.line.slice(0, this.line.indexOf(one))].map((list) => list.filter(({ name }) => name === one.name));
      if (before!.length > 0 || others!.some(({ shared }) => !shared || !one.shared)) continue;
      this.line = this.line.filter((other) => other !== one);
      this.held.push(one);
      one.run();
    }
  }
}

let locks: MadeUpLocks;
let open: { name: string; channel: Channel }[];
/** A channel that all the others of its name hear, but not itself. */
const channel = (name: string): Channel => {
  const own: Channel = {
    onmessage: null,
    postMessage: (data) => open.filter((other) => other.name === name && other.channel !== own).forEach(({ channel: { onmessage } }) => (onmessage as ((event: { data: unknown }) => void) | null)?.({ data })),
    close: () => void (open = open.filter((other) => other.channel !== own)),
  };
  open.push({ name, channel: own });
  return own;
};

/** A reader that waits for this part, and whether it has it, and how often it said that another one does. With `asking`, it asks that one to let go. It lets go itself only when a test says so. */
function asks(part: string, asking = false) {
  const told = { elsewhere: vi.fn(), unanswered: vi.fn(), letGo: vi.fn() };
  const hold = new Hold(part, told, locks, channel);
  const one = { hold, ...told, has: false };
  void hold.take(asking).then(() => (one.has = true));
  return one;
}
const pass = (milliseconds: number) => vi.advanceTimersByTimeAsync(milliseconds);

beforeEach(() => {
  vi.useFakeTimers();
  [locks, open] = [new MadeUpLocks(), []];
});
afterEach(() => void vi.useRealTimers());

describe("the lock", () => {
  it("goes to one at a time, in the order in which they asked", async () => {
    const [first, second, third] = [asks("a"), asks("a"), asks("a")];
    await pass(0);
    expect([first.has, second.has, third.has]).toEqual([true, false, false]);
    first.hold.free();
    await pass(0);
    expect([second.has, third.has]).toEqual([true, false]);
    second.hold.free();
    await pass(0);
    expect(third.has).toBe(true);
  });

  it("another holder is told after 5 seconds, once, and the waiting goes on", async () => {
    const [first, second] = [asks("a"), asks("a")];
    await pass(4999);
    expect(second.elsewhere).not.toHaveBeenCalled();
    await pass(1);
    expect(second.elsewhere).toHaveBeenCalledOnce();
    await pass(60_000);
    first.hold.free();
    await pass(0);
    expect([second.has, second.elsewhere.mock.calls.length, first.elsewhere.mock.calls.length]).toEqual([true, 1, 0]);
  });

  it("one that is free within 5 seconds, as that of a worker that was just ended, is never told", async () => {
    const [first, second] = [asks("a"), asks("a")];
    await pass(2000);
    first.hold.free();
    await pass(60_000);
    expect([second.has, second.elsewhere.mock.calls.length]).toEqual([true, 0]);
  });

  it("one that came free while this reader was too busy to notice is not told either", async () => {
    const [first, second] = [asks("a"), asks("a")];
    const query = locks.query;
    locks.query = async () => { first.hold.free(); await pass(0); return query(); }; // as the timer runs, the lock goes over
    await pass(5000);
    expect([second.has, second.elsewhere.mock.calls.length]).toEqual([true, 0]);
  });

  it("two parts do not hinder each other", async () => {
    const [first, second] = [asks("a"), asks("b")];
    await pass(60_000);
    expect([first.has, second.has, second.elsewhere.mock.calls.length]).toEqual([true, true, 0]);
  });

  it("a refusal of the browser is passed on, and nothing is told later", async () => {
    const told = { elsewhere: vi.fn(), unanswered: vi.fn(), letGo: vi.fn() };
    const refused = { query: locks.query, request: (() => Promise.reject(new Error("refused"))) as unknown as Locks["request"] };
    await expect(new Hold("a", told, refused, channel).take()).rejects.toThrow("refused");
    await pass(60_000);
    expect(told.elsewhere).not.toHaveBeenCalled();
  });

  it("a browser without locks is told in words", () => {
    vi.stubGlobal("navigator", {});
    expect(() => new Hold("a", { elsewhere() {}, unanswered() {}, letGo() {} })).toThrow("This browser cannot keep two tabs apart: it has no Web Locks, or the page is not at https.");
    vi.unstubAllGlobals();
  });
});

describe("asking for the part", () => {
  it("reaches the one that has it, which keeps it until it lets go by itself", async () => {
    const first = asks("a"), other = asks("b");
    await pass(0);
    const second = asks("a", true);
    await pass(9999);
    expect([first.letGo.mock.calls.length, other.letGo.mock.calls.length, second.has]).toEqual([1, 0, false]);
    first.hold.free();
    await pass(0);
    expect([second.has, second.unanswered.mock.calls.length, second.elsewhere.mock.calls.length]).toEqual([true, 0, 0]);
  });

  it("without an answer is told after 10 seconds, once, and the waiting goes on until the part is free", async () => {
    const first = asks("a");
    await pass(0);
    const second = asks("a", true);
    await pass(9999);
    expect(second.unanswered).not.toHaveBeenCalled();
    await pass(1);
    expect(second.unanswered).toHaveBeenCalledOnce();
    await pass(600_000);
    expect([second.has, second.unanswered.mock.calls.length, second.elsewhere.mock.calls.length]).toEqual([false, 1, 0]);
    first.hold.free();
    await pass(0);
    expect(second.has).toBe(true);
  });

  it("two at once: the first one gets it, the second is told at once, and nobody is asked twice", async () => {
    const first = asks("a");
    await pass(0);
    const [second, third] = [asks("a", true), asks("a", true)];
    await pass(0);
    expect([second.elsewhere.mock.calls.length, third.elsewhere.mock.calls.length, first.letGo.mock.calls.length]).toEqual([0, 1, 1]);
    first.hold.free();
    await pass(0);
    expect([second.has, third.has, second.letGo.mock.calls.length]).toEqual([true, false, 0]);
  });

  it("one that asks after that is heard by the new one", async () => {
    const first = asks("a");
    await pass(0);
    const second = asks("a", true);
    await pass(0);
    first.hold.free();
    await pass(0);
    const third = asks("a", true);
    await pass(0);
    expect([first.letGo.mock.calls.length, second.letGo.mock.calls.length, third.elsewhere.mock.calls.length]).toEqual([1, 1, 0]);
    second.hold.free();
    await pass(0);
    expect(third.has).toBe(true);
  });

  it("goes on when a reader that stood in line before gets the part first: that one is asked too", async () => {
    const [first, between] = [asks("a"), asks("a")];
    await pass(0);
    const last = asks("a", true);
    await pass(0);
    first.hold.free();
    await pass(0);
    expect([between.has, between.letGo.mock.calls.length, last.has]).toEqual([true, 1, false]);
    between.hold.free();
    await pass(0);
    expect(last.has).toBe(true);
  });

  it("is heard by nobody who only waits, or has let it go", async () => {
    const [first, second] = [asks("a"), asks("a")];
    await pass(0);
    channel("leafpeek:a").postMessage("let go");
    channel("leafpeek:a").postMessage("another word");
    expect([first.letGo.mock.calls.length, second.letGo.mock.calls.length]).toEqual([1, 0]);
    first.hold.free();
    await pass(0);
    channel("leafpeek:a").postMessage("let go");
    expect([first.letGo.mock.calls.length, second.letGo.mock.calls.length]).toEqual([1, 1]);
  });

  it("of a free part takes it at once", async () => {
    const one = asks("a", true);
    await pass(60_000);
    expect([one.has, one.elsewhere.mock.calls.length, one.unanswered.mock.calls.length]).toEqual([true, 0, 0]);
  });
});

describe("a page", () => {
  it("knows whether a part is held, and hears when it is free, without keeping it", async () => {
    expect(await heldElsewhere("a", locks)).toBe(false);
    const first = asks("a");
    await pass(0);
    expect([await heldElsewhere("a", locks), await heldElsewhere("b", locks)]).toEqual([true, false]);
    const free = vi.fn();
    void whenFree("a", undefined, locks).then(free);
    await pass(60_000);
    expect(free).not.toHaveBeenCalled();
    first.hold.free();
    await pass(0);
    expect(free).toHaveBeenCalledOnce();
    const second = asks("a");
    await pass(0);
    expect(second.has).toBe(true);
  });

  it("does not take another page that waits for a reader", async () => {
    let done!: () => void;
    void locks.request("leafpeek:a", { mode: "shared" }, () => new Promise<void>((settle) => (done = settle)));
    expect([locks.held.length, await heldElsewhere("a", locks)]).toEqual([1, false]);
    done();
  });

  it("can end its waiting", async () => {
    asks("a");
    const stop = new AbortController();
    const waiting = whenFree("a", stop.signal, locks);
    stop.abort(new Error("enough"));
    await expect(waiting).rejects.toThrow("enough");
    expect(locks.line).toEqual([]);
  });

  it("hears when a reader gets its part, and not of another part, another word, or after it stopped", async () => {
    const heard = vi.fn();
    const stop = onTaken("a", heard, channel);
    asks("b");
    channel("leafpeek:a").postMessage("let go");
    await pass(0);
    expect(heard).not.toHaveBeenCalled();
    const first = asks("a");
    await pass(0);
    expect(heard).toHaveBeenCalledOnce();
    stop();
    first.hold.free();
    asks("a");
    await pass(0);
    expect(heard).toHaveBeenCalledOnce();
  });
});
