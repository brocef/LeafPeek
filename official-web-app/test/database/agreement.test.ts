// New accounts of the official site agree to the terms before they get anything of it, or delete the account again: every cell of the table in docs/design.md, "Agreeing to the terms".
import { randomUUID } from "node:crypto";
import { request } from "node:http";
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, inject, it, vi } from "vitest";
import { agree } from "../../app/agreement/answers.ts";
import type { Entries } from "../../shared/agreement.ts";
import { ourDatabase } from "../../shared/database.ts";
import { PROBLEMS, type Problem } from "../../shared/problems.ts";
import { SITE } from "../../shared/settings.ts";
import { Between } from "../between.ts";
import { serverDatabase, signInDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { DEVELOPMENT_KEY, GOOD } from "../settings.ts";
import { accountOn, type Answer, cookieOf, nameOn, ONLY_NOW, Visitor } from "../visitor.ts";

const FORM = { "content-type": "application/x-www-form-urlencoded" };
const CONTACT = "privacy@example.org";
const LONG_AGO = "2020-01-01T00:00:00Z", STILL_TO_COME = "2999-01-01T00:00:00Z";
const between = new Between();
let database: Database;
let accounts: Database;
/** The official site, which asks every account that was made since 2020. */
let site: Server;
/** The same with a time to come, so that every account of today is an old one. */
let later: Server;
/** The same as the first, while our database does not answer. */
let without: Server;
let visitor: Visitor;
let account: string;

const start = (changes: Record<string, string> = {}, address = database.address) => Server.start(address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_AGREEMENT_SINCE: LONG_AGO, LEAFPEEK_CONTACT: CONTACT, SUPABASE_URL: between.address,
  SUPABASE_SECRET_KEY: DEVELOPMENT_KEY!, NODE_OPTIONS: `--import ${new URL("../less-time.mjs", import.meta.url)}`, ...changes });
beforeAll(async () => {
  await between.open();
  [database, accounts] = [await serverDatabase(), signInDatabase()];
  [site, later, without] = await Promise.all([start(), start({ LEAFPEEK_AGREEMENT_SINCE: STILL_TO_COME }), start({}, "postgres://nobody@localhost:9/nothing")]);
}, 60_000);
afterAll(async () => {
  for (const server of [site, later, without]) await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await accounts?.[Symbol.asyncDispose]();
  await between.close();
});
beforeEach(async () => { [visitor, account] = await signedIn(); });
afterEach(() => { between.instead = () => undefined; });

/** Signs in somebody new. */
async function signedIn(): Promise<[Visitor, string]> {
  site.discord.player = newPlayer();
  const one = site.visitor();
  await one.signIn(site.discord);
  return [one, one.session!.user.id];
}
/** The same browser at another server. */
function at(server: Server, who = visitor): Visitor {
  const same = server.visitor();
  for (const [name, value] of who.cookies) same.cookies.set(name, value);
  return same;
}
type Fields = Record<string, string | null>;
const press = (path: string, fields: Fields, who = visitor, origin?: string | null): Promise<Answer> =>
  who.go(path, { method: "POST", headers: FORM, body: String(new URLSearchParams(Object.entries(fields).filter((pair): pair is [string, string] => pair[1] !== null))), ...(origin !== undefined && { origin }) });
const goOn = (fields: Fields = {}, who = visitor, origin?: string | null) => press("/agreement", { account, terms: "0", privacy: "0", ...fields }, who, origin);
const no = (fields: Fields = {}, who = visitor, origin?: string | null) => press("/agreement/decline", { account, ...fields }, who, origin);

const rows = (of = account) => database.ask("select terms, privacy, agreed_at from agreements where account = $1", [of]);
const isThere = async (id = account) => (await accounts.ask("select from auth.users where id = $1", [id])).length === 1;
/** Sends an idea, as from before the account was asked. */
async function sends(): Promise<void> {
  await database.ask("insert into players (id) values ($1) on conflict do nothing", [account]);
  await database.ask("insert into feedback (id, account, kind, words, details) values ($1, $2, 'idea', 'x', '{}')", [randomUUID(), account]);
}
const agrees = async () => expect(await goOn()).toMatchObject({ status: 303, to: "/" });
/** That neither the account nor what we keep of it has changed. */
const nothingHappened = async (agreed = 0) => expect([await isThere(), (await rows()).length]).toEqual([true, agreed]);

/** What a reader reads there, tags within a sentence leaving no trace. */
const words = ({ html }: Answer) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]*>/g, "").replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/\s+/g, " ");
const says = async (problem: Problem, path: string, who = visitor) => {
  const page = await who.go(path);
  expect(page.html).toMatch(/<div role="alert">/);
  expect(words(page)).toContain(PROBLEMS[problem]);
  return page;
};

describe("the page", () => {
  it("asks in the place of the interface, with both boxes unticked, two buttons in forms of their own, a way out and the account number", async () => {
    const page = await visitor.go("/");
    expect(page.status).toBe(200);
    expect(page.html).toMatch(/<h1>Before you go on<\/h1>/);
    expect(words(page)).toContain("I am at least 16 years old, and I agree to the Terms of Service.If you are under 16, press \"No, delete my account\".I have read the Privacy Policy.Continue");
    const boxes = page.html.match(/<input type="checkbox"[^>]*>/g)!;
    expect(boxes.map((box) => [box.match(/name="(\w+)"/)![1], box.match(/value="(\w+)"/)![1], box.includes("checked")])).toEqual([["terms", "0", false], ["privacy", "0", false]]);
    for (const [path, title] of [["/terms", "Terms of Service"], ["/privacy", "Privacy Policy"]]) expect(page.html).toContain(`<a href="${path}" target="_blank" rel="noopener">${title}</a>`);
    const forms = page.html.match(/<form [\s\S]*?<\/form>/g)!;
    expect(forms.map((form) => [form.match(/action="([^"]+)" method="post"/)![1], form.match(/<button class="lp-button">([^<]+)<\/button>/)![1], form.includes(`name="account" value="${account}"`)])).toEqual([
      ["/agreement", "Continue", true], ["/agreement/decline", "No, delete my account", true], ["/sign-out", "Sign out", true]]);
    expect(words(page)).toContain(`Your account number is ${account}.`);
    expect(page.html).not.toContain('role="alert"');
    // Nothing of the interface, not even in what is sent to the scripts.
    expect([nameOn(page), accountOn(page), page.html.includes("lp-app"), page.html.includes(site.discord.player.global_name)]).toEqual([undefined, undefined, false, false]);
  });

  it("shows whoever has sent something a box for that, unticked, and whom to write to", async () => {
    expect(words(await visitor.go("/"))).not.toMatch(/all that I sent|You have sent us/);
    await sends();
    const page = await visitor.go("/");
    expect(words(page)).toContain("Delete my account and all that I sent. This cannot be undone.You have sent us something.");
    expect(page.html).toMatch(/<form action="\/agreement\/decline"[\s\S]*<input type="checkbox" name="all" value="yes"\/>[\s\S]*href="mailto:privacy@example\.org"[\s\S]*<button class="lp-button">No, delete my account/);
  });

  it("comes back at each visit until there is an answer, and signing out works from it", async () => {
    expect(await visitor.signOut("/sign-out", account)).toMatchObject({ status: 303, to: "/sign-in" });
    await visitor.signIn(site.discord);
    expect(words(await visitor.go("/"))).toContain("Before you go on");
    await nothingHappened();
  });

  it("says nothing for a made-up reason in its address", async () => {
    for (const problem of ["MARKER", "database", "tick_first&problem=MARKER"]) expect((await visitor.go(`/?problem=${problem}`)).html, problem).not.toContain('role="alert"');
  });
});

describe('"Continue"', () => {
  it("with both boxes keeps the numbers that the page showed and the time, once, and opens LeafPeek", async () => {
    const page = await visitor.go("/");
    const [terms, privacy] = ["terms", "privacy"].map((name) => page.html.match(new RegExp(`name="${name}" value="(\\d+)"`))![1]!);
    const before = Date.now();
    expect(await goOn({ terms: terms!, privacy: privacy! })).toMatchObject({ status: 303, to: "/", cookies: [] });
    const [first, ...more] = await rows();
    expect([first, more]).toEqual([{ terms: 0, privacy: 0, agreed_at: expect.any(Date) }, []]);
    expect(Math.abs(first.agreed_at.getTime() - before)).toBeLessThan(10_000);
    expect(nameOn(await visitor.go("/"))).toBe(site.discord.player.global_name);
    expect(await goOn()).toMatchObject({ status: 303, to: "/" });
    expect(await rows()).toEqual([first]);
  });

  it("pressed twice at the same moment keeps one answer", async () => {
    for (const { to } of await Promise.all([goOn(), goOn({}, at(site)), goOn({}, at(site))])) expect(to).toBe("/");
    expect(await rows()).toHaveLength(1);
  });

  it.each<[string, Fields, Problem]>([["of the terms", { terms: null }, "no_tick_terms"], ["of the Privacy Policy", { privacy: null }, "no_tick_privacy"], ["of both", { terms: null, privacy: null }, "no_tick_both"]])(
    "without the tick %s says which one is missing", async (_, fields, problem) => {
      expect(await goOn(fields)).toMatchObject({ status: 303, to: `/?problem=${problem}` });
      expect(words(await says(problem, `/?problem=${problem}`))).toContain("Before you go on");
      await nothingHappened();
    });

  it.each<[string, Fields]>([["a lower", { terms: "-1" }], ["a higher", { terms: "1" }], ["a higher of the Privacy Policy", { privacy: "1" }], ["no", { terms: "" }], ["a made-up", { privacy: "MARKER" }], ["an oddly written", { terms: "00" }]])(
    "with %s number says that the text has changed", async (_, fields) => {
      expect(await goOn(fields)).toMatchObject({ status: 303, to: "/?problem=text_changed" });
      await says("text_changed", "/?problem=text_changed");
      await nothingHappened();
    });

  it("without a sign-in, or with that of an account that an earlier press deleted, leads to the sign-in page", async () => {
    expect(await goOn({}, site.visitor())).toMatchObject({ status: 303, to: "/sign-in" });
    await accounts.ask("delete from auth.users where id = $1", [account]);
    expect(await goOn()).toMatchObject({ status: 303, to: "/sign-in" });
    expect(await rows()).toEqual([]);
  });

  it("of a page of another account changes nothing for either, and leads to the page of the one that is signed in", async () => {
    const [bob, his] = await signedIn();
    for (const named of [account, "", "x", null]) expect(await goOn({ account: named }, bob), String(named)).toMatchObject({ status: 303, to: "/" });
    expect([await rows(), await rows(his)]).toEqual([[], []]);
  });

  it("while nobody can say who is signed in does not know whether an answer was saved", async () => {
    between.instead = () => ({ status: 503, body: "{}" });
    expect(await goOn()).toMatchObject({ status: 303, to: "/?problem=answer_unknown", cookies: [] });
    await says("answer_unknown", "/?problem=answer_unknown");
    between.instead = () => undefined;
    expect(words(await says("answer_unknown", "/?problem=answer_unknown"))).toContain("Before you go on");
    await nothingHappened();
  });

  it("while our database is away does not know it either", async () => {
    const there = at(without);
    expect(await goOn({}, there)).toMatchObject({ status: 303, to: "/?problem=answer_unknown" });
    const page = await says("answer_unknown", "/?problem=answer_unknown", there);
    expect(words(page)).toContain("Try again");
    expect(page.html).not.toContain("checkbox");
  });
});

describe('"No, delete my account"', () => {
  it("deletes an account that has sent nothing by one press, and leaves no row of it", async () => {
    const named = [account, site.discord.player.id, site.discord.player.username];
    expect(await no()).toMatchObject({ status: 303, to: "/sign-in?problem=deleted_not_here" });
    expect(visitor.names).toEqual(ONLY_NOW);
    await says("deleted_not_here", "/sign-in?problem=deleted_not_here");
    for (const one of [accounts, database]) {
      for (const { name } of await one.ask("select format('%I.%I', schemaname, tablename) as name from pg_tables where schemaname not in ('pg_catalog', 'information_schema')")) {
        expect(await one.ask(`select from ${name} as one, unnest($1::text[]) as word where strpos(one::text, word) > 0`, [named]), name).toEqual([]);
      }
    }
  });

  it.each([["made since the time", undefined], ["an old one, with a time before it", "2021-05-05T00:00:00Z"]])("deletes an account that has sent something only with the tick: %s", async (_, made) => {
    if (made) await accounts.ask("update auth.users set created_at = $2 where id = $1", [account, made]);
    await sends();
    for (const all of [null, "", "no"]) expect(await no({ all }), String(all)).toMatchObject({ status: 303, to: "/?problem=tick_first", cookies: [] });
    await says("tick_first", "/?problem=tick_first");
    await nothingHappened();
    expect(await no({ all: "yes" })).toMatchObject({ status: 303, to: "/sign-in?problem=deleted_not_here" });
    expect(await isThere()).toBe(false);
  });

  it("never deletes an account that has agreed, ticked or not", async () => {
    await agrees();
    await sends();
    for (const all of [null, "yes"]) expect(await no({ all })).toMatchObject({ status: 303, to: "/", cookies: [] });
    await nothingHappened(1);
  });

  it("without a sign-in deletes nothing, and says so", async () => {
    for (const who of [site.visitor(), await (async () => { const gone = at(site); await visitor.signOut("/sign-out", account); return gone; })()]) expect(await no({}, who)).toMatchObject({ status: 303, to: "/sign-in?problem=signed_out_before" });
    await says("signed_out_before", "/sign-in?problem=signed_out_before", site.visitor());
    await nothingHappened();
  });

  it("of a page of another account deletes neither", async () => {
    const [bob, his] = await signedIn();
    for (const named of [account, "", null]) expect(await no({ account: named, all: "yes" }, bob), String(named)).toMatchObject({ status: 303, to: "/", cookies: [] });
    expect([await isThere(), await isThere(his)]).toEqual([true, true]);
  });

  it("after an earlier press deleted the account says that it is deleted, also while our database is away", async () => {
    const second = at(without);
    await accounts.ask("delete from auth.users where id = $1", [account]);
    for (const who of [visitor, second]) {
      expect(await no({}, who)).toMatchObject({ status: 303, to: "/sign-in?problem=deleted_not_here" });
      expect(who.names).toEqual(ONLY_NOW);
    }
  });

  it("while nobody can say who is signed in promises no more than that this press deleted nothing", async () => {
    between.instead = () => ({ status: 503, body: "{}" });
    expect(await no()).toMatchObject({ status: 303, to: "/?problem=nothing_deleted", cookies: [] });
    await says("nothing_deleted", "/?problem=nothing_deleted");
    between.instead = () => undefined;
    await nothingHappened();
  });

  it("while our database is away deletes nothing, since nobody can see what would go along", async () => {
    const there = at(without);
    expect(await no({ all: "yes" }, there)).toMatchObject({ status: 303, to: "/?problem=not_deleted", cookies: [] });
    await says("not_deleted", "/?problem=not_deleted", there);
    await nothingHappened();
  });

  it("when Supabase does not answer the deletion itself does not know, and says so also once it turns out that the account is gone", async () => {
    let lost: Promise<unknown> | undefined;
    let questions = 0;
    between.instead = (path) => {
      // The library looks the account up first, and then deletes it at the same address.
      if (!path.startsWith("/admin/users/") || (questions += 1) < 2) return undefined;
      lost ??= new Promise((done) => request(inject("auth") + path, { method: "DELETE", headers: { authorization: `Bearer ${DEVELOPMENT_KEY}` } }, (answer) => answer.resume().once("end", () => done(undefined))).end());
      return "nothing";
    };
    expect(await no()).toMatchObject({ status: 303, to: "/?problem=deletion_unknown", cookies: [] });
    await lost;
    between.instead = () => undefined;
    expect(await isThere()).toBe(false);
    expect(await visitor.go("/?problem=deletion_unknown")).toMatchObject({ status: 307, to: "/sign-in?problem=deletion_unknown" });
    await says("deletion_unknown", "/sign-in?problem=deletion_unknown");
    expect(await no()).toMatchObject({ to: "/sign-in?problem=deleted_not_here" });
  });

  it("and says the same on the page itself when the account is still there", async () => {
    between.instead = (path) => (path.startsWith("/admin/") ? "nothing" : undefined);
    expect(await no()).toMatchObject({ status: 303, to: "/?problem=deletion_unknown" });
    between.instead = () => undefined;
    expect(words(await says("deletion_unknown", "/?problem=deletion_unknown"))).toContain("Before you go on");
    await nothingHappened();
  });
});

describe("both buttons", () => {
  it.each(["https://evil.example", "https://sub.leafpeek.app", "null", null])("answer 403 to a page of %s, and change nothing", async (origin) => {
    for (const answer of [await goOn({}, visitor, origin), await no({}, visitor, origin)]) expect(answer).toMatchObject({ status: 403, to: null, cookies: [] });
    await nothingHappened();
  });

  it("answer no other kind of request", async () => {
    for (const path of ["/agreement", "/agreement/decline"]) {
      expect((await visitor.go(`${path}?account=${account}&terms=0&privacy=0`)).status).toBe(405);
      expect((await visitor.go(path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ account, terms: "0", privacy: "0" }) })).status).toBe(415);
      expect((await visitor.go(path, { method: "POST", headers: FORM, body: `account=${account}&terms=0&privacy=0&more=${"x".repeat(1000)}` })).status).toBe(413);
    }
    await nothingHappened();
  });
});

describe("until there is an answer", () => {
  const FEEDBACK = () => ({ account, id: randomUUID(), kind: "problem", words: "x", details: "{}" });
  const send = (who = visitor) => press("/feedback", FEEDBACK(), who);
  const picture = (who = visitor) => who.go("/feedback/picture", { method: "POST", headers: { "content-type": "image/png", "leafpeek-account": account, "leafpeek-report": randomUUID() }, body: "x" });
  const others = async (who = visitor) => [(await press("/feedback/mine", { account }, who)).status, (await press("/feedback/picture/delete", { account, id: randomUUID() }, who)).status];

  it("nothing can be sent, and what was sent before can be seen and its picture deleted", async () => {
    expect([(await send()).status, (await picture()).status]).toEqual([403, 403]);
    expect(await database.ask("select from feedback where account = $1", [account])).toEqual([]);
    expect(await others()).toEqual([200, 204]);
    await agrees();
    expect([(await send()).status, (await picture()).status]).toEqual([204, 409]); // 409: there is no such report, so it was looked for
  });

  it("while our database is away an account that is to be asked gets the page for that, and 503 where it sends", async () => {
    const there = at(without);
    expect(words(await says("database", "/", there))).not.toContain("Before you go on");
    expect([(await send(there)).status, (await picture(there)).status]).toEqual([503, 503]);
  });

  it("while our database is away an account from before the time gets the interface", async () => {
    await using both = await start({ LEAFPEEK_AGREEMENT_SINCE: STILL_TO_COME }, "postgres://nobody@localhost:9/nothing");
    expect(nameOn(await at(both).go("/"))).toBe(site.discord.player.global_name);
  });
});

describe("nobody is asked", () => {
  /** The same as if there were no agreement: the interface, feedback, and two addresses that do nothing. */
  async function isAsBefore(who: Visitor): Promise<void> {
    expect(nameOn(await who.go("/"))).toBe(site.discord.player.global_name);
    expect((await press("/feedback", { account, id: randomUUID(), kind: "idea", words: "x", details: "{}" }, who)).status).toBe(204);
    for (const answer of [await goOn({}, who), await no({ all: "yes" }, who)]) expect(answer).toMatchObject({ status: 303, to: "/", cookies: [] });
    await nothingHappened();
  }

  it("of the accounts from before the time", () => isAsBefore(at(later)));

  it("without a time", async () => {
    await using off = await start({ LEAFPEEK_AGREEMENT_SINCE: "" });
    await isAsBefore(at(off));
    const { html } = await off.visitor().go("/sign-in");
    expect(html).toContain('How you may use this site stands in our <a href="/terms">Terms of Service</a>.');
    expect(html).not.toMatch(/agreement-since|agree to/);
  });

  it("while the site has gone back to asking nobody, and who agreed before is not asked again afterwards", async () => {
    await agrees();
    const before = await rows();
    await using off = await start({ LEAFPEEK_AGREEMENT_SINCE: "" });
    const there = at(off);
    expect(nameOn(await there.go("/"))).toBe(site.discord.player.global_name);
    expect((await press("/feedback", { account, id: randomUUID(), kind: "idea", words: "x", details: "{}" }, there)).status).toBe(204);
    expect(nameOn(await visitor.go("/"))).toBe(site.discord.player.global_name);
    expect(await rows()).toEqual(before);
  });

  it("on a copy, also with a time", async () => {
    await using copy = await start({ LEAFPEEK_ADDRESS: GOOD.LEAFPEEK_ADDRESS });
    await isAsBefore(at(copy));
    const { html } = await copy.visitor().go("/sign-in");
    expect(html).toContain('Whoever runs this site sets the <a href="/terms">Terms of Service</a>.');
    expect(html).not.toMatch(/agreement-since|agree to/);
  });
});

it("the sign-in page says before the button what it makes and keeps, and that one is asked to agree, and names the time for the deploy command", async () => {
  const page = await site.visitor().go("/sign-in");
  expect(words(page)).toMatch(new RegExp("If you have no account here yet, this button makes one as soon as Discord sends you back: from then on we keep who you are at Discord, and when and from which internet address you signed in, "
    + "as our Privacy Policy says\\. Before you can use it, we ask you to agree to our Terms of Service\\..*Sign in with Discord"));
  expect(page.html).toMatch(/as our <a href="\/privacy">Privacy Policy<\/a> says.*agree to our <a href="\/terms">Terms of Service<\/a>/s);
  expect(page.html).toContain(` data-agreement-since="${LONG_AGO}"`);
});

describe("with texts of a test's own, of the numbers 5 and 7", () => {
  const entries: Entries = { terms: [{ number: 4, box: "x" }, { number: 5, box: "x" }], privacy: [{ number: 7, box: "x" }] };
  beforeAll(() => {
    for (const [name, value] of Object.entries({ ...GOOD, LEAFPEEK_ADDRESS: SITE, LEAFPEEK_DATABASE: database.address, SUPABASE_URL: inject("auth"), SUPABASE_SECRET_KEY: DEVELOPMENT_KEY!, LEAFPEEK_AGREEMENT_SINCE: LONG_AGO })) vi.stubEnv(name, value);
  });
  afterAll(async () => {
    await ourDatabase().end();
    vi.unstubAllEnvs();
  });
  const answer = (terms: string, privacy: string) => agree(new Headers({ cookie: cookieOf(visitor) }), new URLSearchParams({ account, terms, privacy }), entries);

  it("takes only the last one of each, and keeps these two", async () => {
    for (const [terms, privacy] of [["4", "7"], ["6", "7"], ["5", "6"], ["5", "8"], ["7", "5"]] as const) expect(await answer(terms, privacy), `${terms} ${privacy}`).toEqual({ to: "/?problem=text_changed", cookies: [] });
    expect(await rows()).toEqual([]);
    expect(await answer("5", "7")).toEqual({ to: "/", cookies: [] });
    expect(await rows()).toMatchObject([{ terms: 5, privacy: 7 }]);
  });

  it("any version that was agreed to counts, and an older page changes nothing afterwards", async () => {
    await answer("5", "7");
    await agrees(); // at a site whose current number is 0
    expect(await rows()).toMatchObject([{ terms: 5, privacy: 7 }]);
    expect(nameOn(await visitor.go("/"))).toBe(site.discord.player.global_name);
  });
});

it("the output holds nothing of a player and no secret", () => {
  expect(without.next.output).toContain("an agreement could not be saved");
  for (const server of [site, later, without]) expect(site.leaks(server.next.output)).toEqual([]);
});
