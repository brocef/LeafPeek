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
 * - "damaged", "journal", "not usable": only from `open()`. The file is no database that can be read; or a part of it may lie in a second file, as when a program was stopped while it wrote; or only another SQLite can use it, such as a newer
 *   one. It stays as it is.
 * - "over": the database was closed, somebody else changed the file, or SQLite's program broke. Open it again.
 */
export type DatabaseProblem = "damaged" | "journal" | "not usable" | "full" | "not saved" | "too long" | "too much" | "refused" | "over";

/** What everything of `leafpeek.database` throws. Its `message` is for you, and `kind` is for your plugin to decide by. It is a type alone and no class, so `instanceof` does not work with it. */
export interface DatabaseError extends Error {
  readonly kind: DatabaseProblem;
}

/**
 * What a function for `whole` must not give, in words that the compiler shows: `unknown` takes every function, and no function is this sentence.
 *
 * A function that gives a promise goes on after `whole` is over. Where its type hides the promise, as `() => void` and `() => any` can, `whole` itself refuses it. One of your own that hands another on to `whole` takes it in the same way: `<T>(does: (() => T) & NoPromise<T>) => db.whole(does)`.
 */
export type NoPromise<Given> = unknown extends Given ? unknown : [Extract<Given, PromiseLike<unknown>>] extends [never] ? unknown : "whole waits for nothing: its function must not be async or give a promise. Wait for what you need before you call it";

/** An open database. `ask`, `change`, `run` and `whole` answer at once; the others give a promise. */
export interface Database {
  /** One statement that only reads: an object for each row. `db.ask("select id, world from visits where start > ?", [10])` */
  ask<Row extends object = DatabaseRow>(sql: string, values?: readonly DatabaseValue[]): Row[];
  /**
   * One statement that changes something: all of it is done, or nothing when it fails. `changed`: how many rows, without those that a trigger changed. So it is 0 for a view whose trigger does the work.
   *
   * `last`: after an `insert` the number of the last new row. It is null where `changed` is 0, as by `insert or ignore` of a row that is there, and where the number is above Number.MAX_SAFE_INTEGER. After a statement that
   * added no row but changed others it says nothing: SQLite then names a row from before. So do not go by it after `update`, `delete` and `on conflict … do update`, nor with a table
   * `without rowid`, whose rows have no such number.
   */
  change(sql: string, values?: readonly DatabaseValue[]): { changed: number; last: number | null };
  /** One or more statements without values, such as those that make the tables. All of them are done, or none. */
  run(sql: string): void;
  /**
   * All changes that the function makes are kept, or none when it throws. Gives what the function gives. The function cannot be `async` or give a promise, since `whole` waits for nothing, and no `whole` stands within another.
   *
   * After "full", "too long" and "too much" all of it is taken back, also where the function caught the error.
   */
  whole<Given>(does: (() => Given) & NoPromise<Given>): Given;
  /**
   * Is kept once LeafPeek has all changes made before this call, and no later: they then outlast this plugin. It fails when LeafPeek did not take them.
   *
   * It does not say that the browser has stored them. LeafPeek does that afterwards, mostly within seconds, and the browser can refuse it. Then the page tells the player. What is not stored yet is lost when the tab is closed.
   */
  saved(): Promise<void>;
  /** Hands over what LeafPeek does not have yet, and closes. What it promises is the same as with `saved()`. It closes also when that fails: then the promise fails, and those changes are lost. */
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
