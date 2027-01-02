// A real database of the kit for a test, with SQLite as a plugin has it.
import type { Database } from "@leafpeek/plugin-kit";
import { playInTurn } from "@leafpeek/plugin-kit/testing";

const MANIFEST = `name: a_database
title: A database
version: 1.0.0
kit: 1
reads: []
database: true
`;
const FILE = "market.sqlite3";

export interface Opened {
  db: Database;
  /** The file as LeafPeek has it, with every change so far. */
  bytes(): Promise<Uint8Array>;
}

/**
 * @param file what lies there already
 * @param room bytes that the database may have
 */
export async function opened({ file, room = 20_000_000 }: { file?: Uint8Array; room?: number } = {}): Promise<Opened> {
  let db: Database | undefined;
  const played = await playInTurn(async ({ database }) => { db = await database.open(FILE); }, [], { manifest: MANIFEST, room, ...(file && { files: { [FILE]: file } }) });
  if (!db) throw new Error(`the database did not open: ${played.log.join("; ")}`);
  const its = db;
  return { db: its, async bytes() { await its.saved(); return played.files[FILE] as Uint8Array; } };
}
