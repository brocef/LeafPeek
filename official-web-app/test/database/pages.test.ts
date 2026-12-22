// The pages of a signed-in player: who may see them, and what each sends to the browser.
import { readdirSync } from "node:fs";
import { afterAll, beforeAll, beforeEach, describe, expect, it } from "vitest";
import { serverDatabase, type Database } from "../database.ts";
import { newPlayer } from "../discord.ts";
import { Server } from "../server.ts";
import { nameOn, type Visitor } from "../visitor.ts";

const SESSION = "__Host-leafpeek.session_token";
/** Each page's file, with an address of it and its heading. */
const PAGES: Record<string, [string, string]> = {
  "page.tsx": ["/", "Overview"],
  "settings/page.tsx": ["/settings", "Settings"],
  "settings/[owner]/page.tsx": ["/settings/core", "Settings"],
  "plugins/[name]/page.tsx": ["/plugins/no%20such%20plugin", "Plugins"],
  "profile/page.tsx": ["/profile", "Profile"],
};
const ADDRESSES = Object.values(PAGES);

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

describe.each(ADDRESSES)("%s", (path, heading) => {
  it("shows the interface, with no game shared and the player's name", async () => {
    const page = await visitor.go(path);
    expect(page.status).toBe(200);
    expect(page.html).toContain(`<h1>${heading}</h1>`);
    expect(page.text).toContain("\nNo game is shared\n");
    expect(nameOn(page)).toBe(name);
    expect(page.html).toMatch(/<a [^>]*href="\/profile"/);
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

  it("leads there too when a player goes to it from another page, and says nothing of them", async () => {
    // As the browser asks then: Next.js draws the page and not what is around it, and its answer is 200 also when it leads elsewhere.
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

it("the profile says how the player signed in", async () => {
  expect((await visitor.go("/profile")).text).toMatch(/Signed in with\n+Discord\n/);
});

it("the profile says only our own sentence, whatever its address asks for", async () => {
  expect((await visitor.go("/profile?problem=still_signed_in")).text).toContain("You are still signed in, because");
  for (const problem of ["MARKER", "database", "still_signed_in&problem=MARKER"]) expect((await visitor.go(`/profile?problem=${problem}`)).html).not.toContain('role="alert"');
});

it("an address that is no page gets a page that says so", async () => {
  for (const path of ["/nowhere", "/plugins", "/plugins/a/b"]) {
    const page = await visitor.go(path);
    expect(page.status, path).toBe(404);
    expect(page.text, path).toContain("There is no such page");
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
  expect(statuses).toEqual([404, 404, 200, 200]);
});

it("the output holds nothing of a player, no secret and no stack of an error", () => {
  expect(server.leaks()).toEqual([]);
});
