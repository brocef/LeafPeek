// Plugins from files, for a page: `reader.plugins` of a BrowserReader. The library's page "Manage plugins" is built on it (../../pages/ManagePlugins.tsx), and a page of somebody else's can build its own.
import type { ReaderState } from "../reader.js";
import type { PluginAnswer, PluginAsk, PluginAsks, PluginFile, PluginKept } from "./loading.js";

/** Bytes of a file that go to LeafPeek. It takes at most 2,000,000 and says so of a larger one, so more need not even be read. */
const READ_AT_MOST = 2_000_001;

const NOT_RUNNING = "LeafPeek is not running.";
const LOADING = "LeafPeek is still loading.";
const ELSEWHERE = "LeafPeek is open in another tab of this browser. Load and change your plugins there, or close that tab.";
const WAITS = "LeafPeek waits for your answer about what this browser has kept.";
const LEAVING = "LeafPeek is closing here.";
const UNREADABLE = "The browser could not read the file. It may have been moved, renamed or changed. Choose it once more.";

/** What came of it, or why nothing did, in words for the player. */
export type Answered<What> = { answer: What } | { why: string };

/** A file that was looked at. None of its code has run. */
export interface LookedAt {
  file: PluginFile;
  bytes: ArrayBuffer;
}

export interface FromFilesState {
  /** Why nothing can be asked now, in words for the player, or null when it can. */
  waits: string | null;
  /** What is loaded is there at the next visit. False for a reader made without `keep`, and when the browser keeps nothing. */
  lasts: boolean;
}

export type PluginList = PluginAsks["list"]["answer"];

/** Nothing here ever fails: a refusal is an answer. */
export interface PluginsFromFiles {
  current(): FromFilesState;
  /** Calls `listener` when `current()` or anything in `list()` may be another. Gives back a function that stops it. */
  subscribe(listener: () => void): () => void;
  /** All that are kept, and LeafPeek's own. */
  list(): Promise<Answered<PluginList>>;
  /** What a file holds. Nothing of it runs, and nothing is changed. */
  look(file: Blob): Promise<Answered<LookedAt>>;
  /** Loads a file that was looked at. **This counts as the player's leave for all of `looked.file.new`,** so show them each of those first.
   * @param copy with what LeafPeek's own plugin of that name has kept. Only where `looked.file.copy` */
  load(looked: LookedAt, copy: boolean): Promise<Answered<null>>;
  /** Starts one that is kept and does not run. **This counts as the player's leave for all of `plugin.asks`.** */
  start(plugin: Pick<PluginKept, "name" | "asks">): Promise<Answered<null>>;
  /** LeafPeek's own runs again in the place of this one, which keeps what it has. */
  goBack(name: string): Promise<Answered<null>>;
  /** @param data with all that it has kept. That cannot be undone, so ask the player once more */
  remove(name: string, data: boolean): Promise<Answered<null>>;
}

function stateOf({ stage, keeping, leaving }: ReaderState): FromFilesState {
  const keeps = keeping?.state;
  const waits = stage === "failed" || stage === "ended" ? NOT_RUNNING : leaving ? LEAVING : stage === "ready" ? null : keeps === "newer" || keeps === "damaged" ? WAITS
    : keeps === "elsewhere" || keeps === "waiting" || keeps === "asking" || keeps === "unanswered" ? ELSEWHERE : LOADING;
  return { waits, lasts: keeping !== null && keeps !== "off" };
}

/** What a page's list shows of the plugins in a view. The numbers and drawings that change with each look are not in it. */
function shownOf(view: unknown): string {
  const { plugins } = (view ?? {}) as { plugins?: Record<string, unknown>[] };
  return JSON.stringify((plugins ?? []).map(({ name, title, from, on, problem, starting, takes }) => [name, title, from, on, problem, starting, takes]));
}

/** The page's side of the messages `plugins`. */
export class FromFiles implements PluginsFromFiles {
  private readonly listeners = new Set<() => void>();
  private readonly asked = new Map<number, (answer: PluginAnswer) => void>();
  private asks = 0;
  private state: FromFilesState;
  private shown = "";

  /** @param post sends the worker what is asked, with a number that comes back with the answer */
  constructor(reader: ReaderState, private readonly post: (ask: number, asks: PluginAsk) => void) {
    this.state = stateOf(reader);
  }

  current(): FromFilesState {
    return this.state;
  }

  subscribe(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  }

  list(): Promise<Answered<PluginList>> {
    return this.ask({ does: "list" });
  }

  async look(file: Blob): Promise<Answered<LookedAt>> {
    let bytes: ArrayBuffer;
    try {
      bytes = await file.slice(0, READ_AT_MOST).arrayBuffer();
    } catch {
      return { why: UNREADABLE };
    }
    const found = await this.ask({ does: "look", file: bytes });
    return "why" in found ? found : { answer: { file: found.answer, bytes } };
  }

  load({ file, bytes }: LookedAt, copy: boolean): Promise<Answered<null>> {
    return this.ask({ does: "load", file: bytes, checksum: file.checksum, agreed: file.new, copy });
  }

  start({ name, asks }: Pick<PluginKept, "name" | "asks">): Promise<Answered<null>> {
    return this.ask({ does: "start", name, agreed: asks });
  }

  goBack(name: string): Promise<Answered<null>> {
    return this.ask({ does: "go_back", name });
  }

  remove(name: string, data: boolean): Promise<Answered<null>> {
    return this.ask({ does: "remove", name, data });
  }

  /** The reader's part: an answer of the worker's. */
  heard(ask: number, answer: PluginAnswer): void {
    const settle = this.asked.get(ask);
    this.asked.delete(ask);
    settle?.(answer);
  }

  /** The reader's part: a new view, also one that the pages do not get yet. */
  viewed(view: unknown): void {
    const shown = shownOf(view);
    if (shown === this.shown) return;
    this.shown = shown;
    this.tell();
  }

  /** The reader's part: its state is another. Once it does not run any more, whoever waits is told so. */
  changed(reader: ReaderState): void {
    const { waits, lasts } = stateOf(reader);
    if (waits === this.state.waits && lasts === this.state.lasts) return;
    this.state = { waits, lasts };
    if (waits === NOT_RUNNING) for (const ask of [...this.asked.keys()]) this.heard(ask, { why: NOT_RUNNING });
    this.tell();
  }

  private ask<Asked extends PluginAsk>(asks: Asked): Promise<Answered<PluginAsks[Asked["does"]]["answer"]>> {
    if (this.state.waits !== null) return Promise.resolve({ why: this.state.waits });
    const ask = (this.asks += 1);
    return new Promise((settle) => {
      this.asked.set(ask, settle as (answer: PluginAnswer) => void);
      this.post(ask, asks);
    });
  }

  private tell(): void {
    for (const listener of [...this.listeners]) listener();
  }
}
