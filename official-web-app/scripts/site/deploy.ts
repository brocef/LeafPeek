// `npm run site -- deploy`: brings the commit that is checked out here to the official site. It is built on this computer, from a fresh clone, so that no
// file that Git ignores can get in. The domain moves to it only after everything before that went well (docs/official-site.md).
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, relative, sep } from "node:path";
import { migrate as migrateDatabase } from "../../database/migrate.ts";
import { ENTRIES, type Entries } from "../../shared/agreement.ts";
import { isForDevelopment, versionsIn } from "../../shared/reader-files.ts";
import { StartProblem } from "../../shared/start.ts";
import { versionOf } from "../../shared/version.ts";
import { comparedWith, SINCE, whatStandsAgainst } from "./agreement.ts";
import { sinceAt, versionAt, whatAStrangerGets, whatIsWrong } from "./ask.ts";
import { whatIsOpen as whatIsOpenThere } from "./closed.ts";
import { databaseIn, withDatabase } from "./database.ts";
import { tooManyFiles, whatIsUnguarded } from "./firewall.ts";
import { apiFor, APP, forOthers, hasSetting, readFile, run, SITE, vercelFor, type Api, type Environment, type Vercel } from "./tools.ts";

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
  if (spawnSync("git", ["-C", root, "merge-base", "--is-ancestor", commit, "refs/heads/main"], { env: env as NodeJS.ProcessEnv }).status !== 0) {
    throw new StartProblem("The commit that is checked out here is not on main. Only main goes to the site.");
  }
  return commit;
}

/** Puts the reader's files into this folder, with the clone's own tool, and gives their version. A commit without that tool, or whose tool makes no worker, has no reader. */
function buildReader(clone: string, folder: string, env: Environment): string | undefined {
  const tool = join(clone, "tools", "build-reader.mjs");
  if (!existsSync(tool)) return undefined;
  run("Building the reader's files", process.execPath, [tool, "--to", folder], { cwd: clone, env });
  const [reader, ...more] = versionsIn(folder);
  if (!reader || more.length > 0) throw new StartProblem("Building the reader's files did not give exactly one version.");
  if (existsSync(join(folder, reader, "worker.js"))) return reader;
  rmSync(join(folder, reader), { recursive: true }); // without its worker no page can use the rest
  return undefined;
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
function whatIsUnfit(app: string, reader?: string): string[] {
  const files = filesOf(app);
  const size = files.reduce((sum, file) => sum + (statSync(file, { throwIfNoEntry: false })?.size ?? 0), 0);
  return [
    ...files.filter((file) => /^\.env.*\.local$/.test(basename(file))).map((file) => `The result holds a settings file of this computer: ${relative(app, file)}`),
    ...files.filter((file) => file.endsWith(".node")).map((file) => `The result holds a program part made for this computer: ${relative(app, file)}`),
    ...[...new Set(files.flatMap((file) => relative(app, file).split(sep)).filter(isForDevelopment))].map((version) => `The result holds a reader for development, which is never given out: ${version}`),
    ...(size > LIMIT ? [`The result has ${Math.ceil(size / 1e6)} MB. At most ${LIMIT / 1e6} may go up.`] : []),
    ...(!reader || existsSync(join(app, ".vercel/output/static/reader", reader, "worker.js")) ? [] : ["The reader's worker.js is not in the result."]),
  ];
}

/** Builds the clone's app as Vercel would, and gives the two versions. */
function build(vercel: Vercel, root: string, clone: string, env: Environment): { app: string; version: string; reader?: string } {
  const app = join(clone, "official-web-app");
  const folder = join(app, "public/reader");
  run("Installing the library's packages", "npm", ["ci", "--ignore-scripts"], { cwd: clone, env });
  run("Building the library", "npm", ["run", "build"], { cwd: clone, env });
  run("Installing the app's packages", "npm", ["ci", "--ignore-scripts"], { cwd: app, env });
  // Next.js's program for resizing pictures, which the app does not use. It is made for this computer, and would go along.
  for (const name of ["sharp", "@img"]) rmSync(join(app, "node_modules", name), { recursive: true, force: true });
  mkdirSync(folder, { recursive: true });
  const reader = buildReader(clone, folder, env);

  vercel(["pull", "--yes", "--environment=production"], { cwd: app });
  if (JSON.parse(readFileSync(join(app, ".vercel/project.json"), "utf8")).settings?.rootDirectory) {
    throw new StartProblem("At Vercel, the project's setting Root Directory must be empty (Settings > Build and Deployment), since the app's folder alone is sent.");
  }
  vercel(["build", "--prod", "--yes"], { cwd: app, env: { LEAFPEEK_ADDRESS: SITE } });
  stopFor(whatIsUnfit(app, reader));
  // By its words too, in all that anybody can load: a folder can be renamed, and a file can lie elsewhere. The clone's own tool knows the words
  const given = join(app, ".vercel/output/static");
  if (filesOf(app).some((file) => file.startsWith(given + sep))) run("Looking for LeafPeek for development in what anybody can load", process.execPath, [join(clone, "tools", "development-words.mjs"), given], { cwd: clone, env });
  return { app, version: versionOf(join(app, ".next"), folder), reader };
}

/** Sends the result up without the domain, and gives the address that Vercel made for it. */
function sendUp(vercel: Vercel, version: string, reader?: string, since?: string): string {
  const settings = { LEAFPEEK_VERSION: version, LEAFPEEK_READER_VERSION: reader, LEAFPEEK_AGREEMENT_SINCE: since };
  const said = vercel(["deploy", "--prebuilt", "--prod", "--skip-domain", "--yes", "--json", ...Object.entries(settings).flatMap(([name, value]) => (value ? ["--env", `${name}=${value}`] : []))], { take: true });
  // When an agent runs it, `vercel` puts the same one level deeper.
  const parsed = JSON.parse(said);
  const address = URL.parse(parsed.deployment?.url ?? parsed.url ?? "");
  if (!address?.hostname.endsWith(".vercel.app")) throw new StartProblem("`vercel deploy` did not say where the new version is.");
  return address.origin;
}

/** The database's part: the migrations, then a look at who may read the tables. */
async function changeDatabase(address: string, migrate: typeof migrateDatabase, whatIsOpen: typeof whatIsOpenThere): Promise<void> {
  const session = address.replace(":6543/", ":5432/"); // a migration needs one connection for itself from its start to its end
  await withDatabase(async () => {
    await migrate(session);
    stopFor(await whatIsOpen(session));
  });
}

/** Fails unless Vercel asks everybody for its own sign-in, at every address of the project. */
function lookAtProtection(api: Api, project: string): void {
  const { ssoProtection } = api(`/v9/projects/${project}`) as { ssoProtection?: { deploymentType?: string } | null };
  if (ssoProtection?.deploymentType === "all") return;
  throw new StartProblem("The project is not closed to strangers. At Vercel > the project > Settings > Deployment Protection, Vercel Authentication must be on, for All Deployments.");
}

/** The project's own addresses under vercel.app. */
function ownAddresses(api: Api, project: string): string[] {
  const { domains = [] } = api(`/v9/projects/${project}/domains`) as { domains?: { name: string }[] };
  return domains.filter(({ name }) => name.endsWith(".vercel.app")).map(({ name }) => `https://${name}`);
}

/** Where the version is that the site has now, or nothing when there is none or Vercel does not say. */
function versionBefore(api: Api): string | undefined {
  try {
    const { url } = api(`/v13/deployments/${new URL(SITE).host}`) as { url?: string };
    return url && /^[a-z0-9-]+\.vercel\.app$/.test(url) ? url : undefined;
  } catch {
    return undefined;
  }
}

/** How one gets back to the version before. */
function wayBack(before: string | undefined, { VERCEL_ORG_ID, VERCEL_PROJECT_ID }: Environment): string {
  const line = (command: string) => `  VERCEL_ORG_ID=${VERCEL_ORG_ID} VERCEL_PROJECT_ID=${VERCEL_PROJECT_ID} vercel ${command}`;
  return before
    ? `This line goes back to the version before:\n${line(`rollback https://${before} --yes`)}\nThe one before goes on working with the database, also when the new version changed it.`
    : `No version before it was found, to which one could go back. This line takes the site offline:\n${line("project pause")}`;
}

/** Everything that a test puts something else in the place of. */
type Given = {
  folder?: string; environment?: Environment; send?: typeof fetch; migrate?: typeof migrateDatabase; whatIsOpen?: typeof whatIsOpenThere; since?: string; entries?: Entries;
};

export async function deploy({ folder = APP, environment = process.env, send = fetch, migrate = migrateDatabase, whatIsOpen = whatIsOpenThere, since = SINCE, entries = ENTRIES }: Given = {}): Promise<void> {
  let stopped = false;
  const say = (step: number, what: string) => {
    if (stopped) throw new StartProblem("You stopped it.");
    process.stdout.write(`\n[${step} of 7] ${what}\n`);
  };
  let left = "The site is as it was."; // how a failure leaves it
  const notes: string[] = []; // what somebody should look at, though the version can go online
  const note = (...sentences: string[]) => {
    notes.push(...sentences);
    for (const sentence of sentences) process.stdout.write(`NOTE: ${sentence}\n`);
  };
  let scratch: string | undefined;
  // Ctrl+C reaches the program that runs meanwhile too. It ends, the step fails, and the clone is removed below. A second one ends this program at once.
  const stop = () => { stopped = true; };
  process.once("SIGINT", stop);
  try {
    say(1, "Looking at the settings and the commit");
    stopFor(whatStandsAgainst(since, entries));
    const settings = readFile(folder);
    const { VERCEL_PROJECT_ID } = settings;
    const database = databaseIn(settings);
    const isClosed = settings.LEAFPEEK_SITE_CLOSED !== "no";
    const vercel = vercelFor(environment, settings);
    const env = forOthers(environment);
    const root = run("Looking for the repository", "git", ["-C", folder, "rev-parse", "--show-toplevel"], { env, take: true }).trim();
    const commit = commitOf(root, env);
    const api = apiFor(vercel, settings);
    if (!hasSetting(api, VERCEL_PROJECT_ID!, "LEAFPEEK_CONTACT")) throw new StartProblem("Vercel has no LEAFPEEK_CONTACT, the address on /privacy that players may write to. `npm run site -- prepare` asks for it.");
    if (isClosed) lookAtProtection(api, VERCEL_PROJECT_ID!);
    note(...whatIsUnguarded(api, VERCEL_PROJECT_ID!));

    say(2, `Building ${commit.slice(0, 12)} from a fresh clone`);
    scratch = mkdtempSync(join(tmpdir(), "leafpeek-site-"));
    const clone = join(scratch, "clone");
    run("Cloning", "git", ["clone", "--quiet", "--no-checkout", root, clone], { env });
    run("Cloning", "git", ["-C", clone, "checkout", "--quiet", "--detach", commit], { env });
    const { app, version, reader } = build(vercel, root, clone, env);
    const there: Vercel = (args, options) => vercel(args, { cwd: app, ...options });
    if (!reader) process.stdout.write("This commit has no reader for the browser, so no game can be shared on the site.\n");
    const expected = { version, reader, folder: join(app, "public/reader"), since, entries };
    const tooMany = reader && tooManyFiles(readdirSync(join(expected.folder, reader)).length);
    if (tooMany) note(tooMany);

    const { stops, notes: aboutTheAgreement } = comparedWith(sinceAt(there, SITE, scratch), since);
    stopFor(stops);
    note(...aboutTheAgreement);

    say(3, "Sending it up without the domain, and asking for it as a stranger");
    const deployment = sendUp(there, version, reader, since);
    const closed = [deployment, ...(isClosed ? ownAddresses(api, VERCEL_PROJECT_ID!) : [])];
    const asStranger = async (addresses: string[]) => (await Promise.all(addresses.map((address) => whatAStrangerGets(send, address, expected)))).flat();
    stopFor(await asStranger(closed));

    say(4, "Bringing the database up to date");
    left = `${SITE} is as it was. What was changed in the database stays, and the version that is online goes on working with it. So put right what stands above, and run this again.`;
    await changeDatabase(database, migrate, whatIsOpen);

    say(5, "Asking the new version");
    stopFor(whatIsWrong(there, deployment, scratch, expected));

    say(6, `Moving ${SITE} to it`);
    const back = wayBack(versionBefore(api), settings);
    left = `Whether ${SITE} already shows the new version is not known. Vercel's page of the project says it, under "Deployments".\n${back}`;
    there(["promote", deployment, "--yes"]);

    say(7, "Asking the site, also as a stranger");
    left = `THE NEW VERSION IS LIVE at ${SITE}, and this did not undo it.\n${back}`;
    const got = await asStranger([...closed, ...(isClosed ? [SITE] : [])]);
    if (got.length > 0) stopFor([...got, "Look at once at Vercel > the project > Settings > Deployment Protection: Vercel Authentication must be on, for All Deployments."]);
    for (let at = 1; at < TRIES && versionAt(there, SITE, scratch) !== version; at++); // each region of Vercel's learns of the move by itself
    stopFor(whatIsWrong(there, SITE, scratch, expected));
    process.stdout.write(`\n${SITE} shows version ${version}, commit ${commit.slice(0, 12)}.\n`);
    note(...notes.splice(0)); // once more, since the build wrote much in between
  } catch (error) {
    if (error instanceof StartProblem) throw new StartProblem(`\nSTOPPED. ${error.message}\n${left}`);
    process.stdout.write(`\nSTOPPED. ${left}\n`);
    throw error;
  } finally {
    process.off("SIGINT", stop);
    if (scratch) rmSync(scratch, { recursive: true, force: true });
  }
}
