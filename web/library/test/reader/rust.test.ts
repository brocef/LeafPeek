// How the worker talks to LeafPeek in Rust, with a made-up program in place of the real one: what happens when it breaks, when it refuses, and when its memory grows.
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import { Running } from "../../src/reader/rust.js";

type Asked = (...given: number[]) => number;
type Given = { worker: Record<string, (...given: number[]) => unknown>; env: Record<string, (...given: never[]) => unknown> };

let given: Given, room: string, answers: (text: string) => string | Uint8Array, well: number, buffer: ArrayBuffer;
const ROOM = 16, ANSWER = 5000, TOP = 900;
let stack: { value: number }, freed: number;
const put = (what: string | Uint8Array, at = ANSWER) => {
  const bytes = typeof what === "string" ? new TextEncoder().encode(what) : what;
  new Uint8Array(buffer, at, bytes.length).set(bytes);
  return bytes.length;
};

beforeEach(() => {
  buffer = new ArrayBuffer(10_000);
  stack = { value: TOP };
  [well, freed] = [1, 0];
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
      page_call: call, page_picture: call, page_files: call, page_file: call, page_put_back: call, page_free_spare: () => void (freed += 1),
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

test("a call that is refused says why, and the next one is made", () => {
  const running = made();
  answers = () => "it is not checking";
  well = 0;
  expect(() => running.call("begin")).toThrow("it is not checking");
  well = 1;
  expect(running.call("step")).toBe("it is not checking");
});

// tests/test_rust_reader_after_a_fault.py has the same with the real program
test.each([["it says where", "a/b.rs:1:2", "LeafPeek broke at a/b.rs:1:2."], ["it says nothing", null, "LeafPeek broke (unreachable)."]])("after it broke and %s, nothing more is asked of it, the reason stays, and its files can still be had", (_, place, reason) => {
  const running = made();
  let asked = 0;
  answers = () => {
    asked += 1;
    stack.value = 3;
    if (place) given.worker.broke!(ANSWER, put(place));
    throw new Error("unreachable");
  };
  for (const again of [() => running.call("step"), () => running.call("step"), () => running.picture(new Uint8ClampedArray(4), 1, 1)]) {
    expect(again).toThrow(Broke);
    expect(again).toThrow(reason);
  }
  expect([asked, stack.value, freed]).toEqual([1, TOP, 1]); // and what was held back for its files is there for them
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
