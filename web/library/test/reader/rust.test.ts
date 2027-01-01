// How the worker talks to LeafPeek in Rust, with a made-up program in place of the real one: what happens when it breaks, when it refuses, and when its memory grows.
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import { Running, programOf } from "../../src/reader/rust.js";

type Asked = (...given: number[]) => number;
type Given = { worker: Record<string, (...given: number[]) => unknown>; env: Record<string, (...given: never[]) => unknown> };

let given: Given, room: string, answers: (text: string) => string | Uint8Array, well: number, buffer: ArrayBuffer;
const ROOM = 16, ANSWER = 5000, TOP = 900;
const PICTURE = 7000;
let stack: { value: number }, freed: number, forgotten: number, letGo: number;
/** The calls for a file, with their numbers. */
let asked: (string | number)[][];
const put = (what: string | Uint8Array, at = ANSWER) => {
  const bytes = typeof what === "string" ? new TextEncoder().encode(what) : what;
  new Uint8Array(buffer, at, bytes.length).set(bytes);
  return bytes.length;
};

beforeEach(() => {
  buffer = new ArrayBuffer(10_000);
  stack = { value: TOP };
  [well, freed, forgotten, letGo, asked] = [1, 0, 0, 0, []];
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
  const number = (name: string): Asked => (...numbers) => (asked.push([name, ...numbers]), call());
  vi.stubGlobal("WebAssembly", { Instance: class {
    exports = {
      memory: { get buffer() { return buffer; } },
      __stack_pointer: stack, page_room: (bytes: number) => ((length = bytes), ROOM), page_answer: () => ANSWER, page_went_well: () => well, page_format: () => 1,
      page_call: call, page_heard: call, page_file_heard: number("file"), page_plugin_file: number("plugin file"), page_picture: call, page_files: call, page_changed: number("changed"), page_piece: number("piece"), page_take: number("take"), page_clear: call, page_let_go: () => void (letGo += 1),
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
  expect([called.begin(), called.look()]).toEqual(['["begin"]', '["look"]']);
  expect(called.heard(3, '{"é":"\\n"}')).toBe('{"é":"\\n"}');
  for (const is of [true, false]) {
    called.plugin_unstarted(3, is);
    expect(calls.mock.lastCall).toEqual(["plugin_unstarted", 3, is]);
  }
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

test("what a plugin writes goes in behind its text, as it is, and what is longer than any file does not", () => {
  const running = made();
  answers = (asked) => `heard ${asked}`;
  expect(running.fileHeard(4, '{"é":1}', new Uint8Array([65, 66]).buffer)).toBe('heard {"é":1}AB');
  expect(running.fileHeard(4, "list", null)).toBe("heard list");
  buffer = new ArrayBuffer(1_100_000);
  answers = (asked) => String(asked.length);
  expect([running.fileHeard(4, "write", new ArrayBuffer(1_000_000)), running.fileHeard(4, "write", new ArrayBuffer(1_000_001))]).toEqual(["1000005", "5"]);
  expect(asked).toEqual([["file", 4, 8], ["file", 4, 4], ["file", 4, 5], ["file", 4, 5]]);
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
  let count = 0;
  answers = () => {
    count += 1;
    stack.value = 3;
    if (place) given.worker.broke!(ANSWER, put(place));
    throw new Error("unreachable");
  };
  for (const again of [() => running.call("step"), () => running.call("step"), () => running.picture(new Uint8ClampedArray(4), 1, 1), () => running.copied(1, 1), () => running.asItIs(""), () => running.offTheLast(""), () => running.room(4), () => running.lastPicture()]) {
    expect(again).toThrow(Broke);
    expect(again).toThrow(reason);
  }
  running.forgetRoom(); // nothing is asked of it for that either
  expect([count, stack.value, freed, forgotten]).toEqual([1, TOP, 1, 0]); // and what was held back for its files is there for them
  answers = () => '{"version": 3, "files": [{"path": "a", "size": 1, "changed": 2.0, "version": 3}]}';
  expect(running.walk()).toEqual({ version: 3, files: [{ path: "a", size: 1, changed: 2, version: 3 }] });
});

const ASKS: [string, (running: Running) => unknown][] = [["walk", (running) => running.walk()], ["changed", (running) => running.changed("a", 1)], ["piece", (running) => running.piece("a", 0)], ["take", (running) => running.take("a", 1, 0, new Uint8Array(1))], ["clear", (running) => running.clear()]];
test.each(ASKS)(
  "a break in %s is one of the program, and its files can be asked for once more", (_, asks) => {
    const running = made();
    answers = () => { throw new Error("unreachable"); };
    expect(() => asks(running)).toThrow(Broke);
    answers = () => "{}";
    expect(() => running.call("step")).toThrow("LeafPeek broke (unreachable).");
    expect(running.walk()).toEqual({});
    expect(freed).toBe(1);
  });

test("a file that is not there is no break", () => {
  const running = made();
  answers = () => "no such file";
  well = 0;
  expect(() => running.piece("a", 0)).toThrow("no such file");
  well = 1;
  answers = () => "goes on";
  expect(running.call("step")).toBe("goes on");
});

test("a file goes in and out in pieces, with its path before each", () => {
  const { folder } = programOf(null as unknown as WebAssembly.Module), whole = Uint8Array.from({ length: 5 }, (_, n) => 250 + n);
  answers = () => whole.subarray(asked.at(-1)![1] as number, (asked.at(-1)![1] as number) + 2);
  const read = folder.read("a/é", 2, 1), last = folder.read("a/é", 4, 1);
  expect([asked, room]).toEqual([[["piece", 2], ["piece", 4]], "a/é"]);
  asked = [];
  answers = () => '{"all": false, "parts": [3]}';
  expect(folder.changed("a", 7)).toEqual({ all: false, parts: [3] });
  answers = () => "something else";
  folder.take("é", 9, 3, Uint8Array.of(65));
  expect([asked, room]).toEqual([[["changed", 7], ["take", 2, 9, 3]], "éA"]);
  folder.letGo();
  folder.clear();
  expect(letGo).toBe(1);
  expect([read, last, read.buffer.byteLength]).toEqual([whole.subarray(2, 3), whole.subarray(4), 1]); // copies: other things have stood there since
});

test.each([-1, 0.5, NaN, Infinity, 2 ** 32])("the program is not asked with %s as a size or a place", (wrong) => {
  const { folder } = programOf(null as unknown as WebAssembly.Module), bytes = new Uint8Array(1);
  for (const asks of [() => folder.read("a", wrong, 1), () => folder.take("a", wrong, 0, bytes), () => folder.take("a", 1, wrong, bytes)]) expect(asks).toThrow(RangeError);
  if (wrong !== 2 ** 32) expect(() => folder.changed("a", wrong)).toThrow(RangeError); // the folder's numbers may be higher
  expect(asked).toEqual([]);
  answers = () => "goes on"; // and that was no break
  expect(folder.read("a", 2 ** 32 - 1, 7).length).toBe(7);
});

test("another program gets the files piece by piece, also an empty one, and has another number", () => {
  const { folder, anew } = programOf(null as unknown as WebAssembly.Module), files = [{ path: "a", size: 3 }, { path: "b", size: 0 }], taken: string[] = [];
  const before = folder.program;
  answers = (text) => {
    const [call, at] = asked.at(-1) ?? [];
    if (call === undefined) return JSON.stringify({ version: 2, files });
    if (call === "take") return taken.push(text), "";
    return text === "a" ? "xyz".slice(at as number, (at as number) + 2) : "";
  };
  anew!();
  expect(asked).toEqual([["piece", 0], ["take", 1, 3, 0], ["piece", 2], ["take", 1, 3, 2], ["piece", 3], ["piece", 0], ["take", 1, 0, 0]]);
  expect(taken).toEqual(["axy", "az", "b"]);
  expect(folder.program).not.toBe(before);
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

test("LeafPeek is told which files the browser holds back, and one that broke is told nothing", () => {
  const program = programOf(null as unknown as WebAssembly.Module), said: string[] = [];
  answers = (text) => { said.push(text); return ""; };
  program.folder.holdBack([["a/é.sqlite3", 5], ["b", null]]);
  program.folder.holdBack([]);
  expect(said).toEqual(['["hold_back",["a/é.sqlite3",5],["b",null]]', '["hold_back"]']);
  answers = () => { throw new Error("unreachable"); };
  expect(() => program.folder.walk()).toThrow(Broke);
  expect(() => program.folder.holdBack([])).not.toThrow();
});

test("a plugin's file goes in behind what is said of it, and one that is too long is cut where LeafPeek still sees that it is", () => {
  buffer = new ArrayBuffer(4_100_000);
  const running = made(), bytes = (text: string) => new TextEncoder().encode(text).buffer as ArrayBuffer;
  answers = (asked) => `${asked.length}:${asked.slice(0, 20)}`;
  expect(running.pluginFile(bytes("a file"), "")).toBe("6:a file");
  expect(running.pluginFile(bytes("a file"), "é")).toBe("7:éa file");
  running.pluginFile(new ArrayBuffer(3_000_000), "");
  expect(asked).toEqual([["plugin file", 0], ["plugin file", 2], ["plugin file", 0]]);
  expect(room.length).toBe(2_000_001);
});
