// @vitest-environment node
// The reader's side of a plugin's files. In the made-up page of plugins.test.ts bytes from a channel are not of the kind that the code there knows.
import { describe, expect, test, vi } from "vitest";
import { Channels } from "../../src/reader/plugins/channels.js";
import type { Handed } from "../../src/reader/plugins/handed.js";

/** A plugin's channel, and the guard's end of it. */
async function start() {
  const page = { start: vi.fn(), end: vi.fn() }, handed = Promise.resolve<Handed>({ guard: "", plugin: null }), heard: unknown[][] = [];
  const hears = (name: string) => (...how: unknown[]) => void heard.push([name, ...how]);
  const channel = new Channels(page, () => handed).start(handed, { ready: hears("ready"), said: hears("said"), file: hears("file"), asksForRoom: hears("asks"), failed: hears("failed"), notLoaded: hears("not loaded"), ended: hears("ended"), answered: hears("answered") });
  await handed;
  return { heard, channel, other: page.start.mock.calls[0]![2] as MessagePort };
}

test("hears what a plugin wants of its files with the bytes, and lets it want more once it has the answer", async () => {
  const one = await start(), wants = (bytes?: number) => JSON.stringify({ type: "file", does: "write", name: "a.txt", bytes }), sends = new Uint8Array([1, 2, 3]).buffer;
  one.channel.ask(1);
  one.other.postMessage(wants(3));
  one.other.postMessage({ answer: 1 }); // the guard's word can come between the two
  one.other.postMessage(sends, [sends]);
  await vi.waitFor(() => expect(one.heard).toEqual([["answered", 1], ["file", wants(3), new Uint8Array([1, 2, 3]).buffer]]));
  const came = new Promise((settle) => { one.other.onmessage = ({ data }) => { if ("file" in data) settle(data); }; }), read = new Uint8Array([9]).buffer;
  one.channel.answer("what came of it", read);
  expect([await came, read.byteLength]).toEqual([{ file: "what came of it", bytes: new Uint8Array([9]).buffer }, 0]);
  one.other.postMessage(wants());
  await vi.waitFor(() => expect(one.heard.at(-1)).toEqual(["file", wants(), null]));
  one.other.postMessage(wants());
  await vi.waitFor(() => expect(one.heard.at(-1)).toEqual(["ended", "it wanted something of its files before the last was done"]));
});

test("ends one that hands over other bytes than it announced, though no guard would have let them through", async () => {
  const one = await start();
  one.other.postMessage('{"type":"file","does":"write","name":"a.txt","bytes":3}');
  one.other.postMessage(new ArrayBuffer(4));
  await vi.waitFor(() => expect(one.heard).toEqual([["ended", "it announced a file and sent something else"]]));
});

describe("a write for which there may be no room", () => {
  const READY = '{"type":"ready"}', wants = (bytes: number) => JSON.stringify({ type: "file", does: "write", name: "a.txt", bytes });

  test("is asked for with its text alone, and its bytes come once they may", async () => {
    const one = await start(), told: unknown[] = [];
    one.other.onmessage = ({ data }) => told.push(data);
    for (const data of [READY, { holds: wants(3) }, "a drawing"]) one.other.postMessage(data);
    await vi.waitFor(() => expect(one.heard).toEqual([["ready"], ["asks", wants(3)], ["said", "a drawing"]]));
    one.channel.handOver();
    one.other.postMessage({ held: new ArrayBuffer(3) });
    await vi.waitFor(() => expect(one.heard.at(-1)).toEqual(["file", wants(3), new ArrayBuffer(3)]));
    one.channel.answer("{}", undefined, 7);
    await vi.waitFor(() => expect(told).toEqual([{ hand_over: true }, { file: "{}", most: 7 }]));
    // And the plugin may write again
    for (const data of [wants(2), new ArrayBuffer(2)]) one.other.postMessage(data);
    await vi.waitFor(() => expect(one.heard.at(-1)).toEqual(["file", wants(2), new ArrayBuffer(2)]));
  });

  test("ends the plugin when its bytes come before they may", async () => {
    const one = await start();
    for (const data of [{ holds: wants(3) }, { held: new ArrayBuffer(3) }]) one.other.postMessage(data);
    await vi.waitFor(() => expect(one.heard).toEqual([["asks", wants(3)], ["ended", "it announced a file and sent something else"]]));
  });

  test("can be refused, and then its bytes may not come any more", async () => {
    const one = await start();
    one.other.postMessage({ holds: wants(3) });
    await vi.waitFor(() => expect(one.heard).toEqual([["asks", wants(3)]]));
    one.channel.answer('{"refused": "no room"}');
    one.channel.handOver();
    one.other.postMessage({ held: new ArrayBuffer(3) });
    await vi.waitFor(() => expect(one.heard.at(-1)).toEqual(["ended", "it announced a file and sent something else"]));
  });

  test.each<[string, unknown[], string]>([
    ["other bytes than announced", [{ holds: wants(3) }, { held: new ArrayBuffer(4) }], "sent something else"], ["bytes that nothing announced", [{ held: new ArrayBuffer(3) }], "sent something else"],
    ["a text that announces none", [{ holds: '{"type":"file","does":"list"}' }], "sent something else"], ["a text of another kind", [{ holds: "x" }], "no text"], ["what is no text", [{ holds: 5 }], "no text"], ["no bytes", [{ held: "x" }], "no text"],
    ["a second one before the answer", [{ holds: wants(3) }, { holds: wants(3) }], "before the last was done"], ["more than three times its room", [{ holds: wants(15_000_001) }], "three times the room"],
  ])("ends the plugin for %s", async (_, sends, why) => {
    const one = await start();
    one.other.postMessage(sends[0]);
    if (sends.length > 1) await vi.waitFor(() => expect(one.heard).toHaveLength(1));
    one.channel.handOver();
    for (const data of sends.slice(1)) one.other.postMessage(data);
    await vi.waitFor(() => expect(one.heard.at(-1)).toEqual(["ended", expect.stringContaining(why)]));
    expect(one.heard.filter(([kind]) => kind === "file")).toEqual([]);
  });
});
