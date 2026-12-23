// The page's side of LeafPeek's reader: starts its worker, hands it a share, and is the `Connection` for the library's pages (docs/displays.md,
// "LeafPeek's reader in a page of your own").
import type { Connection, ConnectionState, SendAnswer, Snapshot } from "../connection/connection.js";
import type { Share } from "../share/share.js";
import type { FromReader, Keeping, Loading, Look, Slow, ToReader } from "./messages.js";

export interface ReaderState {
  /** `failed`: it cannot go on, and `why` says so. `ended`: by `end()`. Make a new reader after either. */
  stage: "loading" | "ready" | "failed" | "ended";
  /** What is being loaded. */
  loading: Loading;
  why: string | null;
  /** Whether a share is being read, or waits for the reader to be loaded. */
  sharing: boolean;
  /** Null for a reader made without `keep`. */
  keeping: Keeping | null;
  /** The last look at the shared window, also after the share; null before the first. */
  look: Look | null;
}

export interface ReaderOptions {
  /** Reads the pictures and starts no plugin until `begin()`, so that the player can first see whether the game is read well. */
  checking?: boolean;
  /** The part of the browser's storage that is this player's: a name that the site chooses, the same for the same player and another one for every other. No two readers of a browser that
   * name the same part run at once. The second one waits, and `current().keeping` says so. */
  keep?: string;
}

export const NOT_RUNNING = "LeafPeek is not running.";
export const STILL_LOADING = "LeafPeek is still loading.";

export const NOT_CHECKING = "LeafPeek is not checking.";
const MOST_LINES = 2000, LONGEST_LINE = 2000; // of the log that is kept; the second in characters

/** What to tell a player whose computer is slow. */
export const SLOW: Readonly<Record<Slow, string>> = {
  fewer: "This computer reads fewer pictures, so some gain messages can be missed.",
  "too slow": "This computer is too slow to read the game in the browser.",
};

/** What the page needs of a share of the share kit. */
export type ReadShare = Pick<Share, "pictures" | "browser" | "ended" | "stop">;

class Told {
  private readonly listeners = new Set<() => void>();

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  };

  tell(): void {
    for (const listener of [...this.listeners]) listener();
  }

  clear(): void {
    this.listeners.clear();
  }
}

export class BrowserReader {
  /** For the library's `App`. Closing it ends the reader. */
  readonly connection: Connection;
  private readonly worker: Worker;
  private state: ReaderState = { stage: "loading", loading: "python", why: null, sharing: false, keeping: null, look: null };
  private snapshot: Snapshot = { view: null, state: "not_shared", failures: 0 };
  private newest: unknown = null; // the newest view, also while no share has begun and the pages do not get it
  private shared = false; // whether a share was ever handed over
  private readonly changes = new Told();
  private readonly views = new Told();
  private readonly asked = new Map<number, (answer: SendAnswer) => void>();
  private asks = 0;
  private heard = 0; // when the reader last said something
  private log: string[] = [];
  private checking: boolean; // until `begin`
  private over: ((error: string | null) => void) | null = null; // settles the `read` under way

  /** `address` is that of `worker.js` among the reader's files, on the page's own site. It begins to load at once. `make` is for tests. */
  constructor(address: string, { checking = false, keep }: ReaderOptions = {}, make = (from: string): Worker => new Worker(from, { type: "module", name: "LeafPeek" })) {
    this.connection = {
      current: () => this.snapshot, subscribe: this.views.subscribe, send: (message) => this.send(message),
      close: () => {
        this.end();
        this.views.clear();
      },
    };
    this.checking = checking;
    if (keep !== undefined) this.state = { ...this.state, keeping: { state: "opening" } };
    this.worker = make(address);
    this.worker.onmessage = ({ data }: MessageEvent<FromReader>) => this.hear(data);
    this.worker.onerror = (event) => this.stop("failed", event.message || `${address} could not be loaded.`);
    this.post({ type: "load", checking, ...(keep !== undefined && { keep }) });
    if (typeof document !== "undefined") {
      document.addEventListener("visibilitychange", this.tellHidden);
      this.tellHidden();
    }
  }

  current(): ReaderState {
    return this.state;
  }

  /** Calls `listener` after each change of `current()`, which is after each look too; gives back a function that stops it. */
  readonly subscribe = (listener: () => void): (() => void) => this.changes.subscribe(listener);

  /** Reads a share, also one that began while the reader still loads. Settled once the share has ended **and** nothing of it is read any more: with
   * null, or with what went wrong. The share is stopped whenever its reading is over, whatever ended it. One at a time: another one is stopped and refused. */
  async read(share: ReadShare): Promise<string | null> {
    if (!this.runs() || this.state.sharing) {
      share.stop();
      throw new Error(this.runs() ? "LeafPeek already reads a share." : NOT_RUNNING);
    }
    try {
      this.post({ type: "share", pictures: share.pictures, browser: share.browser }, [share.pictures]);
    } catch (error) {
      share.stop();
      throw error;
    }
    const over = new Promise<string | null>((settle) => (this.over = settle));
    this.shared = true;
    this.heard = performance.now();
    this.set({ sharing: true, look: null });
    this.show();
    const error = await over;
    share.stop();
    await share.ended;
    return error;
  }

  /** Ends the checking: the plugins start, or do so as soon as the reader is loaded. Throws for a reader that was not made with `checking`, has begun, or runs no more. */
  begin(): void {
    if (!this.runs()) throw new Error(NOT_RUNNING);
    if (!this.checking) throw new Error(NOT_CHECKING);
    this.checking = false;
    this.post({ type: "begin" });
  }

  /** The log: the last 2,000 lines that the reader wrote into the browser's console, each cut at 2,000 characters. Also after its end. They can hold values read from the game. */
  lines(): string[] {
    return [...this.log];
  }

  /** For how many milliseconds the reader has said nothing although it should: it speaks after each look, at least about once a second. 0 while it is
   * loading and while nothing is shared. A long silence means that it hangs, or that the browser has put it to sleep. Only the player should end it for that. */
  silent(): number {
    return this.state.stage === "ready" && this.state.sharing ? performance.now() - this.heard : 0;
  }

  /** Ends the reader at once, with all it holds. A share that it reads is stopped. */
  end(): void {
    this.stop("ended", null);
  }

  private runs(): boolean {
    return this.state.stage === "loading" || this.state.stage === "ready";
  }

  private send(message: unknown): Promise<SendAnswer> {
    if (this.state.stage !== "ready") return Promise.resolve({ taken: false, reason: this.runs() ? STILL_LOADING : NOT_RUNNING });
    const ask = (this.asks += 1);
    return new Promise((settle) => {
      this.post({ type: "send", ask, message }); // throws for what cannot be sent, which no answer can follow
      this.asked.set(ask, settle);
    });
  }

  private hear(message: FromReader): void {
    if (!this.runs()) return;
    this.heard = performance.now();
    switch (message.type) {
      case "loading":
        this.set({ loading: message.part });
        break;
      case "keeping": {
        const { type: _, ...keeping } = message;
        this.set({ keeping });
        break;
      }
      case "ready":
        this.set({ stage: "ready" });
        this.show();
        break;
      case "view":
        this.newest = JSON.parse(message.view);
        this.show();
        break;
      case "answer":
        this.asked.get(message.ask)?.(message.reason === null ? { taken: true } : { taken: false, reason: message.reason });
        this.asked.delete(message.ask);
        break;
      case "look": {
        const { type: _, ...look } = message;
        this.set({ look });
        break;
      }
      case "line":
        this.log = [...this.log, ...message.text.split("\n").map((line) => line.slice(0, LONGEST_LINE))].slice(-MOST_LINES);
        break;
      case "ended":
        this.finish(message.error);
        break;
      case "failed":
        this.stop("failed", message.why);
    }
  }

  private stop(stage: "failed" | "ended", why: string | null): void {
    if (!this.runs()) return;
    this.worker.terminate();
    if (typeof document !== "undefined") document.removeEventListener("visibilitychange", this.tellHidden);
    this.set({ stage, why });
    for (const settle of this.asked.values()) settle({ taken: false, reason: NOT_RUNNING });
    this.asked.clear();
    this.finish(why);
    this.show();
  }

  private finish(error: string | null): void {
    this.over?.(error);
    this.over = null;
    this.set({ sharing: false });
  }

  /** The pages get the view from the first share on, and keep it after its end: the values grow old in it by themselves. */
  private show(): void {
    const state: ConnectionState = !this.runs() ? "lost" : !this.shared ? "not_shared" : this.state.stage === "ready" && this.newest !== null ? "connected" : "connecting";
    const view = this.shared ? this.newest : null;
    if (state === this.snapshot.state && view === this.snapshot.view) return;
    this.snapshot = { view, state, failures: 0 };
    this.views.tell();
  }

  private set(change: Partial<ReaderState>): void {
    this.state = { ...this.state, ...change };
    this.changes.tell();
  }

  private readonly tellHidden = (): void => this.post({ type: "hidden", hidden: document.hidden });

  private post(message: ToReader, handedOver: Transferable[] = []): void {
    this.worker.postMessage(message, handedOver);
  }
}
