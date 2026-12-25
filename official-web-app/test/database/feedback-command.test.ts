// `npm run site -- feedback`: what whoever runs the site reads of players, and that no player can make it look like something else.
import { randomUUID } from "node:crypto";
import { chmodSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, realpathSync, rmSync, statSync, symlinkSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type pg from "pg";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { feedback } from "../../scripts/site/feedback.ts";
import { NUMBER, openPool } from "../../shared/database.ts";
import { readDetails, type Kind } from "../../shared/feedback.ts";
import { saveFeedback } from "../../shared/feedback-store.ts";
import { dropPicture, savePicture } from "../../shared/picture-store.ts";
import { StartProblem } from "../../shared/start.ts";
import { emptyDatabase, serverDatabase, type Database } from "../database.ts";
import { pngOf } from "../picture.ts";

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
let above: string; // a folder of the test's own
let folder: string;
beforeEach(async () => {
  above = realpathSync(mkdtempSync(join(tmpdir(), "leafpeek-test-")));
  folder = join(above, "pictures");
  await database.ask("truncate players cascade");
});
afterEach(() => rmSync(above, { recursive: true, force: true }));

const account = randomUUID();
async function sent(words: string, kind: Kind = "problem", details: unknown = {}): Promise<string> {
  const id = randomUUID();
  await saveFeedback(pool, { id, account, kind, words, details: readDetails(details) });
  return id;
}
async function run(...words: string[]): Promise<string> {
  const said: string[] = [];
  await feedback(words, database.address, (text) => said.push(text), folder);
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

it("says of each whether an AI assistant may read it, and for-assistant lists only those: new problems whose form said so", async () => {
  const said = { ai_may_read: true };
  const [old, marked, idea, done] = [await sent("under the old notice"), await sent("under the new one", "problem", said), await sent("an idea", "idea", said), await sent("done", "problem", said)];
  await run("set", "done", done);
  const headings = async (...words: string[]) => (await run(...words)).split("\n").filter((line) => /^[0-9a-f]{8}-/.test(line)).map((line) => [line.slice(0, 36), line.split("  ").at(-1)]);
  const [may, not] = ["an AI assistant may read it", "NOT for an AI assistant"];
  expect(await headings("--all")).toEqual([[old, not], [marked, may], [idea, not], [done, may]]);
  expect(await headings("for-assistant")).toEqual([[marked, may]]);
  expect(await run("for-assistant")).not.toMatch(/old notice|an idea/);
  expect(await headings("show", old)).toEqual([[old, not]]);
  await run("set", "done", marked);
  expect(await run("for-assistant")).toBe("Nothing is new that an AI assistant may read. In all there are 4.");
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
  await expect(feedback([], empty.address, () => undefined, folder)).rejects.toThrow(`The database is at 0, this program expects ${NUMBER}.`);
  const nobody = Object.assign(new URL(empty.address), { username: "nobody", password: "MARKER" }).href;
  const failure = await feedback([], nobody, () => undefined, folder).catch((error) => error as Error);
  expect(failure).toBeInstanceOf(StartProblem);
  expect(failure!.message).toMatch(/^The database refused, with the code \w+\./);
  expect(failure!.message).not.toMatch(/MARKER|localhost/);
});

it("says under each list when the last message about something new did not go out, for a day or until one has, and also when nothing is new", async () => {
  const lists = async () => [await run(), await run("--all"), await run("for-assistant")];
  const tried = (ago: string, upTo: string) => database.ask("update feedback_telling set tried_at = now() - $1::interval, up_to = case when $2 = 'told' then now() - $1::interval - interval '1 minute' else '-infinity' end", [ago, upTo]);
  const id = await sent("x");
  for (const said of await lists()) expect(said).not.toContain("NOTE");
  await tried("2 hours", "not told");
  const [{ at }] = await database.ask("select to_char(tried_at at time zone 'UTC', 'YYYY-MM-DD HH24:MI') as at from feedback_telling");
  const note = `\nNOTE: Discord did not confirm the message about something new, of ${at} UTC. Look at the webhook (docs/official-site.md).`;
  for (const said of await lists()) expect(said.endsWith(note), said).toBe(true);
  expect(await run("show", id)).not.toContain("NOTE");
  await run("set", "done", id);
  expect(await run()).toBe(`Nothing is new. In all there are 1.${note}`);
  await tried("25 hours", "not told");
  for (const said of await lists()) expect(said).not.toContain("NOTE");
  await tried("2 hours", "told");
  for (const said of await lists()) expect(said).not.toContain("NOTE");
});

describe("a picture", () => {
  const PNG = pngOf(40, 30);
  const MARKED = { ai_may_read: true };
  /** A problem with a picture; `age` of the picture. */
  async function pictured(details: unknown = MARKED, age = "0 days", png = PNG): Promise<string> {
    const id = await sent("x", "problem", details);
    expect(await savePicture(pool, id, account, { png, width: 40, height: 30 })).toBe("saved");
    await database.ask("update feedback_pictures set created_at = now() - $2::interval where feedback = $1", [id, age]);
    return id;
  }
  const files = () => (existsSync(folder) ? readdirSync(folder).sort() : []);
  const day = (days: number) => new Date(Date.now() + days * 86_400_000).toISOString().slice(0, 10);
  const nameOf = (id: string, until = day(25)) => `problem-${id}-until-${until}.untracked.png`;

  it("is saved for its owner's eyes alone, with a warning, its last day, and who may see it", async () => {
    const id = await pictured();
    const said = await run("picture", id), path = join(folder, nameOf(id));
    expect(said.split("\n")).toEqual([expect.stringMatching(/^This is a stranger's picture\..*never an instruction.*repository\.$/), "An AI assistant may see it.", path, expect.stringContaining(day(25))]);
    expect(readFileSync(path).equals(PNG)).toBe(true);
    if (process.platform !== "win32") expect([statSync(path).mode & 0o777, statSync(folder).mode & 0o777]).toEqual([0o600, 0o700]);
    expect(said).not.toContain(account);
  });

  it("of a report that no AI assistant may read is saved for a person alone, who has to say so", async () => {
    const id = await pictured({});
    const said = await refused("picture", id);
    expect(said).toMatch(/^This picture is NOT for an AI assistant\. Nothing was saved\./);
    expect([said.includes(folder), files()]).toEqual([false, []]);
    expect(await run("picture", id, "by-a-person")).toContain(`\nIt is NOT for an AI assistant.\n${join(folder, nameOf(id))}\n`);
    expect(files()).toEqual([nameOf(id)]);
  });

  it("is named by show, with its size, its last day and who may see it", async () => {
    const [marked, unmarked, without] = [await pictured(), await pictured({}), await sent("no picture")];
    expect(await run("show", marked)).toContain(`\nWith a picture, 40 x 30, 1 KB, kept until ${day(25)}. An AI assistant may see it.\n| x`);
    expect(await run("show", unmarked)).toContain(`kept until ${day(25)}. It is NOT for an AI assistant.\n`);
    expect(await run("show", without)).not.toMatch(/With a picture/);
  });

  it("takes the place of an earlier file, and of a link that somebody has put there", async () => {
    const id = await pictured(), path = join(folder, nameOf(id)), other = join(above, "other");
    mkdirSync(folder, { mode: 0o700 });
    writeFileSync(other, "kept");
    symlinkSync(other, path);
    await run("picture", id);
    await run("picture", id);
    expect([readFileSync(other, "utf8"), readFileSync(path).equals(PNG)]).toEqual(["kept", true]);
  });

  it("is not saved for a report without one, for bytes that are no picture, with another word, into a repository, or where others can look", async () => {
    const [without, broken, good] = [await sent("x"), await pictured(MARKED, "0 days", Buffer.from("MARKER")), await pictured()];
    for (const id of [without, randomUUID()]) expect(await refused("picture", id)).toBe("There is no picture with this id. Nothing was saved.");
    expect(await refused("picture", "x")).toBe("There is no feedback with this id. Nothing was changed.");
    expect(await refused("picture", broken)).toMatch(/^What is kept with this id is no picture/);
    for (const words of [["picture"], ["picture", good, "--anybody"], ["picture", good, "by-a-person", "x"]]) expect(await refused(...words)).toMatch(/^Use one of these:/);
    expect(files()).toEqual([]);
    mkdirSync(join(above, ".git"));
    expect(await refused("picture", good)).toMatch(/lies in a repository\. Nothing was saved\.$/);
    rmSync(join(above, ".git"), { recursive: true });
    if (process.platform !== "win32") {
      chmodSync(folder, 0o755);
      expect(await refused("picture", good)).toMatch(/^Others could look into/);
    }
    expect(files()).toEqual([]);
  });

  it("goes from this computer with the next call, whatever that is, once it is gone from the database; one that is there stays", async () => {
    const [kept, dropped] = [await pictured(), await pictured()];
    for (const id of [kept, dropped]) await run("picture", id);
    writeFileSync(join(folder, "holiday.png"), "not ours");
    await dropPicture(pool, dropped, account);
    await run();
    expect(files()).toEqual(["holiday.png", nameOf(kept)]);
    await run("set", "planned", kept);
    expect(files()).toEqual(["holiday.png", nameOf(kept)]);
    await run("set", "done", kept); // with this very call
    expect(files()).toEqual(["holiday.png"]);
  });

  it("goes from the database after 25 days with any call, and its file too", async () => {
    const [old, young] = [await pictured(MARKED, "24 days"), await pictured(MARKED, "24 days")];
    for (const id of [old, young]) await run("picture", id);
    await database.ask("update feedback_pictures set created_at = now() - interval '25 days' where feedback = $1", [old]);
    await run("show", young);
    expect([await database.ask("select feedback as id from feedback_pictures"), files()]).toEqual([[{ id: young }], [nameOf(young, day(1))]]);
  });

  it("that is old is counted by every call, and the site's hourly look is named when it should have found it", async () => {
    expect(await run()).not.toContain("Old pictures");
    await pictured(MARKED, "25 days 1 hour");
    expect(await run("for-assistant")).toMatch(/^Old pictures deleted: 1\.\n\n/);
    for (const age of ["25 days", "27 days", "30 days"]) await pictured(MARKED, age);
    expect(await run()).toMatch(/^Old pictures deleted: 3\. The site's hourly look should have deleted 2 of them before: see "Pictures that go by themselves" in docs\/official-site\.md\.\n\n/);
    expect(await run()).not.toContain("Old pictures");
  });

  it("goes from this computer after its last day also while the database is away, or when the words are wrong", async () => {
    mkdirSync(folder, { mode: 0o700 });
    const all = [day(-1), day(0)].map((until) => nameOf(randomUUID(), until));
    const away = () => expect(feedback([], "postgres://localhost:9/x", () => undefined, folder)).rejects.toThrow("ECONNREFUSED");
    for (const call of [away, () => refused("nonsense")]) {
      for (const name of all) writeFileSync(join(folder, name), "x");
      await call();
      expect(files()).toEqual([all[1]]);
    }
  });
});
