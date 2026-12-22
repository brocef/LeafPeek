// Taking a new version and going back, with the README's own blocks (the spec's criterion 35), as a person does who hosts the app:
// in a clone of the repository with a .env of its own. The tests follow one another: each begins where the one before ended.
import { execFileSync } from "node:child_process";
import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, beforeAll, expect, it } from "vitest";
import { NUMBER } from "../../shared/database.ts";
import type { Visitor } from "../visitor.ts";
import { App, docker, layers, readme, REPOSITORY, UP } from "./app.ts";

let app: App;
let visitor: Visitor;
let first: string; // the backup of v1.0.0
let second: string; // the backup of v1.1.0

const git = (folder: string, ...args: string[]) =>
  execFileSync("git", ["-C", folder, "-c", "user.name=Nobody", "-c", "user.email=nobody@example.invalid", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", ...args],
    { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();

/** Makes a repository that holds what the image is built from, as it is now, in three versions: v1.1.0 has one more migration than
 * v1.0.0, and v1.2.0 two more than that, of which the second fails. */
function makeVersions(folder: string): void {
  mkdirSync(folder);
  const files = execFileSync("git", ["-C", REPOSITORY, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--deduplicate",
    ".gitignore", "package.json", "package-lock.json", "web", "official-web-app"]);
  execFileSync("tar", ["-xf", "-", "-C", folder], { input: execFileSync("tar", ["-C", REPOSITORY, "--null", "-T", "-", "-cf", "-"], { input: files, maxBuffer: 1 << 28 }) });
  const app = join(folder, "official-web-app");
  const migration = (number: number, sql: string) => writeFileSync(join(app, `database/migrations/${String(number).padStart(4, "0")}-of-a-test.sql`), sql);
  const release = (version: string, number: number) => {
    const file = join(app, "shared/database.ts");
    writeFileSync(file, readFileSync(file, "utf8").replace(/^export const NUMBER = \d+;$/m, `export const NUMBER = ${number};`));
    git(folder, "add", "--all");
    git(folder, "commit", "--quiet", "--message", version);
    git(folder, "tag", "--annotate", version, "--message", version);
  };
  git(folder, "init", "--quiet");
  release("v1.0.0", NUMBER);
  migration(NUMBER + 1, "create table added_by_a_test (id integer);");
  release("v1.1.0", NUMBER + 1);
  migration(NUMBER + 2, "create table never_kept (id integer);");
  migration(NUMBER + 3, "select 1 / 0;");
  release("v1.2.0", NUMBER + 3);
}

/** Pastes the README's block that begins with this name, with another value in its first line. */
function paste(name: "NEW" | "BACKUP", value: string) {
  const block = readme(app.folder).match(new RegExp(`^\`\`\`sh\\n${name}=.*\\n([\\s\\S]*?)^\`\`\`$`, "m"))![1];
  return app.run(`${name}=${value}\n${block}`);
}

const last = (output: string) => output.trim().split("\n").at(-1);
const backups = () => readdirSync(join(app.home, "leafpeek-backups")).sort();
const version = () => git(app.folder, "describe", "--tags");
const number = async () => Number(await app.sql("select max(number) from migrations"));
const tables = async (name: string) => Number(await app.sql(`select count(*) from pg_tables where tablename = '${name}'`));
const accounts = async () => Number(await app.sql("select count(*) from accounts"));

beforeAll(async () => {
  app = await App.open();
  makeVersions(join(app.home, "origin"));
  app.folder = join(app.home, "LeafPeek");
  git(app.home, "clone", "--quiet", join(app.home, "origin"), app.folder);
  git(app.folder, "checkout", "--quiet", "v1.0.0");
  writeFileSync(join(app.folder, "official-web-app/.env"), readFileSync(app.writeSettings()));
  const { code, output } = await app.run(UP);
  if (code !== 0) throw new Error(`the first start failed:\n${output.slice(-6000)}`);
  visitor = await app.signedIn();
});
afterAll(() => app?.[Symbol.asyncDispose]());

it("the image holds neither a secret nor what only tests or the picture service need", async () => {
  const image = `${app.project}-server`;
  const [{ Config }] = JSON.parse(await docker("image", "inspect", image));
  expect(Config.Env).toEqual(expect.arrayContaining(["NEXT_TELEMETRY_DISABLED=1", "NODE_ENV=production"]));
  expect(Config.User).toBe("leafpeek-app");
  expect(app.secretsIn(JSON.stringify(Config) + await docker("history", "--no-trunc", image))).toEqual([]);
  const { files, holders } = await layers(app, image);
  expect(files.filter((file) => /node_modules\/(@playwright|playwright[^/]*|sharp|@img|vitest|typescript)\/|(^|\/)\.env|^leafpeek|^app\/(test|docs|web)\//.test(file))).toEqual([]);
  expect(files).toContain("app/container/start.ts");
  expect(holders).toEqual([]);
});

it("to a version with one more migration: it ends with DONE, and the player is still signed in", async () => {
  const { output } = await paste("NEW", "v1.1.0");
  expect(last(output)).toBe("DONE: the server is now v1.1.0");
  [first] = backups() as [string];
  expect(first).toMatch(/^\d{4}-\d\d-\d\d-\d{6}_v1\.0\.0\.sql$/);
  expect(readFileSync(join(app.home, "leafpeek-backups", first), "utf8").includes(app.discord.player.id)).toBe(true);
  expect([version(), await number(), await tables("added_by_a_test")]).toEqual(["v1.1.0", NUMBER + 1, 1]);
  expect(await app.knows(visitor)).toBe(true);
});

it("to a version whose second migration fails: it ends with STOPPED, and going back brings the old version and the account", async () => {
  const { output } = await paste("NEW", "v1.2.0");
  expect(last(output)).toMatch(/^STOPPED: if a line above says 'The backup is'/);
  second = backups().at(-1)!;
  expect(output).toContain(`The backup is ${app.home}/leafpeek-backups/${second}`);
  expect([await number(), await tables("never_kept")]).toEqual([NUMBER + 1, 0]);

  const back = await paste("BACKUP", `~/leafpeek-backups/${second}`);
  expect(last(back.output)).toBe("DONE: the server is v1.1.0 again");
  expect([version(), await number(), await accounts()]).toEqual(["v1.1.0", NUMBER + 1, 1]);
  expect(await app.knows(visitor)).toBe(false);
  await visitor.signIn(app.discord);
  expect([await app.knows(visitor), await accounts()]).toEqual([true, 1]);
});

it("going back from a version that worked: the account is there, and what the version added is gone", async () => {
  const { output } = await paste("BACKUP", `~/leafpeek-backups/${first}`);
  expect(last(output)).toBe("DONE: the server is v1.0.0 again");
  expect([version(), await number(), await tables("added_by_a_test"), await accounts()]).toEqual(["v1.0.0", NUMBER, 0, 1]);
  expect(await app.knows(visitor)).toBe(false);
  await visitor.signIn(app.discord);
  expect(await app.knows(visitor)).toBe(true);
});

it("with the database stopped: the update ends with STOPPED before it changed anything", async () => {
  const read = () => Object.fromEntries(backups().filter((name) => name.endsWith(".sql")).map((name) => [name, readFileSync(join(app.home, "leafpeek-backups", name), "utf8")]));
  const before = read();
  await app.compose("stop database");
  const { output } = await paste("NEW", "v1.1.0");
  expect(last(output)).toMatch(/^STOPPED: if a line above/);
  expect(output).not.toContain("The backup is /");
  expect(version()).toBe("v1.0.0");
  expect(JSON.stringify(read()) === JSON.stringify(before)).toBe(true);
  await app.compose("up -d --wait");
  expect(await app.knows(visitor)).toBe(true);
});

it.each([
  ["with a line that is no SQL", (text: string) => text.replace(/^CREATE TABLE public\.sign_in_sessions/m, "DAMAGED")],
  ["cut off in the middle of its rows", (text: string) => text.slice(0, text.search(/^\\\.$/m) - 20)],
  ["cut off after its rows, without its rules", (text: string) => text.slice(0, text.lastIndexOf("\\.\n") + 3)],
])("going back with a damaged backup, %s: it ends with STOPPED, and the accounts and their rules are still there", async (_, damage) => {
  const rules = () => app.sql("select count(*) from pg_constraint where connamespace = 'public'::regnamespace");
  const [before, whole] = [await rules(), readFileSync(join(app.home, "leafpeek-backups", first), "utf8")];
  const damaged = damage(whole);
  expect(damaged === whole).toBe(false);
  writeFileSync(join(app.home, "leafpeek-backups/damaged_v1.0.0.sql"), damaged);
  const { output } = await paste("BACKUP", "~/leafpeek-backups/damaged_v1.0.0.sql");
  expect(last(output)).toMatch(/^STOPPED: nothing after the failed line was run/);
  expect([await accounts(), await rules()]).toEqual([1, before]);
});
