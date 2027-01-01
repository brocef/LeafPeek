// Made-up settings that pass every rule. None of them is anybody's.
import { readFileSync } from "node:fs";
import { parseEnv } from "node:util";

const PASSWORD = "fedcba9876543210".repeat(4);

/** The app's own. */
export const GOOD = {
  LEAFPEEK_ADDRESS: "https://play.example",
  LEAFPEEK_DATABASE: `postgres://postgres:${PASSWORD}@database/leafpeek`,
  SUPABASE_URL: "https://made-up.supabase.co",
  SUPABASE_SECRET_KEY: "sb_secret_made-up-and-of-nobody",
};

/** Those of the sign-in program beside it. */
export const BESIDE = {
  LEAFPEEK_SECRET: "0123456789abcdef".repeat(4),
  DISCORD_CLIENT_ID: "100000000000000000",
  DISCORD_CLIENT_SECRET: "made-up-client-secret-of-nobody",
};

/** One of the app's settings broken for each rule: the setting's name, and what to change. */
export const BROKEN: [string, Record<string, string>][] = [
  ["LEAFPEEK_ADDRESS", { LEAFPEEK_ADDRESS: "" }],
  ["LEAFPEEK_ADDRESS", { LEAFPEEK_ADDRESS: "http://play.example" }],
  ["LEAFPEEK_ADDRESS", { LEAFPEEK_ADDRESS: "https://Play.Example" }],
  ["LEAFPEEK_DATABASE", { LEAFPEEK_DATABASE: "postgres://postgres:MARKERmarker@database/leafpeek" }],
  ["SUPABASE_URL", { SUPABASE_URL: "http://MARKER.example" }],
  ["SUPABASE_SECRET_KEY", { SUPABASE_SECRET_KEY: "MARKERmarker" }],
  ["LEAFPEEK_DISCORD_WEBHOOK", { LEAFPEEK_DISCORD_WEBHOOK: "https://discord.com/api/webhooks/MARKER/marker" }],
  ["LEAFPEEK_AGREEMENT_SINCE", { LEAFPEEK_AGREEMENT_SINCE: "2027-02-30T18:00:00Z" }],
  ["LEAFPEEK_AGREEMENT_SINCE", { LEAFPEEK_AGREEMENT_SINCE: "MARKER 10 January 2027" }],
  ["LEAFPEEK_DISCORD_WEBHOOK", { LEAFPEEK_DISCORD_WEBHOOK: "https://MARKER.example/api/webhooks/1/marker" }],
];

/** The administrator's key of the sign-in program of compose.dev.yaml, which the tests run. */
export const { SUPABASE_SECRET_KEY: DEVELOPMENT_KEY } = parseEnv(readFileSync(new URL("../.env.development", import.meta.url), "utf8")) as Record<string, string>;

/** Whether an output holds a secret of these settings. */
export const holdsASecret = (output: string) =>
  /MARKER/i.test(output) || [PASSWORD, GOOD.SUPABASE_SECRET_KEY, DEVELOPMENT_KEY!, BESIDE.LEAFPEEK_SECRET, BESIDE.DISCORD_CLIENT_SECRET].some((secret) => output.includes(secret));

/** Made-up settings with which one signs in by a name alone. The run that LEAFPEEK_DEVELOPMENT_RUN names was never there. */
export const BY_NAME = {
  LEAFPEEK_ADDRESS: "http://localhost:3000",
  LEAFPEEK_DATABASE: "postgres://localhost/leafpeek",
  SUPABASE_URL: "http://localhost:9",
  SUPABASE_SECRET_KEY: DEVELOPMENT_KEY!,
  LEAFPEEK_NAME_SIGN_IN: "yes",
  LEAFPEEK_DEVELOPMENT_RUN: `9/${"0123456789abcdef".repeat(4)}`,
};

/** What cargo needs to find what was built before: the programs of these tests get no other variable of this computer. */
export const OF_CARGO = Object.fromEntries(Object.entries(process.env).filter(([name]) => /^(CARGO_|RUSTUP_|USERPROFILE$|LOCALAPPDATA$|APPDATA$|TEMP$|TMP$)/i.test(name)));
