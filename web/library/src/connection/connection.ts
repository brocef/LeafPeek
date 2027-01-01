// The Connection seam: everything a page knows about where views come from. The local app polls LeafPeek's host
// (PollingConnection); a program of your own can write another, over a WebSocket say. Nothing in the library depends on which it gets.

/** `not_shared`: the connection works, and there is nothing to show because no game is shared. It is for an app in which somebody first has to
 * share one; `PollingConnection` never gives it. Of a `view` held beside it only the plugins are drawn whose
 * entry says `without_game`, as in that of a reader with `looking`. */
export type ConnectionState = "connecting" | "connected" | "reconnecting" | "lost" | "not_shared";

/** What a connection holds now. The same object is given until something in it changes. */
export interface Snapshot {
  /** The newest view as parsed JSON, or null before the first. Reading each plugin with `read` is the page's job. */
  view: unknown;
  state: ConnectionState;
  /** Failed tries in a row. */
  failures: number;
}

export type SendAnswer = { taken: true } | { taken: false; reason: string };

export interface Connection {
  current(): Snapshot;
  /** Calls `listener` after each change of `current()`; gives back a function that stops it (as useSyncExternalStore needs). */
  subscribe(listener: () => void): () => void;
  /** Sends a message (a click, an input, a page) to the host, which takes it or refuses it with its reason. */
  send(message: unknown): Promise<SendAnswer>;
  /** Stops every request and timer. */
  close(): void;
}
