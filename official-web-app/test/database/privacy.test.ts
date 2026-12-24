// The privacy notice: everybody can read it, whatever else is away, and it is the right one for who runs the app.
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { SITE } from "../../shared/settings.ts";
import { Between } from "../between.ts";
import { serverDatabase, type Database } from "../database.ts";
import { Server } from "../server.ts";
import type { Visitor } from "../visitor.ts";

const CONTACT = "privacy@example.org";
const between = new Between();
let questions = 0; // to Supabase
let database: Database;
let server: Server;
beforeAll(async () => {
  await between.open();
  between.instead = () => { questions += 1; return undefined; };
  database = await serverDatabase();
  server = await Server.start(database.address, { SUPABASE_URL: between.address, LEAFPEEK_CONTACT: CONTACT });
});
afterAll(async () => {
  await server?.[Symbol.asyncDispose]();
  await database?.[Symbol.asyncDispose]();
  await between.close();
});

/** Gets the page, which must ask Supabase for nothing and change no cookie. */
async function read(who: Visitor): Promise<string> {
  const before = questions;
  const page = await who.go("/privacy");
  expect(page).toMatchObject({ status: 200, cookies: [], news: undefined });
  expect(questions).toBe(before);
  return page.text;
}

it("is the same for everybody: signed in, with a pass that has run out, and not signed in", async () => {
  const player = server.visitor();
  await player.signIn(server.discord);
  expect(questions).toBeGreaterThan(0);
  const text = await read(server.visitor());
  expect(text).toContain("It stays on your computer when you sign out, until you or the browser delete it. We never get it.");
  expect(await read(player)).toBe(text);
  player.expire();
  expect(await read(player)).toBe(text);
});

it.each<[string, () => Promise<void> | void, () => Promise<void> | void]>([
  ["never answers", () => { between.instead = () => "nothing"; }, () => { between.instead = () => undefined; }],
  ["refuses connections", () => between.close(), () => between.open()],
])("opens at once while Supabase %s", async (_, goAway, comeBack) => {
  const visitor = server.visitor();
  await visitor.signIn(server.discord);
  visitor.expire();
  await goAway();
  try {
    const page = await Promise.race([visitor.go("/privacy"), new Promise<undefined>((resolve) => AbortSignal.timeout(2000).addEventListener("abort", () => resolve(undefined)))]);
    expect(page).toMatchObject({ status: 200, cookies: [] });
  } finally {
    await comeBack();
  }
});

describe("says who runs the app", () => {
  it("on a copy: not LeafPeek's makers, and nothing of the companies or the logs that only the official site has", async () => {
    const { text, html } = await server.visitor().go("/privacy");
    expect(text).toContain("This copy of LeafPeek is not run by LeafPeek's makers.");
    expect(html).toContain(`<a href="mailto:${CONTACT}">${CONTACT}</a>`);
    expect(text).not.toMatch(/Oregon|Vercel|Supabase|hobby|leafpeek\.app/);
  });

  it("on a copy without an address to write to", async () => {
    await using other = await Server.start(database.address, { LEAFPEEK_CONTACT: "" });
    const { text } = await other.visitor().go("/privacy");
    expect(text).toContain("ask whoever gave you this address");
  });

  it("on the official site: the whole notice, with two addresses to write to", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_CONTACT: "https://example.org/contact,support@example.org" });
    const { text, html } = await official.visitor().go("/privacy");
    for (const title of ["In short", "What we keep about your account", "Where, and who can see it", "Logs", "In your browser", "How to delete it", "Questions"]) expect(text, title).toContain(`\n${title}\n`);
    expect(text).not.toContain("This copy");
    expect(html).toContain('Write to <a href="https://example.org/contact">https://example.org/contact</a> or <a href="mailto:support@example.org">support@example.org</a>'); // scripts/site/ask.ts looks for it
  });
});
