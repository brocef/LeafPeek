// The one way the server writes to its output: one line each, a fixed text and named facts (the spec's section 7).
import type { Problem } from "./problems.ts";

/** The facts a line may hold. None is a cookie, a token, a secret, the id or name of a player, an address or a query. */
type Facts = {
  error?: unknown; // only its name and code are written
  migration?: number;
  reason?: Problem; // why a sign-in was refused
  outcome?: string; // what became of something that development mode was to save
};

// Postgres puts the failing row in an error's detail, and a message can quote an address, so an error's own text is never written.
const word = (value: unknown) => (typeof value === "string" && /^\w{1,40}$/.test(value) ? value : "unknown");

function errorFacts(error: unknown): string {
  const { name, code } = (error ?? {}) as { name?: unknown; code?: unknown };
  return ` error=${word(name)}${code === undefined ? "" : ` code=${word(code)}`}`;
}

export function log(what: string, facts: Facts = {}): void {
  const migration = facts.migration === undefined ? "" : ` migration=${Number(facts.migration)}`;
  const reason = facts.reason === undefined ? "" : ` reason=${word(facts.reason)}`;
  const outcome = facts.outcome === undefined ? "" : ` outcome=${word(facts.outcome)}`;
  const error = "error" in facts ? errorFacts(facts.error) : "";
  process.stdout.write(`${new Date().toISOString()} ${what}${migration}${reason}${outcome}${error}\n`);
}
