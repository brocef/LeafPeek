// `npm run site -- prepare`, with a stand-in for `vercel`.
import { EventEmitter } from "node:events";
import { readFileSync, statSync } from "node:fs";
import { join } from "node:path";
import { parseEnv } from "node:util";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { askHidden, prepare } from "../../scripts/site/prepare.ts";
import { HOST, KEY, Place } from "../site/place.ts";

let place: Place;
beforeEach(() => { place = new Place(); });
afterEach(() => place.remove());

const CONTACT = "privacy@example.org";
let asked = ""; // the question that everybody may see
const run = (key = KEY, renew = false, contact = CONTACT) =>
  prepare({ folder: place.app, environment: place.environment, renew, ask: async () => key, askOpenly: async (question) => { asked = question; return contact; } });
const file = () => parseEnv(readFileSync(join(place.app, ".env.site.local"), "utf8"));
const password = () => new URL(file().LEAFPEEK_DATABASE!).password;
const handed = () => place.calls.filter(({ args }) => args[0] === "env").map(({ args, input }) => [args[2], args.includes("--sensitive"), input]);

describe.skipIf(process.platform === "win32")("preparing the site (the command is made for a Mac)", { timeout: 30_000 }, () => {
  it("makes the file, hands the settings to Vercel, and prints the text for the database's user", async () => {
    await run();
    expect(file()).toMatchObject({ LEAFPEEK_SITE_CLOSED: "yes", VERCEL_PROJECT_ID: expect.stringMatching(/^prj_/), VERCEL_ORG_ID: expect.stringMatching(/^team_/) });
    expect(file().LEAFPEEK_DATABASE).toMatch(new RegExp(`^postgres://leafpeek_app\\.[a-z]{20}:[0-9a-f]{64}@${HOST}:6543/postgres$`));
    expect(statSync(join(place.app, ".env.site.local")).mode & 0o777).toBe(0o600);
    expect(file().LEAFPEEK_CONTACT).toBe(CONTACT);
    expect(handed()).toEqual([["LEAFPEEK_DATABASE", true, file().LEAFPEEK_DATABASE], ["LEAFPEEK_CONTACT", false, CONTACT], ["SUPABASE_SECRET_KEY", true, KEY]]);
    expect(place.output).toContain("create role leafpeek_app login");
  });

  it("shows no secret, and gives none to `vercel` as an argument or in its environment", async () => {
    await run();
    const seen = place.output + JSON.stringify(place.calls.map(({ args, settings }) => [args, settings]));
    for (const secret of [password(), KEY, "MARKER"]) expect(seen).not.toContain(secret);
    expect(JSON.stringify(file())).not.toContain(KEY);
  });

  it("run again, keeps the password, and with Enter alone the key that Vercel has", async () => {
    await run();
    const before = password();
    place.plan({ atVercel: ["SUPABASE_SECRET_KEY"] });
    await run("");
    expect(password()).toBe(before);
    expect(handed().map(([name]) => name)).toEqual(["LEAFPEEK_DATABASE", "LEAFPEEK_CONTACT", "SUPABASE_SECRET_KEY", "LEAFPEEK_DATABASE", "LEAFPEEK_CONTACT"]);
  });

  it("run again, names the address that players may write to, and Enter alone leaves it", async () => {
    await run();
    expect(asked).not.toContain("Enter alone");
    await run(KEY, false, "");
    expect(asked).toContain(`Enter alone leaves ${CONTACT}`);
    expect(file().LEAFPEEK_CONTACT).toBe(CONTACT);
    await run(KEY, false, "https://example.org/contact");
    expect(file().LEAFPEEK_CONTACT).toBe("https://example.org/contact");
  });

  it.each([["", /needs an address that players may write to/], ["nobody", /must be an e-mail address/]])("hands nothing over when that address is %j", async (contact, sentence) => {
    expect(await place.stops(run(KEY, false, contact))).toMatch(sentence);
    expect([handed(), file().LEAFPEEK_DATABASE]).toEqual([[], ""]);
  });

  it("makes another password when asked to", async () => {
    await run();
    const before = password();
    place.output = "";
    place.plan({ atVercel: ["SUPABASE_SECRET_KEY"] });
    await run("", true);
    expect(password()).not.toBe(before);
    expect(place.output).toContain("alter role leafpeek_app password");
    expect(place.output).not.toContain("create role");
  });

  it("stops at Enter alone when Vercel has no key yet, and does nothing", async () => {
    const said = await place.stops(run(""));
    expect(said).toMatch(/Vercel has no SUPABASE_SECRET_KEY yet/);
    expect(said + place.output).not.toMatch(/MARKER|npm run site -- deploy/);
    expect([handed(), file().LEAFPEEK_DATABASE]).toEqual([[], ""]);
  });

  it("hands nothing over after a key of another kind", async () => {
    expect(await place.stops(run("sb_publishable_x"))).toMatch(/not a secret key/);
    expect(handed()).toEqual([]);
  });

  it("stops when the pooler's address in the file is wrong, and shows nothing of it", async () => {
    place.write("official-web-app/.env.site.local", `SUPABASE_POOLER=postgres://postgres.word:MARKER@${HOST}:6543/postgres\n`);
    expect(await place.stops(run())).toMatch(/SUPABASE_POOLER is missing or wrong(?!.*MARKER)/);
  });

  it("says which step failed, and nothing of the value", async () => {
    place.plan({ failAt: "env" });
    const said = await place.stops(run());
    expect(said).toBe("`vercel env` failed (code 3).");
  });
});

describe("a secret that is typed", () => {
  class Terminal extends EventEmitter {
    isTTY = true as const;
    raw: boolean[] = [];
    setRawMode(on: boolean) { this.raw.push(on); return this as never; }
    setEncoding() { return this as never; }
    resume() { return this as never; }
    pause() { return this as never; }
  }
  const ask = (...typed: string[]) => {
    const terminal = new Terminal();
    let shown = "";
    const answer = askHidden("Key? ", terminal as never, { write: (text: unknown) => { shown += String(text); return true; } } as never);
    for (const text of typed) terminal.emit("data", text);
    return { answer, terminal, shown: () => shown };
  };

  it("is not shown, neither by the terminal nor by us", async () => {
    const { answer, terminal, shown } = ask("sb_", "secret_ab", "\u007fc\r");
    expect(await answer).toBe("sb_secret_ac");
    expect(shown()).toBe("Key? \n");
    expect(terminal.raw).toEqual([true, false]);
  });

  it("can be left with Ctrl+C, and the terminal is as before", async () => {
    const { answer, terminal } = ask("sb_", "\u0003");
    await expect(answer).rejects.toThrow("Stopped.");
    expect(terminal.raw).toEqual([true, false]);
  });
});
