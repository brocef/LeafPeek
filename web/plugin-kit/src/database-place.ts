// Where a plugin's databases lie, for the kit itself. In a test that is the memory (databases-in-memory.ts). In Node it is the plugin's folder (databases-on-disk.ts). In a web page LeafPeek's reader has them, and its words are those of rust/web/src/shut_in/own_files/database.rs.

/** A file as it lies there. */
export interface Lies {
  /** null where there is none. */
  bytes: Uint8Array | null;
  /** It is another one after each change, whoever made it. null where there is no file. */
  version: number | null;
  /** Bytes that the file may have. */
  mayBecome: number;
}

/** One piece of a hand-over: the changed parts of a file, all as they were at one moment. */
export interface Piece {
  name: string;
  /** The kit counts its hand-overs through the plugin's whole run, from 1 on. */
  number: number;
  /** The version on which it rests, and null for a file that is not there yet. */
  version: number | null;
  /** Bytes of the whole file afterwards. */
  size: number;
  /** How many parts come in all, and how many came before this piece. */
  parts: number;
  before: number;
  /** A change failed for want of room, and there is still none for it: bytes that the file would need. Else the player would read that all is well again, since the changes before it are taken. */
  wants?: number;
  bytes: Uint8Array<ArrayBuffer>;
}

/** What came of a piece. After the last one that was taken it has the new version. */
export interface PieceCame {
  refused?: string;
  version?: number;
  mayBecome?: number;
}

/** How a file stands. */
export interface Stands {
  version: number | null;
  mayBecome: number;
  /** The last hand-over of this run that was taken, and the version that the file had after it. */
  taken?: { number: number; version: number };
}

/** It is asked for one thing at a time, files included. Each function can fail, and then nobody knows whether it was done. */
export interface DatabasePlace {
  /** SQLite's program, as bytes (rust/kit-store). */
  program(): Promise<Uint8Array>;
  read(name: string): Promise<Lies>;
  /** Either all pieces of a hand-over are put in, in one step with the last one, or nothing. The bytes are gone here afterwards. */
  change(piece: Piece): Promise<PieceCame>;
  /** @param wants bytes that the plugin would like the file to have. Where there is no room for them, the player is told */
  stands(name: string, wants?: number): Promise<Stands>;
  /** The plugin goes back to the file as it lies there, without the changes for which there was no room. The player is told. */
  gaveUp(name: string): Promise<void>;
  /** SQLite has taken much memory, and everything that was changed is kept. Gives whether LeafPeek ends the plugin for that and starts it anew. Where it does not, it never will in this run. */
  startAnew(name: string): Promise<boolean>;
  /** Milliseconds from now to the next hand-over that goes by itself, where that is another number than 1000. `saved()` and `close()` do not wait for it. */
  every?(): number;
  /** Calls it so many milliseconds later. */
  after(does: () => void, milliseconds: number): void;
}
