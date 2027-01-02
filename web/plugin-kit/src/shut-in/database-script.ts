// What does a plugin's database, as a script of its own: it stands before the kit's in the worker of a plugin whose manifest says `database: true`, and no other plugin loads it. It hands itself to the kit by one name of the worker's scope,
// which the kit takes away before the plugin's file is loaded. Whatever it uses of the browser it has taken by then too (database-program.ts).
import { DatabasesOfPlugin } from "../database.js";
import type { DatabasePlace } from "../database-place.js";
import type { Databases, ForDatabases } from "../no-databases.js";

/** Makes what the kit asks for (`Around.databases`), for databases that lie there. */
export type DatabaseScript = (place: DatabasePlace) => (needs: ForDatabases) => Databases;

const script: DatabaseScript = (place) => (needs) => new DatabasesOfPlugin({ ...needs, place });
(globalThis as { leafpeekDatabases?: DatabaseScript }).leafpeekDatabases = script;
