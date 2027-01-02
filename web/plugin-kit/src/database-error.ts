// The errors of `leafpeek.database`. They stand apart, since the kit needs them too where it has no database (no-databases.ts).
import type { DatabaseError, DatabaseProblem } from "./own-database.js";

/** An error for the plugin: the sentence for its author, and the kind for the plugin itself. */
export const databaseError = (kind: DatabaseProblem, sentence: string, cause?: unknown): DatabaseError => Object.assign(new Error(sentence, cause === undefined ? undefined : { cause }), { kind });
export const isDatabaseError = (error: unknown): error is DatabaseError => error instanceof Error && "kind" in error;
