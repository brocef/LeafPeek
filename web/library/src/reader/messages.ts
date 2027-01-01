// What a page and LeafPeek's reader in its worker say to each other. A page uses `BrowserReader` (reader.ts), which speaks them for it.
import type { Surface } from "../share/share.js";
import type { TakenPixels } from "./covering.js";
import type { OfFrame } from "./plugins/frames.js";
import type { Handed } from "./plugins/handed.js";
import type { PluginAnswer, PluginAsk } from "./plugins/loading.js";

/** What is loading: first the worker itself, which then tells that LeafPeek's program is. */
export type Loading = "worker" | "leafpeek";

/** How a computer is too slow, once it was so for a minute (pace.ts). */
export type Slow = "fewer" | "too slow";

/** One look at the shared window. */
export interface Look {
  /** Of the picture, its window's title bar included. */
  width: number;
  height: number;
  /** Milliseconds for everything that was done for it: fetching its pixels, reading them, the plugins. */
  took: number;
  /** New pictures read each second, over the last 10. */
  perSecond: number;
  /** The window did not change, so its last picture was given once more. */
  again: boolean;
  slow: Slow | null;
  /** Why the newest picture was not read, or null. */
  problem: string | null;
}

/** Why the reader gives no picture. `cancelled`: by the page, or another picture was asked for. `share over`: nothing is shared, or not any more. `not a window`: only of a window alone is it certain that no
 * other program lies over the game. `none`: no picture came yet, or the newest was refused or not read to its end, or LeafPeek could not look for its panels. */
export type NoPicture = "cancelled" | "share over" | "not a window" | "none";

/** Something that has no room left and is held back, while everything else is saved. What was kept of it last stays, whole.
 * `databases`: the records of one of LeafPeek's own plugins, or without a plugin large files of LeafPeek itself. `from files`: all that a plugin from a file has. `pictures`: new small pictures of items. */
export interface HeldBack {
  what: "databases" | "from files" | "pictures";
  /** The plugin's name, or null for LeafPeek itself. */
  plugin: string | null;
}

/** How it stands with what the reader keeps in the browser. */
export interface Keeping {
  /** `opening`: it waits for the lock, or loads. `elsewhere`: another reader has the part, and this one waits on. With `waits`: `waiting` until `take`, then `asking` the other reader to let go, and
   * `unanswered` when it has not done so for 10 seconds, after which this one waits on too. `newer`: what is there is from a newer LeafPeek, and `damaged`: files
   * could not be read; both wait for `goOn`, and nothing is changed until then. `on`: all is well. `failing`: the last save failed, and is tried again. `full`: it is too much. `off`: nothing is kept. */
  state: "opening" | "elsewhere" | "waiting" | "asking" | "unanswered" | "newer" | "damaged" | "on" | "failing" | "full" | "off";
  /** In words, in `failing`, `full` and `off`. */
  why: string | null;
  /** The files that could not be read, in `damaged`. */
  lost: string[];
  /** In `damaged`, what is known of the other copy that the browser has of everything. An older one that is whole: when it was saved and when the newest one was, in milliseconds since 1970, and which of the lost files
   * it has. `did not open`: the lost files may be whole there, but nobody could look. Null: nothing that could help is known, and so in every other state. */
  other: { savedAt: number; newest: number; has: string[] } | "did not open" | null;
  /** Nothing was there, and nothing has been saved since. */
  empty: boolean;
  /** What gets nothing new for want of room. All else is saved, so `state` can be `on` meanwhile. It is saved again by itself once there is room. */
  heldBack: HeldBack[];
  /** How much of LeafPeek's own is kept, once all but `heldBack` is saved; what plugins from files keep has a room of its own and is not counted. In `full`, how much there is to keep. In `damaged`, how many files there were, whosever they are. */
  files: number;
  bytes: number;
  /** When the newest save was made, in milliseconds since 1970: everything up to then is safe. Null before the first. */
  savedAt: number | null;
}

/** Why a plugin did not get what a page handed over. `not running`: no plugin of this name runs, or LeafPeek itself does not, so it can be tried again later. `names`: the plugin is from a file and gets nothing from a page,
 * since other players' names may be in it. That does not change while this plugin is there. */
export type NotHanded = "not running" | "names";

export type ToReader =
  /** With `checking`, no plugin starts before `begin`. With `keep`, LeafPeek's files are kept in that part of the browser's storage, and no two readers of a browser that name the same part run at once. With `waits`, the part
   * is asked for only after `take`. With `looking`, LeafPeek shows what is kept, and of its plugins only those run that are of use without a game. */
  | { type: "load"; checking: boolean; keep?: string; waits?: true; looking?: true }
  /** Asks whoever has the part to let it go, as soon as LeafPeek is loaded. */
  | { type: "take" }
  /** The answer to the reader's `marked`: `marked` of `ReaderOptions` as it is at that moment. */
  | { type: "marked"; is: boolean | undefined }
  | { type: "begin" }
  /** The player's answer, while `keeping` is `newer` or `damaged`. `the older copy` does nothing where `other` tells of none. */
  | { type: "go_on"; answer: "without the lost files" | "the older copy" | "keep nothing" }
  /** LeafPeek ends: each plugin saves, and then the reader does. */
  | { type: "finish" }
  /** `surface` as the share says it when it is handed over. A share of the page's own may leave it out. */
  | { type: "share"; pictures: ReadableStream<VideoFrame>; browser: string; surface?: Surface }
  | { type: "send"; ask: number; message: unknown }
  /** Something for a plugin to show, as JSON text of at most 4,000 bytes. The answer comes as `handed`. */
  | { type: "hand"; ask: number; plugin: string; data: string }
  /** Asks something about plugins from files. The answer comes as `plugins`. */
  | { type: "plugins"; ask: number; asks: PluginAsk }
  /** Asks for a picture without the names that LeafPeek knows the place of, so many seconds from now. One at a time: a new one ends the one before. */
  | { type: "picture"; ask: number; seconds: number }
  /** The page does not want that picture any more. */
  | { type: "no_picture"; ask: number }
  /** What became of the frame of a plugin, by the number of its `start_plugin`. */
  | { type: "plugin_frame"; id: number; is: OfFrame }
  | { type: "hidden"; hidden: boolean };

export type FromReader =
  | { type: "loading"; part: Loading }
  | ({ type: "keeping" } & Keeping)
  /** Is the page's mark there? It waits 3 seconds for the answer. */
  | { type: "marked" }
  | { type: "ready" }
  /** LeafPeek broke off, and goes on from what it had written (broke.ts). */
  | { type: "restarted" }
  /** Another reader asks for the part. This one does what `finish` does, and says how it went in the same way. */
  | { type: "leaving" }
  /** The answer to `finish`: null when all is saved and the lock is free, else why it could not be saved. LeafPeek has ended either way, and `finish` tries the saving once more.
   * `BROKE_AT_ITS_END` (broke.ts) when LeafPeek broke while it closed: what could be saved is saved and the lock is free, and `finish` answers null then. */
  | { type: "finished"; why: string | null }
  /** The view as JSON text, only when it changed. */
  | { type: "view"; view: string }
  /** `reason` is null when the host took the message. */
  | { type: "answer"; ask: number; reason: string | null }
  /** The answer to `plugins`. The view that shows what changed comes after it. */
  | { type: "plugins"; ask: number; answer: PluginAnswer }
  /** The answer to `hand`: null when the plugin has it. */
  | { type: "handed"; ask: number; why: NotHanded | null }
  | ({ type: "look" } & Look)
  /** The answer to `picture`, and the only message that holds pixels. The view and the look that belong to it were told just before. */
  | { type: "picture"; ask: number; picture: TakenPixels }
  | { type: "picture"; ask: number; picture: null; why: NoPicture }
  /** What was written into the worker's console, by the function `how`. */
  | { type: "line"; how: "log" | "warn" | "error"; text: string }
  /** The share's pictures are over, and none is being read any more. */
  | { type: "ended"; error: string | null }
  /** Starts a plugin in a frame of its own, and hands it all this with its end of the channel. The page keeps nothing of either. */
  | { type: "start_plugin"; id: number; handed: Handed; port: MessagePort }
  | { type: "end_plugin"; id: number }
  | { type: "failed"; why: string };
