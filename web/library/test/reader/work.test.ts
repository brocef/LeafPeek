// @vitest-environment node
// The worker's own part of a new start: with a made-up LeafPeek that breaks over a click, while the browser still copies a picture.
import { afterEach, expect, test, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import type { FromReader, ToReader } from "../../src/reader/messages.js";
import { Pixels } from "../../src/reader/pixels.js";
import { Channels } from "../../src/reader/plugins/channels.js";
import type { Called, Program } from "../../src/reader/work.js";

/** It keeps no plugin from a file. */
const none = { plugins_from_files: () => '{"apart": null, "plugins": []}' };

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

test("a program made anew over a click ends the plugins and the fetching of pictures of the old one, each once, and so does one that is given up", async () => {
  const told: FromReader[] = [], heard = new Map<string, () => void>();
  const comes = (type: FromReader["type"]) => new Promise<void>((settle) => heard.set(type, settle));
  vi.stubGlobal("postMessage", (message: FromReader) => {
    told.push(message);
    heard.get(message.type)?.();
  });
  const canvas = vi.fn(function (this: Record<string, unknown>, width: number, height: number) {
    this.getContext = () => ({ canvas: this, drawImage: () => undefined, getImageData: () => ({ data: Uint8ClampedArray.from({ length: 4 * width * height }, (_, at) => [200, 20, 0, 255][at & 3]) }) });
  });
  vi.stubGlobal("OffscreenCanvas", canvas);
  const [warn] = (["warn", "log", "error"] as const).map((how) => vi.spyOn(console, how).mockImplementation(() => undefined));
  const plugins = vi.spyOn(Channels.prototype, "endAll"), pixels = vi.spyOn(Pixels.prototype, "end");
  const { work } = await import("../../src/reader/work.js"); // it takes `postMessage` as it loads

  const step = JSON.stringify({ view: null, refused: null, error: null, per_second: 2 }), made: Record<string, ReturnType<typeof vi.fn>>[] = [];
  const make = () => {
    const steps = Object.fromEntries(["picture", "again", "step", "handle", "begin"].map((name) => [name, vi.fn(() => step)]));
    const one = { ...steps, ...none, shared_from: vi.fn(), room: vi.fn((bytes: number) => new Uint8Array(bytes)), forget_room: vi.fn(), send: vi.fn(() => { throw new Broke("", "unreachable"); }) };
    made.push(one as unknown as typeof made[0]);
    return one as unknown as Called;
  };
  const anew = vi.fn(() => expect([plugins.mock.calls.length, pixels.mock.calls.length]).toEqual([1, 1])); // before another program takes its place
  work(async () => ({ format: 1, folder: {}, make, anew }) as unknown as Program);
  const say = (data: ToReader) => (globalThis as unknown as { onmessage(event: { data: ToReader }): void }).onmessage({ data });

  const ready = comes("ready");
  say({ type: "load", checking: false } as ToReader);
  await ready;
  let copies!: () => void, fails!: (error: Error) => void, closed!: () => void;
  const [copying, over] = [new Promise<void>((settle) => (copies = settle)), new Promise<void>((settle) => (closed = settle))];
  const frame = { format: "NV12", displayWidth: 4, displayHeight: 2, codedWidth: 4, codedHeight: 2, visibleRect: { x: 0, y: 0, width: 4, height: 2 }, timestamp: 0, close: closed, allocationSize: () => 12,
    colorSpace: { primaries: "bt709", transfer: "bt709", matrix: "bt709", fullRange: false }, copyTo: () => (copies(), new Promise((_, refuse) => (fails = refuse))) };
  say({ type: "share", pictures: new ReadableStream({ start: (into) => into.enqueue(frame) }), browser: "Google Chrome 159 on Win32", surface: "window" } as unknown as ToReader);
  await copying;
  const restarted = comes("restarted");
  say({ type: "send", ask: 1, message: {} } as ToReader);
  await restarted;
  fails(new Error("a made-up reason"));
  await over;
  expect([made.length, anew.mock.calls.length, plugins.mock.calls.length, pixels.mock.calls.length]).toEqual([2, 1, 1, 1]);
  expect([canvas.mock.calls.length, made[0].picture.mock.calls.length, made[1].picture.mock.calls.length, told.filter(({ type }) => type === "failed").length]).toEqual([1, 0, 0, 0]);
  expect(warn).not.toHaveBeenCalled();

  // It breaks over each further click too, until it is given up. Then no plugin goes on, and none starts any more
  const close = vi.spyOn(Channels.prototype, "close"), given = comes("failed");
  for (let ask = 2; ask < 10; ask += 1) say({ type: "send", ask, message: {} } as ToReader);
  await given;
  expect(close).toHaveBeenCalledTimes(1);
  expect(told.filter(({ type }) => type === "failed")).toHaveLength(1);
});

// The test plays LeafPeek, and at the other end of each channel the guard
test("a plugin that runs shut in gets what LeafPeek has for it on its own channel, and LeafPeek hears it by the number of that channel, until another LeafPeek takes its place", async () => {
  vi.resetModules();
  const told: FromReader[] = [], waiting = new Set<() => void>();
  const until = (is: () => boolean) => new Promise<void>((settle) => {
    const look = () => { if (is()) { waiting.delete(look); settle(); } };
    waiting.add(look);
    look();
  });
  const looks = () => { for (const look of [...waiting]) look(); };
  vi.stubGlobal("postMessage", (message: FromReader) => { told.push(message); looks(); });
  vi.stubGlobal("location", { href: "https://example.org/reader/1/worker.js" });
  vi.stubGlobal("self", { close: () => undefined });
  vi.stubGlobal("fetch", vi.fn(async (address: string) => new Response(`text of ${address.split("/").at(-1)}`)));
  for (const how of ["warn", "log", "error"] as const) vi.spyOn(console, how).mockImplementation(() => undefined);
  const { work } = await import("../../src/reader/work.js"), { Broke: Breaks } = await import("../../src/reader/broke.js"); // the one that work.js has

  const step = (more: object = {}) => JSON.stringify({ view: null, refused: null, error: null, per_second: 2, ...more });
  const heard: [program: number, channel: number, text: string][] = [], gone: unknown[][] = [];
  let made = 0, breaks = false, lived = 0;
  const unstarted: unknown[][] = [], ofFrames = vi.spyOn((await import("../../src/reader/plugins/channels.js")).Channels.prototype, "frame");
  const started = vi.spyOn((await import("../../src/reader/plugins/channels.js")).Channels.prototype, "start"), hears = () => started.mock.calls[0]![1];
  const start = { start: 1, file: 1, name: "one", manifest: { events: [], reads: [] }, tables: ["maps"] }, hello = { to: 1, text: "hello" };
  const make = () => {
    const number = (made += 1);
    let steps = 0;
    return { ...none, step: () => step((steps += 1) === 1 ? { plugins: [start, hello] } : {}), handle: () => step({ plugins: [{ to: 1, text: "a click" }, { to: 9, text: "nobody's" }] }), send: () => "null", close: () => undefined,
      heard: (channel: number, text: string) => {
        if (breaks) { breaks = false; throw new Breaks("", "unreachable"); }
        heard.push([number, channel, text]);
        looks();
        return text === "goes" ? step({ plugins: [{ end: 1 }] }) : "";
      },
      guard_answered: () => { lived += 1; }, plugin_unstarted: (...what: unknown[]) => { unstarted.push(what); }, plugin_gone: (...how: unknown[]) => { gone.push(how); looks(); return ""; } } as unknown as Called;
  };
  work(async () => ({ format: 1, folder: {}, make, anew: () => undefined, plugins: ["no file", "the file"] }) as unknown as Program);
  const say = (data: unknown) => (globalThis as unknown as { onmessage(event: { data: unknown }): void }).onmessage({ data });
  const frames = () => told.filter((one) => one.type === "start_plugin"), removed = () => told.filter((one) => one.type === "end_plugin").map(({ id }) => id);
  /** The guard's end of a channel, and what came there. */
  const guard = (at: number) => {
    const { port } = frames()[at]!, came: unknown[] = [];
    port.onmessage = ({ data }) => { came.push(data); looks(); };
    return { port, came };
  };

  say({ type: "load", checking: false });
  await until(() => frames().length === 1);
  const bytes = (text: string) => new TextEncoder().encode(text).buffer;
  expect(frames()[0]!.handed).toEqual({ guard: "text of plugin-guard.js", plugin: { kit: bytes("text of plugin-kit.js"), given: { name: "one", file: "the file", manifest: start.manifest, tables: { "maps.json": bytes("text of table-maps.json") } } } });
  const first = guard(0);
  say({ type: "send", ask: 1, message: {} });
  await until(() => first.came.length === 2);
  expect(first.came).toEqual(["hello", "a click"]);
  first.port.postMessage('{"type":"ready"}');
  first.port.postMessage("a drawing");
  await until(() => heard.length === 2);
  expect(heard).toEqual([[1, 1, '{"type":"ready"}'], [1, 1, "a drawing"]]);

  // Of a flood of drawings the first 7 or 8 are handed over at once, and of the others the newest with the next step
  const drawing = (number: number) => String(number).padEnd(900_000, "x");
  for (let number = 10; number < 30; number += 1) first.port.postMessage(drawing(number));
  first.port.postMessage('{"type":"log","line":"x"}'); // a short line passes it, and a short drawing would take its place
  const numbers = () => heard.map(([, , text]) => text.slice(0, 5)).slice(2);
  await until(() => heard.length === 11);
  hears().lives!(); // the last one waits for the step, so the plugin has answered
  expect(lived).toBe(0);
  await until(() => heard.length === 12);
  hears().lives!();
  expect(lived).toBe(1);
  for (const is of [true, false]) hears().unstarted!(is);
  expect(unstarted).toEqual([[1, true], [1, false]]);
  say({ type: "plugin_frame", id: frames()[0]!.id, is: "ready" });
  expect(ofFrames.mock.calls).toEqual([[frames()[0]!.id, "ready"]]);
  expect(numbers()).toEqual([...["10", "11", "12", "13", "14", "15", "16", "17"].map((number) => `${number}xxx`), '{"typ', "29xxx"]);
  heard.length = 2;

  // LeafPeek breaks over the next one. What the old plugin sent after it is dropped, and the new one has the same number
  breaks = true;
  for (const text of ["breaks it", "of the old one", "of the old one"]) first.port.postMessage(text);
  await until(() => frames().length === 2);
  expect(removed()).toEqual([frames()[0]!.id]);
  const second = guard(1);
  second.port.postMessage('{"type":"ready"}');
  first.port.postMessage("of the old one");
  second.port.postMessage("goes"); // and LeafPeek ends it
  await until(() => removed().length === 2);
  expect(heard.slice(2)).toEqual([[2, 1, '{"type":"ready"}'], [2, 1, "goes"]]);
  expect([gone, made]).toEqual([[], 2]);
  say({ type: "finish" });
  await until(() => told.some(({ type }) => type === "finished"));
});

test("a LeafPeek that looks is made as one that checks, so that no plugin runs before it is told to look", async () => {
  vi.stubGlobal("location", { href: "https://example.org/reader/1/worker.js" });
  const step = JSON.stringify({ view: null, refused: null, error: null, per_second: 2 });
  const did = async (load: object) => {
    vi.resetModules();
    const done: unknown[] = [];
    let ready!: () => void;
    const comes = new Promise<void>((settle) => (ready = settle));
    vi.stubGlobal("postMessage", ({ type }: FromReader) => { if (type === "ready") ready(); });
    const { work } = await import("../../src/reader/work.js");
    const make = (checking: boolean) => {
      done.push(checking);
      return { ...none, ...Object.fromEntries(["step", "begin", "look"].map((name) => [name, () => (done.push(name), step)])) } as unknown as Called;
    };
    work(async () => ({ format: 1, folder: {}, make }) as unknown as Program);
    (globalThis as unknown as { onmessage(event: { data: unknown }): void }).onmessage({ data: { type: "load", ...load } });
    await comes;
    return done;
  };
  expect(await did({ checking: false, looking: true })).toEqual([true, "look", "step"]);
  expect(await did({ checking: true })).toEqual([true, "step"]);
  expect(await did({ checking: false })).toEqual([false, "step"]);
});

test("LeafPeek is told how a plugin went that did not run any more", async () => {
  vi.resetModules();
  const told: FromReader[] = [];
  let come: () => void = () => undefined, away = true;
  vi.stubGlobal("postMessage", (message: FromReader) => { told.push(message); come(); });
  vi.stubGlobal("location", { href: "https://example.org/reader/1/worker.js" });
  vi.stubGlobal("self", { close: () => undefined });
  vi.stubGlobal("fetch", async () => (away ? new Response("", { status: 404 }) : new Response("text")));
  const { work } = await import("../../src/reader/work.js"), gone: unknown[][] = [];
  const starts = (id: number) => JSON.stringify({ view: null, refused: null, error: null, per_second: 2, plugins: [{ start: id, file: 0, name: "one", manifest: { events: [], reads: [] }, tables: [] }] });
  let id = 0;
  const make = () => ({ ...none, step: () => starts((id += 1)), handle: () => starts((id += 1)), send: () => "null", heard: () => "", plugin_gone: (...how: unknown[]) => { gone.push(how); come(); return ""; } }) as unknown as Called;
  work(async () => ({ format: 1, folder: {}, make, plugins: ["file"] }) as unknown as Program);
  const say = (data: unknown) => (globalThis as unknown as { onmessage(event: { data: unknown }): void }).onmessage({ data });
  const next = (does: () => void, is: () => boolean) => new Promise<void>((settle) => { come = () => { if (is()) settle(); }; does(); come(); });
  const frames = () => told.filter((one) => one.type === "start_plugin");

  await next(() => say({ type: "load", checking: false }), () => gone.length === 1);
  away = false;
  for (const [at, words] of [['{"type":"failed","why":"its own words","log":["a line"]}'], ["early"]].entries()) {
    await next(() => say({ type: "send", ask: at, message: {} }), () => frames().length === at + 1);
    await next(() => words.forEach((word) => frames()[at]!.port.postMessage(word)), () => gone.length === at + 2);
  }
  expect(gone).toEqual([[1, "not loaded", "plugin-guard.js could not be loaded (404).", [], 0], [2, "could not start", "its own words", ["a line"], 0], [3, "ended", "it sent something before it was ready", [], 0]]);
});

test("a plugin's files go to LeafPeek and back, and at the end the plugins save before LeafPeek ends, or it ends once 2 seconds are over", async () => {
  vi.stubGlobal("location", { href: "https://example.org/reader/1/worker.js" });
  vi.stubGlobal("fetch", async () => new Response("text"));
  const step = (plugins: object[] = []) => JSON.stringify({ view: null, refused: null, error: null, per_second: 2, plugins });
  const start = (id: number) => ({ start: id, file: 0, name: "one", manifest: { events: [], reads: [] }, tables: [], room: 5_000_000 });
  /** @param answers whether the second plugin says goodbye too */
  async function ends(answers: boolean) {
    vi.resetModules();
    const told: FromReader[] = [], did: unknown[][] = [];
    let come: () => void = () => undefined;
    vi.stubGlobal("postMessage", (message: FromReader) => { told.push(message); come(); });
    vi.stubGlobal("self", { close: () => undefined });
    const until = (is: () => boolean) => new Promise<void>((settle) => { come = () => { if (is()) settle(); }; come(); });
    const { work } = await import("../../src/reader/work.js");
    let steps = 0;
    const make = () => ({ ...none,
      step: () => step((steps += 1) === 1 ? [start(1), start(2)] : []), guard_answered: () => undefined,
      file_heard: (channel: number, text: string, bytes: ArrayBuffer | null) => { did.push(["file", channel, text, bytes && [...new Uint8Array(bytes)]]); return step([{ answers: channel, text: "came", read: "/x/a.txt", size: 2 }]); },
      file: (path: string, size: number) => { did.push(["read", path, size]); return new Uint8Array([7, 8]).buffer; },
      goodbye: () => { did.push(["goodbye"]); return step([1, 2].map((to) => ({ to, text: "goodbye" }))); },
      heard: (channel: number, text: string) => { did.push(["heard", channel, text]); return come(), text === "bye" ? step([{ end: channel }]) : ""; },
      close: () => { did.push(["close"]); come(); },
    }) as unknown as Called;
    work(async () => ({ format: 1, folder: {}, make, plugins: ["file"] }) as unknown as Program);
    const say = (data: unknown) => (globalThis as unknown as { onmessage(event: { data: unknown }): void }).onmessage({ data });
    say({ type: "load", checking: false });
    const ports = () => told.flatMap((one) => (one.type === "start_plugin" ? [one.port] : []));
    await until(() => ports().length === 2);
    const wants = '{"type":"file","does":"write","name":"a.txt","bytes":1}', came: unknown[] = [];
    ports().forEach((port, at) => {
      port.onmessage = ({ data }) => {
        came.push([at, data]);
        if (data === "goodbye" && (at === 0 || answers)) { port.postMessage(wants); port.postMessage(new Uint8Array([5]).buffer); }
        else if (typeof data === "object" && data.file && (at === 0 || answers)) port.postMessage("bye");
      };
      port.postMessage('{"type":"ready"}');
    });
    let over: (() => void) | undefined; // the 2 seconds, which are over when the test says so
    const timer = setTimeout, stopped = vi.fn();
    vi.stubGlobal("setTimeout", (does: () => void, milliseconds: number, ...more: unknown[]) => (milliseconds === 2000 ? ((over = does), "the 2 seconds") : timer(does, milliseconds, ...more)));
    const clear = clearTimeout;
    vi.stubGlobal("clearTimeout", (one: never) => ((one as unknown) === "the 2 seconds" ? stopped() : clear(one)));
    say({ type: "finish" });
    if (!answers) {
      await until(() => did.some(([what, , text]) => what === "heard" && text === "bye"));
      expect(did.some(([what]) => what === "close")).toBe(false);
      over!();
    }
    await until(() => did.some(([what]) => what === "close"));
    await vi.waitFor(() => expect(stopped).toHaveBeenCalledTimes(1));
    return { did, came };
  }
  const saves = (channel: number) => [["file", channel, '{"type":"file","does":"write","name":"a.txt","bytes":1}', [5]], ["read", "/x/a.txt", 2], ["heard", channel, "bye"]];
  const both = await ends(true), of = (did: unknown[][], channel: number) => did.filter(([what, one]) => (what === "file" || what === "heard") && one === channel);
  expect([both.did.filter(([what]) => what === "goodbye").length, both.did.at(-1)]).toEqual([1, ["close"]]);
  for (const channel of [1, 2]) expect(of(both.did, channel).slice(-2)).toEqual([saves(channel)[0], saves(channel)[2]]);
  expect(both.came).toContainEqual([0, { file: "came", bytes: new Uint8Array([7, 8]).buffer }]);
  const one = await ends(false);
  expect([of(one.did, 1).slice(-1), of(one.did, 2).filter(([, , text]) => text === "bye"), one.did.at(-1)]).toEqual([[["heard", 1, "bye"]], [], ["close"]]);
});

test("a plugin's bytes for which there may be no room wait for LeafPeek's word, which lets them come or refuses them", async () => {
  vi.resetModules();
  vi.stubGlobal("location", { href: "https://example.org/reader/1/worker.js" });
  vi.stubGlobal("fetch", async () => new Response("text"));
  vi.stubGlobal("self", { close: () => undefined });
  const told: FromReader[] = [], asked: unknown[][] = [];
  vi.stubGlobal("postMessage", (message: FromReader) => void told.push(message));
  const { work } = await import("../../src/reader/work.js");
  const step = (plugins: object[] = []) => JSON.stringify({ view: null, refused: null, error: null, per_second: 2, plugins });
  let steps = 0, room = false;
  const make = () => ({ ...none,
    step: () => step((steps += 1) === 1 ? [{ start: 1, file: 0, name: "one", manifest: { events: [], reads: [] }, tables: [], room: 5_000_000, most: 0 }] : []), guard_answered: () => undefined,
    room_asked: (channel: number, text: string) => { asked.push(["room", channel, text]); return step([room ? { hand_over: channel } : { answers: channel, text: "refused", most: 0 }]); },
    file_heard: (channel: number, text: string, bytes: ArrayBuffer) => { asked.push(["file", channel, text, bytes.byteLength]); return step([{ answers: channel, text: "kept", most: 9 }]); },
  }) as unknown as Called;
  work(async () => ({ format: 1, folder: {}, make, plugins: ["file"] }) as unknown as Program);
  (globalThis as unknown as { onmessage(event: { data: unknown }): void }).onmessage({ data: { type: "load", checking: false } });
  const started = await vi.waitFor(() => { const one = told.find((one) => one.type === "start_plugin"); if (one?.type !== "start_plugin") throw new Error("not yet"); return one; });
  expect(started.handed.plugin!.given.most).toBe(0);
  const wants = '{"type":"file","does":"write","name":"a.txt","bytes":1}', came: unknown[] = [];
  started.port.onmessage = ({ data }) => { if (!("ask" in data)) came.push(data); if (data.hand_over) started.port.postMessage({ held: new ArrayBuffer(1) }); };
  started.port.postMessage({ holds: wants });
  await vi.waitFor(() => expect(came).toEqual([{ file: "refused", most: 0 }]));
  room = true;
  started.port.postMessage({ holds: wants });
  await vi.waitFor(() => expect(came.slice(1)).toEqual([{ hand_over: true }, { file: "kept", most: 9 }]));
  expect(asked).toEqual([["room", 1, wants], ["room", 1, wants], ["file", 1, wants, 1]]);
});

test("a LeafPeek that breaks while its plugins save is not waited for", async () => {
  vi.resetModules();
  vi.stubGlobal("location", { href: "https://example.org/reader/1/worker.js" });
  vi.stubGlobal("fetch", async () => new Response("text"));
  vi.stubGlobal("self", { close: () => undefined });
  vi.spyOn(console, "error").mockImplementation(() => undefined);
  const told: FromReader[] = [], close = vi.fn();
  let come: () => void = () => undefined, says: (data: string) => void = () => undefined;
  vi.stubGlobal("postMessage", (message: FromReader) => { told.push(message); come(); });
  const until = (type: FromReader["type"]) => new Promise<void>((settle) => { come = () => { if (told.some((one) => one.type === type)) settle(); }; come(); });
  const { work } = await import("../../src/reader/work.js"), { Broke: Breaks } = await import("../../src/reader/broke.js");
  const step = (plugins: object[]) => JSON.stringify({ view: null, refused: null, error: null, per_second: 2, plugins });
  let steps = 0;
  const make = () => ({ ...none,
    step: () => step((steps += 1) === 1 ? [{ start: 1, file: 0, name: "one", manifest: { events: [], reads: [] }, tables: [], room: 5 }] : []), guard_answered: () => undefined, plugin_gone: () => "",
    goodbye: () => { queueMicrotask(() => says("its last word")); return step([]); }, heard: (_: number, text: string) => { if (text === "its last word") throw new Breaks("a.rs:1:2", ""); return ""; }, close,
  }) as unknown as Called;
  work(async () => ({ format: 1, folder: {}, make, plugins: ["file"] }) as unknown as Program);
  const say = (data: unknown) => (globalThis as unknown as { onmessage(event: { data: unknown }): void }).onmessage({ data });
  say({ type: "load", checking: false });
  await until("start_plugin");
  const port = told.flatMap((one) => (one.type === "start_plugin" ? [one.port] : []))[0]!;
  says = (text) => port.postMessage(text);
  says('{"type":"ready"}');
  const timer = setTimeout;
  vi.stubGlobal("setTimeout", (does: () => void, milliseconds: number, ...more: unknown[]) => (milliseconds === 2000 ? 0 : timer(does, milliseconds, ...more))); // the 2 seconds never end here
  say({ type: "finish" });
  await until("finished");
  expect(close).not.toHaveBeenCalled();
});

test("a plugin that the player loaded runs with the text that lies in LeafPeek's folder, and what the page asks of such plugins is answered with its number", async () => {
  vi.resetModules();
  vi.stubGlobal("location", { href: "https://example.org/reader/1/worker.js" });
  vi.stubGlobal("fetch", async () => new Response("text"));
  const told: FromReader[] = [];
  let looks = (): void => undefined;
  vi.stubGlobal("postMessage", (message: FromReader) => { told.push(message); looks(); });
  const comes = <Type extends FromReader["type"]>(type: Type) => new Promise<FromReader & { type: Type }>((settle) => {
    looks = () => { const one = told.find((one) => one.type === type); if (one) settle(one as FromReader & { type: Type }); };
    looks();
  });
  for (const how of ["warn", "log", "error"] as const) vi.spyOn(console, how).mockImplementation(() => undefined);
  const apart = vi.fn(async () => true);
  vi.doMock("../../src/reader/plugins/keeps-apart.js", () => ({ keepsPluginsApart: apart }));
  const { work } = await import("../../src/reader/work.js");
  const step = (more: object = {}) => JSON.stringify({ view: null, refused: null, error: null, per_second: 2, ...more });
  const files: unknown[][] = [];
  let loaded = false;
  const start = { start: 1, kept: "/data/loaded/one/plugin.js", size: 7, name: "one", manifest: { events: [], reads: [] }, tables: [], room: 5, most: 5 };
  const make = () => ({ ...none, step: () => step(), apart: () => undefined, handle: () => step(loaded ? { plugins: [start] } : {}), plugin_file: () => ((loaded = true), ""), close: () => undefined,
    hand: (plugin: string) => plugin === "own", may_be_handed: (plugin: string) => plugin !== "one",
    file: (...asked: unknown[]) => (files.push(asked), new TextEncoder().encode("its öde").buffer) }) as unknown as Called;
  work(async () => ({ format: 1, folder: {}, make, plugins: ["another file"] }) as unknown as Program);
  const say = (data: ToReader) => (globalThis as unknown as { onmessage(event: { data: ToReader }): void }).onmessage({ data });
  say({ type: "load", checking: false });
  await comes("ready");
  say({ type: "plugins", ask: 5, asks: { does: "load", file: new ArrayBuffer(1), checksum: "5", agreed: [], copy: false } });
  const started = await comes("start_plugin");
  expect(started.handed.plugin!.given).toMatchObject({ name: "one", file: "its öde" });
  expect(files).toEqual([["/data/loaded/one/plugin.js", 7]]);
  expect(told.find(({ type }) => type === "plugins")).toEqual({ type: "plugins", ask: 5, answer: { answer: null } });
  expect(apart).toHaveBeenCalledTimes(1);
  // What the page hands over: LeafPeek's own gets it, one that is off or not there does not, and one from a file never does
  ["own", "nobody", "one"].forEach((plugin, ask) => say({ type: "hand", ask, plugin, data: "1" }));
  expect(told.filter(({ type }) => type === "handed")).toEqual([null, "not running", "names"].map((why, ask) => ({ type: "handed", ask, why })));
  vi.doUnmock("../../src/reader/plugins/keeps-apart.js");
});

/** A LeafPeek that hands out what lies in `waits`, and notes what is handed in. */
async function handing(takes: boolean) {
  vi.resetModules();
  const told: FromReader[] = [], heard = new Map<string, () => void>();
  vi.stubGlobal("postMessage", (message: FromReader) => { told.push(message); heard.get(message.type)?.(); });
  for (const how of ["warn", "log", "error"] as const) vi.spyOn(console, how).mockImplementation(() => undefined);
  const { work } = await import("../../src/reader/work.js"), { Broke: Breaks } = await import("../../src/reader/broke.js");
  const step = (view: string | null = null) => JSON.stringify({ view, refused: null, error: null, per_second: 2 });
  const waits: ArrayBuffer[] = [], handedIn: [program: number, text: string][] = [], out = vi.fn(() => waits.shift() ?? null);
  let made = 0;
  const make = () => {
    const number = (made += 1);
    return { ...none, step: () => step(), handle: () => step(), close: () => undefined, send: (message: string) => { if (message === '"break"') throw new Breaks("", "unreachable"); return "null"; }, handed_out: out,
      handed_in: (text: string) => (handedIn.push([number, text]), step(`after ${text}`)) } as unknown as Called;
  };
  const more = vi.fn();
  work(async () => ({ format: 1, folder: {}, make, anew: () => undefined }) as unknown as Program, takes ? more : undefined);
  const say = (data: unknown) => (globalThis as unknown as { onmessage(event: { data: unknown }): void }).onmessage({ data });
  const ready = new Promise<void>((settle) => heard.set("ready", settle));
  say({ type: "load", checking: false });
  await ready;
  return { say, told, waits, handedIn, out, more, click: (message: unknown = {}) => say({ type: "send", ask: 1, message }) };
}

test("what LeafPeek hands out goes to the one that the worker was started with, all of it with one step, and the answer reaches the LeafPeek that runs then", async () => {
  const { told, waits, handedIn, more, click } = await handing(true), two = [new ArrayBuffer(1), new ArrayBuffer(2)];
  expect(more).not.toHaveBeenCalled();
  waits.push(...two);
  click();
  expect(more.mock.calls.map(([bytes]) => bytes)).toEqual(two);
  const [first, second] = more.mock.calls.map(([, answer]) => answer as (text: string) => void);
  first!("one");
  expect(told.at(-1)).toEqual({ type: "view", view: "after one" });
  click("break");
  second!("two");
  expect(handedIn).toEqual([[1, "one"], [2, "two"]]);
});

test("a worker as the players have it asks for nothing of the kind, and no message of the page brings an answer in", async () => {
  const { say, waits, handedIn, out, click } = await handing(false);
  waits.push(new ArrayBuffer(1));
  click();
  const answer = '{"answers": [{"type": "collected", "text": "made up"}]}';
  for (const message of [{ type: "handed_in", text: answer }, { type: "answer", ask: 1, text: answer }, { type: "take", text: answer }, { type: "hand", plugin: "nobody", data: answer }, JSON.parse(answer)]) say(message);
  click();
  expect([out.mock.calls.length, handedIn]).toEqual([0, []]);
});
