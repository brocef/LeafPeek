// What goes from the reader to a plugin's frame, and what the reader and the guard say to each other besides the plugin's own texts.
import type { Why } from "./allowed.js";

/** What the plugin's worker gets before any message. */
export interface Given {
  /** As in the manifest. The browser names the plugin's file so in the trace of an error. */
  name: string;
  /** The plugin's file. */
  file: string;
  /** What the kit has to know of the manifest: `Manifest` in web/plugin-kit/src/manifest.ts. */
  manifest: { events: readonly string[]; reads: readonly string[] | "all"; localSettings?: readonly string[] };
  /** The texts of the tables that the manifest names, by their files' names. */
  tables: Readonly<Record<string, string>>;
  /** Bytes that the plugin's files may have together. */
  room: number;
}

/** What the frame gets, once, with the guard's end of the channel. All code comes as text: the frame may load nothing. */
export interface Handed {
  /** The guard's script. */
  guard: string;
  /** The kit's script, which starts the plugin's worker, and what that one gets. Null for a guard alone, which only shows whether a new one answers. */
  plugin: { kit: string; given: Given } | null;
}

/** From the reader to the guard, beside the texts for the plugin. */
export interface Question {
  ask: number;
}

/** From the guard to the reader, beside the plugin's texts. A plugin cannot say these: the guard passes on nothing of it but texts. */
export type OfGuard = { answer: number } | { ended: Why };

/** From the reader to the guard, which hands it on to the plugin's worker: what came of the last thing that the plugin wanted of its files. The text is the core's, and `bytes` are those of a file that was read. */
export interface FileAnswer {
  file: string;
  bytes?: ArrayBuffer;
}
