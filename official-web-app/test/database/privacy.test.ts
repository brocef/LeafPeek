// The privacy notice, the terms of use, the page of the licences and robots.txt: everybody can read them, whatever else is away. And the notice and the terms are the right ones for who runs the app.
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { SITE } from "../../shared/settings.ts";
import { Between } from "../between.ts";
import { serverDatabase, type Database } from "../database.ts";
import { Server } from "../server.ts";
import type { Visitor } from "../visitor.ts";

const CONTACT = "privacy@example.org";
const OVERLAYS_KEY = "If you use LeafPeek's overlay on the game, a key by which this browser and the overlay on your computer know each other. We never get it.";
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
async function read(who: Visitor, path: string): Promise<string> {
  const before = questions;
  const page = await who.go(path);
  expect(page).toMatchObject({ status: 200, cookies: [], news: undefined });
  expect(questions).toBe(before);
  return page.text;
}

it.each([
  ["/privacy", "It stays on your computer when you sign out, until you or the browser delete it. We never get it."],
  ["/licences", "This software is based in part on the work of the Independent JPEG Group."],
  ["/terms", "Whoever runs it sets the rules for using it"],
  ["/robots.txt", "Disallow: /"],
])("%s is the same for everybody: signed in, with a pass that has run out, and not signed in", async (path, sentence) => {
  const player = server.visitor();
  await player.signIn(server.discord);
  expect(questions).toBeGreaterThan(0);
  const text = await read(server.visitor(), path);
  expect(text).toContain(sentence);
  expect(await read(player, path)).toBe(text);
  player.expire();
  expect(await read(player, path)).toBe(text);
});

describe.each(["/privacy", "/licences", "/terms", "/robots.txt"])("%s", (path) => it.each<[string, () => Promise<void> | void, () => Promise<void> | void]>([
  ["never answers", () => { between.instead = () => "nothing"; }, () => { between.instead = () => undefined; }],
  ["refuses connections", () => between.close(), () => between.open()],
])("opens at once while Supabase %s", async (_, goAway, comeBack) => {
  const visitor = server.visitor();
  await visitor.signIn(server.discord);
  visitor.expire();
  await goAway();
  try {
    const page = await Promise.race([visitor.go(path), new Promise<undefined>((resolve) => AbortSignal.timeout(2000).addEventListener("abort", () => resolve(undefined)))]);
    expect(page).toMatchObject({ status: 200, cookies: [] });
  } finally {
    await comeBack();
  }
}));

it("the page of the licences shows FFmpeg, the data's credit and the game's names first, and without the reader's files no list of parts", async () => {
  const { text, html } = await server.visitor().go("/licences");
  for (const title of ["FFmpeg", "JPEG pictures", "Data about the game", "Names and pictures from the game", "The pages of this site"]) expect(text, title).toContain(`\n${title}\n`);
  expect(html).toContain('<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>');
  expect(text).toContain("Copyright (c) Meta Platforms, Inc. and affiliates.");
  expect(html).not.toMatch(/licences\.txt|packages\.json/);
});

describe("the terms of use", () => {
  const REPOSITORY = '<a href="https://github.com/brocef/LeafPeek">';

  it("of the official site: for people alone, no programs, no interface, and whom to ask", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_CONTACT: "https://example.org/contact,support@example.org" });
    const { text, html } = await official.visitor().go("/terms");
    for (const title of ["Terms of use", "This site is for people", "No bots, scripts or scraping", "There is no interface for other programs", "What we do about it", "No promises", "Questions"]) expect(text, title).toContain(`\n${title}\n`);
    const words = text.replace(/\s+/g, " ");
    for (const sentence of [
      "Use it yourself, by hand, in a web browser. By signing in you agree to these terms.",
      "Do not let a program use this site for you: no bots, no scrapers or crawlers, no scripts that sign in, click, or ask our addresses for data, and no collecting of its pages or files by a program.",
      "This also holds for AI assistants and agents that act on their own.",
      "We offer no API.",
      "take its source code and run it on your own computer or server",
      "These terms are about this site, and take nothing away from that licence.",
    ]) expect(words).toContain(sentence);
    expect(html).toContain('asks us first: <a href="https://example.org/contact">https://example.org/contact</a> or <a href="mailto:support@example.org">support@example.org</a>'); // scripts/site/ask.ts looks for it
    expect(html).toContain(REPOSITORY);
    expect(html).toContain('<a href="/privacy">');
    expect(text).not.toContain("This copy");
  });

  it("of a copy: whoever runs it sets the rules, and none of the official site's is there", async () => {
    const { text, html } = await server.visitor().go("/terms");
    expect(text).toContain("This copy of LeafPeek is not run by LeafPeek's makers.");
    expect(html).toContain(`<a href="mailto:${CONTACT}">${CONTACT}</a>`);
    expect(text).not.toMatch(/bots|scrap|hobby|no API|you agree|leafpeek\.app/);
    await using other = await Server.start(database.address, { LEAFPEEK_CONTACT: "" });
    expect((await other.visitor().go("/terms")).text).toContain("whoever gave you this address");
  });

  it("are named on the sign-in page before its button: to agree to them on the official site, and as the runner's own on a copy", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE });
    const [there, here] = [(await official.visitor().go("/sign-in")).html, (await server.visitor().go("/sign-in")).html];
    expect(there).toMatch(/By signing in you agree to our <a href="\/terms">terms of use<\/a>\.<\/p><button/);
    expect(here).toMatch(/Whoever runs this site sets the <a href="\/terms">terms of use<\/a>\.<\/p><button/);
    expect(here).not.toContain("you agree");
  });
});

it("robots.txt asks every crawler to stay away from everything, and says in words where the terms and the source code are", async () => {
  const answer = await fetch(`${server.address}/robots.txt`);
  expect([answer.status, answer.headers.get("content-type")]).toEqual([200, "text/plain; charset=utf-8"]);
  const lines = (await answer.text()).trimEnd().split("\n");
  expect(lines.filter((line) => !line.startsWith("#"))).toEqual(["User-agent: *", "Disallow: /"]);
  const comment = lines.filter((line) => line.startsWith("#")).join("\n");
  expect(comment).toContain("/terms");
  expect(comment).toContain("https://github.com/brocef/LeafPeek");
});

describe("says who runs the app", () => {
  it("on a copy: not LeafPeek's makers, and nothing of the companies or the logs that only the official site has", async () => {
    const { text, html } = await server.visitor().go("/privacy");
    expect(text).toContain("This copy of LeafPeek is not run by LeafPeek's makers.");
    expect(text).not.toContain("Anthropic");
    expect(text).not.toContain("something new was sent to us");
    expect(text.replace(/\s+/g, " ")).toMatch(/a picture of the game, if you add one\. The app deletes a picture after 28 days at the most/);
    expect(text.replace(/\s+/g, " ")).toContain(OVERLAYS_KEY);
    expect(html).toContain(`<a href="mailto:${CONTACT}">${CONTACT}</a>`);
    expect(text).not.toMatch(/Oregon|Vercel|Supabase|Anthropic|hobby|leafpeek\.app/);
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
    // The AI assistant is named before "nobody else", and what was sent under the notice before is left out.
    expect(text.replace(/\s+/g, " ")).toMatch(/An AI assistant from Anthropic may read the problems that you report.* What was sent before has none, and we do not give it to the assistant\. We give it to nobody else, unless a law forces us to\./);
    expect(html).toContain('<a href="https://www.anthropic.com/legal/privacy">');
    // The overlay's key: that it lies in the browser, and each way to delete it.
    for (const sentence of [OVERLAYS_KEY, "It takes what LeafPeek keeps of every player there, and the overlay's key.", 'Only the overlay\'s key: "Overlay on the game", at the foot of the side bar > "Forget the overlay".']) {
      expect(text.replace(/\s+/g, " ")).toContain(sentence);
    }
    // The picture that a player can add to a problem: that it is sent, for how long it is kept, that the assistant gets it too, and how it is deleted.
    for (const sentence of [/No picture of the game is sent to this site, unless you add one to a problem report\./, /the report is dealt with, after 28 days at the most, or you delete it or your account\./, /It gets your words, the details that went with them, the picture if you added one,/, /A picture that you sent: Profile > "What you sent" > "Delete the picture"\./,
      // What Discord learns, also by the message to whoever runs the site (shared/feedback-telling.ts).
      /Discord learns that you sign in to LeafPeek, and when\. A message there can also tell us that something new was sent to us: how many problems and ideas, and nothing of who sent them or what they say\./]) {
      expect(text.replace(/\s+/g, " ")).toMatch(sentence);
    }
    expect(html).toContain('Write to <a href="https://example.org/contact">https://example.org/contact</a> or <a href="mailto:support@example.org">support@example.org</a>'); // scripts/site/ask.ts looks for it
  });

  // The form says of the AI assistant what the notice says, so its page has to know the same (shared/feedback.ts, `official`).
  it("to the page with the form too", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE });
    const [player, there] = [server.visitor(), official.visitor()];
    await player.signIn(server.discord);
    for (const [name, value] of player.cookies) there.cookies.set(name, value);
    expect((await player.go("/")).html).toContain('\\"official\\":false');
    expect((await there.go("/")).html).toContain('\\"official\\":true');
  });
});
