// @vitest-environment node
// `reader.plugins`, the page's functions for plugins from files, with a made-up worker.
import { expect, it, vi } from "vitest";
import { OPENING } from "../../src/reader/keeping.js";
import type { FromReader, ToReader } from "../../src/reader/messages.js";
import { BrowserReader, type ReaderOptions } from "../../src/reader/reader.js";

function started(options?: ReaderOptions) {
  const worker = { postMessage: vi.fn((_message: ToReader) => undefined), terminate: vi.fn(), onmessage: null as unknown, onerror: null as unknown };
  const reader = new BrowserReader("/reader/1-0/worker.js", options, () => worker as unknown as Worker);
  const tell = (...messages: FromReader[]) => messages.forEach((data) => (worker.onmessage as (event: { data: FromReader }) => void)({ data }));
  const asked = () => worker.postMessage.mock.calls.map(([message]) => message).filter((message) => message.type === "plugins");
  return { reader, plugins: reader.plugins, tell, asked };
}
const FILE = { name: "one", checksum: "abc", new: ["reads:shop"] };

it("asks nothing before LeafPeek is loaded, and says why", async () => {
  const { plugins, tell, asked } = started({ keep: "a-part" });
  const waits = () => plugins.current().waits;
  expect(waits()).toContain("still loading");
  expect(await plugins.list()).toEqual({ why: waits() });
  tell({ type: "keeping", ...OPENING, state: "elsewhere" });
  expect(waits()).toContain("another tab");
  tell({ type: "keeping", ...OPENING, state: "damaged", lost: ["a"] });
  expect(waits()).toContain("your answer");
  expect(asked()).toEqual([]);
  tell({ type: "keeping", ...OPENING, state: "on" }, { type: "ready" });
  expect(plugins.current()).toEqual({ waits: null, lasts: true });
  tell({ type: "keeping", ...OPENING, state: "off", why: "no" });
  expect(plugins.current()).toEqual({ waits: null, lasts: false });
  tell({ type: "leaving" });
  expect(waits()).toContain("closing");
});

it("settles each question with its own answer, also in another order, and hands over what the player was shown", async () => {
  const { plugins, tell, asked } = started();
  tell({ type: "ready" });
  expect(plugins.current().lasts).toBe(false); // made without `keep`
  const looked = plugins.look(new Blob(["code"]));
  await vi.waitFor(() => expect(asked()).toHaveLength(1));
  const list = plugins.list();
  const [look, second] = asked().map((message) => (message as { ask: number }).ask);
  tell({ type: "plugins", ask: second!, answer: { answer: { apart: true, plugins: [], own: [] } } }, { type: "plugins", ask: look!, answer: { answer: FILE as never } });
  expect(await list).toEqual({ answer: { apart: true, plugins: [], own: [] } });
  const found = await looked;
  if (!("answer" in found)) throw new Error(found.why);
  expect(new TextDecoder().decode(found.answer.bytes)).toBe("code");
  void plugins.load(found.answer, true);
  void plugins.start({ name: "one", asks: ["names"] });
  void plugins.goBack("one");
  void plugins.remove("one", true);
  expect(asked().slice(2).map((message) => (message as { asks: unknown }).asks)).toEqual([
    { does: "load", file: found.answer.bytes, checksum: "abc", agreed: ["reads:shop"], copy: true }, { does: "start", name: "one", agreed: ["names"] }, { does: "go_back", name: "one" }, { does: "remove", name: "one", data: true }]);
});

it("reads no more of a file than LeafPeek needs to refuse it, and says so when the browser cannot read it", async () => {
  const { plugins, tell, asked } = started();
  tell({ type: "ready" });
  void plugins.look(new Blob([new Uint8Array(3_000_000)]));
  await vi.waitFor(() => expect(asked()).toHaveLength(1));
  expect((asked()[0] as unknown as { asks: { file: ArrayBuffer } }).asks.file.byteLength).toBe(2_000_001);
  const gone = { slice: () => ({ arrayBuffer: () => Promise.reject(new Error("NotReadableError")) }) } as unknown as Blob;
  expect(await plugins.look(gone)).toEqual({ why: expect.stringContaining("could not read the file") });
});

it("leaves nobody waiting when LeafPeek ends", async () => {
  const { reader, plugins, tell } = started();
  tell({ type: "ready" });
  const waits = [plugins.list(), plugins.goBack("one")];
  reader.end();
  expect(await Promise.all(waits)).toEqual(Array(2).fill({ why: "LeafPeek is not running." }));
  expect(await plugins.list()).toEqual({ why: "LeafPeek is not running." });
});

it("tells of a change in the list once, also before a share, and not of each new drawing", () => {
  const { plugins, tell } = started(), heard = vi.fn();
  tell({ type: "ready" });
  const stop = plugins.subscribe(heard);
  const view = (more: object) => tell({ type: "view", view: JSON.stringify({ plugins: [{ name: "one", title: "One", from: "file", on: true, problem: "", panel: [1], ...more }] }) });
  view({});
  view({ panel: [2] });
  expect(heard).toHaveBeenCalledTimes(1);
  view({ takes: 4 });
  view({ takes: 4, on: false });
  expect(heard).toHaveBeenCalledTimes(3);
  view({ takes: 4, on: false, starting: true });
  expect(heard).toHaveBeenCalledTimes(4);
  stop();
  view({ problem: "It stopped." });
  expect(heard).toHaveBeenCalledTimes(4);
});
