// `npm run site -- deploy`, with stand-ins for the programs that it calls, for the database and for the internet (the site's spec, criterion 7).
import { appendFileSync, existsSync, readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import type { Entries } from "../../shared/agreement.ts";
import { deploy } from "../../scripts/site/deploy.ts";
import { BODIES } from "../../scripts/site/firewall.ts";
import { allSet, holdsFor } from "../firewall.ts";
import { HOST, PASSWORD, Place } from "../site/place.ts";

const NEW = "https://new-one.vercel.app";
const SITE = "https://leafpeek.app";
const OWN = "https://leafpeek-site.vercel.app";
/** The headers of the sign-in page. */
const POLICY = { "content-security-policy": "frame-src leafpeek.app/reader/v1/plugin-frame.html; frame-ancestors 'none'", "cache-control": "no-store" };
const framing = (rule: string) => ({ status: 200, headers: { ...POLICY, "content-security-policy": `${rule}frame-ancestors 'none'` } });
const settings = (more = "") => `VERCEL_PROJECT_ID=prj_x\nVERCEL_ORG_ID=team_x\nLEAFPEEK_DATABASE=postgres://leafpeek_app.word:${PASSWORD}@${HOST}:6543/postgres\n${more}`;

let place: Place;
beforeEach(() => {
  place = new Place();
  place.write("official-web-app/.env.site.local", settings());
});
afterEach(() => place.remove());

type Changes = { migrate?: () => Promise<void>; open?: string[]; stranger?: (address: string) => Response; since?: string; entries?: Entries };
/** Runs the command. What the stand-ins for the database and a stranger's requests see goes into the same list as the programs' calls. */
function run({ migrate, open = [], stranger = () => new Response(null, { status: 401 }), ...agreement }: Changes = {}): Promise<void> {
  const note = (step: string, ...args: string[]) => appendFileSync(join(place.folder, "calls"), `${JSON.stringify({ step, args, settings: [] })}\n`);
  return deploy({
    folder: place.app, environment: place.environment, ...agreement,
    migrate: async (address: string) => { note("migrate", new URL(address).port); await migrate?.(); },
    whatIsOpen: async (address: string) => { note("look", new URL(address).port); return open; },
    send: (async (address: string) => { note("stranger", address); return stranger(address); }) as unknown as typeof fetch,
  });
}
const noFolderLeft = () => expect(readdirSync(join(place.folder, "tmp"))).toEqual([]);

describe.skipIf(process.platform === "win32")("bringing a version online (the command is made for a Mac)", () => {
  it("keeps the order: build, send without the domain, ask as a stranger, database, ask, move the domain, ask again", async () => {
    await run();
    expect(place.steps().filter((step, at, all) => step !== all[at - 1])).toEqual(["--version", "whoami", "api env", "api projects", "api security", "npm", "reader", "pull", "build", "curl", "deploy", "api domains", "stranger",
      "migrate", "look", "curl", "api deployments", "promote", "stranger", "curl"]);
    const of = (step: string) => place.calls.filter((call) => call.step === step).map(({ args }) => args);
    expect(of("deploy")).toEqual([["deploy", "--prebuilt", "--prod", "--skip-domain", "--yes", "--json", "--env", expect.stringMatching(/^LEAFPEEK_VERSION=[0-9a-f]{12}$/), "--env", "LEAFPEEK_READER_VERSION=v1"]]);
    expect(of("reader")).toEqual([[expect.stringContaining("/clone/tools/build-reader.mjs"), "--to", expect.stringMatching(/\/public\/reader$/)]]);
    expect(of("promote")).toEqual([["promote", NEW, "--yes"]]);
    expect([of("migrate"), of("look")]).toEqual([[["5432"]], [["5432"]]]);
    const asked = (at: string) => of("curl").map(([, address]) => address!).filter((address) => address.startsWith(at)).map((address) => address.slice(at.length));
    const all = ["/health", "/news", "/sign-in", "/privacy", "/terms", "/robots.txt", "/llms.txt", "/sign-out", "/reader/v1/packages.json", "/reader/v1/python.wasm", "/reader/v1/worker.js", "/reader/x%2f..%2fnews"];
    expect(asked(NEW)).toEqual(all);
    expect(asked(SITE)).toEqual(["/sign-in", "/news", ...all]); // the first of them before anything is sent
    const paths = ["/", "/sign-in", "/health", "/reader/v1/worker.js"];
    expect(of("stranger").flat().sort()).toEqual([NEW, NEW, OWN, OWN, SITE].flatMap((address) => paths.map((path) => address + path)).sort());
    expect(place.output).toContain(`${SITE} shows version `);
    expect(place.output).not.toContain("NOTE");
    noFolderLeft();
  });

  it("asks nothing that the firewall's rule on bodies would refuse", async () => {
    await run();
    const asked = place.calls.filter(({ step }) => step === "curl").map(({ args }) => {
      const after = (name: string) => (args.includes(name) ? args[args.indexOf(name) + 1] : undefined);
      const data = after("--data"); // with it, also when it is empty, curl names the length
      return { method: after("--request") ?? (data === undefined ? "GET" : "POST"), path: new URL(args[1]!).pathname, headers: { "content-length": data === undefined ? undefined : String(data.length) } };
    });
    expect(new Set(asked.filter(({ method }) => method === "POST").map(({ path }) => path))).toEqual(new Set(["/news", "/sign-out"]));
    expect(asked.filter((one) => holdsFor(BODIES, one))).toEqual([]);
  });

  /** The notes that the command gave: each comes where it was found, and once more at the end. */
  const notes = () => {
    const all = place.output.split("\n").filter((line) => line.startsWith("NOTE: "));
    expect(all.slice(all.length / 2)).toEqual(all.slice(0, all.length / 2));
    expect(place.output.trim().split("\n").at(-1)).toBe(all.at(-1));
    return all.slice(all.length / 2);
  };

  it.each<[string, object, RegExp]>([
    ["a rule is missing at Vercel's firewall", { firewall: JSON.stringify({ ...allSet(), rules: allSet().rules.slice(1) }) }, /"Reader files" is missing/],
    ["the firewall's settings cannot be read", { firewall: "MARKER" }, /could not be seen/],
    ["Vercel does not answer about its firewall", { failAt: "api security" }, /could not be seen/],
    ["the reader has more files than the firewall's rule was made for", { moreFiles: Array.from({ length: 10 }, (_, at) => `more-${at}.zip`) }, /has 13 files.* 120 in 10 minutes/],
  ])("when %s, it says so and goes on", async (_, plan, sentence) => {
    place.plan(plan);
    await run();
    expect(place.steps()).toContain("promote");
    expect(notes()).toEqual([expect.stringMatching(sentence)]);
    expect(place.output).not.toContain("MARKER");
  });

  it.each(["api env", "api projects", "npm", "reader", "pull", "build", "deploy", "api domains", "curl"])("a failure of %s leaves the domain where it was", async (failAt) => {
    place.plan({ failAt });
    expect(await place.stops(run())).toMatch(/STOPPED\. .*failed \(code 3\)\.\n.* is as it was\./);
    expect(place.steps()).toContain(failAt);
    expect(place.steps()).not.toContain("promote");
    noFolderLeft();
  });

  it.each<[string, Changes, RegExp]>([
    ["the database refuses the password", { migrate: () => Promise.reject(Object.assign(new Error("MARKER"), { code: "28P01" })) }, /code 28P01.*30 minutes/],
    ["a migration fails", { migrate: () => Promise.reject(Object.assign(new Error("MARKER"), { code: "42601" })) }, /code 42601\.\n/],
    ["a table is open", { open: ["anon has the right SELECT on players."] }, /anon has the right/],
  ])("when %s, the domain stays where it was", async (_, changes, sentence) => {
    const said = await place.stops(run(changes));
    expect(said).toMatch(sentence);
    expect(said).toContain("https://leafpeek.app is as it was. What was changed in the database stays"); // true with and without a version before
    expect(said + place.output).not.toMatch(/MARKER/);
    expect(place.steps().filter((step) => step === "migrate")).toHaveLength(1);
    expect(place.steps()).not.toContain("promote");
    noFolderLeft();
  });

  it.each<[string, (address: string) => Response, RegExp]>([
    ["a page of the new version", (address) => new Response("page", { status: address.startsWith(NEW) ? 200 : 401 }), /A stranger gets an answer \(200\) at https:\/\/new-one/],
    ["a page at the project's own address", (address) => new Response("page", { status: address.startsWith(OWN) ? 200 : 401 }), /A stranger gets an answer \(200\) at https:\/\/leafpeek-site/],
    ["our own sign-in", () => new Response(null, { status: 307, headers: { location: `${NEW}/sign-in` } }), /A stranger gets an answer \(307\)/],
    ["our own page for what is not there", () => new Response(null, { status: 404 }), /A stranger gets an answer \(404\)/],
    ["no answer", () => { throw new Error("MARKER"); }, /could not be seen/],
  ])("when a stranger gets %s, neither the database nor the domain is touched", async (_, stranger, sentence) => {
    const said = await place.stops(run({ stranger }));
    expect(said).toMatch(sentence);
    expect(said).toContain("The site is as it was.");
    expect(said + place.output).not.toMatch(/MARKER/);
    for (const step of ["migrate", "promote"]) expect(place.steps()).not.toContain(step);
  });

  it("takes Vercel's own word that an address has no version yet, as before the first one", async () => {
    await run({ stranger: (address) => address.startsWith(OWN) ? new Response(null, { status: 404, headers: { "x-vercel-error": "DEPLOYMENT_NOT_FOUND" } }) : new Response(null, { status: 401 }) });
    expect(place.steps()).toContain("promote");
  });

  it.each<[string, object, RegExp]>([
    ["/health", { status: 503 }, /\/health answers 503, not 200/],
    ["/news", { status: 401, headers: { "leafpeek-news": '{"account":null,"version":"another"}' } }, /does not name the new version/],
    ["/sign-in", { status: 200 }, /without its policy/],
    ["/sign-in", framing("frame-src leafpeek.app/reader/v0/plugin-frame.html; "), /does not name this version's file for plugins/],
    ["/sign-in", framing("frame-src 'self'; "), /does not name this version's file for plugins/],
    ["/sign-in", framing(""), /does not name this version's file for plugins/],
    ["/privacy", { status: 200, body: '<nav data-version="0"></nav>Write to whoever gave you this address' }, /\/privacy does not say whom to write to/],
    ["/privacy", { status: 200, body: '<nav data-version="1"></nav><a href="mailto:a@example.org" data-contact="true">a@example.org</a>' }, /\/privacy does not show the official site's Privacy Policy, number 0/],
    ["/terms", { status: 404 }, /\/terms answers 404, not 200/],
    ["/terms", { status: 200, body: 'This copy of LeafPeek is not run by LeafPeek\'s makers. <a href="mailto:a@example.org" data-contact="true">a@example.org</a>' }, /\/terms does not show the official site's Terms of Service, number 0/],
    ["/terms", { status: 200, body: '<nav data-version="0"></nav>' }, /\/terms does not say whom to write to/],
    ["/robots.txt", { status: 200, body: "User-agent: *\nDisallow:\n" }, /\/robots\.txt is not the official site's/],
    ["/robots.txt", { status: 200, body: "User-agent: *\nDisallow: /\n" }, /\/robots\.txt is not the official site's/],
    ["/llms.txt", { status: 404 }, /\/llms\.txt answers 404, not 200/],
    ["/llms.txt", { status: 200, body: "# LeafPeek\n\nPrograms may read everything here.\n" }, /\/llms\.txt is not the official site's/],
    ["/sign-out", { status: 413 }, /\/sign-out answers 413, not 303/],
    ["/sign-out", { status: 303, headers: { location: "/#/profile" } }, /\/sign-out does not lead to the sign-in page/],
    ["/reader/v1/worker.js", { status: 200, body: "other" }, /worker\.js is not the file/],
    ["/reader/v1/python.wasm", { status: 200, body: "wasm" }, /another cache-control/],
    ["/reader/x%2f..%2fnews", { status: 200 }, /answers 200, not 404/],
  ])("when the new version answers %s wrongly, the domain stays where it was", async (path, answer, sentence) => {
    place.plan({ answers: { [path]: answer } });
    expect(await place.stops(run())).toMatch(sentence);
    expect(place.steps()).not.toContain("promote");
  });

  describe("with the agreement of new accounts", () => {
    const SINCE = "2026-01-10T18:00:00Z", LATER = "2026-01-10T18:00:01Z", EARLIER = "2026-01-10T17:59:59Z";
    const one = (number: number) => [{ number, box: "Made up." }] as const;
    const entries: Entries = { terms: one(1), privacy: one(1) };
    const names = (since?: string) => ({ status: 200, body: `<p${since ? ` data-agreement-since="${since}"` : ""}>page</p>` });
    const on = (plan: object = {}) => { place.plan({ numbers: 1, ...plan }); return run({ since: SINCE, entries }); };
    const handedOver = () => place.calls.find(({ step }) => step === "deploy")!.args.filter((arg) => arg.startsWith("LEAFPEEK_AGREEMENT"));

    it("off, as it is now: the new version is given no time", async () => {
      await run();
      expect(handedOver()).toEqual([]);
    });

    it.each([["for the first time", undefined], ["with the time that is online", SINCE], ["with an earlier one", LATER]])("on, %s: the new version is given the time, and nothing is to be looked at", async (_, online) => {
      await on({ online: names(online) });
      expect(handedOver()).toEqual([`LEAFPEEK_AGREEMENT_SINCE=${SINCE}`]);
      expect(place.steps()).toContain("promote");
      expect(place.output).not.toContain("NOTE");
    });

    it.each<[string, string, Entries, RegExp]>([
      ["a time that is still to come", new Date(Date.now() + 3600_000).toISOString().replace(/\.\d+/, ""), entries, /which is still to come/],
      ["a time that is none", "10 January 2027", entries, /SINCE in .* must be a time/],
      ["number 0 of the terms", SINCE, { ...entries, terms: one(0) }, /The Terms of Service has number 0/],
      ["number 0 of the Privacy Policy", SINCE, { ...entries, privacy: one(0) }, /The Privacy Policy has number 0/],
    ])("stops before it builds, with %s", async (_, since, entries, sentence) => {
      expect(await place.stops(run({ since, entries }))).toMatch(sentence);
      expect(place.steps()).toEqual([]);
    });

    it("stops before anything is sent, with a later time than the site has: who came in between would not be asked", async () => {
      const said = await place.stops(on({ online: names(EARLIER) }));
      expect(said).toMatch(/is 2026-01-10T18:00:00Z, later than 2026-01-10T17:59:59Z/);
      expect(said).toContain("The site is as it was.");
      expect(place.steps()).not.toContain("deploy");
    });

    it("says so when the site asks and the new version does not, and goes on", async () => {
      place.plan({ online: names(SINCE) });
      await run();
      expect(place.steps()).toContain("promote");
      expect(notes()).toEqual([expect.stringMatching(/asks accounts since 2026-01-10T18:00:00Z to agree to the terms, and the new version asks nobody/)]);
    });

    it.each<[string, object]>([["an error", { status: 503, body: "page" }], ["a page of Vercel's own", { status: 403, body: "" }], ["a time that is none", names("soon")]])("says so when the site answers with %s, which does not mean that it asks nobody", async (_, online) => {
      await on({ online });
      expect(place.steps()).toContain("promote");
      expect(notes()).toEqual([expect.stringMatching(/could not be asked since when/)]);
    });

    it.each<[string, string | undefined, object, RegExp]>([
      ["names no time", SINCE, names(), /does not say that accounts since 2026-01-10T18:00:00Z are asked/],
      ["names another time", SINCE, names(EARLIER), /does not say that accounts since/],
      ["names a time that it should not", undefined, names(SINCE), /asks accounts since .* and this version should ask nobody/],
    ])("stops when the sign-in page of the new version %s, before the domain moves", async (_, since, page, sentence) => {
      const answer = { ...page, headers: POLICY };
      place.plan({ numbers: since ? 1 : 0, answers: { "/sign-in": answer } });
      expect(await place.stops(run(since ? { since, entries } : {}))).toMatch(sentence);
      expect(place.steps()).not.toContain("promote");
    });

    it("stops when the site does not name the time after the domain has moved, and says that the new version is live", async () => {
      const said = await place.stops(on({ after: { "/sign-in": { ...names(), headers: POLICY } } }));
      expect(said).toMatch(/does not say that accounts since 2026-01-10T18:00:00Z are asked/);
      expect(said).toContain("THE NEW VERSION IS LIVE");
    });
  });

  it.each<[string, object, RegExp]>([
    ["a settings file of this computer", { alsoThere: [".env.production.local"] }, /holds a settings file/],
    ["a program part for a Mac", { alsoThere: ["sharp.node"] }, /holds a program part/],
    ["a reader for development", { reader: "0.5.0-development-0123456789ab", worker: "Discard Last" }, /holds a reader for development, which is never given out: 0\.5\.0-development-0123456789ab/],
    ["a reader for development in a folder with another name", { worker: "Discard Last" }, /Looking for LeafPeek for development in what anybody can load failed/],
    ["something of LeafPeek for development outside of the reader's folder", { beside: "Discard Last" }, /Looking for LeafPeek for development in what anybody can load failed/],
  ])("sends nothing when the result holds %s", async (_, plan, sentence) => {
    place.plan(plan);
    expect(await place.stops(run())).toMatch(sentence);
    expect(place.steps()).not.toContain("deploy");
  });

  it("says that the domain has moved when a stranger gets the site after that, and what to look at", async () => {
    const said = await place.stops(run({ stranger: (address) => new Response(null, { status: address.startsWith(SITE) ? 200 : 401 }) }));
    expect(said).toMatch(/A stranger gets an answer \(200\) at https:\/\/leafpeek\.app\/(.|\n)*Deployment Protection(.|\n)*THE NEW VERSION IS LIVE/);
    expect(said).toContain("VERCEL_ORG_ID=team_x VERCEL_PROJECT_ID=prj_x vercel rollback https://old-one.vercel.app --yes");
  });

  it("after the first version there is none to go back to, and it says how the site is taken offline", async () => {
    place.plan({ failAt: "api deployments" });
    const said = await place.stops(run({ stranger: (address) => new Response(null, { status: address.startsWith(SITE) ? 200 : 401 }) }));
    expect(said).toMatch(/THE NEW VERSION IS LIVE(.|\n)*vercel project pause$/);
  });

  it.each<[string, () => void]>([
    ["its tool makes no worker", () => place.plan({ noWorker: true })],
    ["there is no tool for it", () => { place.git("rm", "--quiet", "tools/build-reader.mjs"); place.commit(); }],
  ])("goes without the reader when %s, and says so", async (_, change) => {
    change();
    await run();
    expect(place.output).toContain("has no reader for the browser");
    expect(existsSync(join(place.folder, "up/static/reader/v1"))).toBe(false);
    expect(JSON.stringify(place.calls)).not.toMatch(/READER_VERSION|\/reader\/v1/);
  });

  it("lets strangers see the site once the settings say so, and still not the version's own address", async () => {
    place.plan({ protection: "all_except_custom_domains" });
    place.write("official-web-app/.env.site.local", settings("LEAFPEEK_SITE_CLOSED=no\n"));
    await run({ stranger: (address) => new Response(null, { status: address.startsWith(SITE) ? 200 : 401 }) });
    expect(place.steps()).not.toContain("api domains");
    expect(await place.stops(run({ stranger: () => new Response(null, { status: 200 }) }))).toMatch(/at https:\/\/new-one/);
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
    it.each([["another scope", { protection: "all_except_custom_domains" }], ["none", { project: '{"ssoProtection":null}' }]])("with a protection at Vercel of %s", async (_, plan) => {
      place.plan(plan);
      await stopsAtOnce(/not closed to strangers/);
    });
    it("with an answer about the protection that cannot be read, of which it shows nothing", async () => {
      place.plan({ project: "MARKER" });
      await stopsAtOnce(/^\nSTOPPED\. The answer of `vercel api` could not be read\.\nThe site is as it was\.$/);
    });
    it("without the settings", async () => {
      place.write("official-web-app/.env.site.local", "VERCEL_PROJECT_ID=prj_x\n");
      await stopsAtOnce(/LEAFPEEK_DATABASE is missing/);
    });
    it("while Vercel has no address that players may write to", async () => {
      place.plan({ atVercel: ["SUPABASE_URL"] });
      await stopsAtOnce(/Vercel has no LEAFPEEK_CONTACT.*prepare/);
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
