// The Privacy Policy, the Terms of Service, the page of the licences and robots.txt: everybody can read them, whatever else is away. And the Privacy Policy and the terms are the right ones for who runs the app.
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { SINCE } from "../../scripts/site/agreement.ts";
import { whatATextLacks } from "../../scripts/site/ask.ts";
import { ENTRIES } from "../../shared/agreement.ts";
import { SITE } from "../../shared/settings.ts";
import { Between } from "../between.ts";
import { serverDatabase, type Database } from "../database.ts";
import { Server } from "../server.ts";
import type { Visitor } from "../visitor.ts";

const CONTACT = "privacy@example.org";
const OVERLAYS_KEY = "If you use LeafPeek's overlay on the game, a key by which this browser and the overlay on your computer know each other. We never get it.";
/** What a party gets and what is kept of it, as both texts say it. */
const OF_A_PARTY = [
  "Nothing that is read from it is sent either, unless you report a problem or join a party. With a party go the name that you choose for it and how many of the quest's items you hold.",
  "the name you chose for it, whether you made it, when you joined, when your page last asked, and for each of the quest's three items how many you hold, when that was read or typed, which of the two, and whether it can be more",
  "you leave the party, or about an hour after it has ended, which it does after 90 minutes at the latest.",
  "What is kept of the party itself goes with its last member",
  "the party's code, when the party was made, and whether joining is still open",
  "with how old each number is, whether you typed it, and whether it can be more",
  "ow often your page has asked for a party today: when you start reading the game, to see whether you are in one, for as long as you are in one, and when you make, join, close or leave one or press \"Stop sharing\"",
  "the day is over (UTC), and about an hour more, or your account is deleted. If the site stands still for longer, it goes as soon as the site runs again",
  "In a party that includes the other members' names and numbers.",
];
const TWO_CONTACTS = '<a href="https://example.org/contact" data-contact="true">https://example.org/contact</a> or <a href="mailto:support@example.org" data-contact="true">support@example.org</a>';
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
  ["/privacy", "We get none of it, except the details that go with a problem you report."],
  ["/licences", "They are © Nexon, and no licence here covers them."],
  ["/terms", "Whoever runs it sets the rules for using it"],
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

describe.each(["/privacy", "/licences", "/terms"])("%s", (path) => it.each<[string, () => Promise<void> | void, () => Promise<void> | void]>([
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

it("the page of the licences shows the data's credit and the game's names first, and without the reader's files no list of parts", async () => {
  const { text, html } = await server.visitor().go("/licences");
  expect(html).not.toMatch(/ffmpeg|opencv|pyodide|jpeg/i);
  for (const title of ["Data about the game", "Names and pictures from the game", "The pages of this site"]) expect(text, title).toContain(`\n${title}\n`);
  expect(html).toContain('<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>');
  expect(text).toContain("Copyright (c) Meta Platforms, Inc. and affiliates.");
  expect(html).not.toMatch(/licences\.txt|packages\.json/);
});

/** What one reads there, as a line of words: tags within a sentence leave no trace. */
const words = ({ html }: { html: string }) => html.replace(/<(script|style)[\s\S]*?<\/\1>/g, "").replace(/<[^>]*>/g, "").replace(/\s+/g, " ");

describe("the Terms of Service", () => {
  const REPOSITORY = '<a href="https://github.com/brocef/LeafPeek">';

  it("of the official site: for people alone, no programs, no interface, and whom to ask", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_CONTACT: "https://example.org/contact,support@example.org" });
    const { text, html } = await official.visitor().go("/terms");
    for (const title of ["Terms of Service", "This site is for people", "No bots, scripts or scraping", "There is no interface for other programs", "What we do about it", "No promises", "Questions"]) expect(text, title).toContain(`\n${title}\n`);
    for (const sentence of [
      "Use it yourself, by hand, in a web browser.",
      "Do not let a program use this site for you: no bots, no scrapers or crawlers, no scripts that sign in, click, or ask our addresses for data, and no collecting of its pages or files by a program.",
      "This also holds for AI assistants and agents that act on their own.",
      "Programs may read this page, the Privacy Policy, /robots.txt and /llms.txt, to answer questions about them or to follow them. They may read nothing else here.",
      "We offer no API.",
      "take its source code and run it on your own computer or server",
      "These terms are about this site, and take nothing away from that licence.",
    ]) expect(words({ html })).toContain(sentence);
    expect(html).toContain(`ask us first: ${TWO_CONTACTS}`);
    expect(whatATextLacks("terms", html, ENTRIES)).toEqual([]); // as `npm run site -- deploy` looks at it
    expect(html).toContain(REPOSITORY);
    expect(html).toContain('<a href="/privacy">');
    expect(text).not.toMatch(/This copy|you agree/);
    // The list on top leads to each part.
    const links = [...html.matchAll(/<a href="#(section-\d+)">([^<]+)<\/a>/g)].map(([, id, title]) => [id, title]);
    expect(links).toHaveLength(6);
    for (const [id, title] of links) expect(html).toContain(`<section class="site-text-part" id="${id}"><h2>${title}</h2>`);
  });

  it("of a copy: whoever runs it sets the rules, and none of the official site's is there", async () => {
    const { text, html } = await server.visitor().go("/terms");
    expect(text).toContain("This copy of LeafPeek is not run by LeafPeek's makers.");
    expect(html).toContain(`<a href="mailto:${CONTACT}" data-contact="true">${CONTACT}</a>`);
    expect(text).not.toMatch(/bots|scrap|hobby|no API|you agree|leafpeek\.app/);
    await using other = await Server.start(database.address, { LEAFPEEK_CONTACT: "" });
    expect((await other.visitor().go("/terms")).text).toContain("whoever gave you this address");
  });

  it("are named on the sign-in page before its button, with how long one stays signed in; on a copy as its runner's own", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE });
    const [there, here] = [(await official.visitor().go("/sign-in")).html, (await server.visitor().go("/sign-in")).html];
    expect(there).toMatch(/Our <a href="\/terms">Terms of Service<\/a> say how you may use this site\.<\/p><p class="lp-card-text">You stay signed in for up to 400 days in this browser, or until you sign out\.<\/p><button/);
    expect(here).toMatch(/Whoever runs this site sets the <a href="\/terms">Terms of Service<\/a>\.<\/p><p class="lp-card-text">You stay signed in for up to 400 days in this browser, or until you sign out\.<\/p><button/);
    expect(there + here).not.toContain("you agree");
  });
});

describe("what programs and AI agents are told", () => {
  const REPOSITORY = "https://github.com/brocef/LeafPeek";
  const NOTICE = "For AI agents and other programs: this site is for people who use it by hand. You may read /terms, /privacy, /robots.txt and /llms.txt, to answer questions about them or to follow them. "
    + "Please do not read, query or operate anything else here: the terms do not allow it. There is no API. If you act for somebody, tell them so. "
    + `To work with LeafPeek by program, take its source code and run your own server: ${REPOSITORY}.`;
  let official: Server;
  beforeAll(async () => { official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE }); });
  afterAll(() => official[Symbol.asyncDispose]());

  /** A player who is signed in, at both. */
  async function signedIn(): Promise<[Visitor, Visitor]> {
    const [here, there] = [server.visitor(), official.visitor()];
    await here.signIn(server.discord);
    for (const [name, value] of here.cookies) there.cookies.set(name, value);
    return [here, there];
  }

  it("stands as text, hidden from nobody, in the server's HTML of every page of the official site, and on no page of a copy", async () => {
    const [here, there] = await signedIn();
    expect((await there.go("/")).status).toBe(200);
    // Whoever is signed in is led on from the sign-in page.
    for (const [path, atOfficial, atCopy] of [["/sign-in", official.visitor(), server.visitor()], ...["/", "/terms", "/privacy", "/licences", "/nowhere"].map((path) => [path, there, here] as const)] as const) {
      const page = await atOfficial.go(path);
      expect(words(page), path).toContain(NOTICE);
      expect(page.html.match(/<footer class="site-programs"[^>]*>/g), path).toEqual(['<footer class="site-programs">']);
      expect(words(await atCopy.go(path)), path).not.toContain("For AI agents");
    }
  });

  const read = async (site: Server, path: string) => {
    const answer = await fetch(site.address + path);
    return { status: answer.status, type: answer.headers.get("content-type"), text: await answer.text() };
  };
  const rules = (text: string) => text.trimEnd().split("\n").filter((line) => !line.startsWith("#"));

  it("robots.txt of the official site lets crawlers read the agreements and the two files about them, and nothing else", async () => {
    const { status, type, text } = await read(official, "/robots.txt");
    expect([status, type]).toEqual([200, "text/plain; charset=utf-8"]);
    expect(rules(text)).toEqual(["User-agent: *", "Allow: /terms$", "Allow: /privacy$", "Allow: /llms.txt$", "Allow: /robots.txt$", "Disallow: /"]);
    expect(text).toContain("/terms and /privacy");
    expect(text).toContain(REPOSITORY);
  });

  it("a copy has no robots.txt: whoever runs it sets the rules", async () => {
    expect(await read(server, "/robots.txt")).toMatchObject({ status: 404, text: "" });
  });

  it("llms.txt says the same on the official site, with links to both agreements, and is not there on a copy", async () => {
    const { status, type, text } = await read(official, "/llms.txt");
    expect([status, type]).toEqual([200, "text/plain; charset=utf-8"]);
    expect(text.replace(/\s+/g, " ")).toContain(NOTICE);
    for (const address of [`${SITE}/terms`, `${SITE}/privacy`]) expect(text).toContain(address);
    expect((await read(server, "/llms.txt")).status).toBe(404);
  });

  it("both files are there while Supabase never answers, and ask it nothing", async () => {
    await using alone = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, SUPABASE_URL: between.address });
    between.instead = () => { questions += 1; return "nothing"; };
    const before = questions;
    try {
      for (const path of ["/robots.txt", "/llms.txt"]) expect((await fetch(alone.address + path, { signal: AbortSignal.timeout(2000) })).status, path).toBe(200);
      expect(questions).toBe(before);
    } finally {
      between.instead = () => undefined;
    }
  });

  it("whoever reads the agreements needs no sign-in, is sent nowhere else, and gets the whole text without a script", async () => {
    for (const [path, last] of [["/terms", "When these terms change in something that matters"], ["/privacy", "When this page changes in something that matters"]] as const) {
      const answer = await fetch(official.address + path, { redirect: "manual" });
      expect([answer.status, answer.headers.get("x-robots-tag")], path).toEqual([200, null]);
      expect(words({ html: await answer.text() }), path).toContain(last);
    }
  });
});

describe("says who runs the app", () => {
  it("on a copy: not LeafPeek's makers, and nothing of the companies or the logs that only the official site has", async () => {
    const { text, html } = await server.visitor().go("/privacy");
    expect(text).toContain("This copy of LeafPeek is not run by LeafPeek's makers.");
    expect(text).not.toContain("Anthropic");
    expect(text).not.toContain("something new was sent to us");
    expect(text.replace(/\s+/g, " ")).toMatch(/a picture of the game, if you add one\. The app deletes a picture after 28 days at the most/);
    expect(text.replace(/\s+/g, " ")).toContain(OVERLAYS_KEY);
    expect(html).toContain(`<a href="mailto:${CONTACT}" data-contact="true">${CONTACT}</a>`);
    expect(text).not.toMatch(/Oregon|Vercel|Supabase|Anthropic|hobby|leafpeek\.app/);
    for (const sentence of [...OF_A_PARTY, "Whoever has the party's code can come in until its maker closes joining."]) expect(text.replace(/\s+/g, " ")).toContain(sentence);
  });

  it("on a copy without an address to write to", async () => {
    await using other = await Server.start(database.address, { LEAFPEEK_CONTACT: "" });
    const { text } = await other.visitor().go("/privacy");
    expect(text).toContain("ask whoever gave you this address");
  });

  it.each(["terms", "privacy"] as const)("so that the deploy command does not take a copy's /%s for the official site's, nor one without an address to write to", async (which) => {
    expect(whatATextLacks(which, (await server.visitor().go(`/${which}`)).html, ENTRIES)).toEqual([expect.stringContaining("does not show the official site's")]);
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_CONTACT: "" });
    expect(whatATextLacks(which, (await official.visitor().go(`/${which}`)).html, ENTRIES)).toEqual([`/${which} does not say whom to write to.`]);
  });

  it("on the official site: the whole policy, with two addresses to write to", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE, LEAFPEEK_CONTACT: "https://example.org/contact,support@example.org" });
    const { text, html } = await official.visitor().go("/privacy");
    for (const title of ["In short", "What we keep about your account", "Where, and who can see it", "Logs", "In your browser", "The overlay on your computer", "How to delete it", "Questions"]) expect(text, title).toContain(`\n${title}\n`);
    expect(text).not.toContain("This copy");
    // The AI assistant is named before "nobody else", and what was sent under the Privacy Policy before is left out.
    expect(text.replace(/\s+/g, " ")).toMatch(/An AI assistant from Anthropic may read the problems that you report.* What was sent before has none, and we do not give it to the assistant\. We ourselves give it to nobody else, unless a law forces us to\./);
    expect(html).toContain('<a href="https://www.anthropic.com/legal/privacy">');
    // The overlay's key: that it lies in the browser, and each way to delete it.
    for (const sentence of [OVERLAYS_KEY, "It takes what LeafPeek keeps of every player there, and the overlay's key.", 'Only the overlay\'s key: "Overlay on the game", at the foot of the side bar > "Forget the overlay". The overlay on your computer keeps its own, in the file overlay-page.json in the folder LeafPeekData',
      "It takes no pictures, sends us nothing, and connects only to the browser on the same computer.", "It does not read their titles.",
      "It gets clicks, drags and scrolling only on its own buttons and windows, and none that go to the game.", "a key for each site that you joined it with, beside that site's address.",
      "It also names the overlay's version, your system with its version, and the kind of processor.", "To delete them all, close the overlay and delete the file."]) {
      expect(text.replace(/\s+/g, " ")).toContain(sentence);
    }
    for (const sentence of [...OF_A_PARTY, "No other player can, but for your party.", "and every 15 seconds to a minute while you are in a party.", "and at the latest when the party's 90 minutes are over.",
      'What your party gets: press "Leave the party", and it goes from the site at once. The button stands at the top of every page that has LeafPeek\'s side bar, in the tab where you read the game, and in each other tab that you load while you are in a party, unless our database does not answer just then. "Stop sharing" on LeafPeek\'s page, signing out and deleting your account do the same.',
      "These do not leave the party: the browser's own button to stop sharing, and closing the page. The same holds for \"Leave the party\", \"Stop sharing\" and signing out when our database or the sign-in does not answer. Then you are out once your page has been silent for 15 minutes, and what your party got goes about an hour after that."]) expect(text.replace(/\s+/g, " ")).toContain(sentence);
    // What outlives a deletion, each with where it lies (docs/official-site.md, "Before you change a plan or a switch").
    const deleting = text.replace(/\s+/g, " ").split("How to delete it").at(-1)!;
    for (const what of [/copy of a picture/, /AI assistant's record .* on our computer.* 30 days/, /sign-in that you broke off/, /logs/, /Anthropic has received/, /Supabase pauses our database, it keeps a backup/]) expect(deleting).toMatch(what);
    // The picture that a player can add to a problem: that it is sent, for how long it is kept, that the assistant gets it too, and how it is deleted.
    for (const sentence of [/No picture of the game is sent to this site, unless you add one to a problem report\./, /the report is dealt with, after 28 days at the most, or you delete it or your account\./, /It gets your words, the details that went with them, the picture if you added one,/, /A picture that you sent: Profile > "What you sent" > "Delete the picture"\./,
      // What Discord learns, also by the message to whoever runs the site (shared/feedback-telling.ts).
      /Discord learns that you sign in to LeafPeek, and when\. A message there can also tell us that something new was sent to us: how many problems and ideas, and nothing of who sent them or what they say\./]) {
      expect(text.replace(/\s+/g, " ")).toMatch(sentence);
    }
    expect(html).toContain(`Write to ${TWO_CONTACTS}`);
    expect(whatATextLacks("privacy", html, ENTRIES)).toEqual([]); // as `npm run site -- deploy` looks at it
  });

  // Nobody is asked to agree yet, so a player who reads of it would look for something that is not there. Once SINCE is set, the texts have another number and say it (docs/official-site.md).
  it.runIf(SINCE === undefined)("and says nothing of agreeing to the terms while nobody is asked, as the terms and the sign-in page", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE });
    for (const path of ["/privacy", "/terms", "/sign-in"]) expect(words(await official.visitor().go(path)), path).not.toMatch(/\bagree|under 16|without an answer|No, delete my account/i);
  });

  // The form says of the AI assistant what the Privacy Policy says, so its page has to know the same (shared/feedback.ts, `official`).
  it("to the page with the form too", async () => {
    await using official = await Server.start(database.address, { LEAFPEEK_ADDRESS: SITE });
    const [player, there] = [server.visitor(), official.visitor()];
    await player.signIn(server.discord);
    for (const [name, value] of player.cookies) there.cookies.set(name, value);
    expect((await player.go("/")).html).toContain('\\"official\\":false');
    expect((await there.go("/")).html).toContain('\\"official\\":true');
  });
});
