// What the kit knows of a plugin's databases. What does them (database.ts) is handed in by whoever runs the plugin: in a web page only a plugin that asks for a database loads it (shut-in/database-script.ts).
import { databaseError } from "./database-error.js";
import { own } from "./fields.js";
import type { FilesInTurn } from "./files.js";
import type { PluginDatabases } from "./own-database.js";

/** What the databases of a run need of the kit. */
export interface ForDatabases {
  files: Pick<FilesInTurn, "files" | "inTurn">;
  /** Milliseconds since 1970. */
  now(): number;
  log(line: string): void;
}

/** All databases of one run of a plugin. */
export interface Databases {
  databases: PluginDatabases;
  /** Whether the kit has this file open, or is about to. */
  isOpen(name: string): boolean;
  /** The plugin ends: hands over what is left. */
  end(): Promise<void>;
}

/** For a plugin whose manifest does not say that it keeps a database. */
export const NO_DATABASES: Databases = {
  databases: own<PluginDatabases>("leafpeek.database", {
    open: async () => { throw databaseError("refused", 'leafpeek.database.open: the manifest does not say that the plugin keeps a database. Add the line "database: true" to it'); },
  }),
  isOpen: () => false,
  end: async () => undefined,
};
