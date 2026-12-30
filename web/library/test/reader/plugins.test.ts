// The page's and the reader's side of plugins that run shut in: which messages count, and what is refused although the guard should have refused it.
import { afterEach, describe, expect, it, vi } from "vitest";
import { Channels, type Hears } from "../../src/reader/plugins/channels.js";
import { PluginFiles } from "../../src/reader/plugins/files.js";
import { Frames } from "../../src/reader/plugins/frames.js";
import type { Handed } from "../../src/reader/plugins/handed.js";
import type { FromReader } from "../../src/reader/messages.js";
import { BrowserReader } from "../../src/reader/reader.js";

const HANDED: Handed = { guard: "the guard", plugin: null };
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
    tell({ type: "end_plugin", id: 2 });
    expect(shown()).toHaveLength(2);
    tell({ type: "failed", why: "made up" });
    expect([shown(), reader.current().stage]).toEqual([[], "failed"]);
  });
});

describe("the reader", () => {
  function made() {
    const clock = { now: 0 }, page = { start: vi.fn(), end: vi.fn() };
    const channels = new Channels(page, () => clock.now);
    const start = () => {
      const heard: unknown[][] = [];
      const hears: Hears = { ready: () => heard.push(["ready"]), said: (text) => heard.push(["said", text]), failed: (...why) => heard.push(["failed", ...why]), ended: (why) => heard.push(["ended", why]), answered: (question) => heard.push(["answered", question]) };
      const channel = channels.start(HANDED, hears), [id, , other] = page.start.mock.calls.at(-1) as [number, Handed, MessagePort];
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
    const { start, page } = made(), one = start(), two = start();
    expect(two.id).not.toBe(one.id);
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
    const { start, page } = made(), one = start();
    one.other.postMessage(data);
    one.other.postMessage(READY);
    await vi.waitFor(() => expect(one.heard).toEqual([["ended", expect.stringContaining(why)]]));
    expect(page.end.mock.calls).toEqual([[one.id]]);
  });

  it("does not end a plugin for what gathered while the reader stood still, and does for more than that", async () => {
    const { start } = made(), one = start();
    one.other.postMessage(READY);
    for (let n = 0; n < 1999; n += 1) one.other.postMessage("x");
    await arrived(one);
    expect(one.heard).toHaveLength(2000);
    one.other.postMessage("x");
    await vi.waitFor(() => expect(one.heard.at(-1)).toEqual(["ended", "it sent more than 200 messages in a second"]));
  });

  it("ends all, and hears nothing of what was on its way", async () => {
    const { start, channels, page } = made(), one = start(), two = start();
    one.other.postMessage(READY);
    channels.endAll();
    channels.endAll();
    one.channel.send("x");
    await new Promise((settle) => setTimeout(settle, 0));
    expect([one.heard, two.heard, page.end.mock.calls]).toEqual([[], [], [[one.id], [two.id]]]);
  });
});

describe("the files for a frame", () => {
  it("are loaded once, and again after a failure", async () => {
    const asked: string[] = [];
    let fails = true;
    const files = new PluginFiles("https://example.org/r/", async (address) => { asked.push(address.split("/r/")[1]!); if (fails) throw new Error("away"); return `text of ${address.split("/").at(-1)}`; });
    await expect(files.forGuard()).rejects.toThrow("away");
    fails = false;
    asked.length = 0;
    const plugin = { name: "one", file: "code", manifest: { events: [], reads: [] } };
    expect(await files.forPlugin(plugin, ["equipment", "items"])).toEqual({ guard: "text of plugin-guard.js", plugin: { kit: "text of plugin-kit.js", given: { ...plugin, tables: Object.fromEntries(["equipment.json", "items.json", "shared-icons.json", "pictures.json"].map((name) => [name, `text of table-${name}`])) } } });
    expect(await files.forGuard()).toEqual({ guard: "text of plugin-guard.js", plugin: null });
    expect(asked.sort()).toEqual(["plugin-guard.js", "plugin-kit.js", "table-equipment.json", "table-items.json", "table-pictures.json", "table-shared-icons.json"]);
  });
});
