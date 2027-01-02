// What went wrong with the database.
import type { DatabaseError } from "@leafpeek/plugin-kit";

/** In the kit's words; null for any other error. */
export function problemOf(error: unknown): DatabaseError["kind"] | null {
  const kind = (error as { kind?: unknown } | null | undefined)?.kind;
  return error instanceof Error && typeof kind === "string" ? (kind as DatabaseError["kind"]) : null;
}
