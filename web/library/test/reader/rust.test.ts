// How the worker talks to LeafPeek in Rust, with a made-up program in place of the real one: what happens when it breaks, when it refuses, and when its memory grows.
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import { Running, programOf } from "../../src/reader/rust.js";

type Asked = (...given: number[]) => number;
type Given = { worker: Record<string, (...given: number[]) => unknown>; env: Record<string, (...given: never[]) => unknown> };

let given: Given, room: string, answers: (text: string) => string | Uint8Array, well: number, buffer: ArrayBuffer;
const ROOM = 16, ANSWER = 5000, TOP = 900;
const PICTURE = 7000;
let stack: { value: number }, freed: number, forgotten: number;
const put = (what: string | Uint8Array, at = ANSWER) => {
  const bytes = typeof what === "string" ? new TextEncoder().encode(what) : what;
  new Uint8Array(buffer, at, bytes.length).set(bytes);
  return bytes.length;
};

beforeEach(() => {
  buffer = new ArrayBuffer(10_000);
  stack = { value: TOP };
  [well, freed, forgotten] = [1, 0, 0];
  answers = () => "";
  let length = 0;
  const call: Asked = () => {
    room = new TextDecoder().decode(new Uint8Array(buffer, ROOM, length));
    const before = buffer;
    const said = answers(room);
    if (buffer === before) { // the old memory is gone, as when the real one grows
      buffer = new ArrayBuffer(before.byteLength + 1000);
      new Uint8Array(buffer).set(new Uint8Array(before));
      structuredClone(before, { transfer: [before] });
    }
    return put(said);
  };
  vi.stubGlobal("WebAssembly", { Instance: class {
    exports = {
      memory: { get buffer() { return buffer; } },
      __stack_pointer: stack, page_room: (bytes: number) => ((length = bytes), ROOM), page_answer: () => ANSWER, page_went_well: () => well, page_format: () => 1,
      page_call: call, page_heard: call, page_picture: call, page_files: call, page_file: call, page_put_back: call,
      page_picture_room: () => PICTURE, page_picture_copied: call, page_picture_as_it_is: call, page_off_the_last: call, page_last_picture: call, page_forget_room: () => void (forgotten += 1), page_free_spare: () => void (freed += 1),
    };
    constructor(_: unknown, imports: Given) { given = imports; }
  } });
});
afterEach(() => vi.unstubAllGlobals());

const made = () => new Running(null as unknown as WebAssembly.Module);

test("a call goes in and comes back as text, while the memory grows", () => {
  answers = (asked) => `heard ${asked}`;
  const running = made();
  expect(running.call("send", "{\"é\": 1}")).toBe('heard ["send","{\\"é\\": 1}"]');
  expect(running.picture(new Uint8ClampedArray([65, 66, 67, 68]), 1, 1)).toBe("heard ABCD");
});

test("a picture that the browser copies has a room that no other call uses, and the view of it is empty once the memory grew", () => {
  const running = made(), into = running.room(4);
  expect([into.byteOffset, into.length]).toEqual([PICTURE, 4]);
  into.set([1, 2, 3, 4]);
  running.call("step");
  expect(into.length).toBe(0);
  expect([...new Uint8Array(buffer, PICTURE, 4)]).toEqual([1, 2, 3, 4]);
  answers = () => "read";
  expect(running.copied(1, 1)).toBe("read");
  answers = (asked) => `heard ${asked}`;
  expect([running.asItIs("how"), running.offTheLast("so")]).toEqual(["heard how", "heard so"]);
  answers = () => new Uint8Array([9, 8, 7, 255]);
  expect(running.lastPicture()).toEqual(new Uint8ClampedArray([9, 8, 7, 255]));
  running.forgetRoom();
  expect(forgotten).toBe(1);
});

test("LeafPeek is started with the plugins' files where there are any, and what a plugin says goes in as it came", () => {
  answers = (asked) => asked;
  const calls = vi.spyOn(Running.prototype, "call");
  const file = 'a "file"', { plugins, make } = programOf(null as unknown as WebAssembly.Module, [file, "another"], [1]);
  expect(plugins).toEqual([file, "another"]);
  const called = make(false);
  make(true, true);
  programOf(null as unknown as WebAssembly.Module).make(true);
  expect(calls.mock.calls).toEqual([["start", "a web page", false, [file, "another"], [1], false], ["start", "a web page", true, [file, "another"], [1], true], ["start", "a web page", true]]);
  expect(called.heard(3, '{"é":"\\n"}')).toBe('{"é":"\\n"}');
  expect(called.plugin_gone(3, "silent", "why", [], 2.5)).toBe('["plugin_gone",3,"silent","why",[],2.5]');
  calls.mockRestore();
});

test("of a plugin's text no more goes in than LeafPeek takes, and one that was cut is still too long for it", () => {
  const running = made();
  let bytes = 0;
  answers = (asked) => { bytes = new TextEncoder().encode(asked).length; return ""; };
  for (const [text, least, most] of [["x".repeat(1_000_000), 1_000_000, 1_000_000], ["\ud55c".repeat(333_333), 999_999, 999_999], ["\ud55c".repeat(1_000_000), 1_000_001, 1_000_004], ["\ud83c\udf41".repeat(500_000), 1_000_001, 1_000_004], ["", 0, 0]] as const) {
    buffer = new ArrayBuffer(1_100_000);
    running.heard(1, text);
    expect([bytes >= least, bytes <= most], text.slice(0, 2)).toEqual([true, true]);
  }
});

test("a call that is refused says why, and the next one is made", () => {
  const running = made();
  answers = () => "it is not checking";
  well = 0;
  expect(() => running.call("begin")).toThrow("it is not checking");
  well = 1;
  expect(running.call("step")).toBe("it is not checking");
});

// tests/browser/after-a-fault.test.mjs has the same with the real program
test.each([["it says where", "a/b.rs:1:2", "LeafPeek broke at a/b.rs:1:2."], ["it says nothing", null, "LeafPeek broke (unreachable)."]])("after it broke and %s, nothing more is asked of it, the reason stays, and its files can still be had", (_, place, reason) => {
  const running = made();
  let asked = 0;
  answers = () => {
    asked += 1;
    stack.value = 3;
    if (place) given.worker.broke!(ANSWER, put(place));
    throw new Error("unreachable");
  };
  for (const again of [() => running.call("step"), () => running.call("step"), () => running.picture(new Uint8ClampedArray(4), 1, 1), () => running.copied(1, 1), () => running.asItIs(""), () => running.offTheLast(""), () => running.room(4), () => running.lastPicture()]) {
    expect(again).toThrow(Broke);
    expect(again).toThrow(reason);
  }
  running.forgetRoom(); // nothing is asked of it for that either
  expect([asked, stack.value, freed, forgotten]).toEqual([1, TOP, 1, 0]); // and what was held back for its files is there for them
  answers = () => '[{"path": "a", "size": 1, "changed": 2.0}]';
  expect(running.walk()).toEqual([{ path: "a", size: 1, changed: 2 }]);
});

test.each([["walk", (running: Running) => running.walk()], ["readFile", (running: Running) => running.readFile("a")], ["writeFile", (running: Running) => running.writeFile("a", new Uint8Array(1))]] as const)(
  "a break in %s is one of the program, and its files can be asked for once more", (_, asks) => {
    const running = made();
    answers = () => { throw new Error("unreachable"); };
    expect(() => asks(running)).toThrow(Broke);
    answers = () => "[]";
    expect(() => running.call("step")).toThrow("LeafPeek broke (unreachable).");
    expect(running.walk()).toEqual([]);
    expect(freed).toBe(1);
  });

test("a file that is not there is no break", () => {
  const running = made();
  answers = () => "no such file";
  well = 0;
  expect(() => running.readFile("a")).toThrow("no such file");
  well = 1;
  answers = () => "goes on";
  expect(running.call("step")).toBe("goes on");
});

test("a file's bytes are a copy, and a written one goes with its path before it", () => {
  const running = made(), bytes = Uint8Array.of(0, 255, 7);
  answers = () => bytes;
  const read = running.readFile("a/b");
  expect(room).toBe("a/b");
  answers = () => "something else";
  running.writeFile("é", Uint8Array.of(65));
  expect(room).toBe("éA");
  expect(read).toEqual(bytes);
});

test("a line goes to its function of the console", () => {
  const heard: string[] = [];
  for (const how of ["log", "warn", "error"] as const) vi.spyOn(console, how).mockImplementation((line) => void heard.push(`${how} ${line}`));
  made();
  for (const how of [0, 1, 2]) given.worker.say!(how, ANSWER, put("a line"));
  expect(heard).toEqual(["log a line", "warn a line", "error a line"]);
  vi.restoreAllMocks();
});

test("SQLite gets the time, its offset and random bytes", () => {
  made();
  vi.useFakeTimers({ now: 1_798_400_000_123 });
  const { sqlite_wasm_now_ms: now, sqlite_wasm_tz_offset: offset, sqlite_wasm_random: random } = given.env as Record<string, (...given: unknown[]) => number>;
  expect([now!(ANSWER), new DataView(buffer).getBigInt64(ANSWER, true)]).toEqual([0, 1_798_400_000_123n]);
  vi.useRealTimers();
  vi.spyOn(Date.prototype, "getTimezoneOffset").mockReturnValue(300);
  expect([offset!(1_798_400_000n, ANSWER), new DataView(buffer).getInt32(ANSWER, true)]).toEqual([0, -18_000]);
  vi.restoreAllMocks();
  buffer = new ArrayBuffer(200_000);
  expect(random!(0, 200_000)).toBe(0); // more than the browser gives in one call
  expect(new Uint8Array(buffer, 190_000).some((byte) => byte !== 0)).toBe(true);
});
