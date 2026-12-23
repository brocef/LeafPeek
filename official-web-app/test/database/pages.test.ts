// The one page of a signed-in player: who may see it, and what it sends to the browser. What it shows is drawn there (test/browser/).
import { readdirSync } from "node:fs";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { nameOn, type Visitor } from "../visitor.ts";

const SESSION = "__Host-leafpeek.session_token";
/** The pages behind the sign-in. Each has to ask by itself who is signed in. */
const PAGES: Record<string, string> = { "page.tsx": "/" };

let database: Database;
let server: Server;
let visitor: Visitor;
let name: string;

beforeAll(async () => {
  database = await serverDatabase();
  server = await Server.start(database.address);
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
});
beforeEach(async () => {
  server.discord.player = newPlayer();
  name = server.discord.player.global_name;
  visitor = server.visitor();
  await visitor.signIn(server.discord);
});

const endSessions = () => database.ask("delete from sign_in_sessions where account_id = (select id from accounts where name = $1)", [name]);

it("the list of pages here is whole", () => {
  const files = readdirSync(new URL("../../app/(player)/", import.meta.url), { recursive: true, encoding: "utf8" }).map((file) => file.replaceAll("\\", "/"));
  expect(files.filter((file) => /(^|\/)page\.tsx$/.test(file)).sort()).toEqual(Object.keys(PAGES).sort());
});

describe.each(Object.values(PAGES))("%s", (path) => {
  it("shows the side bar, with no game shared and the player's name", async () => {
    const page = await visitor.go(path);
    expect(page.status).toBe(200);
    expect(page.text).toContain("\nNo game is shared\n");
    expect(nameOn(page)).toBe(name);
    expect(page.html).toMatch(/<a [^>]*href="#\/profile"/);
  });

  it("sends nothing of the session or the account but the name", async () => {
    const [token] = decodeURIComponent(visitor.cookies.get(SESSION)!).split(".");
    const [row] = await database.ask("select id, account_id from sign_in_sessions where token = $1", [token]);
    const { html } = await visitor.go(path);
    for (const secret of [token, row.id, row.account_id, server.discord.player.id, "discord.invalid", "cdn.discordapp.com"]) expect(html.includes(secret), secret).toBe(false);
  });

  it("leads to the sign-in page when nobody is signed in", async () => {
    await endSessions();
    for (const who of [visitor, server.visitor()]) expect(await who.go(path)).toMatchObject({ status: 307, to: "/sign-in" });
  });

  it("leads there too when only the page is asked for, as Next.js can, and says nothing of them", async () => {
    // Next.js then draws the page and not what is around it, and its answer is 200 also when it leads elsewhere.
    const shown = ["", { children: ["(player)", { children: ["another", { children: ["__PAGE__", {}] }] }] }, null, null];
    const headers = { rsc: "1", "next-router-state-tree": encodeURIComponent(JSON.stringify(shown)) };
    const go = async () => visitor.go((await visitor.go(path, { headers })).to!, { headers }); // to the same address with Next.js's own mark of the headers
    expect(await go()).toMatchObject({ status: 200, html: expect.not.stringContaining("NEXT_REDIRECT") });
    await endSessions();
    const answer = await go();
    expect(answer.html).toContain('"NEXT_REDIRECT;replace;/sign-in;307;"');
    expect(answer.html).not.toContain(name);
  });
});

it("an address that is no page gets a page that says so", async () => {
  // With those that led to a page before 2026-12-22.
  for (const path of ["/nowhere", "/settings", "/settings/core", "/plugins/x", "/profile"]) {
    const page = await visitor.go(path);
    expect(page.status, path).toBe(404);
    expect(page.text, path).toContain("There is no such page");
    expect(page.html, path).toContain('<a href="/">Go to LeafPeek</a>');
  }
});

it("a name in the address that is no text, or a long one, writes nothing into the log", async () => {
  const before = server.next.output.length;
  const statuses = [];
  for (const path of ["/plugins/%E0%A4%AMARKER", "/settings/%FFMARKER", "/plugins/%25E0%25A4%25AMARKER", `/plugins/MARKER${"x".repeat(2000)}`]) {
    statuses.push(await fetch(server.address + path, { headers: { cookie: `${SESSION}=${visitor.cookies.get(SESSION)}` } }).then((answer) => answer.status));
  }
  await visitor.go("/sign-out", { method: "POST", origin: null }); // writes one line, after whatever the others wrote
  await expect.poll(() => server.next.output.slice(before)).toContain("was refused");
  expect(server.next.output.slice(before).trim().split("\n")).toHaveLength(1);
  expect(statuses).toEqual([404, 404, 404, 404]);
});

it("the output holds nothing of a player, no secret and no stack of an error", () => {
  expect(server.leaks()).toEqual([]);
});
