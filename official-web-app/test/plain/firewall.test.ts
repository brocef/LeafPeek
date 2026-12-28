// The official site's rules at Vercel's firewall: what they hold for, what the command says when they are not set, and that the documents have their numbers.
import { readFileSync } from "node:fs";
import { posix } from "node:path";
import { describe, expect, it } from "vitest";
import { BODIES, MOST, READER_FILES, tooManyFiles, whatIsUnguarded, WINDOW } from "../../scripts/site/firewall.ts";
import { apiFor } from "../../scripts/site/tools.ts";
import { PICTURES } from "../../shared/feedback.ts";
import { allSet, holdsFor } from "../firewall.ts";

const read = (path: string) => readFileSync(new URL(`../../${path}`, import.meta.url), "utf8");

/** The names of the files of the reader in Python, from the tool that makes them. */
function filesOfPython(): string[] {
  const tool = read("../tools/build_reader.py");
  const lock = tool.match(/^LOCK = "([^"]+)"/m)![1]!;
  const ofPython = [...tool.match(/^PYODIDE = \(LOCK, (.+)\)$/m)![1]!.matchAll(/"([^"]+)"/g)].map(([, name]) => name!);
  const { downloads } = JSON.parse(read("../tools/reader-packages.json")) as { downloads: { name: string; address: string }[] };
  const packages = downloads.filter(({ name }) => name !== "pyodide").map(({ address }) => posix.basename(address));
  return [lock, ...ofPython, ...packages, "leafpeek.zip", "licences.txt", "packages.json", "worker.js"];
}

/** The same of the one in Rust. */
const filesOfRust = () => [read("../tools/build-reader.mjs").match(/^export const FILE = "([^"]+)"/m)![1]!, "licences.txt", "packages.json", "worker.js"];

describe("the rule on the reader's files", () => {
  it("counts each of them, and has room for ten first visits", () => {
    for (const [files, count] of [[filesOfPython(), 12], [filesOfRust(), 4]] as const) {
      expect(new Set(files).size).toBe(count);
      for (const name of files) expect(holdsFor(READER_FILES, { method: "GET", path: `/reader/v1/${name}` }), name).toBe(true);
      expect(tooManyFiles(files.length)).toBeUndefined();
    }
  });

  it("counts no page, script or style of the app", () => {
    for (const path of ["/", "/sign-in", "/news", "/_next/static/chunks/x.js", "/_next/static/chunks/x.css", "/health", "/feedback"]) expect(holdsFor(READER_FILES, { method: "GET", path }), path).toBe(false);
  });

  it("is said to be too small for a reader of 13 files, with both numbers", () => {
    expect(tooManyFiles(12)).toBeUndefined();
    expect(tooManyFiles(13)).toMatch(/\b13 files.*\b120 in 10 minutes/);
  });
});

describe("the rule on bodies", () => {
  const refuses = (method: string, path: string, length?: number) => holdsFor(BODIES, { method, path, headers: { "content-length": length?.toString() } });

  it.each<[string, string, number | undefined]>([
    ["GET", "/", undefined], ["HEAD", "/", undefined], ["POST", "/news", 0], ["POST", "/sign-out", 11], ["POST", "/sign-in/start", 1000], ["POST", "/sign-out", 9999],
    ["POST", "/feedback", 0], ["POST", "/feedback", 10_000], ["POST", "/feedback", 60_000], ["POST", "/feedback", 99_999], ["POST", "/feedback/mine", 44],
    ["POST", "/feedback/picture", 0], ["POST", "/feedback/picture", 99_999], ["POST", "/feedback/picture", 100_000], ["POST", "/feedback/picture", PICTURES.bytes], ["POST", "/feedback/picture", 2_999_999], ["POST", "/feedback/picture/delete", 95],
  ])("lets %s %s with a length of %s through", (method, path, length) => {
    expect(refuses(method, path, length)).toBe(false);
  });

  it.each<[string, string, number | undefined]>([
    ["POST", "/sign-out", 10_000], ["GET", "/", 10_000], ["POST", "/feedback/mine", 10_000], ["POST", "/sign-out", 1_000_000], ["POST", "/feedback", 100_000], ["POST", "/feedback", 1_000_000],
    ["POST", "/news", undefined], ["PUT", "/", undefined], ["POST", "/feedback", undefined],
    ["POST", "/feedback/picture", 3_000_000], ["POST", "/feedback/picture", 10_000_000], ["POST", "/feedback/picture", 2_000_000_000], ["POST", "/feedback/picture", undefined], ["POST", "/feedback/picture/delete", 10_000], ["POST", "/feedback/picture/", 10_000],
    ["POST", "/feedback", 2_600_000], ["POST", "/news", 2_600_000],
  ])("refuses %s %s with a length of %s", (method, path, length) => {
    expect(refuses(method, path, length)).toBe(true);
  });

  it("lets the longest form through that the app takes for what players report", () => {
    const longest = Number(read("app/feedback/route.ts").match(/^const LONGEST = ([\d_]+);/m)![1]!.replaceAll("_", ""));
    expect(longest).toBeGreaterThanOrEqual(10_000); // so the address needs its own size
    expect(refuses("POST", "/feedback", longest)).toBe(false);
  });
});

describe("what the command says of Vercel's settings", () => {
  type Answer = ReturnType<typeof allSet>;
  const said = (change: (answer: Answer) => unknown) => {
    const answer = allSet();
    const changed = change(answer);
    return whatIsUnguarded(() => changed ?? answer, "prj_x");
  };
  const rule = (answer: Answer, name: string) => answer.rules.find((one) => one.name === name)!;

  it("is nothing when all is set, with Bot Protection at Log or at Challenge", () => {
    expect(said(() => undefined)).toEqual([]);
    expect(said((answer) => { answer.managedRules.bot_protection.action = "challenge"; })).toEqual([]);
  });

  it("is nothing for the same rules in another spelling", () => {
    expect(said((answer) => {
      rule(answer, "Reader files").action.mitigate.rateLimit!.action = null;
      const { conditionGroup } = rule(answer, "Bodies");
      conditionGroup.reverse();
      Object.assign(conditionGroup[0]!.conditions[0]!, { op: "inc", neg: true, value: ["HEAD", "GET"] });
      conditionGroup[0]!.conditions[1]!.key = "Content-Length";
      conditionGroup[1]!.conditions.at(-1)!.neg = false;
    })).toEqual([]);
  });

  it.each(["Reader files", "Bodies"])("names the rule %s when it is missing, switched off, not valid, or only logs", (name) => {
    expect(said((answer) => { answer.rules = answer.rules.filter((one) => one.name !== name); })).toEqual([expect.stringMatching(new RegExp(`"${name}" is missing`))]);
    expect(said((answer) => { rule(answer, name).active = false; })).toEqual([expect.stringMatching(new RegExp(`"${name}" is switched off`))]);
    expect(said((answer) => { Object.assign(rule(answer, name), { valid: false }); })).toEqual([expect.stringMatching(new RegExp(`"${name}" is not valid`))]);
    expect(said((answer) => { rule(answer, name).action.mitigate = { action: "log" }; })).toEqual([expect.stringMatching(new RegExp(`"${name}" at Vercel is another`))]);
  });

  it.each<[string, (answer: Answer) => void]>([
    ["Reader files", (answer) => { rule(answer, "Reader files").action.mitigate.rateLimit!.limit = 3; }],
    ["Reader files", (answer) => { rule(answer, "Reader files").action.mitigate.rateLimit!.window = 60; }],
    ["Reader files", (answer) => { rule(answer, "Reader files").action.mitigate.rateLimit!.keys = ["ja4"]; }],
    ["Reader files", (answer) => { rule(answer, "Reader files").conditionGroup[0]!.conditions[0]!.value = "/read/"; }],
    ["Bodies", (answer) => { rule(answer, "Bodies").conditionGroup.pop(); }],
    ["Bodies", (answer) => { rule(answer, "Bodies").conditionGroup[0]!.conditions.shift(); }],
    ["Bodies", (answer) => { rule(answer, "Bodies").conditionGroup[1]!.conditions.at(-1)!.key = "content-type"; }],
  ])("names the rule %s when a part of it is another (%#)", (name, change) => {
    expect(said(change)).toEqual([expect.stringMatching(new RegExp(`"${name}" at Vercel is another`))]);
  });

  it("names Bot Protection when it is off or not there", () => {
    expect(said((answer) => { answer.managedRules.bot_protection.active = false; })).toEqual([expect.stringMatching(/^Bot Protection is switched off/)]);
    expect(said(({ firewallEnabled, rules }) => ({ firewallEnabled, rules }))).toEqual([expect.stringMatching(/^Bot Protection is switched off/)]);
  });

  it("is one sentence when the firewall as a whole is off", () => {
    expect(said((answer) => { answer.firewallEnabled = false; answer.rules = []; })).toEqual(["Vercel's firewall is switched off."]);
  });

  it("names all three when nothing was ever set", () => {
    expect(said(() => ({ configured: false }))).toHaveLength(3);
  });

  it.each<[string, () => unknown]>([
    ["no JSON", () => { throw new Error("MARKER"); }], ["null", () => null], ["an error", () => ({ error: { message: "MARKER" } })], ["a rule of another form", () => ({ ...allSet(), rules: [{ name: "Bodies", active: true }] })],
  ])("says that it could not be seen when the answer is %s, and shows nothing of it", (_, api) => {
    expect(whatIsUnguarded(api, "prj_x")).toEqual(["Whether Vercel's firewall holds the site's rules could not be seen."]);
  });

  it("asks for the project's settings, and names the team in the same address", () => {
    const asked: string[][] = [];
    whatIsUnguarded(apiFor((args) => { asked.push(args); return JSON.stringify(allSet()); }, { VERCEL_ORG_ID: "team_x" }), "prj_x");
    expect(asked).toEqual([["api", "/v1/security/firewall/config/active?projectId=prj_x&teamId=team_x", "--raw"]]);
  });
});

it("the page for whoever runs the site has the rules' names and numbers", () => {
  const page = read("docs/official-site.md");
  for (const text of [READER_FILES.name, BODIES.name, `${MOST} requests`, `${WINDOW / 60} minutes`, "10,000 bytes", "100,000 bytes", "3,000,000 bytes"]) expect(page).toContain(text);
  // The rule stands there as it is typed in. It only logs until somebody has looked, and refuses after a second command.
  const typed = page.match(/--data '(\{.+\})'/)![1]!;
  expect(JSON.parse(typed)).toEqual({ ...BODIES, action: { mitigate: { action: "log" } } });
  expect(page).toContain(`vercel firewall rules update "${BODIES.name}" --action ${BODIES.action.mitigate.action}`);
});
