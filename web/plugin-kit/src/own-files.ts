// What a plugin sees of its files. files.ts does it.

/** One of the plugin's files. */
export interface FileRecord {
  readonly name: string;
  /** In bytes. */
  readonly size: number;
}

/**
 * Why something of `leafpeek.files` was refused, in one word, such as "no room" where the plugin has used up its 5 MB or the browser has no more, "too large" for a file of more than 1 MB, and "open" for a database that the plugin has open. "failed" is all that LeafPeek
 * cannot say more of, such as a broken disk. A newer LeafPeek can have more words, so have an `else` for those that you do not know.
 */
export type FileReason =
  | "no name" | "name of Windows" | "a database" | "open" | "other capitals" | "too large" | "no room" | "too many" | "not there" | "there already" | "no text" | "at the end" | "failed";

/** What a function of `leafpeek.files` throws when LeafPeek refuses it. Its `message` is for you, and `reason` is for your plugin to decide by. It is a type alone and no class, so `instanceof` does not work with it. */
export interface FileError extends Error {
  readonly reason: FileReason;
}

/**
 * The plugin's own files, which nobody else reads or writes. They are still there when LeafPeek starts the next time.
 *
 * A name is one word with an ending, such as "list.json": the letters a to z, digits, _ and -, and at most 100 letters. A file has at most 1 MB, and all of them together at most 5 MB and 200 files.
 *
 * Each function gives a promise. What LeafPeek refuses is an error that says why, a `FileError`, and then nothing has changed. They are done one after the other, in the order in which they were called.
 */
export interface PluginFiles {
  /** The text of a file, or null when there is none of this name. */
  read(name: string): Promise<string | null>;
  /** The bytes of a file, or null when there is none of this name. For a file that may be no text. */
  readBytes(name: string): Promise<Uint8Array | null>;
  /** Writes a file whole, in the place of the one that is there. It is there whole or not at all: whatever happens meanwhile, the old one stays until then. */
  write(name: string, content: string | Uint8Array): Promise<void>;
  /** Adds to the end of a file, and makes it when there is none. */
  append(name: string, content: string | Uint8Array): Promise<void>;
  /** Gives a file another name. It never takes the place of another file. */
  move(name: string, to: string): Promise<void>;
  /** Removes a file. Nothing happens when there is none of this name. */
  remove(name: string): Promise<void>;
  /** The plugin's files, in the order of their names. */
  list(): Promise<readonly FileRecord[]>;
}
