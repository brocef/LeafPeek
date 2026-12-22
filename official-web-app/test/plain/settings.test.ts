import { describe, expect, it } from "vitest";
import { readSettings } from "../../shared/settings.ts";
import { StartProblem } from "../../shared/start.ts";
import { GOOD } from "../settings.ts";

/** The sentences the settings give, one for each problem; none when they are good. */
function sentences(changes: Record<string, string | undefined>): string[] {
  try {
    readSettings({ ...GOOD, ...changes });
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
      address: GOOD.LEAFPEEK_ADDRESS, secret: GOOD.LEAFPEEK_SECRET, database: GOOD.LEAFPEEK_DATABASE,
      discordId: GOOD.DISCORD_CLIENT_ID, discordSecret: GOOD.DISCORD_CLIENT_SECRET, sessionAddress: undefined,
    });
  });

  it.each([
    ["LEAFPEEK_ADDRESS", "http://localhost:3000"],
    ["LEAFPEEK_ADDRESS", "https://localhost"],
    ["LEAFPEEK_ADDRESS", "https://play.example:8443"],
    ["LEAFPEEK_SECRET", GOOD.LEAFPEEK_SECRET.toUpperCase()],
    ["LEAFPEEK_DATABASE", "postgresql://leafpeek@localhost:5432/leafpeek"],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek:short@localhost/leafpeek"],
    ["DISCORD_CLIENT_ID", "1".repeat(20)],
    ["LEAFPEEK_SESSION_ADDRESS", "ws://localhost:3001/ws"],
    ["LEAFPEEK_SESSION_ADDRESS", ""],
  ])("%s may be %s", (name, value) => {
    expect(sentences({ [name]: value })).toEqual([]);
  });
});

describe("a setting that breaks its rule", () => {
  it.each(Object.keys(GOOD))("%s missing or empty", (name) => {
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
    ["LEAFPEEK_SECRET", GOOD.LEAFPEEK_SECRET.slice(1), HEX],
    ["LEAFPEEK_SECRET", `${GOOD.LEAFPEEK_SECRET}0`, HEX],
    ["LEAFPEEK_SECRET", `${GOOD.LEAFPEEK_SECRET}\n`, HEX],
    ["LEAFPEEK_SECRET", `g${GOOD.LEAFPEEK_SECRET.slice(1)}`, HEX],
    ["LEAFPEEK_SECRET", "0123456".repeat(10).slice(0, 64), HEX],
    ["LEAFPEEK_SECRET", "abcdefABCDEF1".repeat(5).slice(0, 64), HEX],
    ["LEAFPEEK_DATABASE", "not an address", "postgres://"],
    ["LEAFPEEK_DATABASE", `mysql://leafpeek:${OTHER}@database/leafpeek`, "postgres://"],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek@database/leafpeek", HEX],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek:short@database/leafpeek", HEX],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek:short@localhost.play.example/leafpeek", HEX],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek:%zz@database/leafpeek", HEX],
    ["LEAFPEEK_DATABASE", `postgres://leafpeek:${GOOD.LEAFPEEK_SECRET}@database/leafpeek`, "LEAFPEEK_SECRET"],
    ["LEAFPEEK_DATABASE", `postgres://leafpeek:${GOOD.LEAFPEEK_SECRET.toUpperCase()}@database/leafpeek`, "LEAFPEEK_SECRET"],
    ["LEAFPEEK_DATABASE", "postgres://leafpeek@localhost/leafpeek?host=database", "?"],
    ["DISCORD_CLIENT_ID", "1".repeat(16), "17 to 20 digits"],
    ["DISCORD_CLIENT_ID", "1".repeat(21), "17 to 20 digits"],
    ["DISCORD_CLIENT_ID", "leafpeek-by-discord", "17 to 20 digits"],
    ["DISCORD_CLIENT_SECRET", "x".repeat(19), "20 characters"],
    ["DISCORD_CLIENT_SECRET", `${"x".repeat(12)} ${"x".repeat(12)}`, "20 characters"],
    ["LEAFPEEK_SESSION_ADDRESS", "ws://play.example:3001/ws", "ws://localhost:3001/ws"],
    ["LEAFPEEK_SESSION_ADDRESS", "ws://localhost:3001/", "ws://localhost:3001/ws"],
    ["LEAFPEEK_SESSION_ADDRESS", "http://localhost:3001/ws", "ws://localhost:3001/ws"],
  ])("%s as in case %#", (name, value, says) => {
    const [sentence, ...more] = sentences({ [name]: value });
    expect(sentence.startsWith(name)).toBe(true);
    expect(sentence).toContain(says);
    expect(more).toEqual([]);
  });

  it("a variable that the sign-in library reads by itself", () => {
    const [sentence, ...more] = sentences({ BETTER_AUTH_TRUSTED_ORIGINS: "https://evil.example" });
    expect(sentence).toContain("BETTER_AUTH_TRUSTED_ORIGINS");
    expect(sentence).not.toContain("evil");
    expect(more).toEqual([]);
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
    LEAFPEEK_SECRET: marker, LEAFPEEK_DATABASE: `postgres://${marker}:${marker}@${marker}/${marker}`,
    DISCORD_CLIENT_ID: marker, DISCORD_CLIENT_SECRET: marker, LEAFPEEK_SESSION_ADDRESS: marker, BETTER_AUTH_SECRETS: marker,
  };
  for (const changes of [secrets, { ...secrets, LEAFPEEK_ADDRESS: marker, LEAFPEEK_DATABASE: marker }]) {
    const all = sentences(changes);
    expect(all).toHaveLength(7);
    expect(all.join("\n")).not.toMatch(/marker/i);
  }
});
