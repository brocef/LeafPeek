// How `npm run dev` gets ready for development mode (scripts/results.ts), with a made-up tool and a made-up program, so nothing is compiled.
import { existsSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { openResults } from "../../scripts/results.ts";

let home: string, told: string, said: string;
beforeEach(() => {
  home = mkdtempSync(join(tmpdir(), "leafpeek-test-"));
  told = said = "";
  vi.spyOn(process.stdout, "write").mockImplementation((text) => { told += text; return true; });
  vi.spyOn(process.stderr, "write").mockImplementation((text) => { said += text; return true; });
});
afterEach(() => {
  vi.restoreAllMocks();
  rmSync(home, { recursive: true, force: true });
});

function script(name: string, text: string): string {
  writeFileSync(join(home, name), text);
  return join(home, name);
}
/** A tool whose program is Node with this script, which stands where the folder of the task files does. */
const tool = (program: string) => script("tool.mjs", `console.log(${JSON.stringify(JSON.stringify({ program: process.execPath, tasks: script("program.cjs", program), branch: "next-one" }))});`);
const SAYS = 'console.log(JSON.stringify({ task_files: process.argv[1], data: process.argv[2] ?? "the usual one" })); process.stdin.resume();';

it("the program says where it saves, and the server gets that, with another secret at each start", () => {
  const one = openResults(undefined, undefined, tool(SAYS)), two = openResults(join(home, "data"), undefined, tool(SAYS)), tasks = join(home, "program.cjs");
  expect(one).toEqual({ secret: expect.stringMatching(/^[0-9a-f]{64}$/), keeper: [process.execPath, tasks, "the usual one"], data: "the usual one" });
  expect(two).toMatchObject({ keeper: [process.execPath, tasks, join(home, "data")], data: join(home, "data") });
  expect(one.secret).not.toBe(two.secret);
  expect(told).toContain(`The tasks: ${tasks}, of the branch next-one. Reports and captures are saved in ${join(home, "data")}.`);
  expect([one, two].some(({ secret }) => told.includes(secret))).toBe(false);
  expect([said, existsSync(join(home, "data"))]).toEqual(["", false]);
});

it("another folder of task files can be named", () => {
  const own = script("own.cjs", SAYS); // here this is a program, as the folder of the tool is
  expect(openResults(join(home, "data"), own, tool("process.exit(1);"))).toMatchObject({ keeper: [process.execPath, own, join(home, "data")] });
  expect(told).toContain(`The tasks: ${own}. Reports`);
});

it.each([["is not built", () => script("tool.mjs", "process.exit(1);"), "could not be built"], ["does not start", () => tool("process.exit(1);"), "does not start"]])("when it %s, the app starts all the same, and the panel can say why nothing is saved", (_, its, why) => {
  expect(openResults(undefined, undefined, its())).toMatchObject({ keeper: expect.stringContaining(why), data: "" });
  expect(said).toContain("The app starts, but no report and no capture can be saved.");
});

it("a program that says its folders and does not end is ended, and the app starts all the same", () => {
  const begun = Date.now();
  expect(openResults(undefined, undefined, tool("console.log(JSON.stringify({ task_files: 'a', data: 'b' })); setInterval(() => {}, 1000);"), 1_000)).toMatchObject({ keeper: expect.stringContaining("does not start"), data: "" });
  expect(Date.now() - begun).toBeGreaterThanOrEqual(1_000);
});

it("the repository has the tool that is run without another", () => {
  const [, path] = readFileSync(new URL("../../scripts/results.ts", import.meta.url), "utf8").match(/new URL\("([^"]+)", import\.meta\.url\)/)!;
  expect(existsSync(new URL(path!, new URL("../../scripts/results.ts", import.meta.url)))).toBe(true);
});
