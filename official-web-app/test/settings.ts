// Made-up settings that pass every rule. None of them is anybody's.
export const GOOD = {
  LEAFPEEK_ADDRESS: "https://play.example",
  LEAFPEEK_SECRET: "0123456789abcdef".repeat(4),
  LEAFPEEK_DATABASE: `postgres://leafpeek:${"fedcba9876543210".repeat(4)}@database/leafpeek`,
  DISCORD_CLIENT_ID: "100000000000000000",
  DISCORD_CLIENT_SECRET: "made-up-client-secret-of-nobody",
};

/** One setting broken for each rule of the spec's section 3: the setting's name, and what to change. */
export const BROKEN: [string, Record<string, string>][] = [
  ["LEAFPEEK_ADDRESS", { LEAFPEEK_ADDRESS: "" }],
  ["LEAFPEEK_ADDRESS", { LEAFPEEK_ADDRESS: "http://play.example" }],
  ["LEAFPEEK_ADDRESS", { LEAFPEEK_ADDRESS: "https://Play.Example" }],
  ["LEAFPEEK_SECRET", { LEAFPEEK_SECRET: "MARKERmarker" }],
  ["LEAFPEEK_DATABASE", { LEAFPEEK_DATABASE: "postgres://leafpeek:MARKERmarker@database/leafpeek" }],
  ["LEAFPEEK_DATABASE", { LEAFPEEK_DATABASE: `postgres://leafpeek:${GOOD.LEAFPEEK_SECRET}@database/leafpeek` }],
  ["DISCORD_CLIENT_ID", { DISCORD_CLIENT_ID: "MARKERmarker" }],
  ["DISCORD_CLIENT_SECRET", { DISCORD_CLIENT_SECRET: "MARKERmarker" }],
  ["LEAFPEEK_SESSION_ADDRESS", { LEAFPEEK_SESSION_ADDRESS: "ws://play.example/ws" }],
  ["BETTER_AUTH_SECRETS", { BETTER_AUTH_SECRETS: "1:MARKERmarker" }],
];

/** Whether an output holds a secret of these made-up settings. */
export const holdsASecret = (output: string) =>
  /MARKER/i.test(output) || [GOOD.LEAFPEEK_SECRET, "fedcba9876543210", GOOD.DISCORD_CLIENT_SECRET].some((secret) => output.includes(secret));

/** Made-up settings with which one signs in by a name alone. The run that LEAFPEEK_DEVELOPMENT_RUN names was never there. */
export const BY_NAME = {
  LEAFPEEK_ADDRESS: "http://localhost:3000",
  LEAFPEEK_SECRET: GOOD.LEAFPEEK_SECRET,
  LEAFPEEK_DATABASE: "postgres://localhost/leafpeek",
  LEAFPEEK_NAME_SIGN_IN: "yes",
  LEAFPEEK_DEVELOPMENT_RUN: `9/${"0123456789abcdef".repeat(4)}`,
};
