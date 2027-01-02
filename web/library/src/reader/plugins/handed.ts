// What goes from the reader to a plugin's frame, and what the reader and the guard say to each other besides the plugin's own texts.
import type { Why } from "./allowed.js";

/** What the plugin's worker gets before any message. */
export interface Given {
  /** As in the manifest. The browser names the plugin's file so in the trace of an error. */
  name: string;
  /** The plugin's file. */
  file: string;
  /** What the kit has to know of the manifest: `Manifest` in web/plugin-kit/src/manifest.ts. */
  manifest: { events: readonly string[]; reads: readonly string[] | "all"; localSettings?: readonly string[]; database?: true };
  /** The tables that the manifest names, by their files' names: the bytes of their texts (`bytesOf`). */
  tables: Readonly<Record<string, ArrayBuffer>>;
  /** SQLite's program, for a plugin whose manifest says `database: true` alone. */
  store?: ArrayBuffer;
  /** Bytes that the plugin's files may have together. */
  room: number;
  /** The most bytes with which its first write may have room. */
  most?: number;
}

/** What the frame gets, once, with the guard's end of the channel. All code comes with it: the frame may load nothing. */
export interface Handed {
  /** The guard's script. */
  guard: string;
  /** The kit's script as the bytes of its text (`bytesOf`), which starts the plugin's worker, and what that one gets. Before it stands the script of the databases, for a plugin that keeps one. Null for a guard alone, which only shows whether a new one answers. */
  plugin: { kit: ArrayBuffer; given: Given } | null;
}

/** The large ones of what a plugin gets. Whoever passes them on hands them over by this list, so that they are moved and not copied. As texts the reader's page, the frame, the guard and the plugin each kept a copy, and the browser one more
 * for each message, for as long as they lived: some 5 MB for the item table. */
export const bytesOf = (plugin: Handed["plugin"]): ArrayBuffer[] => (plugin ? [plugin.kit, ...largeIn(plugin.given)] : []);
export const largeIn = ({ tables, store }: Given): ArrayBuffer[] => [...Object.values(tables), ...(store ? [store] : [])];

/** From the reader to the guard, beside the texts for the plugin. */
export interface Question {
  ask: number;
}

/** From the reader to the guard: the bytes that it held back may come. */
export interface HandOver {
  hand_over: true;
}

/** From the guard to the reader, beside the plugin's texts. A plugin cannot say these: the guard passes on nothing of it but texts, and the bytes that they announced.
 * `holds`: the text of a write for whose bytes there may be no room. They stay with the guard until the reader says that they may come, and then they are `held`. */
export type OfGuard = { answer: number } | { ended: Why } | { holds: string } | { held: ArrayBuffer };

/** From the reader to the guard, which hands it on to the plugin's worker: what came of the last thing that the plugin wanted of its files. The text is the core's, and `bytes` are those of a file that was read. */
export interface FileAnswer {
  file: string;
  bytes?: ArrayBuffer;
  /** The most bytes with which the next write may have room. */
  most?: number;
}
