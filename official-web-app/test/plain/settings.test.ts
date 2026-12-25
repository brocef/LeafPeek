import { describe, expect, it } from "vitest";
import { discordSettings, dockerSettings, readSettings } from "../../shared/settings.ts";
import { StartProblem } from "../../shared/start.ts";
import { BESIDE, BY_NAME, GOOD } from "../settings.ts";

/** The sentences that the settings give in Docker, where all are looked at, one for each problem; none when they are good. */
const sentences = (changes: Record<string, string | undefined>) => sentencesOf({ ...GOOD, ...BESIDE, ...changes }, dockerSettings);

function sentencesOf(...settings: Parameters<typeof readSettings>): string[] {
  try {
    readSettings(...settings);
    return [];
  } catch (error) {
    if (!(error instanceof StartProblem)) throw error;
    return error.message.split("\n");
  }
}

const OTHER = "00112233445566778899aabbccddeeff".repeat(2);
const HEX = "openssl rand -hex 32";
const ADDRESS = (right: string) => `LEAFPEEK_ADDRESS must be written as ${right}. In Docker it comes from LEAFPEEK_DOMAIN: use small letters and nothing but the domain.`;

describe("good settings", () => {
  it("are read", () => {
    expect(readSettings(GOOD)).toEqual({
      address: GOOD.LEAFPEEK_ADDRESS, database: GOOD.LEAFPEEK_DATABASE, supabaseUrl: GOOD.SUPABASE_URL, supabaseKey: GOOD.SUPABASE_SECRET_KEY, discord: true, nameSignIn: false,
    });
  });

  it.each([
    ["LEAFPEEK_ADDRESS", "http://localhost:3000"],
    ["LEAFPEEK_ADDRESS", "https://localhost"],
    ["LEAFPEEK_ADDRESS", "https://play.example:8443"],
    ["LEAFPEEK_SECRET", BESIDE.LEAFPEEK_SECRET.toUpperCase()],
    ["LEAFPEEK_DATABASE", "postgresql://leafpeek@localhost:5432/leafpeek"],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek:short@localhost/leafpeek"],
    ["SUPABASE_URL", "http://auth:9999"],
    ["SUPABASE_URL", "http://localhost:9999"],
    ["DISCORD_CLIENT_ID", "1".repeat(20)],
  ])("%s may be %s", (name, value) => {
    expect(sentences({ [name]: value })).toEqual([]);
  });
});

describe("whom players may write to", () => {
  it.each(["privacy@example.org", "first.last+leafpeek@mail.example.org", "https://example.org/contact", "https://example.org", "privacy@example.org,support@example.org", "https://example.org,a@example.org"])("may be %s", (contact) => {
    expect(readSettings({ ...GOOD, LEAFPEEK_CONTACT: contact }).contact).toBe(contact);
  });

  it.each([undefined, ""])("may be missing, as %j", (contact) => {
    expect(readSettings({ ...GOOD, LEAFPEEK_CONTACT: contact }).contact).toBeUndefined();
  });

  it.each(["MARKER", "MARKER@localhost", "a@MARKER.example?bcc=b@example.org", "a@example.org,b@example.org,MARKER@example.org", "a@example.org, MARKER@example.org", "MARKER@example.org,", "A <MARKER@example.org>", " MARKER@example.org", "mailto:MARKER@example.org",
    "http://MARKER.example", "javascript:MARKER", "https://a:MARKER@example.org", "https://", "a@example.org\nMARKER", "HTTPS://MARKER.example", "https:MARKER.example", "https:/MARKER.example", "https:\\\\MARKER.example",
    "https://example.org/MARKER#a", "https://example.org/$MARKER", "https://example.org/\u202eMARKER"])("is refused as %j, and not shown", (contact) => {
    const [sentence, ...more] = sentences({ LEAFPEEK_CONTACT: contact });
    expect(sentence).toMatch(/^LEAFPEEK_CONTACT must be an e-mail address/);
    expect(sentence).not.toContain("MARKER");
    expect(more).toEqual([]);
  });
});

describe("where news of a report goes", () => {
  it.each(["https://discord.com/api/webhooks/123456789012345678/Made-up_Word", "https://canary.discord.com/api/webhooks/1/a", "https://ptb.discord.com/api/webhooks/1/a", "http://localhost:4000/api/webhooks/1/a"])("may be %s", (webhook) => {
    expect(readSettings({ ...GOOD, LEAFPEEK_DISCORD_WEBHOOK: webhook }).webhook).toBe(webhook);
  });

  it.each([undefined, ""])("may be missing, as %j", (webhook) => {
    expect(readSettings({ ...GOOD, LEAFPEEK_DISCORD_WEBHOOK: webhook }).webhook).toBeUndefined();
  });

  it.each(["MARKER", "http://discord.com/api/webhooks/1/MARKER", "https://discord.com.MARKER.example/api/webhooks/1/a", "https://MARKER@discord.com/api/webhooks/1/a", "https://MARKER.discord.com/api/webhooks/1/a", "https://discord.com/api/webhooks/1/MARKER/github", "https://discord.com/api/webhooks/1/MARKER?wait=true",
    "https://discord.com/api/webhooks/1/MARKER#a", "https://discord.com/api/webhooks/1/", "https://discord.com/api/webhooks/1/MARKER\n", " https://discord.com/api/webhooks/1/MARKER", "https://discord.com/api/webhooks/MARKER/a", "https://discord.com:444/api/webhooks/1/MARKER",
    "http://localhost/api/webhooks/1/MARKER", "http://127.0.0.1:4000/api/webhooks/1/MARKER", "http://localhost:4000.MARKER.example/api/webhooks/1/a"])("is refused as %j, and not shown", (webhook) => {
    const [sentence, ...more] = sentences({ LEAFPEEK_DISCORD_WEBHOOK: webhook });
    expect(sentence).toMatch(/^LEAFPEEK_DISCORD_WEBHOOK must be a webhook's address/);
    expect(sentence).not.toContain("MARKER");
    expect(more).toEqual([]);
  });
});

describe("a setting that breaks its rule", () => {
  it.each(Object.keys({ ...GOOD, ...BESIDE }))("%s missing or empty", (name) => {
    for (const value of [undefined, ""]) {
      const [sentence, ...more] = sentences({ [name]: value });
      expect(sentence).toContain(`${name} is missing. `);
      expect(more).toEqual([]);
    }
  });

  it.each([
    ["https://Play.Example", "https://play.example"],
    ["https://play.example/", "https://play.example"],
    ["https://play.example:443", "https://play.example"],
    ["https://play.example/leafpeek?a=b", "https://play.example"],
    ["http://localhost:3000/", "http://localhost:3000"],
  ])("the address %s", (address, right) => {
    expect(sentences({ LEAFPEEK_ADDRESS: address })).toEqual([ADDRESS(right)]);
  });

  it.each([
    ["LEAFPEEK_ADDRESS", "http://play.example", "https://"],
    ["LEAFPEEK_ADDRESS", "http://localhost.play.example", "https://"],
    ["LEAFPEEK_ADDRESS", "http://127.0.0.1:3000", "https://"],
    ["LEAFPEEK_ADDRESS", "play.example", "https://"],
    ["LEAFPEEK_ADDRESS", "ftp://play.example", "https://"],
    ["LEAFPEEK_SECRET", BESIDE.LEAFPEEK_SECRET.slice(1), HEX],
    ["LEAFPEEK_SECRET", `${BESIDE.LEAFPEEK_SECRET}0`, HEX],
    ["LEAFPEEK_SECRET", `${BESIDE.LEAFPEEK_SECRET}\n`, HEX],
    ["LEAFPEEK_SECRET", `g${BESIDE.LEAFPEEK_SECRET.slice(1)}`, HEX],
    ["LEAFPEEK_SECRET", "0123456".repeat(10).slice(0, 64), HEX],
    ["LEAFPEEK_SECRET", "abcdefABCDEF1".repeat(5).slice(0, 64), HEX],
    ["LEAFPEEK_DATABASE", "not an address", "postgres://"],
    ["LEAFPEEK_DATABASE", `mysql://leafpeek:${OTHER}@database/leafpeek`, "postgres://"],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek@database/leafpeek", HEX],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek:short@database/leafpeek", HEX],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek:short@localhost.play.example/leafpeek", HEX],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek:%zz@database/leafpeek", HEX],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek@localhost/leafpeek?host=database", "?"],
    ["SUPABASE_URL", "made-up.supabase.co", "https://"],
    ["SUPABASE_URL", "https://made-up.supabase.co/", "nothing after it"],
    ["SUPABASE_URL", "https://made-up.supabase.co/auth/v1", "nothing after it"],
    ["SUPABASE_URL", "http://made-up.supabase.co", "https://"],
    ["SUPABASE_URL", "http://127.0.0.1:9999", "https://"],
    ["SUPABASE_SECRET_KEY", "sb_publishable_made-up", "sb_secret_"],
    ["SUPABASE_SECRET_KEY", "e30.e30.e30", "sb_secret_"],
    ["DISCORD_CLIENT_ID", "1".repeat(16), "17 to 20 digits"],
    ["DISCORD_CLIENT_ID", "1".repeat(21), "17 to 20 digits"],
    ["DISCORD_CLIENT_ID", "leafpeek-by-discord", "17 to 20 digits"],
    ["DISCORD_CLIENT_SECRET", "x".repeat(19), "20 characters"],
    ["DISCORD_CLIENT_SECRET", `${"x".repeat(12)} ${"x".repeat(12)}`, "20 characters"],
  ])("%s as in case %#", (name, value, says) => {
    const [sentence, ...more] = sentences({ [name]: value });
    expect(sentence.startsWith(name)).toBe(true);
    expect(sentence).toContain(says);
    expect(more).toEqual([]);
  });

  it.each([BESIDE.LEAFPEEK_SECRET, BESIDE.LEAFPEEK_SECRET.toUpperCase()])("the secret that is the database's password too, as in case %#", (password) => {
    expect(sentences({ LEAFPEEK_DATABASE: `postgres://postgres:${password}@database/leafpeek` })).toEqual([expect.stringMatching(/^LEAFPEEK_SECRET is the same as LEAFPEEK_DATABASE_PASSWORD/)]);
  });

  it("two at once give two sentences", () => {
    const both = sentences({ LEAFPEEK_SECRET: "", DISCORD_CLIENT_ID: "letters" });
    expect(both.map((sentence) => sentence.split(" ")[0])).toEqual(["LEAFPEEK_SECRET", "DISCORD_CLIENT_ID"]);
  });
});

it("no sentence holds a value, but for the corrected address", () => {
  const marker = "MARKERmarker";
  const secrets = {
    LEAFPEEK_ADDRESS: `https://${marker}:${marker}@play.example`,
    LEAFPEEK_SECRET: marker, SUPABASE_URL: marker, LEAFPEEK_DATABASE: `postgres://${marker}:${marker}@${marker}/${marker}`,
    DISCORD_CLIENT_ID: marker, DISCORD_CLIENT_SECRET: marker,
  };
  for (const changes of [secrets, { ...secrets, LEAFPEEK_ADDRESS: marker, LEAFPEEK_DATABASE: marker }]) {
    const all = sentences(changes);
    expect(all).toHaveLength(6);
    expect(all.join("\n")).not.toMatch(/marker/i);
  }
});

describe("signing in with a name alone", () => {
  const { DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET } = BESIDE;
  const byName = (changes: Record<string, string | undefined> = {}) => sentencesOf({ ...BY_NAME, ...changes }, discordSettings);

  it("is on when it is asked for and everything is local, and needs no Discord", () => {
    expect(readSettings(BY_NAME)).toMatchObject({ nameSignIn: true, discord: false });
    expect(readSettings({ ...BY_NAME, DISCORD_CLIENT_ID: "", DISCORD_CLIENT_SECRET: "" })).toMatchObject({ nameSignIn: true, discord: false });
  });

  it("goes together with Discord, whose settings must then be whole and right", () => {
    expect(readSettings({ ...BY_NAME, DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET })).toMatchObject({ nameSignIn: true, discord: true });
    expect(byName({ DISCORD_CLIENT_ID })).toEqual([expect.stringContaining("DISCORD_CLIENT_SECRET is missing")]);
    expect(byName({ DISCORD_CLIENT_SECRET })).toEqual([expect.stringContaining("DISCORD_CLIENT_ID is missing")]);
    expect(byName({ DISCORD_CLIENT_ID: "letters", DISCORD_CLIENT_SECRET })).toEqual([expect.stringContaining("17 to 20 digits")]);
  });

  it("is off when the setting is empty or not there, and Discord is then needed", () => {
    for (const value of [undefined, ""]) {
      expect(readSettings({ ...GOOD, LEAFPEEK_NAME_SIGN_IN: value }).nameSignIn).toBe(false);
      expect(byName({ LEAFPEEK_NAME_SIGN_IN: value })).toHaveLength(2);
    }
  });

  it.each(["no", "true", "1", "YES", " yes", "MARKER"])("is refused when the setting is %s: nothing is guessed", (value) => {
    const [sentence, ...more] = byName({ LEAFPEEK_NAME_SIGN_IN: value });
    expect(sentence).toMatch(/^LEAFPEEK_NAME_SIGN_IN must be yes, or not be there/);
    expect(sentence).not.toContain("MARKER");
    expect(more).toEqual([]);
  });

  it.each([
    ["the address is a real site's", { LEAFPEEK_ADDRESS: "https://play.example" }, "LEAFPEEK_ADDRESS does not begin with http://localhost"],
    ["the address is https, as in Docker", { LEAFPEEK_ADDRESS: "https://localhost" }, "LEAFPEEK_ADDRESS does not begin with http://localhost"],
    ["it is production mode", { NODE_ENV: "production" }, "production mode"],
    ["`npm run dev` did not start it", { LEAFPEEK_DEVELOPMENT_RUN: undefined }, "it was not started by `npm run dev`"],
    ["the database is elsewhere", { LEAFPEEK_DATABASE: GOOD.LEAFPEEK_DATABASE }, "LEAFPEEK_DATABASE is not on localhost"],
    ["Supabase is elsewhere", { SUPABASE_URL: GOOD.SUPABASE_URL, SUPABASE_SECRET_KEY: GOOD.SUPABASE_SECRET_KEY }, "SUPABASE_URL is not on localhost"],
    ["the sign-in program is Docker's", { SUPABASE_URL: "http://auth:9999" }, "SUPABASE_URL is not on localhost"],
  ])("stops the start when %s", (_, changes, why) => {
    const [sentence, ...more] = byName(changes);
    expect(sentence).toMatch(/^LEAFPEEK_NAME_SIGN_IN lets anybody sign in as anybody/);
    expect(sentence).toContain(why);
    expect(sentence).toContain("Remove it");
    expect(more).toEqual([]);
  });

  it("stops the start of a real site, with all reasons in one sentence", () => {
    const [sentence, ...more] = sentences({ LEAFPEEK_NAME_SIGN_IN: "yes" });
    for (const why of ["LEAFPEEK_ADDRESS", "npm run dev", "LEAFPEEK_DATABASE", "SUPABASE_URL"]) expect(sentence).toContain(why);
    expect(more).toEqual([]);
  });
});
