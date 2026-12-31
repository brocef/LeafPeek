// @vitest-environment node
// The reader's side of a plugin's files. In the made-up page of plugins.test.ts bytes from a channel are not of the kind that the code there knows.
import { expect, test, vi } from "vitest";
import { Channels } from "../../src/reader/plugins/channels.js";
import type { Handed } from "../../src/reader/plugins/handed.js";

/** A plugin's channel, and the guard's end of it. */
async function start() {
  const page = { start: vi.fn(), end: vi.fn() }, handed = Promise.resolve<Handed>({ guard: "", plugin: null }), heard: unknown[][] = [];
  const hears = (name: string) => (...how: unknown[]) => void heard.push([name, ...how]);
  const channel = new Channels(page, () => handed).start(handed, { ready: hears("ready"), said: hears("said"), file: hears("file"), failed: hears("failed"), notLoaded: hears("not loaded"), ended: hears("ended"), answered: hears("answered") });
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
