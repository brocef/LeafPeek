// Taking a new version and going back, with the README's own blocks (the spec's criterion 35), as a person does who hosts the app:
// in a clone of the repository with settings of its own. The tests follow one another: each begins where the one before ended. Each version brings
// made-up files of the reader.
import { execFileSync } from "node:child_process";
import { chmodSync, copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { join } from "node:path";
import { afterAll, beforeAll, expect, it, vi } from "vitest";
import { NUMBER } from "../../shared/database.ts";
import { Program } from "../program.ts";
import { makeVersion } from "../reader.ts";
import type { Visitor } from "../visitor.ts";
import { App, copyRepository, docker, layers, readme, UP } from "./app.ts";

let app: App;
let visitor: Visitor;
let first: string; // the backup of v1.0.0
let second: string; // the backup of v1.1.0
let oldest: string; // the app's version in v1.0.0

const git = (folder: string, ...args: string[]) =>
  execFileSync("git", ["-C", folder, "-c", "user.name=Nobody", "-c", "user.email=nobody@example.invalid", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", ...args],
    { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();

/** Makes a repository that holds what the image is built from, as it is now, in six versions: v1.1.0 has one more migration than
 * v1.0.0. v1.1.1 and v1.1.2 change only the proxy's rules: to others, and to some that Caddy refuses. v1.1.3 has the rules of before. v1.2.0 has
 * two more migrations, of which the second fails. The reader is at r1 in v1.0.0, at r2 in v1.1.0 to v1.1.2, at r3 in v1.1.3 and at r4 in v1.2.0. */
function makeVersions(folder: string): void {
  copyRepository(folder);
  const app = join(folder, "official-web-app");
  const migration = (number: number, sql: string) => writeFileSync(join(app, `database/migrations/${String(number).padStart(4, "0")}-of-a-test.sql`), sql);
  // Fills the image's stage `reader`, which is empty so far.
  const compose = join(app, "compose.app.yaml");
  writeFileSync(compose, readFileSync(compose, "utf8").replace("      target: server\n", "$&      additional_contexts:\n        reader: ../made-up-reader\n"));
  const release = (version: string, number: number, reader: string) => {
    rmSync(join(folder, "made-up-reader"), { recursive: true, force: true });
    makeVersion(join(folder, "made-up-reader"), reader, { "worker.js": `of ${reader}` });
    const file = join(app, "shared/database.ts");
    writeFileSync(file, readFileSync(file, "utf8").replace(/^export const NUMBER = \d+;$/m, `export const NUMBER = ${number};`));
    git(folder, "add", "--all");
    git(folder, "commit", "--quiet", "--message", version);
    git(folder, "tag", "--annotate", version, "--message", version);
  };
  git(folder, "init", "--quiet", "--initial-branch=main");
  release("v1.0.0", NUMBER, "r1");
  migration(NUMBER + 1, "create table added_by_a_test (id integer);");
  release("v1.1.0", NUMBER + 1, "r2");
  const rules = readFileSync(join(app, "Caddyfile"), "utf8");
  writeFileSync(join(app, "Caddyfile"), withHeader(rules));
  release("v1.1.1", NUMBER + 1, "r2");
  writeFileSync(join(app, "Caddyfile"), rules.replace("reverse_proxy server:3000", "no_such_rule server:3000"));
  release("v1.1.2", NUMBER + 1, "r2");
  writeFileSync(join(app, "Caddyfile"), rules);
  release("v1.1.3", NUMBER + 1, "r3");
  migration(NUMBER + 2, "create table never_kept (id integer);");
  migration(NUMBER + 3, "select 1 / 0;");
  release("v1.2.0", NUMBER + 3, "r4");
}

/** The proxy's rules, and one more that shows. */
const withHeader = (rules: string) => rules.replace("{$LEAFPEEK_DOMAIN} {", "$&\n\theader X-Of-A-Test yes");
const header = async () => (await app.send("https://localhost/sign-in")).headers.get("x-of-a-test");

/** The README's block that begins with this name, with another value in its first line. */
function block(name: "NEW" | "BACKUP", value: string): string {
  const rest = readme(app.folder).match(new RegExp(`^\`\`\`sh\\n${name}=.*\\n([\\s\\S]*?)^\`\`\`$`, "m"))![1];
  return `${name}=${value}\n${rest}`;
}

const paste = (name: "NEW" | "BACKUP", value: string) => app.run(block(name, value));

/** The versions of the reader whose worker the proxy gives out. */
async function readers(): Promise<string[]> {
  const found: string[] = [];
  for (const version of ["r1", "r2", "r3", "r4"]) {
    const answer = await app.send(`https://localhost/reader/${version}/worker.js`);
    if (answer.status === 200 && await answer.text() === `of ${version}`) found.push(version);
  }
  return found;
}
/** The app's version, as the page of a signed-in player holds it. */
const appVersion = async () => (await visitor.go("/")).html.match(/\\"version\\":\\"([0-9a-f]{12})\\"/)![1]!;

const last = (output: string) => output.trim().split("\n").at(-1);
const backups = () => readdirSync(join(app.home, "leafpeek-backups")).sort();
const version = () => git(app.folder, "describe", "--tags");
const number = async () => Number(await app.sql("select max(number) from migrations"));
const tables = async (name: string) => Number(await app.sql(`select count(*) from pg_tables where tablename = '${name}'`));
const accounts = async () => Number(await app.sql("select count(*) from auth.users"));
const rules = () => app.sql("select count(*) from pg_constraint where connamespace in ('public'::regnamespace, 'auth'::regnamespace)");

beforeAll(async () => {
  app = await App.open();
  makeVersions(join(app.home, "origin"));
  app.folder = join(app.home, "LeafPeek");
  git(app.home, "clone", "--quiet", join(app.home, "origin"), app.folder);
  git(app.folder, "checkout", "--quiet", "v1.0.0");
  app.writeSettings();
  // As after a clone by somebody whose files nobody else may read, but for one that everybody may change.
  execFileSync("chmod", ["-R", "go=", app.folder]);
  chmodSync(join(app.folder, "official-web-app/shared/log.ts"), 0o666);
  const { code, output } = await app.run(UP);
  if (code !== 0) throw new Error(`the first start failed:\n${output.slice(-6000)}`);
  visitor = await app.signedIn();
  oldest = await appVersion();
});
afterAll(() => app?.[Symbol.asyncDispose]());

it("the images hold neither a secret nor what only tests or the picture service need", async () => {
  const image = `${app.project}-server`;
  const [{ Config }] = JSON.parse(await docker("image", "inspect", image));
  expect(Config.Env).toEqual(expect.arrayContaining(["NEXT_TELEMETRY_DISABLED=1", "NODE_ENV=production"]));
  expect(Config.User).toBe("leafpeek-app");
  expect(app.secretsIn(JSON.stringify(Config) + await docker("history", "--no-trunc", image))).toEqual([]);
  const { files, holders } = await layers(app, image);
  expect(files.filter((file) => /node_modules\/(@playwright|playwright[^/]*|sharp|@img|vitest|typescript)\/|(^|\/)\.env|^leafpeek|^app\/(test|docs|web)\//.test(file))).toEqual([]);
  expect(files).toContain("app/container/start.ts");
  expect(holders).toEqual([]);
  // Looking at the proxy's rules makes keys. One in the image would be the same for everybody who gets the image.
  const proxy = (await layers(app, `${app.project}-proxy`)).files;
  expect(proxy).toContain("etc/caddy/Caddyfile");
  expect(proxy.filter((file) => file.endsWith(".key"))).toEqual([]);
});

it("every file of the image can be read by the app's own user and changed by none but root, whatever the clone's files allow", async () => {
  const wrong = await docker("run", "--rm", "--network", "none", "--user", "root", "--label", `com.docker.compose.project=${app.project}`, `${app.project}-server`,
    "find", "/app", "!", "-type", "l", "(", "!", "-user", "root", "-o", "!", "-perm", "-a=r", "-o", "-perm", "/go=w", "-o", "-type", "d", "!", "-perm", "-a=x", ")");
  expect(wrong).toBe("");
});

it("no settings go into the build at all, so that no stage and no cache of it holds them", async () => {
  // The image's own stages leave the settings behind, so this looks at what Docker is handed for the build.
  const folder = join(app.home, "context");
  mkdirSync(folder);
  for (const name of ["web/.env", "official-web-app/.env", "official-web-app/.env.local", "official-web-app/shared/.env.production.local"]) writeFileSync(join(app.folder, name), `A=${app.settings.LEAFPEEK_SECRET}\n`);
  copyFileSync(join(app.folder, "official-web-app/Dockerfile.dockerignore"), join(app.home, "All.dockerignore"));
  await docker("buildx", "build", "--quiet", "--file", app.write("All", "FROM scratch\nCOPY . /\n"), "--output", `type=local,dest=${folder}`, app.folder);
  const handed = readdirSync(folder, { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile()).map((entry) => join(entry.parentPath, entry.name));
  expect(handed).toContain(join(folder, "official-web-app/compose.yaml")); // so it did look at the right folder
  for (const name of ["web/.env", "official-web-app/.env", "official-web-app/.env.local"]) rmSync(join(app.folder, name)); // Compose would read the second
  expect(existsSync(join(app.folder, "official-web-app/.env.production.local"))).toBe(true);
  expect(handed.filter((name) => /\/\.?env\./.test(name) || /\/\.env/.test(name) || app.secretsIn(readFileSync(name, "latin1")).length > 0)).toEqual([]);
});

it("to a version with one more migration: it ends with DONE, and the player is still signed in", async () => {
  mkdirSync(join(app.home, "leafpeek-backups"), { mode: 0o755 }); // there already, and open to everybody
  const { output } = await paste("NEW", "v1.1.0");
  expect(last(output)).toBe("DONE: the server is now v1.1.0");
  expect(statSync(join(app.home, "leafpeek-backups")).mode & 0o777).toBe(0o700);
  [first] = backups() as [string];
  expect(first).toMatch(/^\d{4}-\d\d-\d\d-\d{6}_v1\.0\.0\.sql$/);
  expect(readFileSync(join(app.home, "leafpeek-backups", first), "utf8").includes(app.discord.player.id)).toBe(true);
  expect([version(), await number(), await tables("added_by_a_test")]).toEqual(["v1.1.0", NUMBER + 1, 1]);
  expect(await app.knows(visitor)).toBe(true);
  expect(await readers()).toEqual(["r1", "r2"]); // a page of v1.0.0 may still be open
  expect(await appVersion()).not.toBe(oldest);
});

it("to a version that changes only the proxy's rules, and back: DONE is said when the proxy runs them", async () => {
  expect(await header()).toBe(null);
  expect(last((await paste("NEW", "v1.1.1")).output)).toBe("DONE: the server is now v1.1.1");
  expect(await header()).toBe("yes");
  expect(last((await paste("BACKUP", `~/leafpeek-backups/${backups().at(-1)}`)).output)).toBe("DONE: the server is v1.1.0 again");
  expect(await header()).toBe(null);
});

it("to a version whose rules the proxy refuses: it ends with STOPPED, and the site goes on as it was", async () => {
  expect(last((await paste("NEW", "v1.1.2")).output)).toMatch(/^STOPPED: if a line above says 'The backup is'/);
  expect((await app.send("https://localhost/health")).status).toBe(200);
  expect(last((await paste("BACKUP", `~/leafpeek-backups/${backups().at(-1)}`)).output)).toBe("DONE: the server is v1.1.0 again");
});

it("the proxy's rules changed by hand: the README's command to start brings them in", async () => {
  const file = join(app.folder, "official-web-app/Caddyfile");
  const before = readFileSync(file, "utf8");
  for (const [text, expected] of [[withHeader(before), "yes"], [before, null]] as const) {
    writeFileSync(file, text);
    expect((await app.run(UP)).code).toBe(0);
    expect(await header()).toBe(expected);
  }
  await visitor.signIn(app.discord); // going back has signed everybody out
});

it("to a branch of this computer, which may be old: it ends with STOPPED before it changed anything", async () => {
  const before = backups();
  const { output } = await paste("NEW", "main");
  expect(last(output)).toMatch(/^STOPPED: if a line above/);
  expect([version(), backups()]).toEqual(["v1.1.0", before]);
});

it("to a version whose second migration fails: it ends with STOPPED, and going back brings the old version and the account", async () => {
  const { output } = await paste("NEW", "v1.2.0");
  expect(last(output)).toMatch(/^STOPPED: if a line above says 'The backup is'/);
  second = backups().at(-1)!;
  expect(output).toContain(`The backup is ${app.home}/leafpeek-backups/${second}`);
  expect([await number(), await tables("never_kept")]).toEqual([NUMBER + 1, 0]);
  expect(await readers()).toEqual(expect.arrayContaining(["r1", "r2"])); // a version that never started takes no other's place

  const back = await paste("BACKUP", `~/leafpeek-backups/${second}`);
  expect(last(back.output)).toBe("DONE: the server is v1.1.0 again");
  expect([version(), await number(), await accounts()]).toEqual(["v1.1.0", NUMBER + 1, 1]);
  expect(await app.knows(visitor)).toBe(false);
  await visitor.signIn(app.discord);
  expect([await app.knows(visitor), await accounts()]).toEqual([true, 1]);
  expect(await readers()).toEqual(["r1", "r2"]);
});

it("going back from a version that worked: the account is there, what the version added is gone, and the app is the version of before", async () => {
  const { output } = await paste("BACKUP", `~/leafpeek-backups/${first}`);
  expect(last(output)).toBe("DONE: the server is v1.0.0 again");
  expect([version(), await number(), await tables("added_by_a_test"), await accounts()]).toEqual(["v1.0.0", NUMBER, 0, 1]);
  expect(await app.knows(visitor)).toBe(false);
  await visitor.signIn(app.discord);
  expect(await app.knows(visitor)).toBe(true);
  expect([await appVersion(), await readers()]).toEqual([oldest, ["r1", "r2"]]);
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
  ["with a line that is no SQL", (text: string) => text.replace(/^CREATE TABLE auth\.sessions/m, "DAMAGED")],
  ["cut off in the middle of its rows", (text: string) => text.slice(0, text.search(/^\\\.$/m) - 20)],
  ["cut off after its rows, without its rules", (text: string) => text.slice(0, text.lastIndexOf("\\.\n") + 3)],
])("going back with a damaged backup, %s: it ends with STOPPED, and the accounts and their rules are still there", async (_, damage) => {
  const [before, whole] = [await rules(), readFileSync(join(app.home, "leafpeek-backups", first), "utf8")];
  const damaged = damage(whole);
  expect(damaged === whole).toBe(false);
  writeFileSync(join(app.home, "leafpeek-backups/damaged_v1.0.0.sql"), damaged);
  const { output } = await paste("BACKUP", "~/leafpeek-backups/damaged_v1.0.0.sql");
  expect(last(output)).toMatch(/^STOPPED: nothing after the failed line was run/);
  expect([await accounts(), await rules()]).toEqual([1, before]);
});

it("going back while the terminal is closed midway: the accounts and their rules are still there", async () => {
  const before = await rules();
  const whole = readFileSync(join(app.home, "leafpeek-backups", first), "utf8");
  // In its middle the backup waits for a lock that the test holds. Behind it stands more than Docker takes in beforehand.
  const middle = whole.search(/^ALTER TABLE ONLY auth\.\w+\n +ADD CONSTRAINT/m);
  expect(middle).toBeGreaterThan(0);
  writeFileSync(join(app.home, "leafpeek-backups/slow_v1.0.0.sql"),
    `${whole.slice(0, middle)}select pg_catalog.pg_advisory_lock(1);\n${`-- ${"x".repeat(1000)}\n`.repeat(100_000)}${whole.slice(middle)}`);
  const count = (question: string) => app.sql(`select count(*) from ${question}`);
  await using holder = new Program("docker", ["exec", "-i", await app.container("database"), "psql", "-U", "postgres", "-d", "leafpeek",
    "-c", "select pg_advisory_lock(1)", "-c", "\\echo it is held", "-f", "-"]);
  await holder.line(/it is held/);
  await using terminal = app.start(block("BACKUP", "~/leafpeek-backups/slow_v1.0.0.sql"));
  // Nothing in Postgres tells of a wait, so it is asked again and again.
  await vi.waitFor(async () => expect(await count("pg_locks where locktype = 'advisory' and not granted")).toBe("1"), { timeout: 60_000, interval: 200 });
  await terminal.killGroup();
  await holder.endInput();
  await vi.waitFor(async () => expect(await count("pg_stat_activity where application_name = 'psql' and pid <> pg_backend_pid()")).toBe("0"), { timeout: 60_000, interval: 200 });
  expect([await accounts(), await rules()]).toEqual([1, before]);
});

it("after a going back that failed for good, the version of before starts again with what it held", async () => {
  expect(last((await paste("NEW", "v1.1.0")).output)).toBe("DONE: the server is now v1.1.0");
  writeFileSync(join(app.home, "leafpeek-backups/bad_v1.0.0.sql"), "DAMAGED;\n-- PostgreSQL database dump complete\n");
  expect(last((await paste("BACKUP", "~/leafpeek-backups/bad_v1.0.0.sql")).output)).toMatch(/^STOPPED: nothing after/);
  expect(version()).toBe("v1.0.0");
  expect((await app.run(`git checkout v1.1.0 && ${UP}`)).code).toBe(0);
  expect([await number(), await app.knows(visitor)]).toEqual([NUMBER + 1, true]);
});

it("to a version with a third version of the reader: only the newest two are given out", async () => {
  expect(last((await paste("NEW", "v1.1.3")).output)).toBe("DONE: the server is now v1.1.3");
  expect(await readers()).toEqual(["r2", "r3"]);
});

it("a start in another container waits while one works on the reader's files, and goes on when that one is ended by force", async () => {
  const run = (name: string, limit: number) => new Program("docker", ["run", "--rm", "--interactive", "--network", "none", "--name", `${app.project}-${name}`,
    "--label", `com.docker.compose.project=${app.project}`, "--volume", `${app.project}_reader:/var/lib/leafpeek-reader`, `${app.project}-server`,
    "node", "--input-type=module", "-e", `
      import { lockVolume } from "/app/container/reader.ts";
      console.log("it asks for the lock");
      try {
        lockVolume("/var/lib/leafpeek-reader", ${limit});
        console.log("it has the lock");
        process.stdin.resume();
      } catch ({ message }) {
        console.log(message);
      }`]);
  await using first = run("first", 1000);
  await first.line(/it has the lock/);
  await using late = run("late", 100);
  await late.line(/Another start of the app still works on the reader's files/);
  await using second = run("second", 60_000);
  await second.line(/it asks for the lock/);
  await docker("kill", `${app.project}-first`);
  await second.line(/it has the lock/);
  await second.endInput();
});
