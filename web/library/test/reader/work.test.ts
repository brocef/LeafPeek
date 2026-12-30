// @vitest-environment node
// The worker's own part of a new start: with a made-up LeafPeek that breaks over a click, while the browser still copies a picture.
import { afterEach, expect, test, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import type { FromReader, ToReader } from "../../src/reader/messages.js";
import { Pixels } from "../../src/reader/pixels.js";
import { Channels } from "../../src/reader/plugins/channels.js";
import type { Called, Program } from "../../src/reader/work.js";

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
    const one = { ...steps, shared_from: vi.fn(), room: vi.fn((bytes: number) => new Uint8Array(bytes)), forget_room: vi.fn(), send: vi.fn(() => { throw new Broke("", "unreachable"); }) };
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
