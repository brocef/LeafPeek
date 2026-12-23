// `npm run site -- deploy`: brings the commit that is checked out here to the official site. It is built on this computer, from a fresh clone, so that no
// file that Git ignores can get in. The domain moves to it only after everything before that went well (docs/official-site.md).
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, relative } from "node:path";
import { migrate as migrateDatabase } from "../../database/migrate.ts";
import { versionsIn } from "../../shared/reader-files.ts";
import { StartProblem } from "../../shared/start.ts";
import { versionOf } from "../../shared/version.ts";
import { versionAt, whatAStrangerGets, whatIsWrong } from "./ask.ts";
import { whatIsOpen as whatIsOpenThere } from "./closed.ts";
import { APP, forOthers, readFile, run, SITE, vercelFor, type Environment, type Vercel } from "./tools.ts";

const DATABASE = /^postgres:\/\/leafpeek_app\.[a-z0-9]+:[0-9a-f]{64}@[a-z0-9-]+\.pooler\.supabase\.com:6543\/postgres$/;
const LIMIT = 90_000_000; // bytes; Vercel's free plan takes 100 MB at once
const TRIES = 20; // requests to the domain until it shows the new version

const stopFor = (problems: string[]) => {
  if (problems.length > 0) throw new StartProblem(problems.join("\n"));
};

/** The commit that is checked out: it must be on main, and nothing here may differ from it. */
function commitOf(root: string, env: Environment): string {
  const git = (what: string, ...args: string[]) => run(what, "git", ["-C", root, ...args], { env, take: true }).trim();
  if (git("Looking for changes", "status", "--porcelain")) throw new StartProblem("This folder holds changes that are in no commit. Commit them, or take them away: `git status` names them.");
  const commit = git("Looking for the commit", "rev-parse", "HEAD");
  if (spawnSync("git", ["-C", root, "merge-base", "--is-ancestor", commit, "main"], { env: env as NodeJS.ProcessEnv }).status !== 0) {
    throw new StartProblem("The commit that is checked out here is not on main. Only main goes to the site.");
  }
  return commit;
}

/** Puts the reader's files into this folder, with the clone's own tool and a Python of this computer. */
function buildReader(root: string, clone: string, folder: string, env: Environment): void {
  const isNewEnough = (python: string) => spawnSync(python, ["-c", "import sys; sys.exit(sys.version_info < (3, 13))"], { env: env as NodeJS.ProcessEnv, stdio: "ignore" }).status === 0;
  const python = [join(root, ".venv/bin/python"), "python3.14", "python3.13", "python3"].find(isNewEnough);
  if (!python) throw new StartProblem("The reader's files need Python 3.13 or newer, and none was found in .venv or on the PATH.");
  run("Building the reader's files", python, [join(clone, "tools/build_reader.py"), "--to", folder], { cwd: clone, env });
}

/** Every file that goes up: those of the result, and those that a function names elsewhere, with their paths here. */
function filesOf(app: string): string[] {
  const output = join(app, ".vercel/output");
  const files = readdirSync(output, { recursive: true, withFileTypes: true }).filter((entry) => !entry.isDirectory()).map((entry) => join(entry.parentPath, entry.name));
  const named = files.filter((file) => basename(file) === ".vc-config.json")
    .flatMap((file) => Object.entries((JSON.parse(readFileSync(file, "utf8")).filePathMap ?? {}) as Record<string, string>).flatMap((pair) => pair.map((path) => join(app, path))));
  return [...new Set([...files, ...named])];
}

/** What of the result must not go up, or is missing in it. */
function whatIsUnfit(app: string, reader: string): string[] {
  const files = filesOf(app);
  const size = files.reduce((sum, file) => sum + (statSync(file, { throwIfNoEntry: false })?.size ?? 0), 0);
  return [
    ...files.filter((file) => /^\.env.*\.local$/.test(basename(file))).map((file) => `The result holds a settings file of this computer: ${relative(app, file)}`),
    ...files.filter((file) => file.endsWith(".node")).map((file) => `The result holds a program part made for this computer: ${relative(app, file)}`),
    ...(size > LIMIT ? [`The result has ${Math.ceil(size / 1e6)} MB. At most ${LIMIT / 1e6} may go up.`] : []),
    ...(existsSync(join(app, ".vercel/output/static/reader", reader, "worker.js")) ? [] : ["The reader's worker.js is not in the result."]),
  ];
}

/** Builds the clone's app as Vercel would, and gives the two versions. */
function build(vercel: Vercel, root: string, clone: string, env: Environment): { app: string; version: string; reader: string } {
  const app = join(clone, "official-web-app");
  const folder = join(app, "public/reader");
  run("Installing the library's packages", "npm", ["ci", "--ignore-scripts"], { cwd: clone, env });
  run("Building the library", "npm", ["run", "build"], { cwd: clone, env });
  run("Installing the app's packages", "npm", ["ci", "--ignore-scripts"], { cwd: app, env });
  // Next.js's program for resizing pictures, which the app does not use. It is made for this computer, and would go along.
  for (const name of ["sharp", "@img"]) rmSync(join(app, "node_modules", name), { recursive: true, force: true });
  mkdirSync(folder, { recursive: true });
  buildReader(root, clone, folder, env);
  const [reader, ...more] = versionsIn(folder);
  if (!reader || more.length > 0) throw new StartProblem("Building the reader's files did not give exactly one version.");

  vercel(["pull", "--yes", "--environment=production"], { cwd: app });
  if (JSON.parse(readFileSync(join(app, ".vercel/project.json"), "utf8")).settings?.rootDirectory) {
    throw new StartProblem("At Vercel, the project's setting Root Directory must be empty (Settings > Build and Deployment), since the app's folder alone is sent.");
  }
  vercel(["build", "--prod", "--yes"], { cwd: app, env: { LEAFPEEK_ADDRESS: SITE } });
  stopFor(whatIsUnfit(app, reader));
  return { app, version: versionOf(join(app, ".next"), folder), reader };
}

/** Sends the result up without the domain, and gives the address that Vercel made for it. */
function sendUp(vercel: Vercel, version: string, reader: string): string {
  const said = vercel(["deploy", "--prebuilt", "--prod", "--skip-domain", "--yes", "--json", "--env", `LEAFPEEK_VERSION=${version}`, "--env", `LEAFPEEK_READER_VERSION=${reader}`], { take: true });
  // When an agent runs it, `vercel` puts the same one level deeper.
  const parsed = JSON.parse(said);
  const address = URL.parse(parsed.deployment?.url ?? parsed.url ?? "");
  if (!address?.hostname.endsWith(".vercel.app")) throw new StartProblem("`vercel deploy` did not say where the new version is.");
  return address.origin;
}

/** The database's part: the migrations, then a look at who may read the tables. */
async function changeDatabase(address: string, migrate: typeof migrateDatabase, whatIsOpen: typeof whatIsOpenThere): Promise<void> {
  const session = address.replace(":6543/", ":5432/"); // a migration needs one connection for itself from its start to its end
  try {
    await migrate(session);
    stopFor(await whatIsOpen(session));
  } catch (error) {
    if (error instanceof StartProblem) throw error;
    const code = String((error as { code?: unknown } | null)?.code ?? "none");
    // The error's own text can quote an address or a row, so only its code is shown.
    throw new StartProblem(`The database refused, with the code ${/^\w+$/.test(code) ? code : "unknown"}.${code === "28P01"
      ? " That is a wrong password. Do not simply try again: after two wrong ones Supabase shuts this computer out for 30 minutes. Was the text of `prepare` run in the SQL Editor?" : ""}`);
  }
}

/** The other addresses at Vercel that lead to this version. */
function otherAddresses(vercel: Vercel, deployment: string): string[] {
  const { aliases = [] } = JSON.parse(vercel(["inspect", deployment, "--json"], { take: true })) as { aliases?: string[] };
  return aliases.map((name) => `https://${name}`).filter((address) => address !== SITE);
}

export async function deploy({ folder = APP, environment = process.env as Environment, send = fetch, migrate = migrateDatabase, whatIsOpen = whatIsOpenThere } = {}): Promise<void> {
  let stopped = false;
  const say = (step: number, what: string) => {
    if (stopped) throw new StartProblem("You stopped it.");
    process.stdout.write(`\n[${step} of 7] ${what}\n`);
  };
  let left = "The site is as it was."; // how a failure leaves it
  let scratch: string | undefined;
  // Ctrl+C reaches the program that runs meanwhile too. It ends, the step fails, and the clone is removed below. A second one ends this program at once.
  const stop = () => { stopped = true; };
  process.once("SIGINT", stop);
  try {
    say(1, "Looking at the settings and the commit");
    const settings = readFile(folder);
    const { LEAFPEEK_DATABASE = "", LEAFPEEK_SITE_CLOSED } = settings;
    if (!DATABASE.test(LEAFPEEK_DATABASE)) throw new StartProblem("LEAFPEEK_DATABASE is missing or wrong in official-web-app/.env.site.local. `npm run site -- prepare` writes it.");
    const vercel = vercelFor(environment, settings);
    const env = forOthers(environment);
    const root = run("Looking for the repository", "git", ["-C", folder, "rev-parse", "--show-toplevel"], { env, take: true }).trim();
    const commit = commitOf(root, env);

    say(2, `Building ${commit.slice(0, 12)} from a fresh clone`);
    scratch = mkdtempSync(join(tmpdir(), "leafpeek-site-"));
    const clone = join(scratch, "clone");
    run("Cloning", "git", ["clone", "--quiet", "--no-checkout", root, clone], { env });
    run("Cloning", "git", ["-C", clone, "checkout", "--quiet", "--detach", commit], { env });
    const { app, version, reader } = build(vercel, root, clone, env);
    const there: Vercel = (args, options) => vercel(args, { cwd: app, ...options });
    const expected = { version, reader, folder: join(app, "public/reader") };

    say(3, "Sending it up, without the domain");
    const deployment = sendUp(there, version, reader);

    say(4, "Bringing the database up to date");
    left = "The site shows the version before. The database may already be the new one's.";
    await changeDatabase(LEAFPEEK_DATABASE, migrate, whatIsOpen);

    say(5, "Asking the new version");
    stopFor([...whatIsWrong(there, deployment, scratch, expected), ...await whatAStrangerGets(send, deployment, expected)]);

    say(6, `Moving ${SITE} to it`);
    left = `Whether ${SITE} already shows the new version is not known. Vercel's page of the project says it, under "Deployments".`;
    there(["promote", deployment, "--yes"]);

    say(7, "Asking the site, also as a stranger");
    left = `${SITE} already shows the new version.`;
    const closed = [deployment, ...otherAddresses(there, deployment), ...(LEAFPEEK_SITE_CLOSED === "no" ? [] : [SITE])];
    const got = (await Promise.all(closed.map((address) => whatAStrangerGets(send, address, expected)))).flat();
    if (got.length > 0) got.push("Look at once at Vercel > the project > Settings > Deployment Protection: Vercel Authentication must be on, for All Deployments.");
    for (let at = 1; at < TRIES && versionAt(there, SITE, scratch) !== version; at++); // each region of Vercel's learns of the move by itself
    stopFor([...got, ...whatIsWrong(there, SITE, scratch, expected)]);
    process.stdout.write(`\n${SITE} shows version ${version}, commit ${commit.slice(0, 12)}.\n`);
  } catch (error) {
    if (error instanceof StartProblem) throw new StartProblem(`\nSTOPPED. ${error.message}\n${left}`);
    process.stdout.write(`\nSTOPPED. ${left}\n`);
    throw error;
  } finally {
    process.off("SIGINT", stop);
    if (scratch) rmSync(scratch, { recursive: true, force: true });
  }
}
