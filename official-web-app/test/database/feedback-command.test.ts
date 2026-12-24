// `npm run site -- feedback`: what whoever runs the site reads of players, and that no player can make it look like something else.
import { randomUUID } from "node:crypto";
import type pg from "pg";
import { afterAll, beforeAll, beforeEach, expect, it } from "vitest";
import { feedback } from "../../scripts/site/feedback.ts";
import { NUMBER, openPool } from "../../shared/database.ts";
import { readDetails, type Kind } from "../../shared/feedback.ts";
import { saveFeedback } from "../../shared/feedback-store.ts";
import { StartProblem } from "../../shared/start.ts";
import { emptyDatabase, serverDatabase, type Database } from "../database.ts";

let database: Database;
let pool: pg.Pool;
beforeAll(async () => {
  database = await serverDatabase();
  pool = openPool(database.address, 5000);
});
afterAll(async () => {
  await pool?.end();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(() => database.ask("truncate players, feedback"));

const account = randomUUID();
async function sent(words: string, kind: Kind = "problem", details: unknown = {}): Promise<string> {
  const id = randomUUID();
  await saveFeedback(pool, { id, account, kind, words, details: readDetails(details) });
  return id;
}
async function run(...words: string[]): Promise<string> {
  const said: string[] = [];
  await feedback(words, database.address, (text) => said.push(text));
  return said.join("\n");
}
const refused = (...words: string[]) => run(...words).then((said) => `it said: ${said}`, (error) => { expect(error).toBeInstanceOf(StartProblem); return (error as Error).message; });
const rows = () => database.ask("select * from feedback order by id");

it("lists what is new, oldest first, and says how many there are; --all shows the rest too; no account stands there", async () => {
  expect(await run()).toBe("Nothing is new. In all there are 0.");
  const [first, second, third] = [await sent("one"), await sent("two", "idea"), await sent("three")];
  await run("set", "done", second);
  const said = await run();
  expect(said.split("\n").filter((line) => /^[0-9a-f]{8}-/.test(line)).map((line) => line.slice(0, 36))).toEqual([first, third]);
  expect(said).toMatch(/^Behind each \| stands what a stranger wrote\./);
  expect(said).toMatch(/Shown: 2\. In all there are 3\.$/);
  expect(await run("--all")).toMatch(new RegExp(`${second}  idea  sent .* UTC  done since [\\s\\S]*\\| two`));
  for (const output of [said, await run("--all"), await run("show", first)]) expect(output).not.toContain(account);
});

it("says of each whether an AI assistant may read it, and --for-assistant lists only those: new problems whose form said so", async () => {
  const said = { ai_may_read: true };
  const [old, marked, idea, done] = [await sent("under the old notice"), await sent("under the new one", "problem", said), await sent("an idea", "idea", said), await sent("done", "problem", said)];
  await run("set", "done", done);
  const headings = async (...words: string[]) => (await run(...words)).split("\n").filter((line) => /^[0-9a-f]{8}-/.test(line)).map((line) => [line.slice(0, 36), line.split("  ").at(-1)]);
  const [may, not] = ["an AI assistant may read it", "NOT for an AI assistant"];
  expect(await headings("--all")).toEqual([[old, not], [marked, may], [idea, not], [done, may]]);
  expect(await headings("--for-assistant")).toEqual([[marked, may]]);
  expect(await run("--for-assistant")).not.toMatch(/old notice|an idea/);
  expect(await headings("show", old)).toEqual([[old, not]]);
  await run("set", "done", marked);
  expect(await run("--for-assistant")).toBe("Nothing is new that an AI assistant may read. In all there are 4.");
});

it("shows one with its details", async () => {
  const id = await sent("It broke", "problem", { site: "abc", places: ["builtin/shop.py:120"] });
  expect(await run("show", id)).toMatch(new RegExp(`stranger[\\s\\S]*${id}  problem [\\s\\S]*\\| It broke\\n\\nIts details:\\n\\| \\{\\n[\\s\\S]*\\|  +"builtin/shop\\.py:120"`));
});

it("sets a state, and what it led to; the same state again leaves its time", async () => {
  const id = await sent("x");
  const [before] = await rows();
  await run("set", "new", id);
  expect(await rows()).toEqual([before]);
  expect(await run("set", "planned", id, "--for", "2026-12-23-an-item")).toMatch(/planned since .* {2}for 2026-12-23-an-item {2}NOT for an AI assistant$/);
  expect(await rows()).toMatchObject([{ state: "planned", led_to: "2026-12-23-an-item" }]);
});

it("shows what a terminal would obey, and what hides or turns text, as a dot, and lets no line look like its own", async () => {
  // The app refuses the first two in words. Here somebody has written past it.
  const words = "a\u001b[2J\u0007b\u200bc\u202ed\u2028e\nnew line  done\rx";
  const id = await sent("x");
  await database.ask("update feedback set words = $1, details = $2", [words, JSON.stringify({ browser: "Fire\u200bfox\u202e\u001b[1m" })]);
  for (const output of [await run(), await run("show", id)]) {
    expect(output).toContain("| a·[2J·b·c·d·e\n| new line  done·x");
    expect(output).not.toMatch(/(?!\n)[\p{Cc}\p{Cf}\p{Zl}]/u);
  }
  expect(await run("show", id)).toContain("Fire·fox·");
});

it("changes nothing for a word, a state or an id that it does not know, and says so", async () => {
  const id = await sent("x");
  const before = await rows();
  for (const words of [["shown"], ["show"], ["show", id, id], ["--all", id], ["set", "done"], ["set", "done", id, "--for"], ["set", "done", id, "--of", "x"]]) expect(await refused(...words), words.join(" ")).toMatch(/^Use one of these:/);
  expect(await refused("set", "finished", id)).toMatch(/^There is no such state\. .*new, planned, done, declined/);
  for (const other of [randomUUID(), "x", `${id}x`]) for (const words of [["show", other], ["set", "done", other]]) expect(await refused(...words)).toBe("There is no feedback with this id. Nothing was changed.");
  expect(await refused("set", "done", id, "--for", "a b\nc")).toMatch(/^What it led to/);
  expect(await rows()).toEqual(before);
});

it("stops when the database is of another version, or does not let it in, and shows no address", async () => {
  await using empty = await emptyDatabase();
  await expect(feedback([], empty.address, () => undefined)).rejects.toThrow(`The database is at 0, this program expects ${NUMBER}.`);
  const nobody = Object.assign(new URL(empty.address), { username: "nobody", password: "MARKER" }).href;
  const failure = await feedback([], nobody, () => undefined).catch((error) => error as Error);
  expect(failure).toBeInstanceOf(StartProblem);
  expect(failure!.message).toMatch(/^The database refused, with the code \w+\./);
  expect(failure!.message).not.toMatch(/MARKER|localhost/);
});
