// LeafPeek's own scripts in a plugin's frame, with a made-up browser: what each takes, and what it never does. A real one is asked in tests/browser/plugin-channel.test.mjs and plugin-ways-out.test.mjs.
import { describe, expect, test, vi } from "vitest";
import { Allowed, FAILED, GUARD_COUNTS_OVER, LEAST, READER_COUNTS_OVER, READY, ROOM } from "../../library/src/reader/plugins/allowed.js";
import type { MadeWorker } from "../src/shut-in/browser.js";
import { frame } from "../src/shut-in/frame.js";
import { guard, guardIn } from "../src/shut-in/guard.js";
import { Log } from "../src/shut-in/log.js";
import { takeAway } from "../src/shut-in/take-away.js";
import { pluginIn } from "../src/shut-in/worker.js";

const port = () => ({ onmessage: null as MadeWorker["onmessage"], onmessageerror: null as MadeWorker["onmessageerror"], onerror: null as MadeWorker["onerror"], postMessage: vi.fn(), terminate: vi.fn() });
const says = (one: ReturnType<typeof port>, data: unknown, ports: unknown[] = []) => one.onmessage!({ data, ports });
const said = (one: ReturnType<typeof port>) => one.postMessage.mock.calls.map(([message]) => message);

describe("the frame", () => {
  function made(origin = "null") {
    const listeners: ((event: never) => void)[] = [], workers: { script: object; worker: ReturnType<typeof port> }[] = [], page = { postMessage: vi.fn() };
    frame({
      origin, parent: page, performance, setTimeout: undefined as never,
      Worker: class { constructor(script: string) { const worker = port(); workers.push({ script: JSON.parse(script), worker }); return worker; } } as never,
      Blob: class { constructor(readonly parts: string[]) {} } as never,
      URL: { createObjectURL: (blob) => JSON.stringify(blob), revokeObjectURL: () => undefined },
      addEventListener: (_, hears) => void listeners.push(hears as never),
      removeEventListener: (_, hears) => void listeners.splice(listeners.indexOf(hears as never), 1),
    });
    return { page, workers, hears: (event: object) => [...listeners].forEach((hears) => hears(event as never)) };
  }
  const [KIT, TABLE, STORE] = [new ArrayBuffer(3), new ArrayBuffer(5), new ArrayBuffer(7)], HANDED = { guard: "the guard", plugin: { kit: KIT, given: { tables: { "items.json": TABLE } } } };

  test("says one word, and hands what it gets to a guard, once", () => {
    const { page, workers, hears } = made();
    expect(page.postMessage.mock.calls).toEqual([["ready", "*"]]);
    hears({ source: page, data: HANDED, ports: ["the reader's channel"] });
    expect(workers).toMatchObject([{ script: { parts: ["the guard"] } }]);
    expect(workers[0]!.worker.postMessage.mock.calls).toEqual([[HANDED.plugin, ["the reader's channel", KIT, TABLE]]]);
    hears({ source: page, data: HANDED, ports: ["another"] });
    expect([workers.length, page.postMessage.mock.calls.length]).toEqual([1, 1]);
    // It listens to nothing that the guard says
    expect([workers[0]!.worker.onmessage, workers[0]!.worker.onerror]).toEqual([null, null]);
  });

  test("hands SQLite's program on with the tables, for a plugin that has it", () => {
    const { page, workers, hears } = made(), { given } = HANDED.plugin, plugin = { ...HANDED.plugin, given: { ...given, store: STORE } };
    hears({ source: page, data: { ...HANDED, plugin }, ports: ["the reader's"] });
    expect(workers[0]!.worker.postMessage.mock.calls).toEqual([[plugin, ["the reader's", KIT, TABLE, STORE]]]);
  });

  test("takes nothing from another window than the page that holds it, and still waits for that one", () => {
    const { page, workers, hears } = made();
    for (const source of [{ postMessage: () => undefined }, null, undefined]) hears({ source, data: HANDED, ports: ["a stranger's"] });
    expect(workers).toEqual([]);
    hears({ source: page, data: HANDED, ports: ["the reader's"] });
    expect(workers).toHaveLength(1);
  });

  test.each<[string, unknown, unknown[]]>([
    ["nothing", undefined, []], ["null", null, ["a channel"]], ["a text", "ready", ["a channel"]], ["an object of somebody else's", { type: "hello" }, ["a channel"]], ["no channel", HANDED, []], ["two channels", HANDED, ["one", "two"]],
    ["a guard that is no text", { ...HANDED, guard: 5 }, ["a channel"]], ["no word on a plugin", { guard: "the guard" }, ["a channel"]], ["a plugin without a kit", { guard: "the guard", plugin: { given: { tables: {} } } }, ["a channel"]], ["a kit that is a text", { guard: "the guard", plugin: { kit: "the kit", given: { tables: {} } } }, ["a channel"]],
    ["a plugin without tables", { guard: "the guard", plugin: { kit: KIT, given: {} } }, ["a channel"]], ["null for the tables", { guard: "the guard", plugin: { kit: KIT, given: { tables: null } } }, ["a channel"]],
    ["a program that is a text", { guard: "the guard", plugin: { kit: KIT, given: { tables: {}, store: "SQLite" } } }, ["a channel"]], ["a table that is a text", { guard: "the guard", plugin: { kit: KIT, given: { tables: { "maps.json": TABLE, "items.json": "a table" } } } }, ["a channel"]],
  ])("passes over %s from the page, and still waits", (_, data, ports) => {
    const { page, workers, hears } = made();
    hears({ source: page, data, ports });
    expect(workers).toEqual([]);
    hears({ source: page, data: { guard: "the guard", plugin: null }, ports: ["the reader's"] });
    expect(workers.map(({ worker }) => worker.postMessage.mock.calls)).toEqual([[[null, ["the reader's"]]]]);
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

  test("counts messages and letters over any 10 seconds, and not from one ten to the next", () => {
    const at = (times: [number, number][], letters = 1) => {
      const { reader, worker, clock } = made();
      says(worker, READY);
      for (const [now, many] of times) { clock.now = now; for (let n = 0; n < many; n += 1) says(worker, "x".repeat(letters)); }
      return (said(reader).at(-1) as { ended?: string }).ended;
    };
    expect(at([[0, 1999], [10_000, 2000], [20_000, 2000]])).toBeUndefined();
    expect(at([[0, 2000]])).toContain("200 messages");
    expect(at([[9000, 1500], [11_000, 501]])).toContain("200 messages"); // 2,001 within 2 seconds, though in two tens of the clock
    expect(at([[0, 39], [10_000, 40]], 999_990)).toBeUndefined();
    expect(at([[5000, 20], [14_000, 21]], 999_990)).toContain("4,000,000 letters");
  });

  test("ends a plugin whose worker breaks or sends what cannot be read, and lets none of its words go on into the console", () => {
    const broke = made(), preventDefault = vi.fn();
    broke.worker.onerror!({ preventDefault });
    expect([said(broke.reader), preventDefault.mock.calls.length]).toEqual([[{ ended: "its worker broke" }], 1]);
    const unread = made();
    unread.worker.onmessageerror!({});
    expect(said(unread.reader)).toEqual([{ ended: "it sent something that is no text" }]);
  });

  test("hands the plugin's worker its tables and copies none of them", () => {
    const worker = port(), given = { tables: { "items.json": new ArrayBuffer(5) } }, scope = { onmessage: null as never, performance, Worker: class { constructor() { return worker; } }, Blob: class {}, URL: { createObjectURL: () => "blob:made-up" } };
    guardIn(scope as never);
    (scope.onmessage as (event: object) => void)({ data: { kit: new ArrayBuffer(3), given }, ports: [port()] });
    expect(worker.postMessage.mock.calls).toEqual([[given, [given.tables["items.json"]]]]);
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

describe("the guard of a plugin with files", () => {
  const wants = (bytes?: number, does = "write") => JSON.stringify({ type: "file", does, name: "a.txt", bytes });
  function made(room?: number, most?: number) {
    const reader = port(), worker = port(), clock = { now: 0 };
    guard(reader, worker, () => clock.now, room, most);
    const ended = () => (said(reader).at(-1) as { ended?: string }).ended;
    /** Hands so many bytes over, and gets the answer. */
    const hands = (bytes: number) => { says(worker, wants(bytes)); if (ended() === undefined) says(worker, new ArrayBuffer(bytes)); says(reader, { file: "{}" }); };
    return { reader, worker, clock, ended, hands };
  }

  test("passes on what was announced, also before the plugin is ready, and the answer with its bytes", () => {
    const { reader, worker } = made(), bytes = new ArrayBuffer(3), read = new ArrayBuffer(5);
    for (const data of [wants(3), bytes]) says(worker, data);
    says(reader, { file: "{}" });
    says(worker, wants(undefined, "read"));
    says(reader, { file: "a", bytes: read });
    says(worker, READY);
    expect(reader.postMessage.mock.calls).toEqual([[wants(3), []], [bytes, [bytes]], [wants(undefined, "read"), []], [READY, []]]);
    expect(worker.postMessage.mock.calls).toEqual([[{ file: "{}" }, []], [{ file: "a", bytes: read }, [read]]]);
  });

  test("answers a question also between a text and its bytes", () => {
    const { reader, worker } = made();
    says(worker, wants(3));
    says(reader, { ask: 7 });
    says(worker, new ArrayBuffer(3));
    expect(said(reader)).toEqual([wants(3), { answer: 7 }, new ArrayBuffer(3)]);
  });

  const announced = "announced a file and sent something else", nobody = "nobody can read";
  test.each<[string, unknown[], string]>([
    ["bytes that nothing announced", [new ArrayBuffer(3)], "no text"], ["more bytes than announced", [wants(3), new ArrayBuffer(4)], announced], ["fewer", [wants(3), new ArrayBuffer(2)], announced], ["a text in their place", [wants(3), "x"], announced],
    ["a view of bytes", [wants(3), new Uint8Array(3)], announced], ["bytes that can grow", [wants(3), new (ArrayBuffer as never as new (size: number, how: object) => ArrayBuffer)(3, { maxByteLength: 1_000_000 })], announced], ["bytes after a text that announced none", [wants(undefined, "read"), new ArrayBuffer(3)], "no text"],
    ["a number that is none", [wants(1.5)], nobody], ["a negative number", [wants(-1)], nobody], ["a text for a number", [wants("3" as never)], nobody], ["what is no JSON", ['{"type":"file",'], nobody], ["a very long text", [`{"type":"file","name":"${"x".repeat(1000)}"}`], nobody],
    ["a second one before the answer", [wants(undefined, "list"), wants(undefined, "list")], "before the last was done"], ["more than it may in one", [wants(3 * ROOM + 1)], "three times the room"],
  ])("ends a plugin for %s", (_, sends, why) => {
    const { worker, ended } = made();
    for (const data of [READY, ...sends]) says(worker, data);
    expect(ended()).toContain(why);
    expect(worker.terminate).toHaveBeenCalledTimes(1);
  });

  test("ends one that hands over more than three times its room within any 10 seconds, however small each is", () => {
    const large = made();
    for (let n = 0; n < 3; n += 1) large.hands(ROOM);
    expect(large.ended()).toBeUndefined();
    large.clock.now = 9999;
    large.hands(1);
    expect(large.ended()).toContain("three times the room");
    const small = made(), many = Math.floor((3 * ROOM) / LEAST);
    for (let n = 0; n < many; n += 1) small.hands(0);
    expect([many, small.ended()]).toEqual([228, undefined]);
    small.hands(0);
    expect(small.ended()).toContain("three times the room");
    const slow = made();
    for (let n = 0; n < 20; n += 1) { slow.clock.now = n * 10_000; for (let of = 0; of < 3; of += 1) slow.hands(ROOM); }
    expect(slow.ended()).toBeUndefined();
  });

  describe("when there may be no room", () => {
    test("asks first and hands over nothing, and hands it over once it may", () => {
      const { reader, worker } = made(undefined, 2), bytes = new ArrayBuffer(3);
      says(worker, READY);
      says(worker, wants(3));
      expect(said(reader)).toEqual([READY]); // the plugin may still send something else than it announced
      says(worker, bytes);
      says(worker, "a drawing");
      expect(reader.postMessage.mock.calls).toEqual([[READY, []], [{ holds: wants(3) }, []], ["a drawing", []]]);
      says(reader, { hand_over: true });
      says(reader, { hand_over: true }); // there is nothing any more
      expect(reader.postMessage.mock.calls.slice(3)).toEqual([[{ held: bytes }, [bytes]]]);
      says(reader, { file: "{}", most: 2 });
      expect(said(worker)).toEqual([{ file: "{}", most: 2 }]);
    });

    test("lets the bytes go when the reader refuses, and the plugin goes on", () => {
      const { reader, worker, ended } = made(undefined, 2);
      for (const data of [READY, wants(3), new ArrayBuffer(3)]) says(worker, data);
      says(reader, { file: '{"refused": "no room"}', most: 2 });
      says(reader, { hand_over: true });
      for (const data of [wants(2), new ArrayBuffer(2)]) says(worker, data);
      expect(said(reader)).toEqual([READY, { holds: wants(3) }, wants(2), new ArrayBuffer(2)]);
      expect([said(worker), ended()]).toEqual([[{ file: '{"refused": "no room"}', most: 2 }], undefined]);
    });

    test("goes by what the reader said last", () => {
      const { reader, worker } = made(undefined, 2);
      const kinds = () => said(reader).map((one) => (typeof one === "string" ? "text" : one instanceof ArrayBuffer ? "bytes" : "asks"));
      const writes = () => { for (const data of [wants(3), new ArrayBuffer(3)]) says(worker, data); };
      writes();
      says(reader, { file: "{}", most: 3 });
      writes();
      says(reader, { file: "{}" }); // says nothing of it, so what was said stays
      writes();
      says(reader, { file: "{}", most: 0 });
      writes();
      expect(kinds()).toEqual(["asks", "text", "bytes", "text", "bytes", "asks"]);
    });

    test("ends a plugin that sends something else than it announced, or more after that, as at any time", () => {
      const other = made(undefined, 2), second = made(undefined, 2);
      for (const data of [READY, wants(3), new ArrayBuffer(4)]) says(other.worker, data);
      expect(said(other.reader)).toEqual([READY, { ended: expect.stringContaining(announced) }]);
      for (const data of [READY, wants(3), new ArrayBuffer(3), wants(3)]) says(second.worker, data);
      expect(second.ended()).toContain("before the last was done");
      says(second.reader, { hand_over: true });
      expect(said(second.reader)).toHaveLength(3);
    });
  });

  /** The size and the pace of the Market Analyzer's store, for whose kind a larger room is to come. */
  test("lets one through that has a large room and hands over 120 MB every 5 seconds for ten minutes, while the reader checks it too", () => {
    const clock = { now: 0 }, SIZE = 120_000_000, bytes = new ArrayBuffer(SIZE);
    const sees = [GUARD_COUNTS_OVER, READER_COUNTS_OVER].map((seconds) => new Allowed(seconds, () => clock.now, 180_000_000));
    for (const one of sees) {
      one.refuses(READY, 0);
      for (clock.now = 0; clock.now <= 600_000; clock.now += 5000) {
        expect([one.refuses(wants(SIZE), 0), one.refuses(bytes, 0)]).toEqual([null, null]);
        one.answered();
      }
    }
  });

  test("has the room that LeafPeek says, and asks above what may be had at its start", () => {
    const scope = { onmessage: null as never, performance, Blob: class {}, URL: { createObjectURL: () => "", revokeObjectURL: () => undefined }, Worker: class { constructor() { return worker; } } }, reader = port(), worker = port();
    guardIn(scope as never);
    (scope.onmessage as (event: object) => void)({ data: { kit: "", given: { room: 100_000, most: 10, tables: {} } }, ports: [reader] });
    for (const data of [wants(11), new ArrayBuffer(11)]) says(worker, data);
    expect(said(reader)).toEqual([{ holds: wants(11) }]);
    says(reader, { file: "{}", most: 1_000_000 });
    says(worker, wants(300_001));
    expect(said(reader).at(-1)).toMatchObject({ ended: expect.stringContaining("three times the room") });
  });
});

describe("an honest plugin", () => {
  /** When a plugin sends what, in milliseconds: every line that the kit lets out, each as long as it may be, and `drawings` a second, with these letters a second. */
  function sends(drawings: number, letters: number): { at: number; text: string }[] {
    const clock = { now: 0 }, sent: { at: number; text: string }[] = [], line = "x".repeat(2000), drawing = "x".repeat(letters / drawings);
    const log = new Log((text) => sent.push({ at: clock.now, text }), () => clock.now);
    sent.push({ at: 0, text: READY });
    log.begin();
    for (; clock.now < 60_000; clock.now += 10) {
      for (let n = 0; n < 100; n += 1) log.write(line); // all of a second's at its very beginning, which is the worst
      if (Math.floor((clock.now * drawings) / 1000) > Math.floor(((clock.now - 10) * drawings) / 1000)) sent.push({ at: clock.now, text: drawing });
    }
    return sent;
  }
  /** What arrives somewhere that stands still for 5 seconds from then on. */
  const late = (sent: { at: number; text: string }[], from: number) => sent.map(({ at, text }) => ({ at: at >= from && at < from + 5000 ? from + 5000 : at, text }));
  const refusal = (arrives: { at: number; text: string }[], seconds: number) => {
    const clock = { now: 0 }, allowed = new Allowed(seconds, () => clock.now);
    for (const { at, text } of arrives) { clock.now = at; const why = allowed.refuses(text, 0); if (why !== null) return `${why}, at ${at}`; }
    return null;
  };

  test("is ended neither by its guard nor by the reader, when each of them stands still for 5 seconds", () => {
    const sent = sends(25, 2_400_000);
    for (let from = 10_000; from < 11_000; from += 90) {
      const guarded = late(sent, from);
      expect(refusal(guarded, GUARD_COUNTS_OVER)).toBeNull();
      for (const after of [-4000, 0, 1000, 2500, 4990, 5000, 9000]) expect(refusal(late(guarded, from + after), READER_COUNTS_OVER)).toBeNull();
    }
  });

  test("is not ended by much: a third more drawings are too many for the guard after it stood still, and without that they are not", () => {
    const sent = sends(35, 1_000_000);
    expect(refusal(late(sent, 10_000), GUARD_COUNTS_OVER)).toContain("200 messages");
    expect(refusal(sent, GUARD_COUNTS_OVER)).toBeNull();
  });
});

describe("the plugin's worker", () => {
  const HELLO = { type: "hello", leafpeek: "1.0.0", settings: {} }, STATE = { type: "state", time: 5, values: {}, unread: [], areas: {} };
  const browsers = vi.fn(), lines = vi.fn();
  /** The kit with a plugin whose file gives this, after LeafPeek's first messages. */
  const made = (plugin: unknown, ...messages: object[]) => madeWith({}, plugin, ...messages);
  /** @param more what it is given beside that */
  async function madeWith(more: object, plugin: unknown, ...messages: object[]) {
    const sent: { type: string; [name: string]: unknown }[] = [], handed: unknown[] = [], hears = new Map<string, (event: object) => void>();
    const scope = {
      set onmessage(does: (event: object) => void) { hears.set("message", does); }, postMessage: (data: unknown) => void (typeof data === "string" ? sent.push(JSON.parse(data)) : handed.push(data)), performance: { now: () => 0 }, setTimeout: () => { throw new Error("it waits"); }, console: { error: browsers, log: lines },
      Blob: class {}, TextDecoder, URL: { createObjectURL: () => "blob:made-up", revokeObjectURL: () => undefined }, addEventListener: (kind: string, does: (event: object) => void) => void hears.set(kind, does),
    };
    pluginIn(scope as never, async () => ({ default: plugin }));
    const says = (data: unknown) => hears.get("message")!({ data });
    says({ file: "", name: "made_up", manifest: { events: [], reads: [], localSettings: [] }, tables: {}, room: ROOM, ...more });
    for (const message of [HELLO, ...messages]) says(JSON.stringify(message));
    await vi.waitFor(() => expect(sent.length).toBeGreaterThan(0));
    return { sent, hears, handed, says };
  }

  test("starts a plugin that waits for its files, which can be had before it is ready, and hands it nothing meanwhile", async () => {
    type Kit = import("../src/index.js").LeafPeek;
    const { sent, says } = await made(async ({ files, draw }: Kit) => { const text = await files.read("a.txt"); draw(() => [{ type: "stat", label: text!, value: { number: 1 } }]); }, STATE);
    await Promise.resolve();
    expect(sent).toEqual([{ type: "file", does: "read", name: "a.txt" }]);
    says({ file: '{"there":true}', bytes: new Uint8Array([104, 105]).buffer });
    await vi.waitFor(() => expect(sent.map(({ type }) => type)).toEqual(["file", "ready", "draw"]));
    expect(sent[2]).toMatchObject({ panel: [{ label: "hi" }] });
  });

  test("says why an async plugin could not start, with what it wrote", async () => {
    const { sent } = await made(async ({ log }: { log(text: string): void }) => { log("a line"); await null; throw new Error("made up"); }, STATE);
    expect(sent).toEqual([{ type: "failed", why: expect.stringContaining("Error: made up"), log: ["a line"] }]);
  });

  test("hands over what is written right after its text, and says its last word only when that is saved", async () => {
    type Kit = import("../src/index.js").LeafPeek;
    const { sent, says, handed } = await made(({ files, end }: Kit) => end(() => { void files.write("a.txt", "hi"); }), { type: "goodbye" });
    await vi.waitFor(() => expect(handed).toHaveLength(1));
    expect([sent.slice(-1), new Uint8Array(handed[0] as ArrayBuffer)]).toEqual([[{ type: "file", does: "write", name: "a.txt", bytes: 2 }], new Uint8Array([104, 105])]);
    says({ file: "{}" });
    await vi.waitFor(() => expect(sent.at(-1)).toEqual({ type: "bye" }));
  });

  test("has the room that was kept back for its end only once it is told goodbye", async () => {
    type Kit = import("../src/index.js").LeafPeek;
    let count = 0;
    const { sent, says } = await made(({ files, end }: Kit) => { void (async () => { for (; count < 213; count += 1) await files.write("a.txt", ""); })(); end(() => files.write("last.txt", "")); });
    const answers = () => says({ file: "{}" }), files = () => sent.filter(({ type }) => type === "file");
    for (let number = 1; number <= 213; number += 1) { while (files().length < number) await new Promise((over) => setImmediate(over)); answers(); }
    says(JSON.stringify({ type: "goodbye" })); // a wait would be an error here
    await vi.waitFor(() => expect(files().at(-1)).toMatchObject({ name: "last.txt" }));
    answers();
    await vi.waitFor(() => expect(sent.at(-1)).toEqual({ type: "bye" }));
  });

  test("of a plugin with a database as much is kept back for its end as the whole database can be, and else one large file", async () => {
    type Kit = import("../src/index.js").LeafPeek;
    for (const [more, most] of [[{}, 213], [{ store: new ArrayBuffer(8) }, 152]] as const) { // three times the room is 228 of them
      let count = 0, waited = "";
      const { sent, says } = await madeWith(more, ({ files }: Kit) => { void (async () => { for (; ; count += 1) await files.write("a.txt", ""); })().catch((error: Error) => { waited = error.message; }); });
      let answered = 0;
      while (!waited) {
        if (sent.filter(({ type }) => type === "file").length > answered) { answered += 1; says({ file: "{}" }); }
        await new Promise((over) => setImmediate(over));
      }
      expect([count, waited]).toEqual([most, expect.stringContaining("it waits")]);
    }
  });

  test.each([["an object without anything", Object.create(null)], ["an error whose trace fails", Object.defineProperty(new Error("x"), "stack", { get() { throw new Error("no trace"); } })]])("says that a plugin could not start that throws %s", async (_, thrown) => {
    const { sent } = await made(() => { throw thrown; });
    expect(sent).toEqual([{ type: "failed", why: "something that cannot be made into text", log: [] }]);
  });

  test("asks for the data with the state that is drawn, and one that takes no state gives its data as before", async () => {
    type Kit = { data(gives: (state: { time: number }) => unknown): void };
    const dataOf = async (plugin: (leafpeek: Kit) => void) => (await made(plugin, STATE, { ...STATE, time: 6 })).sent.filter(({ type }) => type === "draw").map(({ data }) => data);
    expect(await dataOf(({ data }) => data(({ time }) => time))).toEqual([5, 6]);
    expect(await dataOf(({ data }) => { let asked = 0; data(() => (asked += 1)); })).toEqual([1, 2]);
  });

  test("answers each state of a plugin that throws an object without anything, and writes what nobody caught into the log", async () => {
    const { sent, hears } = await made((leafpeek: { draw(does: () => never): void }) => leafpeek.draw(() => { throw Object.create(null); }), STATE, STATE);
    expect(sent.filter(({ type }) => type === "draw")).toMatchObject([1, 2].map(() => ({ panel: [{ tone: "bad" }] })));
    sent.length = 0;
    hears.get("unhandledrejection")!({ preventDefault: () => undefined, reason: Object.create(null) });
    expect(sent).toEqual([{ type: "log", line: "something that cannot be made into text" }]);
  });

  test("writes the plugin's log into the browser's console too, with its name, also when it cannot start", async () => {
    lines.mockClear();
    browsers.mockClear();
    const { sent } = await made(({ draw, log }: import("../src/index.js").LeafPeek) => { log("it starts"); draw(() => { log("50%c"); return []; }); }, STATE);
    await vi.waitFor(() => expect(sent.at(-1)).toMatchObject({ type: "draw" }));
    expect(lines.mock.calls).toEqual([["%s: %s", "made_up", "it starts"], ["%s: %s", "made_up", "50%c"]]);
    expect(sent.filter(({ type }) => type === "log").map(({ line }) => line)).toEqual(["it starts", "50%c"]);
    lines.mockClear();
    await made(({ log }: import("../src/index.js").LeafPeek) => { log("a line"); throw new Error("made up"); }, STATE);
    expect([lines.mock.calls, browsers.mock.calls]).toEqual([[["%s: %s", "made_up", "a line"]], [["%s: %s", "made_up", expect.stringContaining("Error: made up")]]]);
  });

  test("lets no word of a plugin begin a line of its own in the browser's console or turn the writing, and goes on where the console fails", async () => {
    type Kit = import("../src/index.js").LeafPeek;
    lines.mockClear();
    browsers.mockClear();
    await made(({ log }: Kit) => { log("one\u2028LeafPeek: two\u202e"); throw new Error("three\nLeafPeek: four\u202e"); }, STATE);
    expect(lines.mock.calls).toEqual([["%s: %s", "made_up", "one LeafPeek: two\ufffd"]]);
    expect(browsers.mock.calls[0]![2]).toMatch(/^Error: three\n {4}LeafPeek: four\ufffd/);
    const breaks = () => { throw new Error("no console"); };
    lines.mockImplementation(breaks);
    browsers.mockImplementation(breaks);
    try {
      expect((await made(({ log }: Kit) => { log("a line"); throw new Error("made up"); }, STATE)).sent).toMatchObject([{ type: "failed", log: ["a line"] }]);
      const { sent } = await made(({ log, draw }: Kit) => { log("a line"); draw(() => []); }, STATE);
      await vi.waitFor(() => expect(sent.at(-1)).toMatchObject({ type: "draw" }));
    } finally {
      lines.mockReset();
      browsers.mockReset();
    }
  });

  test("writes into the browser's console why a drawing was refused, and the plugin hears nothing of it", async () => {
    const { sent, hears } = await made((leafpeek: { draw(does: () => unknown[]): void }) => leafpeek.draw(() => []), STATE), before = sent.length;
    hears.get("message")!({ data: JSON.stringify({ type: "refused", why: "One's drawing was refused: made up" }) });
    expect([browsers.mock.calls, sent.length]).toEqual([[["One's drawing was refused: made up"]], before]);
  });

  test("goes through no more than the beginning of an error that is as long as a text can be", async () => {
    const LONG = `${"a line\n".repeat(50)}${"x".repeat(400_000_000)}`; // 300 MB more, and the browser itself refuses it
    const failed = await made(() => { throw new Error(LONG); });
    expect((failed.sent[0]!.why as string).length).toBeLessThanOrEqual(2000);
    const { sent, hears } = await made((leafpeek: { draw(does: () => never): void; log(text: string): void }) => { leafpeek.draw(() => { throw new Error(LONG); }); leafpeek.log(LONG); }, STATE);
    hears.get("error")!({ preventDefault: () => undefined, error: new Error(LONG) });
    hears.get("unhandledrejection")!({ preventDefault: () => undefined, reason: LONG });
    expect(sent.filter(({ type }) => type === "draw")).toHaveLength(1);
    expect(Math.max(...sent.map((one) => JSON.stringify(one).length))).toBeLessThan(5000);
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
