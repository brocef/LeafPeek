// What a plugin sees of its database. database.ts does it.

/** What a statement can be given for a `?`. `true` and `false` are kept as 1 and 0. */
export type DatabaseValue = string | number | boolean | null;

/** One row of an answer, by the names of its columns. */
export type DatabaseRow = Record<string, string | number | null>;

/**
 * Why something of `leafpeek.database` failed, in one word for your plugin to decide by.
 *
 * - "refused": wrong SQL, a wrong value, something that is not allowed, or no `database: true` in the manifest.
 * - "full": there is no room for the change, or LeafPeek had none for those before it.
 * - "too long": the statement took over 5 seconds. "too much": it needed too much memory, or its answer is above 16 MB.
 * - "not saved": only from `saved()` and `close()`. LeafPeek could not take the changes.
 * - "damaged", "journal": only from `open()`. The file is no database that can be read, or a program was stopped while it wrote it. It stays as it is.
 * - "over": the database was closed, somebody else changed the file, or SQLite's program broke. Open it again.
 */
export type DatabaseProblem = "damaged" | "journal" | "full" | "not saved" | "too long" | "too much" | "refused" | "over";

/** What everything of `leafpeek.database` throws. Its `message` is for you, and `kind` is for your plugin to decide by. It is a type alone and no class, so `instanceof` does not work with it. */
export interface DatabaseError extends Error {
  readonly kind: DatabaseProblem;
}

/** An open database. `ask`, `change`, `run` and `whole` answer at once; the others give a promise. */
export interface Database {
  /** One statement that only reads: an object for each row. `db.ask("select id, world from visits where start > ?", [10])` */
  ask<Row extends object = DatabaseRow>(sql: string, values?: readonly DatabaseValue[]): Row[];
  /** One statement that changes something: how many rows it changed, and the number of the last new row. That is null where the number is above Number.MAX_SAFE_INTEGER. */
  change(sql: string, values?: readonly DatabaseValue[]): { changed: number; last: number | null };
  /** One or more statements without values, such as those that make the tables. All of them are done, or none. */
  run(sql: string): void;
  /**
   * All changes that the function makes are kept, or none when it throws. Gives what the function gives. The function cannot be `async`, and no `whole` stands within another.
   *
   * After "full", "too long" and "too much" all of it is taken back, also where the function caught the error.
   */
  whole<Given>(does: () => Given): Given;
  /** Is kept once LeafPeek has all changes made before this call, so that they outlast the plugin. The browser's storage has them about a second later. It fails when LeafPeek did not take them. */
  saved(): Promise<void>;
  /** Hands over what LeafPeek does not have yet, and closes. It closes also when that fails: then the promise fails, and those changes are lost. */
  close(): Promise<void>;
  /** Bytes that it has now. */
  readonly size: number;
  /** Bytes that it may have, as far as is known now. */
  readonly most: number;
}

/** The plugin's database. The manifest has to say `database: true`. */
export interface PluginDatabases {
  /**
   * Opens a database, and makes it when there is none. The name is one of a file and ends in ".sqlite3". One is open at a time.
   *
   * The whole file is checked first, which takes a while with many records. So open it while the plugin starts: it has 60 seconds then, and 10 later.
   */
  open(name: string): Promise<Database>;
}
