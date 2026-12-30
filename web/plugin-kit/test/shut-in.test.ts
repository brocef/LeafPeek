// LeafPeek's own scripts in a plugin's frame, with a made-up browser: what each takes, and what it never does. A real one is asked in tests/browser/plugin-channel.test.mjs and plugin-ways-out.test.mjs.
import { describe, expect, test, vi } from "vitest";
import { FAILED, READY } from "../../library/src/reader/plugins/allowed.js";
import type { MadeWorker } from "../src/shut-in/browser.js";
import { frame } from "../src/shut-in/frame.js";
import { guard, guardIn } from "../src/shut-in/guard.js";
import { Log } from "../src/shut-in/log.js";
import { takeAway } from "../src/shut-in/take-away.js";

const port = () => ({ onmessage: null as MadeWorker["onmessage"], onmessageerror: null as MadeWorker["onmessageerror"], onerror: null as MadeWorker["onerror"], postMessage: vi.fn(), terminate: vi.fn() });
const says = (one: ReturnType<typeof port>, data: unknown, ports: unknown[] = []) => one.onmessage!({ data, ports });
const said = (one: ReturnType<typeof port>) => one.postMessage.mock.calls.map(([message]) => message);

describe("the frame", () => {
  function made(origin = "null") {
    const listeners: ((event: never) => void)[] = [], workers: { script: object; worker: ReturnType<typeof port> }[] = [], page = { postMessage: vi.fn() };
    frame({
      origin, parent: page, performance,
      Worker: class { constructor(script: string) { const worker = port(); workers.push({ script: JSON.parse(script), worker }); return worker; } } as never,
      Blob: class { constructor(readonly parts: string[]) {} } as never,
      URL: { createObjectURL: (blob) => JSON.stringify(blob), revokeObjectURL: () => undefined },
      addEventListener: (_, hears) => void listeners.push(hears as never),
      removeEventListener: (_, hears) => void listeners.splice(listeners.indexOf(hears as never), 1),
    });
    return { page, workers, hears: (event: object) => [...listeners].forEach((hears) => hears(event as never)) };
  }
  const HANDED = { guard: "the guard", plugin: { kit: "the kit", given: {} } };

  test("says one word, and hands what it gets to a guard, once", () => {
    const { page, workers, hears } = made();
    expect(page.postMessage.mock.calls).toEqual([["ready", "*"]]);
    hears({ source: page, data: HANDED, ports: ["the reader's channel"] });
    expect(workers).toMatchObject([{ script: { parts: ["the guard"] } }]);
    expect(workers[0]!.worker.postMessage.mock.calls).toEqual([[HANDED.plugin, ["the reader's channel"]]]);
    hears({ source: page, data: HANDED, ports: ["another"] });
    expect([workers.length, page.postMessage.mock.calls.length]).toEqual([1, 1]);
    // It listens to nothing that the guard says
    expect([workers[0]!.worker.onmessage, workers[0]!.worker.onerror]).toEqual([null, null]);
  });

  test("takes nothing from another window than the page that holds it, and still waits for that one", () => {
    const { page, workers, hears } = made();
    for (const source of [{ postMessage: () => undefined }, null, undefined]) hears({ source, data: HANDED, ports: ["a stranger's"] });
    expect(workers).toEqual([]);
    hears({ source: page, data: HANDED, ports: ["the reader's"] });
    expect(workers).toHaveLength(1);
  });

  test("does nothing with a site's own origin, where a plugin would have all that the site has", () => {
    const { page, workers, hears } = made("https://example.org");
    hears({ source: page, data: HANDED, ports: ["the reader's"] });
    expect([page.postMessage.mock.calls, workers]).toEqual([[], []]);
  });
});

describe("the guard", () => {
  function made() {
    const reader = port(), worker = port(), clock = { now: 0 };
    guard(reader, worker, () => clock.now);
    return { reader, worker, clock };
  }

  test("passes texts on, both ways, and answers questions itself", () => {
    const { reader, worker } = made();
    says(reader, "for the plugin");
    says(reader, { ask: 5 });
    says(worker, READY);
    says(worker, "a drawing");
    expect([said(worker), said(reader)]).toEqual([["for the plugin"], [{ answer: 5 }, READY, "a drawing"]]);
  });

  test.each<[string, unknown, unknown[], string]>([
    ["an object", { answer: 1 }, [], "no text"], ["bytes", new ArrayBuffer(8), [], "no text"], ["a text with a channel", "x", [{}], "handed something along"], ["too long a text", "x".repeat(1_000_001), [], "1,000,000 letters"],
    ["a second ready", READY, [], "twice"],
  ])("ends a plugin for %s, and then passes on nothing in either way", (_, data, ports, why) => {
    const { reader, worker } = made();
    says(worker, READY);
    says(worker, data, ports);
    says(worker, "what was on its way");
    says(reader, "for the plugin");
    says(reader, { ask: 1 });
    expect(said(reader)).toEqual([READY, { ended: expect.stringContaining(why) }, { answer: 1 }]);
    expect([said(worker), worker.terminate.mock.calls.length]).toEqual([[], 1]);
  });

  test("before the plugin is ready takes only that, or why it failed, and nothing after that", () => {
    const early = made();
    says(early.worker, '{"type":"draw"}');
    expect(said(early.reader)).toEqual([{ ended: "it sent something before it was ready" }]);
    const failed = made(), why = `${FAILED}"why":"made up"}`;
    says(failed.worker, why);
    says(failed.worker, READY);
    expect([said(failed.reader), failed.worker.terminate.mock.calls.length]).toEqual([[why], 1]);
  });

  test("counts messages and letters over any second, and not from one second to the next", () => {
    const at = (times: [number, number][], letters = 1) => {
      const { reader, worker, clock } = made();
      says(worker, READY);
      for (const [now, many] of times) { clock.now = now; for (let n = 0; n < many; n += 1) says(worker, "x".repeat(letters)); }
      return (said(reader).at(-1) as { ended?: string }).ended;
    };
    expect(at([[0, 199], [1000, 200], [2000, 200]])).toBeUndefined();
    expect(at([[0, 200]])).toContain("200 messages");
    expect(at([[900, 150], [1100, 51]])).toContain("200 messages"); // 201 within 0.2 seconds, though in two seconds of the clock
    expect(at([[0, 3], [1000, 4]], 999_990)).toBeUndefined();
    expect(at([[500, 2], [1400, 3]], 999_990)).toContain("4,000,000 letters");
  });

  test("ends a plugin whose worker breaks or sends what cannot be read, and lets none of its words go on into the console", () => {
    const broke = made(), preventDefault = vi.fn();
    broke.worker.onerror!({ preventDefault });
    expect([said(broke.reader), preventDefault.mock.calls.length]).toEqual([[{ ended: "its worker broke" }], 1]);
    const unread = made();
    unread.worker.onmessageerror!({});
    expect(said(unread.reader)).toEqual([{ ended: "it sent something that is no text" }]);
  });

  test("without a plugin answers, and makes no worker", () => {
    const scope = { onmessage: null as never, Worker: vi.fn(), performance }, reader = port();
    guardIn(scope as never);
    (scope.onmessage as (event: object) => void)({ data: null, ports: [reader] });
    expect(scope.onmessage).toBeNull(); // it takes one message
    says(reader, { ask: 3 });
    says(reader, "for a plugin");
    expect([said(reader), scope.Worker.mock.calls]).toEqual([[{ answer: 3 }], []]);
  });
});

describe("the log on its way out", () => {
  test("waits until the plugin is ready, keeps to 100 lines a second, and says how many it left out", () => {
    const clock = { now: 0 }, sent: string[] = [], log = new Log((line) => sent.push(line), () => clock.now);
    log.write("early");
    expect([sent, log.early()]).toEqual([[], ["early"]]);
    log.begin();
    for (let n = 0; n < 120; n += 1) log.write(`line ${n}`);
    expect([sent.length, sent[0], sent.at(-1)]).toEqual([100, "early", "line 98"]);
    log.tellLeft();
    expect(sent).toHaveLength(100);
    clock.now = 1000;
    log.write("later");
    expect(sent.slice(100)).toEqual(["21 more lines were left out: LeafPeek takes 100 in a second", "later"]);
    log.write("x".repeat(5000));
    expect(sent.at(-1)).toHaveLength(2000);
  });

  test("keeps the first 100 lines of a plugin that is not ready yet", () => {
    const sent: string[] = [], log = new Log((line) => sent.push(line), () => 0);
    for (let n = 0; n < 5000; n += 1) log.write(String(n));
    log.begin();
    expect([sent.length, sent.at(-1)]).toEqual([100, "99"]); // how many are missing is told later, when there is room for a line
  });
});

test("every name goes, also those that are inherited, but for the ones that stay", () => {
  const far = { far: 1, setTimeout: 2 }, near = Object.create(far, { near: { get: () => { throw new TypeError("asked of what it is inherited from"); }, configurable: true } });
  const scope = Object.create(near, { fetch: { value: 3, writable: true }, stays: { value: 4 }, console: { value: 5, configurable: true } });
  expect(takeAway(scope, new Set(["setTimeout"]))).toEqual(["stays"]);
  expect([scope.far, scope.near, scope.fetch, scope.console, scope.setTimeout, scope.stays]).toEqual([undefined, undefined, undefined, undefined, 2, 4]);
  expect(typeof scope.toString).toBe("function"); // what every object has
});
