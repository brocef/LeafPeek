// A plugin's file runs in a test as LeafPeek runs it: anew for each start, alone, and with nothing besides what a plugin is promised.
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { afterAll, expect, test } from "vitest";
import { consoleFor } from "../src/running.js";
import { play, state } from "../src/testing.js";
import { manifest } from "./given.js";

const folder = mkdtempSync(join(tmpdir(), "leafpeek-kit-"));
afterAll(() => rmSync(folder, { recursive: true }));
let files = 0;
/** A plugin's file with this code after its manifest. */
function plugin(code: string, ending = "js"): URL {
  files += 1;
  const file = join(folder, `one-${files}.${ending}`);
  writeFileSync(file, `/* leafpeek-plugin\n${manifest("reads: []")}\n*/\n${code}`);
  return pathToFileURL(file);
}
const shown = (code: string): unknown => play(plugin(`export default ({ draw }) => draw(() => [{ type: "notice", text: JSON.stringify(${code}) }]);`), [state()]).last?.panel;
const notice = (value: unknown) => [{ type: "notice", text: JSON.stringify(value) }];

test("variables outside of the plugin's function begin anew with each play", () => {
  const counter = plugin(`let starts = 0;\nexport default ({ draw }) => { starts += 1; draw(() => [{ type: "notice", text: String(starts) }]); };`);
  for (const _ of [1, 2]) expect(play(counter, [state()]).last?.panel).toEqual([{ type: "notice", text: "1" }]);
  expect(play(counter, [state(), { type: "hello", leafpeek: null } as never, state()]).last?.panel).toEqual([{ type: "notice", text: "1" }]);
});

test("a file imports nothing", () => {
  const why = "a plugin's file imports nothing";
  expect(() => play(plugin(`import { readFileSync } from "node:fs";\nexport default () => {};`), [])).toThrow(why);
  expect(() => play(plugin(`import other from "./one-1.js";\nexport default () => {};`), [])).toThrow(why);
  expect(() => play(plugin(`await 1;\nexport default () => {};`), [])).toThrow("waits with await outside of a function");
  expect(() => play(plugin(`export const a = 1;`), [])).toThrow("gives no function as its default");
  expect(() => play(plugin(`export default () => {`), [])).toThrow(SyntaxError);
});

test("an import while the plugin runs fails too", async () => {
  const { log, ended } = play(plugin(`export default ({ end }) => end(async () => { await import("node:fs"); });`), [state(), { type: "goodbye" }]);
  await ended;
  expect(log[0]).toContain("a plugin's file imports nothing");
});

test("a file has the language and what is promised, and nothing else of Node's", () => {
  expect(shown(`[typeof process, typeof fetch, typeof require, typeof Buffer, typeof WebSocket, typeof performance, typeof queueMicrotask, typeof URL, typeof globalThis.process, typeof global]`)).toEqual(notice(Array(10).fill("undefined")));
  expect(shown(`[typeof setTimeout, typeof clearTimeout, typeof setInterval, typeof clearInterval, typeof structuredClone, typeof console.log, typeof Map, typeof Intl, typeof globalThis.setTimeout]`)).toEqual(notice(["function", "function", "function", "function", "function", "function", "function", "object", "function"]));
  // The test itself keeps them, and a plugin may call something of its own by such a name
  expect(typeof process.version).toBe("string");
  expect(play(plugin(`const process = 5, name = 6;\nexport default ({ draw }) => draw(() => [{ type: "notice", text: String(process + name) }]);`), [state()]).last?.panel).toEqual([{ type: "notice", text: "11" }]);
});

test("a timer is a number, as in a browser, and is ended by it", async () => {
  const { log, ended } = play(plugin(`export default ({ end }) => end(() => new Promise((over) => {
  const [once, again] = [setTimeout(() => console.log("never"), 1), setInterval(() => { console.log("again"); clearInterval(again); setTimeout(over, 1); }, 1)];
  clearTimeout(once);
  console.log(typeof once, typeof again);
}));`), [state(), { type: "goodbye" }]);
  await ended;
  expect(log).toEqual(["number number", "again"]);
});

test("a file has at most 2 MB", () => {
  const long = plugin("export default () => {};");
  writeFileSync(fileURLToPath(long), " ".repeat(2_000_001));
  expect(() => play(long, [])).toThrow("the plugin's file has more than 2 MB");
  writeFileSync(fileURLToPath(long), " ".repeat(2_000_000));
  expect(() => play(long, [])).toThrow("the plugin's file does not begin with a manifest: a comment whose first line is /* leafpeek-plugin");
});

test("a file can be in TypeScript", () => {
  const typed = `import type { Plugin } from "@leafpeek/plugin-kit";
import { type LeafPeek, type State } from "@leafpeek/plugin-kit";
interface Said { text: string }
const plugin: Plugin = ({ draw }: LeafPeek): void => { draw(({ time }: State) => [{ type: "notice", ...({ text: typeof process + String(time) } satisfies Said) }]); };
export default plugin;`;
  for (const ending of ["ts", "mts"]) expect(play(plugin(typed, ending), [state({}, { time: 7 })])).toMatchObject({ log: [], last: { panel: [{ type: "notice", text: "undefined7" }] } });
  // More than types is refused, as Node does it, and so is an import of anything else
  expect(() => play(plugin(`enum A { B }\nexport default () => {};`, "ts"), [])).toThrow("enum");
  expect(() => play(plugin(`import { Plugin } from "@leafpeek/plugin-kit";\nexport default () => {};`, "ts"), [])).toThrow(SyntaxError);
  expect(() => play(plugin(`import { play } from "@leafpeek/plugin-kit/testing";\nexport default () => {};`, "ts"), [])).toThrow("a plugin's file imports nothing");
  expect(() => play(plugin(`import "@leafpeek/plugin-kit";\nexport default () => {};`), [])).toThrow("a plugin's file imports nothing");
});

test("an error at the start names the plugin's own file, which is there", () => {
  for (const ending of ["js", "ts"]) {
    for (const code of [`export default () => { throw new Error("at the start"); };`, `throw new Error("at the top");`]) {
      const file = plugin(code, ending);
      let stack = "";
      try { play(file, [state()]); } catch (error) { stack = (error as Error).stack ?? ""; }
      // Its own place, after the seven lines of its manifest
      expect([file.href, fileURLToPath(file)].some((own) => stack.includes(`${own}:8:`)), stack).toBe(true);
      expect(stack).not.toContain("leafpeek-plays");
    }
  }
});

test("the console of a file writes into its log, and errors name the file and its line", () => {
  const { log } = play(plugin(`console.log("begun", { a: 1 });\nexport default ({ draw }) => draw(() => {\n  throw new Error("x");\n});`), [state()]);
  expect(log[0]).toBe('begun {"a":1}');
  expect(log[1]).toBe("Error: x");
  // The manifest has seven lines, so the third line of the code is the tenth
  expect(log[2]).toMatch(/one-\d+\.js:10:9/);
  expect(log.join("\n")).not.toContain("leafpeek-plays");
});

test("the console writes texts as they are and the rest as JSON", () => {
  const lines: string[] = [];
  const own = consoleFor((line) => lines.push(line));
  const round: { self?: unknown } = {};
  round.self = round;
  own.log("a", 1, [2], undefined, null);
  own.warn("two\nlines");
  own.error(round, 5n);
  expect(lines).toEqual(["a 1 [2] undefined null", "two", "lines", "[object Object] [object BigInt]"]);
});
