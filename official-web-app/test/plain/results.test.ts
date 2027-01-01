// How the local site has something saved in development mode (shared/keeper.ts), with a made-up program in the place of the real one (made-up-keeper.mjs).
import { randomUUID } from "node:crypto";
import { once } from "node:events";
import { mkdtempSync, rmSync } from "node:fs";
import { createServer, type AddressInfo, type Server, type Socket } from "node:net";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { collected, freeOn } from "../../shared/keeper.ts";
import { shared, type Place, type Run } from "../../shared/results.ts";

let folder: string, holds: Server, run: Run;
beforeEach(async () => {
  folder = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  holds = createServer().listen(0, "127.0.0.1");
  await once(holds, "listening");
  run = { secret: "x", data: folder, keeper: [process.execPath, fileURLToPath(new URL("../made-up-keeper.mjs", import.meta.url)), String((holds.address() as AddressInfo).port)] };
});
afterEach(async () => {
  await collected(run, { gone: false }, randomUUID(), bytes("end")); // it runs no more
  shared().keeper = undefined;
  holds.close();
  rmSync(folder, { recursive: true, force: true });
});

const bytes = (text: string) => new TextEncoder().encode(text);
const asks = async (text: string, place: Place = { gone: false }, ...more: [((folder: string) => Promise<number>)?, number?]) => JSON.parse(await collected(run, place, randomUUID(), bytes(text), ...more));
const first = async (text: string) => (await asks(text)).answers[0];
/** The next request that is held. What is written to it lets it go on. */
const held = async () => (await once(holds, "connection"))[0] as Socket;

it("it gets the bytes as they are with their length and the free space, and one program does all of them", async () => {
  const one = await first("one"), large = await first(`two${"x".repeat(3_000_000)}`);
  expect([one.text, one.length, large.text.slice(0, 4), large.length]).toEqual(["one", 3, "twox", 3_000_003]);
  expect(one.free).toBeGreaterThan(0);
  expect(large.pid).toBe(one.pid);
});

it("the file loaded a second time, as Next.js does it, has the same program and the same places", async () => {
  const { pid } = await first("one");
  vi.resetModules();
  const [again, its] = [await import("../../shared/keeper.ts"), await import("../../shared/results.ts")];
  expect(again.collected).not.toBe(collected);
  expect(its.shared()).toBe(shared());
  expect(JSON.parse(await again.collected(run, { gone: false }, randomUUID(), bytes("two"))).answers[0].pid).toBe(pid);
});

it("what comes while one is saved waits, and one whose connection broke meanwhile is not begun", async () => {
  const place: Place = { gone: false }, came: string[] = [], holding = held();
  const all = [asks("hold"), asks("left", place), asks("three")].map((one) => one.then(({ answers: [answer], failed }) => came.push(failed ?? answer.text)));
  const socket = await holding;
  expect(came).toEqual([]);
  place.gone = true;
  socket.write("go on");
  await Promise.all(all);
  expect(came).toEqual(["hold", "Nothing was saved: the connection broke while it waited.", "three"]);
});

it("a request that comes twice is saved once, and has the same answer both times", async () => {
  const twice = (name: string, place: Place = { gone: false }) => collected(run, place, name, bytes("hold")), place: Place = { gone: false };
  let times = 0;
  holds.on("connection", (socket) => {
    times += 1;
    place.gone = true; // the browser's first connection broke while it was being saved
    socket.write("go on");
  });
  const [one, other] = await Promise.all([twice("a", place), twice("a")]);
  expect([JSON.parse(one).answers[0].text, other, await twice("a"), times]).toEqual(["hold", one, one, 1]);
  await twice("b");
  expect(times).toBe(2);
  // The first was never begun, so the second is
  expect(JSON.parse(await twice("c", { gone: true })).failed).toContain("Nothing was saved");
  expect([JSON.parse(await twice("c")).answers[0].text, times]).toEqual(["hold", 3]);
});

it.each([["end", 0], ["deaf", 5_000_000]])("when the program ends over a request (%s), that one is told so, and the next one is done by a new one", async (how, more) => {
  const { pid } = await first("one");
  expect(await asks(how + "x".repeat(more))).toEqual({ answers: [], failed: "The program that saves has ended: it may still have been saved. The next try starts it again." });
  expect((await first("two")).pid).not.toBe(pid);
});

it("a program that never answers is ended after the limit, and what waited behind it is done by a new one", async () => {
  const { pid } = await first("one"), holding = held();
  const stuck = asks("hold", undefined, undefined, 1_000), behind = asks("two"), socket = await holding, gone = new Promise((settle) => socket.once("close", settle));
  socket.on("error", () => undefined).resume();
  expect(await stuck).toEqual({ answers: [], failed: "The program that saves did not answer and was ended: it may still have been saved. The next try starts it again." });
  await gone; // the program held this connection, so it has ended
  const { answers: [answer] } = await behind;
  expect([answer.text, answer.pid === pid]).toEqual(["two", false]);
});

it("a disk that never says how much is free holds up nothing either, and nothing is sent when it says so late", async () => {
  let says = (_: number) => {};
  const stuck = asks("one", undefined, () => new Promise((settle) => { says = settle; }), 100);
  expect((await stuck).failed).toContain("did not answer");
  says(5);
  expect((await first("two")).text).toBe("two");
});

it("a program that is not there, or was not built, is told in a sentence", async () => {
  run = { ...run, keeper: [join(folder, "nothing")] };
  expect((await asks("one")).failed).toContain("has ended");
  run = { ...run, keeper: "the program that saves could not be built." };
  expect(await asks("one")).toEqual({ answers: [], failed: "Nothing was saved: the program that saves could not be built." });
});

it("the free space is that of the data folder, or of the nearest one above it that is there, and each time anew", async () => {
  const asked: string[] = [], free = async (path: string) => asked.push(path);
  expect([await freeOn(folder, free), await freeOn(join(folder, "a", "b"), free), await freeOn(tmpdir(), free)]).toEqual([1, 2, 3]);
  expect(asked).toEqual([folder, folder, tmpdir()]);
  run = { ...run, data: join(folder, "not", "yet") };
  expect([(await asks("one", undefined, free)).answers[0].free, (await asks("two", undefined, free)).answers[0].free]).toEqual([4, 5]);
  expect(asked.slice(3)).toEqual([folder, folder]);
});

it("why the free space is not known goes to the program, without the folder's name", async () => {
  const none = () => Promise.reject(Object.assign(new Error(`no ${folder}`), { code: "EIO" }));
  expect((await asks("one", undefined, none)).answers[0].free).toBe("the system does not say how much of the disk is free (EIO)");
});
