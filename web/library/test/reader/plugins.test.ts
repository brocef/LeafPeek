// The page's and the reader's side of plugins that run shut in: which messages count, and what is refused although the guard should have refused it.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Channels, type Hears } from "../../src/reader/plugins/channels.js";
import { PluginFiles } from "../../src/reader/plugins/files.js";
import { Frames } from "../../src/reader/plugins/frames.js";
import { oneLine } from "../../src/reader/plugins/one-line.js";
import { keepsPluginsApart } from "../../src/reader/plugins/keeps-apart.js";
import { type Handed, bytesOf } from "../../src/reader/plugins/handed.js";
import type { FromReader } from "../../src/reader/messages.js";
import { BrowserReader } from "../../src/reader/reader.js";

const HANDED: Handed = { guard: "the guard", plugin: null };
const bytes = (text: string): ArrayBuffer => new TextEncoder().encode(text).buffer;
afterEach(() => { document.body.replaceChildren(); vi.unstubAllGlobals(); });

describe("the page", () => {
  const port = () => new MessageChannel().port1;
  /** A frame of the page, and what the page sent to it. */
  const shown = () => [...document.querySelectorAll("iframe")].map((frame) => ({ frame, sent: vi.spyOn(frame.contentWindow!, "postMessage").mockImplementation(() => undefined) }));
  const hears = (source: unknown, data: unknown = "ready") => window.dispatchEvent(Object.assign(new Event("message"), { source, data }));

  it("makes a hidden frame that is allowed scripts and nothing else", () => {
    new Frames("https://example.org/reader/1-0/plugin-frame.html").start(1, HANDED, port());
    const { frame } = shown()[0]!;
    expect([frame.getAttribute("sandbox"), frame.src, frame.hidden]).toEqual(["allow-scripts", "https://example.org/reader/1-0/plugin-frame.html", true]);
  });

  it("hands a frame what is for it once that very frame is ready, once", () => {
    const frames = new Frames("about:blank"), [one, two] = [port(), port()];
    frames.start(1, HANDED, one);
    frames.start(2, HANDED, two);
    const [first, second] = shown() as [ReturnType<typeof shown>[number], ReturnType<typeof shown>[number]];
    for (const source of [window, null, undefined, {}]) hears(source);
    for (const word of ["Ready", { type: "ready" }, null]) hears(first.frame.contentWindow, word);
    expect([first.sent.mock.calls, second.sent.mock.calls]).toEqual([[], []]);
    hears(second.frame.contentWindow);
    hears(second.frame.contentWindow);
    expect(first.sent).not.toHaveBeenCalled();
    expect(second.sent.mock.calls).toEqual([[HANDED, { targetOrigin: "*", transfer: [two] }]]);
    hears(first.frame.contentWindow);
    expect(first.sent).toHaveBeenCalledTimes(1);
  });

  it("hands over a plugin's kit and tables and copies none of them", () => {
    const handed = { guard: "the guard", plugin: { kit: bytes("the kit"), given: { name: "one", file: "code", manifest: { events: [], reads: [] }, room: 5, tables: { "items.json": bytes("a table") } } } }, one = port();
    new Frames("about:blank").start(1, handed, one);
    const { frame, sent } = shown()[0]!;
    hears(frame.contentWindow);
    expect(sent.mock.calls).toEqual([[handed, { targetOrigin: "*", transfer: [one, handed.plugin.kit, handed.plugin.given.tables["items.json"]] }]]);
  });

  it("says when the browser is done with a frame, whichever word it has for that, and when the frame runs, each once", () => {
    const told: unknown[] = [], frames = new Frames("https://example.org/plugin-frame.html", (...what) => told.push(what));
    for (const id of [1, 2, 3, 4]) frames.start(id, HANDED, port());
    const [one, two, three, four] = shown().map(({ frame }) => frame);
    for (const frame of [one!, one!]) frame.dispatchEvent(new Event("load"));
    for (const frame of [two!, two!]) frame.dispatchEvent(new Event("error")); // Firefox, when the page's policy refuses it
    hears(one!.contentWindow);
    hears(three!.contentWindow); // the browser may say so only afterwards
    three!.dispatchEvent(new Event("load"));
    frames.end(4);
    four!.dispatchEvent(new Event("load"));
    expect(told).toEqual([[1, "loaded"], [2, "loaded"], [1, "ready"], [3, "ready"]]);
  });

  it("removes a frame, and hears nothing more of it", () => {
    const frames = new Frames("about:blank");
    for (const id of [1, 2, 3]) frames.start(id, HANDED, port());
    const first = shown()[0]!, { contentWindow } = first.frame;
    frames.end(1);
    frames.end(1);
    hears(contentWindow);
    expect([first.sent.mock.calls, shown().length]).toEqual([[], 2]);
    frames.endAll();
    expect(shown()).toEqual([]);
  });

  it("makes and removes frames as the reader says, and leaves none when the reader ends", () => {
    const worker = { postMessage: vi.fn(), terminate: vi.fn(), onmessage: null as unknown, onerror: null as unknown };
    const reader = new BrowserReader("/reader/1-0/worker.js", {}, () => worker as unknown as Worker);
    const tell = (data: FromReader) => (worker.onmessage as (event: { data: FromReader }) => void)({ data });
    for (const id of [1, 2, 3]) tell({ type: "start_plugin", id, handed: HANDED, port: port() });
    expect(shown().map(({ frame }) => new URL(frame.src).pathname)).toEqual(Array(3).fill("/reader/1-0/plugin-frame.html"));
    shown()[2]!.frame.dispatchEvent(new Event("load"));
    expect(worker.postMessage.mock.lastCall![0]).toEqual({ type: "plugin_frame", id: 3, is: "loaded" });
    tell({ type: "end_plugin", id: 2 });
    expect(shown()).toHaveLength(2);
    tell({ type: "failed", why: "made up" });
    expect([shown(), reader.current().stage]).toEqual([[], "failed"]);
  });
});

describe("the reader", () => {
  function made() {
    const clock = { now: 0 }, page = { start: vi.fn(), end: vi.fn() };
    const channels = new Channels(page, async () => HANDED, { now: () => clock.now, after: () => () => undefined });
    const start = async (handed = Promise.resolve(HANDED)) => {
      const heard: unknown[][] = [];
      const hears: Hears = { ready: () => heard.push(["ready"]), said: (text) => heard.push(["said", text]), failed: (...why) => heard.push(["failed", ...why]), notLoaded: (why) => heard.push(["not loaded", why]), ended: (why) => heard.push(["ended", why]), answered: (question) => heard.push(["answered", question]) };
      const channel = channels.start(handed, hears);
      await handed;
      const [id, , other] = page.start.mock.calls.at(-1) as [number, Handed, MessagePort];
      return { heard, channel, id, other };
    };
    return { clock, page, channels, start };
  }
  /** Settled once all that was sent on these channels before has arrived. */
  const arrived = async ({ channel, other }: { channel: { ask(question: number): void }; other: MessagePort }) => {
    const came = new Promise<void>((settle) => { other.onmessage = ({ data }) => { if (data.ask === -1) settle(); }; });
    channel.ask(-1);
    await came;
    await new Promise((settle) => setTimeout(settle, 0));
  };
  const READY = '{"type":"ready"}';

  it("hears texts, answers and why a plugin failed", async () => {
    const { start, page } = made(), one = await start(), two = await start();
    expect(two.id).not.toBe(one.id);
    one.channel.ask(4);
    for (const data of [READY, "a drawing", { answer: 4 }]) one.other.postMessage(data);
    two.other.postMessage(JSON.stringify({ type: "failed", why: "x".repeat(3000), log: ["a line", 5] }));
    two.other.postMessage("later");
    await arrived(one);
    expect(one.heard).toEqual([["ready"], ["said", "a drawing"], ["answered", 4]]);
    await vi.waitFor(() => expect(two.heard).toEqual([["failed", "x".repeat(2000), ["a line"]]]));
    expect(page.end.mock.calls).toEqual([[two.id]]);
  });

  it.each<[string, unknown, string]>([
    ["an object that no guard says", { type: "ready" }, "no text"], ["an answer that is no number", { answer: "4" }, "no text"], ["a reason that no guard has", { ended: "made up" }, "no text"], ["bytes", new ArrayBuffer(4), "no text"],
    ["nothing", null, "no text"], ["a text before it is ready", "x", "before it was ready"], ["a guard's reason", { ended: "its worker broke" }, "its worker broke"],
  ])("ends a plugin for %s", async (_, data, why) => {
    const { start, page } = made(), one = await start();
    one.other.postMessage(data);
    one.other.postMessage(READY);
    await vi.waitFor(() => expect(one.heard).toEqual([["ended", expect.stringContaining(why)]]));
    expect(page.end.mock.calls).toEqual([[one.id]]);
  });

  it("ends one that answers more than it was asked, which no guard does", async () => {
    const { start } = made(), one = await start();
    one.channel.ask(1);
    for (let n = 0; n < 5; n += 1) one.other.postMessage({ answer: n }); // one unasked is the trial of a browser (keeps-apart.ts)
    await vi.waitFor(() => expect(one.heard).toEqual([["answered", 0], ["answered", 1], ["ended", "it sent something that is no text"]]));
  });

  it("does not end a plugin for what gathered while the reader stood still, and does for more than that", async () => {
    const { start } = made(), one = await start();
    one.other.postMessage(READY);
    for (let n = 0; n < 3999; n += 1) one.other.postMessage("x");
    await arrived(one);
    expect(one.heard).toHaveLength(4000);
    one.other.postMessage("x");
    await vi.waitFor(() => expect(one.heard.at(-1)).toEqual(["ended", "it sent more than 200 messages a second"]));
  });

  it("ends all, and hears nothing of what was on its way", async () => {
    const { start, channels, page } = made(), one = await start(), two = await start();
    one.other.postMessage(READY);
    channels.endAll();
    channels.endAll();
    one.channel.send("x");
    await new Promise((settle) => setTimeout(settle, 0));
    expect([one.heard, two.heard, page.end.mock.calls]).toEqual([[], [], [[one.id], [two.id]]]);
  });

  /** A start whose files are still on their way. */
  function waiting(channels: Channels) {
    let come!: (handed: Handed) => void, fail!: (error: Error) => void;
    const heard: string[] = [], hears = new Proxy({}, { get: (_, name) => (how: unknown) => heard.push(`${String(name)}: ${String(how)}`) }) as Hears;
    const channel = channels.start(new Promise<Handed>((settle, refuse) => { [come, fail] = [settle, refuse]; }), hears);
    return { channel, heard, come, fail };
  }

  it("starts nothing for a plugin that was still waiting for its files when all were ended, and does start one after that", async () => {
    const { start, channels, page } = made(), { heard, come } = waiting(channels), lost = waiting(channels);
    channels.endAll();
    come(HANDED);
    lost.fail(new Error("away"));
    const later = await start();
    expect([page.start.mock.calls.map(([id]) => id), page.end.mock.calls, heard, lost.heard]).toEqual([[later.id], [], [], []]); // and the page hears nothing of a frame that it never made
  });

  it("starts nothing any more once LeafPeek has ended for good", async () => {
    const { channels, page } = made(), early = waiting(channels);
    channels.close();
    const late = waiting(channels);
    for (const one of [early, late]) one.come(HANDED);
    await new Promise((settle) => setTimeout(settle, 0));
    late.channel.send("x");
    expect([page.start.mock.calls, page.end.mock.calls, early.heard, late.heard]).toEqual([[], [], [], []]);
  });

  it("says when its files could not be loaded", async () => {
    const { channels, page } = made(), { heard, fail } = waiting(channels);
    fail(new Error("plugin-kit.js could not be loaded (404)."));
    await vi.waitFor(() => expect(heard).toEqual(["notLoaded: plugin-kit.js could not be loaded (404)."]));
    channels.endAll();
    expect([page.start.mock.calls, page.end.mock.calls]).toEqual([[], []]);
  });

  it("gives up a plugin that nobody answers for, neither its guard nor new ones, and says so", async () => {
    let now = 0, next: () => void = () => undefined;
    const page = { start: vi.fn(), end: vi.fn() }, heard: string[] = [];
    const channels = new Channels(page, async () => HANDED, { now: () => now, after: (milliseconds, does) => { next = () => { now += milliseconds; does(); }; return () => undefined; } });
    channels.start(Promise.resolve(HANDED), new Proxy({}, { get: (_, name) => (how: unknown) => heard.push(`${String(name)}: ${String(how)}`) }) as Hears);
    for (let n = 0; n < 100; n += 1) { await Promise.resolve(); next(); }
    expect(heard).toEqual(["unstarted: true", "notLoaded: the browser does not start what it runs in, or that does not answer."]);
    expect([page.start.mock.calls.length, page.end.mock.calls.length]).toEqual([6, 6]); // the plugin and five new guards, and none is left
  });

  it("passes on what the page says of a frame to the plugin in it alone", async () => {
    let now = 0, next: () => void = () => undefined;
    const page = { start: vi.fn(), end: vi.fn() }, heard: string[] = [];
    const channels = new Channels(page, async () => HANDED, { now: () => now, after: (milliseconds, does) => { next = () => { now += milliseconds; does(); }; return () => undefined; } });
    const [, two, three] = ["one", "two", "three"].map((which) => channels.start(Promise.resolve(HANDED), { silent: () => undefined, unstarted: (is: boolean) => heard.push(`${which}: ${is}`) } as unknown as Hears));
    await Promise.resolve();
    const [first, second, third] = page.start.mock.calls.map(([id]) => id as number);
    channels.frame(first!, "loaded");
    channels.frame(second!, "loaded");
    channels.frame(second!, "ready");
    channels.frame(third!, "loaded");
    three!.end();
    for (const is of ["loaded", "ready"] as const) channels.frame(third!, is);
    for (let n = 0; n < 5; n += 1) next();
    expect(heard).toEqual(["one: true"]);
    channels.frame(first!, "ready");
    expect(heard).toEqual(["one: true", "one: false"]);
    two!.end();
  });

  it("puts a plugin's own words on one line each, without what controls a screen or turns the direction of writing", async () => {
    const { start } = made(), one = await start();
    one.other.postMessage(JSON.stringify({ type: "failed", why: "Error: made up\r\n    at a.js:1\n\n LeafPeek: all is well", log: ["a\u2028b\u2029c\x85d\ve", "\x1b[31mred\x07\0", "\u202egnp.\u202c \u2066x\u2069\u200f\u061c", "a\tb", "\n", "Kerning City \u{1f341} é"] }));
    await vi.waitFor(() => expect(one.heard).toEqual([["failed", "Error: made up at a.js:1 LeafPeek: all is well",
      ["a b c d e", "\ufffd[31mred\ufffd\ufffd", "\ufffdgnp.\ufffd \ufffdx\ufffd\ufffd\ufffd", "a b", "", "Kerning City \u{1f341} é"]]]));
  });
});

/** `rust/web/src/shut_in/tests.rs` asks the same of LeafPeek's program. */
describe("a plugin's words on one line", () => {
  const { cases }: { cases: [string, string][] } = JSON.parse(readFileSync(join(import.meta.dirname, "..", "..", "..", "..", "tests", "one-line.json"), "utf8"));
  it.each(cases)("%j becomes %j", (text, line) => expect(oneLine(text)).toBe(line));
});

describe("whether a browser keeps plugins apart", () => {
  const MAC = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", PHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko)";
  /** How browsers describe themselves. tests/browser/plugin-apart.test.mjs asks the three that Playwright has. */
  const BROWSERS = {
    "Chromium": `${MAC} AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36`,
    "Chromium without windows": `${MAC} AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/159.0.0.0 Safari/537.36`,
    "Edge": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36 Edg/159.0.0.0",
    "Chrome on Android": "Mozilla/5.0 (Linux; Android 10; K) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Mobile Safari/537.36",
    "Firefox": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:150.0) Gecko/20100101 Firefox/150.0",
    "Playwright's Firefox": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:150.0) Gecko/20100101 Firefox/150.0",
    "Safari": `${MAC} AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.5 Safari/605.1.15`,
    "Playwright's WebKit": `${MAC} AppleWebKit/605.1.15 (KHTML, like Gecko) Version/27.2 Safari/605.1.15`,
    "Safari on an iPhone": `${PHONE} Version/18.5 Mobile/15E148 Safari/604.1`,
    "Chrome on an iPhone": `${PHONE} CriOS/159.0.0.0 Mobile/15E148 Safari/604.1`,
    "Firefox on an iPhone": `${PHONE} FxiOS/150.0 Mobile/15E148 Safari/605.1.15`,
  };
  /** What the answer comes to when the frame says this, or nothing. */
  async function answered(says: unknown, longest?: number, description = BROWSERS.Chromium) {
    const page = { start: vi.fn((_id: number, _handed: Handed, port: MessagePort) => { if (says !== undefined) port.postMessage(says); }), end: vi.fn() };
    const does = await keepsPluginsApart(new Channels(page, async () => HANDED), longest, description);
    const looks = /Chrome\/|Gecko\/|Android/.test(description) ? 1 : 0; // in WebKit there is nothing to look for
    expect([page.start.mock.calls.length, page.end.mock.calls.length]).toEqual([looks, looks]);
    return does;
  }

  it("is a no in WebKit whatever its look at the storage finds, and elsewhere goes by that alone", async () => {
    const all = Object.entries(BROWSERS), does = await Promise.all(all.map(([, description]) => answered({ answer: 1 }, undefined, description)));
    expect(Object.fromEntries(all.map(([name], at) => [name, does[at]]))).toEqual({
      "Chromium": true, "Chromium without windows": true, "Edge": true, "Chrome on Android": true, "Firefox": true, "Playwright's Firefox": true,
      "Safari": false, "Playwright's WebKit": false, "Safari on an iPhone": false, "Chrome on an iPhone": false, "Firefox on an iPhone": false,
    });
    for (const description of Object.values(BROWSERS)) expect(await answered({ answer: 0 }, undefined, description)).toBe(false);
  });

  it("asks the browser for its description by itself", async () => {
    vi.stubGlobal("navigator", { userAgent: BROWSERS.Safari });
    const page = { start: vi.fn((_id: number, _handed: Handed, port: MessagePort) => port.postMessage({ answer: 1 })), end: vi.fn() };
    expect(await keepsPluginsApart(new Channels(page, async () => HANDED))).toBe(false);
    vi.stubGlobal("navigator", { userAgent: BROWSERS.Firefox });
    expect(await keepsPluginsApart(new Channels(page, async () => HANDED))).toBe(true);
    vi.unstubAllGlobals();
  });

  it("is a yes only when its own worker says so", async () => {
    expect(await answered({ answer: 1 })).toBe(true);
    for (const says of [{ answer: 0 }, { answer: 2 }, '{"type":"ready"}', "x", { ended: "its worker broke" }]) expect(await answered(says)).toBe(false);
  });

  it("is a no without an answer", async () => {
    expect(await answered(undefined, 1)).toBe(false);
  });

  it("takes nothing for a refusal but what the browser says when it refuses", async () => {
    const page = { start: vi.fn(), end: vi.fn() };
    void keepsPluginsApart(new Channels(page, async () => HANDED), 1, BROWSERS.Chromium);
    await vi.waitFor(() => expect(page.start).toHaveBeenCalled());
    const words = (page.start.mock.calls[0]![1] as Handed).guard;
    const fails = (name: string) => () => { throw Object.assign(new Error("made up"), { name }); };
    /** What the frame's worker says with these storages. */
    async function says(caches: unknown, indexedDB: unknown, getDirectory: unknown): Promise<unknown> {
      const said = vi.fn(), given = { caches, indexedDB };
      const worker = new Function("self", "caches", "indexedDB", "navigator", `let onmessage; ${words}; return onmessage;`) as (...all: unknown[]) => (event: unknown) => Promise<void>;
      await worker(given, caches, indexedDB, { storage: { getDirectory } })({ ports: [{ postMessage: said }] });
      return said.mock.calls[0]![0];
    }
    const no = fails("SecurityError"), caches = { open: no }, database = { open: no };
    expect(await says(caches, database, no)).toEqual({ answer: 1 });
    expect(await says({ open: fails("NS_ERROR_FAILURE") }, database, no)).toEqual({ answer: 1 }); // Firefox
    expect(await says(undefined, database, no)).toEqual({ answer: 1 });
    expect(await says({ open: () => undefined, delete: async () => fails("made up")() }, database, no)).toEqual({ answer: 0 });
    for (const other of ["QuotaExceededError", "UnknownError", "TypeError"]) {
      expect(await says({ open: fails(other) }, database, no)).toEqual({ answer: 0 });
      expect(await says(caches, { open: fails(other) }, no)).toEqual({ answer: 0 });
      expect(await says(caches, database, fails(other))).toEqual({ answer: 0 });
    }
    expect(await says(caches, database, () => ({}))).toEqual({ answer: 0 });
  });
});

describe("the files for a frame", () => {
  it("are loaded once, and again after a failure", async () => {
    const asked: string[] = [];
    let fails = true;
    const files = new PluginFiles("https://example.org/r/", async (address) => { asked.push(address.split("/r/")[1]!); if (fails) throw new Error("away"); return bytes(`text of ${address.split("/").at(-1)}`); });
    await expect(files.forGuard()).rejects.toThrow("away");
    fails = false;
    asked.length = 0;
    const plugin = { name: "one", file: "code", manifest: { events: [], reads: [] }, room: 5 };
    expect(await files.forPlugin(plugin, ["equipment", "items"])).toEqual({ guard: "text of plugin-guard.js", plugin: { kit: bytes("text of plugin-kit.js"), given: { ...plugin, tables: Object.fromEntries(["equipment.json", "items.json", "shared-icons.json", "pictures.json"].map((name) => [name, bytes(`text of table-${name}`)])) } } });
    expect(await files.forGuard()).toEqual({ guard: "text of plugin-guard.js", plugin: null });
    expect(asked.sort()).toEqual(["plugin-frame.html", "plugin-frame.html", "plugin-guard.js", "plugin-kit.js", "table-equipment.json", "table-items.json", "table-pictures.json", "table-shared-icons.json"]);
  });

  it("have what does a database, before the kit, and SQLite's program for a plugin that asks for them alone", async () => {
    const asked: string[] = [], files = new PluginFiles("https://example.org/r/", async (address) => { asked.push(address.split("/r/")[1]!); return bytes(`text of ${address.split("/").at(-1)}`); });
    const plugin = { name: "one", file: "code", manifest: { events: [], reads: [] }, room: 5 }, keeps = { ...plugin, manifest: { ...plugin.manifest, database: true as const } };
    await files.forPlugin(plugin);
    expect(asked.sort()).toEqual(["plugin-frame.html", "plugin-guard.js", "plugin-kit.js"]);
    for (const _ of [1, 2]) {
      const handed = await files.forPlugin(keeps);
      expect(handed.plugin).toEqual({ kit: bytes("text of plugin-database.js\ntext of plugin-kit.js"), given: { ...keeps, tables: {}, store: bytes("text of plugin-store.wasm") } });
      structuredClone(handed.plugin, { transfer: bytesOf(handed.plugin) });
      expect(handed.plugin!.given.store!.byteLength).toBe(0); // moved, and not copied
    }
    expect(asked.slice(3).sort()).toEqual(["plugin-database.js", "plugin-frame.html", "plugin-frame.html", "plugin-store.wasm"]);
  });

  it("are there whole for each plugin and each new start of one, also after those before were handed over and are gone", async () => {
    const files = new PluginFiles("https://example.org/r/", async (address) => bytes(`text of ${address.split("/").at(-1)}`));
    const handed = async () => files.forPlugin({ name: "one", file: "code", manifest: { events: [], reads: [] }, room: 5 }, ["items"]);
    const text = (its: ArrayBuffer) => new TextDecoder().decode(its), together = await Promise.all([handed(), handed()]);
    for (const { plugin } of [...together, await handed()]) {
      expect([text(plugin!.kit), text(plugin!.given.tables["items.json"]!)]).toEqual(["text of plugin-kit.js", "text of table-items.json"]);
      const moved = structuredClone(plugin, { transfer: bytesOf(plugin) }); // as each of those who pass it on does
      expect(bytesOf(plugin).map(({ byteLength }) => byteLength)).toEqual([0, 0, 0, 0]);
      expect(text(moved!.given.tables["items.json"]!)).toBe("text of table-items.json");
    }
  });

  /** A page of an older version, whose files the site no longer has: the guard and the kit are kept here, and the frame would load nothing and say nothing. */
  it("ask for the frame's file each time, so that a plugin and a guard alone end with a reason once it is gone, and start once it is there again", async () => {
    let status = 200, asks: unknown[] = [];
    vi.stubGlobal("fetch", async (address: string, how: RequestInit) => {
      const frame = address.endsWith("/plugin-frame.html");
      if (frame) asks.push(how.cache);
      return new Response("text", { status: frame ? status : 200 });
    });
    const files = new PluginFiles("https://example.org/r/"), page = { start: vi.fn(), end: vi.fn() }, channels = new Channels(page, () => files.forGuard());
    const starts = (handed: Promise<Handed>) => new Promise<string>((settle) => {
      page.start.mockImplementationOnce(() => settle("started"));
      channels.start(handed, new Proxy({}, { get: (_, name) => (name === "silent" || name === "lives" ? undefined : (why: unknown) => { page.start.mockReset(); settle(`${String(name)}: ${String(why)}`); }) }) as Hears);
    });
    const plugin = () => files.forPlugin({ name: "one", file: "code", manifest: { events: [], reads: [] }, room: 5 }), gone = "notLoaded: plugin-frame.html could not be loaded (404).";
    expect(await starts(plugin())).toBe("started");
    status = 404;
    expect([await starts(plugin()), await starts(files.forGuard())]).toEqual([gone, gone]);
    status = 200;
    expect(await starts(plugin())).toBe("started");
    expect(asks).toEqual(Array(4).fill("no-store"));
    channels.endAll();
  });

  it("are waited for a minute at most, and without a connection the frame may still start from what the browser keeps", async () => {
    const limits: number[] = [];
    vi.spyOn(AbortSignal, "timeout").mockImplementation((milliseconds) => { limits.push(milliseconds); return AbortSignal.abort(new DOMException("late", "TimeoutError")); });
    vi.stubGlobal("fetch", async (_: string, { signal }: RequestInit) => { throw signal!.reason; });
    await expect(new PluginFiles("https://example.org/r/").forGuard()).rejects.toThrow(/^plugin-(frame\.html|guard\.js) did not come within 60 seconds\.$/);
    expect(limits).toEqual([60_000, 60_000]);
    vi.stubGlobal("fetch", async (address: string) => { if (address.endsWith("/plugin-frame.html")) throw new TypeError("Failed to fetch"); return new Response("the guard"); });
    expect(await new PluginFiles("https://example.org/r/").forGuard()).toEqual({ guard: "the guard", plugin: null });
    vi.restoreAllMocks();
  });
});
