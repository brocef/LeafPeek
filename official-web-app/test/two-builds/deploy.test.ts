// `npm run site -- deploy`, with stand-ins for the programs that it calls, for the database and for the internet (the site's spec, criterion 7).
import { appendFileSync, existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { deploy } from "../../scripts/site/deploy.ts";
import { HOST, PASSWORD, Place } from "../site/place.ts";

const NEW = "https://new-one.vercel.app";
const SITE = "https://leafpeek.app";
const settings = (more = "") => `VERCEL_PROJECT_ID=prj_x\nVERCEL_ORG_ID=team_x\nLEAFPEEK_DATABASE=postgres://leafpeek_app.word:${PASSWORD}@${HOST}:6543/postgres\n${more}`;

let place: Place;
beforeEach(() => {
  place = new Place();
  place.write("official-web-app/.env.site.local", settings());
});
afterEach(() => place.remove());

type Changes = { migrate?: () => Promise<void>; open?: string[]; stranger?: (address: string) => Response };
/** Runs the command. What the stand-ins for the database and a stranger's requests see goes into the same list as the programs' calls. */
function run({ migrate, open = [], stranger = () => new Response(null, { status: 401 }) }: Changes = {}): Promise<void> {
  const note = (step: string, ...args: string[]) => appendFileSync(join(place.folder, "calls"), `${JSON.stringify({ step, args, settings: [] })}\n`);
  return deploy({
    folder: place.app, environment: place.environment,
    migrate: async (address: string) => { note("migrate", new URL(address).port); await migrate?.(); },
    whatIsOpen: async (address: string) => { note("look", new URL(address).port); return open; },
    send: (async (address: string) => { note("stranger", address); return stranger(address); }) as unknown as typeof fetch,
  });
}
const noFolderLeft = () => expect(readdirSync(join(place.folder, "tmp"))).toEqual([]);

describe.skipIf(process.platform === "win32")("bringing a version online (the command is made for a Mac)", () => {
  it("keeps the order: build, send without the domain, database, ask, move the domain, ask again", async () => {
    await run();
    expect(place.steps().filter((step, at, all) => step !== all[at - 1])).toEqual(["--version", "whoami", "npm", "python", "pull", "build", "deploy", "migrate", "look",
      "curl", "stranger", "promote", "inspect", "stranger", "curl"]);
    const of = (step: string) => place.calls.filter((call) => call.step === step).map(({ args }) => args);
    expect(of("deploy")).toEqual([["deploy", "--prebuilt", "--prod", "--skip-domain", "--yes", "--json", "--env", expect.stringMatching(/^LEAFPEEK_VERSION=[0-9a-f]{12}$/), "--env", "LEAFPEEK_READER_VERSION=v1"]]);
    expect(of("promote")).toEqual([["promote", NEW, "--yes"]]);
    expect([of("migrate"), of("look")]).toEqual([[["5432"]], [["5432"]]]);
    const asked = (at: string) => of("curl").map(([, address]) => address!).filter((address) => address.startsWith(at)).map((address) => address.slice(at.length));
    const all = ["/health", "/news", "/sign-in", "/reader/v1/python.wasm", "/reader/v1/worker.js", "/reader/x%2f..%2fnews"];
    expect(asked(NEW)).toEqual(all);
    expect(asked(SITE)).toEqual(["/news", ...all]);
    const paths = ["/", "/sign-in", "/health", "/reader/v1/worker.js"];
    expect(of("stranger").flat().sort()).toEqual([NEW, NEW, "https://leafpeek-site.vercel.app", SITE].flatMap((address) => paths.map((path) => address + path)).sort());
    expect(place.output).toContain(`${SITE} shows version `);
    noFolderLeft();
  });

  it.each(["npm", "python", "pull", "build", "deploy", "curl"])("a failure of %s leaves the domain where it was", async (failAt) => {
    place.plan({ failAt });
    expect(await place.stops(run())).toMatch(/STOPPED\. .*failed \(code 3\)\.\n.*(as it was|version before)/);
    expect(place.steps()).toContain(failAt);
    expect(place.steps()).not.toContain("promote");
    noFolderLeft();
  });

  it.each<[string, Changes, RegExp]>([
    ["the database refuses the password", { migrate: () => Promise.reject(Object.assign(new Error("MARKER"), { code: "28P01" })) }, /code 28P01.*30 minutes/],
    ["a migration fails", { migrate: () => Promise.reject(Object.assign(new Error("MARKER"), { code: "42601" })) }, /code 42601\.\n/],
    ["a table is open", { open: ["anon has the right SELECT on players."] }, /anon has the right/],
    ["a stranger gets a page", { stranger: () => new Response("page") }, /A stranger gets an answer \(200\) at https:\/\/new-one/],
    ["a stranger is sent to our own sign-in", { stranger: () => new Response(null, { status: 307, headers: { location: `${NEW}/sign-in` } }) }, /A stranger gets an answer \(307\)/],
    ["a stranger's request has no answer", { stranger: () => { throw new Error("MARKER"); } }, /could not be seen/],
  ])("when %s, the domain stays where it was", async (_, changes, sentence) => {
    const said = await place.stops(run(changes));
    expect(said).toMatch(sentence);
    expect(said + place.output).not.toMatch(/MARKER/);
    expect(place.steps().filter((step) => step === "migrate")).toHaveLength(1);
    expect(place.steps()).not.toContain("promote");
    noFolderLeft();
  });

  it.each<[string, object, RegExp]>([
    ["/health", { status: 503 }, /\/health answers 503, not 200/],
    ["/news", { status: 401, headers: { "leafpeek-news": '{"account":null,"version":"another"}' } }, /does not name the new version/],
    ["/sign-in", { status: 200 }, /without its policy/],
    ["/reader/v1/worker.js", { status: 200, body: "other" }, /worker\.js is not the file/],
    ["/reader/v1/python.wasm", { status: 200, body: "wasm" }, /another cache-control/],
    ["/reader/x%2f..%2fnews", { status: 200 }, /answers 200, not 404/],
  ])("when the new version answers %s wrongly, the domain stays where it was", async (path, answer, sentence) => {
    place.plan({ answers: { [path]: answer } });
    expect(await place.stops(run())).toMatch(sentence);
    expect(place.steps()).not.toContain("promote");
  });

  it.each<[string, object, RegExp]>([
    ["a settings file of this computer", { alsoThere: [".env.production.local"] }, /holds a settings file/],
    ["a program part for a Mac", { alsoThere: ["sharp.node"] }, /holds a program part/],
  ])("sends nothing when the result holds %s", async (_, plan, sentence) => {
    place.plan(plan);
    expect(await place.stops(run())).toMatch(sentence);
    expect(place.steps()).not.toContain("deploy");
  });

  it("says that the domain has moved when a stranger gets the site after that, and what to look at", async () => {
    const said = await place.stops(run({ stranger: (address) => new Response(null, { status: address.startsWith(SITE) ? 200 : 401 }) }));
    expect(said).toMatch(/A stranger gets an answer \(200\) at https:\/\/leafpeek\.app\/(.|\n)*Deployment Protection(.|\n)*already shows the new version/);
  });

  it("lets strangers see the site alone once the settings say so", async () => {
    place.write("official-web-app/.env.site.local", settings("LEAFPEEK_SITE_CLOSED=no\n"));
    await run({ stranger: (address) => new Response(null, { status: address.startsWith(SITE) ? 200 : 401 }) });
  });

  it("does not know whether the domain moved when that step fails", async () => {
    place.plan({ failAt: "promote" });
    expect(await place.stops(run())).toMatch(/is not known/);
  });

  it("no secret and no file that Git ignores is in the result, in an argument, in another program's environment or in the output", async () => {
    place.write("official-web-app/.env.production.local", "LEAFPEEK_SECRET=MARKER\n");
    await run();
    const up = join(place.folder, "up");
    const sent = readdirSync(up, { recursive: true, withFileTypes: true }).filter((entry) => entry.isFile()).map((entry) => join(entry.parentPath, entry.name));
    expect(existsSync(join(up, ".env.production"))).toBe(true); // the tracked one goes along, as with the real `vercel`
    const everything = [...sent, ...sent.map((file) => readFileSync(file, "utf8")), JSON.stringify(place.calls), place.output].join("\n");
    expect(everything).not.toMatch(/MARKER|\.env\.\w+\.local/);
    expect(everything).not.toContain(PASSWORD);
    expect([...new Set(place.calls.flatMap(({ settings }) => settings))]).toEqual(["LEAFPEEK_ADDRESS"]);
  });

  describe("stops before it builds", () => {
    const stopsAtOnce = async (sentence: RegExp) => {
      expect(await place.stops(run())).toMatch(sentence);
      expect(place.steps()).not.toContain("npm");
    };
    it("with a change that is in no commit", async () => {
      place.write("new.ts", "");
      await stopsAtOnce(/in no commit/);
    });
    it("with a commit that is not on main", async () => {
      place.git("switch", "--quiet", "--create", "other");
      place.commit();
      await stopsAtOnce(/not on main/);
    });
    it("without the settings", async () => {
      place.write("official-web-app/.env.site.local", "VERCEL_PROJECT_ID=prj_x\n");
      await stopsAtOnce(/LEAFPEEK_DATABASE is missing/);
    });
    it.each(["65.11.9", "59.20.0"])("with `vercel` %s, which would hand its secret on", async (version) => {
      place.plan({ version });
      await stopsAtOnce(/65\.12 or newer/);
    });
    it("with a `vercel` that is signed in nowhere", async () => {
      place.plan({ failAt: "whoami" });
      await stopsAtOnce(/vercel login/);
    });
  });
});
