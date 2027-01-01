// The page's side of LeafPeek's reader: starts its worker, hands it a share, and is the `Connection` for the library's pages (docs/displays.md,
// "LeafPeek's reader in a page of your own").
import type { Connection, ConnectionState, SendAnswer, Snapshot } from "../connection/connection.js";
import type { Share } from "../share/share.js";
import { RESTARTED, RESTARTS } from "./broke.js";
import { type Answer, OPENING } from "./keeping.js";
import type { TakenPixels } from "./covering.js";
import type { FromReader, Keeping, Loading, Look, NoPicture, NotHanded, Slow, ToReader } from "./messages.js";
import { Frames } from "./plugins/frames.js";
import { FromFiles, type PluginsFromFiles } from "./plugins/from-files.js";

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
  /** Another reader has asked for the part. This one reads nothing any more, saves, and ends once all is safe. `finish()` says how that goes, and tries once more after a failure. */
  leaving: boolean;
  /** The last look at the shared window, also after the share; null before the first. */
  look: Look | null;
  /** LeafPeek had a fault within the last 5 minutes and has started again by itself. The view then has a notice of it for the player, before its own. */
  restarted: boolean;
}

export interface ReaderOptions {
  /** Reads the pictures and starts no plugin until `begin()`, so that the player can first see whether the game is read well. */
  checking?: boolean;
  /** Keeps LeafPeek's files in the browser from now on: settings, and what plugins store. This is the name of the player's part there, which the site chooses: the same for the same player, and another
   * one for every other. No two readers of a browser that name the same part run at once. `current().keeping` says how it goes. */
  keep?: string;
  /** With `keep`: loads, and leaves the part to whichever reader has it until `take()`. */
  waits?: true;
  /** Shows what is kept under `keep` and never takes a share: for a page on which no game is shared. Of LeafPeek's plugins only those run whose entry in the view says `without_game`, and none from a file. The connection goes on
   * saying `not_shared`, with a view beside it, and the library's `App` draws the pages of those plugins. It has the part like any other reader, so end it with `finish()` before or while another one takes over. Not together
   * with `checking` or `waits`. */
  looking?: true;
  /** With `keep`: says whether the page has a mark of its own now that something is kept under that name, set once `savedAt` was told and taken away when the data are deleted; undefined when it cannot be read.
   * Leave it out when the page has no such mark. The reader asks only when one of its two copies is gone. False lets it tell data that a page of before 2026-12-24 deleted, in one copy only, from a damage. */
  marked?: () => boolean | undefined;
}

export const NOT_RUNNING = "LeafPeek is not running.";
export const STILL_LOADING = "LeafPeek is still loading.";

export const NOT_CHECKING = "LeafPeek is not checking.";
export const NOT_WAITING = "LeafPeek does not wait to take over.";
export const ONLY_LOOKS = "This LeafPeek only looks at what is kept.";
const MOST_LINES = 2000, LONGEST_LINE = 2000; // of the log that is kept; the second in characters

const MOST_HANDED = 4000; // bytes, as rust/host/src/driven/mod.rs has it too

const LATE = 10_000; // milliseconds after a picture is due, in which its answer has to come

/** A picture of the game for somebody else, with what LeafPeek read of the same moment. */
export interface TakenPicture extends TakenPixels {
  taken: true;
  /** The newest view, as JSON gives it, and the last look: both of the picture itself. */
  view: unknown;
  look: Look | null;
}

/** `late`: no answer within 10 seconds after the picture was due. `not running`: the reader has failed or ended. */
export type PictureAnswer = TakenPicture | { taken: false; why: NoPicture | "late" | "not running" };

export interface PictureWish {
  /** Seconds from now, 0 without it. */
  after?: number;
  /** Ends the countdown, and drops a picture that is on its way. */
  signal?: AbortSignal;
}

/** What to tell a player whose computer is slow. */
export const SLOW: Readonly<Record<Slow, string>> = {
  fewer: "This computer reads fewer pictures, so some gain messages can be missed.",
  "too slow": "This computer is too slow to read the game in the browser.",
};

/** What the page needs of a share of the share kit. Without `source`, the view says that the kind of share is not known (`share`), and an overlay then draws nothing on the game. */
export type ReadShare = Pick<Share, "pictures" | "browser" | "ended" | "stop"> & Partial<Pick<Share, "source">>;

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
  /** Plugins that the player loads from files. Give it to the library's `App` as `plugins`, and its page for them is there. */
  readonly plugins: PluginsFromFiles;
  private readonly fromFiles: FromFiles;
  private readonly worker: Worker;
  private frames: Frames | null = null; // from the first plugin on that runs shut in
  private readonly address: string;
  private state: ReaderState = { stage: "loading", loading: "worker", why: null, sharing: false, keeping: null, leaving: false, look: null, restarted: false };
  private snapshot: Snapshot = { view: null, state: "not_shared", failures: 0 };
  private newest: unknown = null; // the newest view, also while no share has begun and the pages do not get it
  private shown: unknown = null; // the same, with what the reader itself has to tell
  private restartedAt = 0;
  private forgets: ReturnType<typeof setTimeout> | undefined; // takes the sentence after a fault away where no look does
  private shared = false; // whether a share was ever handed over
  private readonly changes = new Told();
  private readonly views = new Told();
  private readonly asked = new Map<number, (answer: SendAnswer) => void>();
  private asks = 0;
  private readonly wanted = new Map<number, { due: number; settle: (answer: PictureAnswer) => void }>(); // the pictures that were asked for
  private readonly handed = new Map<number, (why: NotHanded | null) => void>();
  private pending = false; // a `finish` waits for its answer
  private heard = 0; // when the reader last said something
  private log: string[] = [];
  private readonly marked: () => boolean | undefined;
  private checking: boolean; // until `begin`
  private waits: boolean; // until `take`
  private readonly looking: boolean;
  private ending: { answer: Promise<string | null>; settle: (why: string | null) => void } | null = null; // the last `finish`
  private over: ((error: string | null) => void) | null = null; // settles the `read` under way

  /** `address` is that of `worker.js` among the reader's files, on the page's own site. It begins to load at once. `make` is for tests. */
  constructor(address: string, { checking = false, keep, marked = () => undefined, waits, looking }: ReaderOptions = {}, make = (from: string): Worker => new Worker(from, { type: "module", name: "LeafPeek" })) {
    if (looking && (checking || waits)) throw new Error("A reader with `looking` has neither `checking` nor `waits`.");
    this.connection = {
      current: () => this.snapshot, subscribe: this.views.subscribe, send: (message) => this.send(message),
      close: () => {
        this.end();
        this.views.clear();
      },
    };
    this.address = address;
    this.checking = checking;
    this.marked = marked;
    this.waits = waits ?? false;
    this.looking = looking ?? false;
    if (keep !== undefined) this.state = { ...this.state, keeping: waits ? { ...OPENING, state: "waiting" } : OPENING };
    this.plugins = this.fromFiles = new FromFiles(this.state, (ask, asks) => this.post({ type: "plugins", ask, asks }));
    this.worker = make(address);
    this.worker.onmessage = ({ data }: MessageEvent<FromReader>) => this.hear(data);
    this.worker.onerror = (event) => this.stop("failed", event.message || `${address} could not be loaded.`);
    this.post({ type: "load", checking, ...(keep !== undefined && { keep }), ...(waits && { waits }), ...(looking && { looking }) });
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
   * null, or with what went wrong. The share is stopped whenever its reading is over, whatever ended it. One at a time: another one is stopped and refused. So is any at a reader with `looking`. */
  async read(share: ReadShare): Promise<string | null> {
    if (this.looking) {
      share.stop();
      throw new Error(this.runs() ? ONLY_LOOKS : NOT_RUNNING);
    }
    if (!this.runs() || this.ending || this.state.sharing) {
      share.stop();
      throw new Error(this.runs() && !this.ending ? "LeafPeek already reads a share." : NOT_RUNNING);
    }
    try {
      const surface = share.source?.().surface;
      this.post({ type: "share", pictures: share.pictures, browser: share.browser, ...(surface && { surface }) }, [share.pictures]);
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

  /** For a reader made with `waits`: as soon as it has loaded, it asks the reader that has the part to let it go. That one saves first, and nobody takes the part by force: `keeping.state` is `asking`
   * meanwhile, and `unanswered` when nothing has come of it for 10 seconds. It goes on by itself once the part is free. Hand it the share first. Throws for a reader without `waits`, a second time, or once it runs no more. */
  take(): void {
    if (!this.runs()) throw new Error(NOT_RUNNING);
    if (!this.waits) throw new Error(NOT_WAITING);
    this.waits = false;
    this.post({ type: "take" });
  }

  /** The player's answer while `keeping.state` is `newer` or `damaged`: LeafPeek waits for it. "without the lost files" keeps the others and forgets those, and the next save overwrites the
   * other copy too, so say first what `keeping.other` tells of it. "the older copy" takes that copy as it is, and does nothing where `keeping.other` tells of none. "keep nothing" leaves everything as it is, and nothing new is kept. To look once more, end this reader and make another. */
  goOn(answer: Answer): void {
    this.post({ type: "go_on", answer });
  }

  /** Ends the share and LeafPeek, whose plugins save, then makes a last save, and ends the reader. Settled with null once everything is safe, else with the reason why not: the reader is then still
   * there with what is not saved, and `finish()` tries once more.
   * `BROKE_AT_ITS_END` is such a reason too, a sentence for the player: LeafPeek broke while it closed, all else is saved, and another tab can go on. The next `finish()` is settled with null. It has no limit of time. A page that will not wait calls `end()`. */
  finish(): Promise<string | null> {
    if (!this.runs()) return Promise.resolve(NOT_RUNNING);
    if (!this.pending) {
      this.awaitTheEnd();
      this.post({ type: "finish" });
    }
    return this.ending!.answer;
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

  /** Takes a picture of the shared window for somebody else, such as whoever looks for a fault: covered but for what LeafPeek knows to be harmless, and never without the page asking here. The countdown runs in
   * the worker, so it goes on while the page is hidden behind the game. Only of a window that is shared alone. It is always settled, and one at a time: a second call cancels the first.
   * **Nothing is sent anywhere.** A page that sends the picture must tell the player so, show it to them first, and ask them to look for names. */
  takePicture({ after = 0, signal }: PictureWish = {}): Promise<PictureAnswer> {
    if (!this.runs() || this.ending) return Promise.resolve({ taken: false, why: "not running" });
    if (!this.state.sharing) return Promise.resolve({ taken: false, why: "share over" });
    if (signal?.aborted) return Promise.resolve({ taken: false, why: "cancelled" });
    const ask = (this.asks += 1);
    return new Promise((settle) => {
      const drop = (why: "cancelled" | "late") => {
        this.post({ type: "no_picture", ask });
        this.answer(ask, { taken: false, why });
      };
      const cancel = () => drop("cancelled");
      const late = setTimeout(() => drop("late"), 1000 * after + LATE);
      signal?.addEventListener("abort", cancel);
      this.wanted.set(ask, {
        due: performance.now() + 1000 * after,
        settle: (answer) => {
          clearTimeout(late);
          signal?.removeEventListener("abort", cancel);
          settle(answer);
        },
      });
      this.post({ type: "picture", ask, seconds: after });
    });
  }

  /** Hands a plugin something to show that the page has from elsewhere: any value that JSON can hold, of at most 4,000 bytes as JSON text. The plugin draws it wherever it draws, also on an overlay. It lies in
   * memory alone: LeafPeek writes it into no log and no file, and keeps it nowhere. A plugin gets it only while it runs, so hand it over again after `begin()` and when the plugin is turned on.
   * @param answered is called once with whether the plugin has got it: null, or why not (`NotHanded`). A plugin that shows nothing because it never gets anything can so be told from one that is only off
   * @returns false when it was not handed over: it is too large, or the reader is not ready. Then `answered` is not called. */
  hand(plugin: string, data: unknown, answered?: (why: NotHanded | null) => void): boolean {
    const text = JSON.stringify(data) ?? "null";
    if (this.state.stage !== "ready" || this.ending || new TextEncoder().encode(text).length > MOST_HANDED) return false;
    const ask = (this.asks += 1);
    if (answered) this.handed.set(ask, answered);
    this.post({ type: "hand", ask, plugin, data: text });
    return true;
  }

  /** Ends the reader at once. What it had not saved is gone. A share that it reads is stopped. */
  end(): void {
    this.stop("ended", null);
  }

  private runs(): boolean {
    return this.state.stage === "loading" || this.state.stage === "ready";
  }

  private awaitTheEnd(): void {
    this.pending = true;
    let settle!: (why: string | null) => void;
    const answer = new Promise<string | null>((done) => (settle = done));
    this.ending = { answer, settle };
  }

  private send(message: unknown): Promise<SendAnswer> {
    if (this.state.stage !== "ready" || this.ending) return Promise.resolve({ taken: false, reason: this.runs() && !this.ending ? STILL_LOADING : NOT_RUNNING });
    const ask = (this.asks += 1);
    return new Promise((settle) => {
      this.post({ type: "send", ask, message }); // throws for what cannot be sent, which no answer can follow
      this.asked.set(ask, settle);
    });
  }

  /** Settles the asking for a picture. An answer to one that is settled is dropped, with its pixels. */
  private answer(ask: number, answer: PictureAnswer): void {
    const wanted = this.wanted.get(ask);
    this.wanted.delete(ask);
    wanted?.settle(answer);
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
      case "marked":
        this.post({ type: "marked", is: this.marked() });
        break;
      case "ready":
        this.set({ stage: "ready" });
        this.show();
        break;
      case "view":
        this.newest = JSON.parse(message.view);
        this.fromFiles.viewed(this.newest);
        this.showNewest();
        break;
      case "restarted":
        this.restartedAt = this.heard;
        this.set({ restarted: true });
        this.showNewest();
        if (this.looking) {
          clearTimeout(this.forgets);
          this.forgets = setTimeout(() => {
            this.set({ restarted: false });
            this.showNewest();
          }, RESTARTS.within);
        }
        break;
      case "answer":
        this.asked.get(message.ask)?.(message.reason === null ? { taken: true } : { taken: false, reason: message.reason });
        this.asked.delete(message.ask);
        break;
      case "plugins":
        this.fromFiles.heard(message.ask, message.answer);
        break;
      case "handed": {
        const answered = this.handed.get(message.ask);
        this.handed.delete(message.ask);
        answered?.(message.why);
        break;
      }
      case "look": {
        const { type: _, ...look } = message, restarted = this.state.restarted && this.heard - this.restartedAt < RESTARTS.within;
        const over = this.state.restarted && !restarted;
        this.set({ look, restarted });
        if (over) this.showNewest();
        break;
      }
      case "picture": {
        const wanted = this.wanted.get(message.ask);
        if (!wanted) break;
        // By the clock, since the browser slows this page's own timers while it is hidden: the page may not say "no answer" and then show a picture.
        if (performance.now() > wanted.due + LATE) this.answer(message.ask, { taken: false, why: "late" });
        else this.answer(message.ask, message.picture ? { taken: true, ...message.picture, view: this.newest, look: this.state.look } : { taken: false, why: message.why });
        break;
      }
      case "line":
        this.log = [...this.log, ...message.text.split("\n").map((line) => line.slice(0, LONGEST_LINE))].slice(-MOST_LINES);
        break;
      case "ended":
        this.shareOver(message.error);
        break;
      case "leaving":
        if (!this.pending) this.awaitTheEnd();
        this.set({ leaving: true });
        break;
      case "finished": {
        const { settle } = this.ending!;
        this.pending = false;
        if (message.why === null) this.stop("ended", null);
        settle(message.why);
        break;
      }
      case "start_plugin":
        this.frames ??= new Frames(new URL("plugin-frame.html", new URL(this.address, location.href)).href, (id, is) => this.post({ type: "plugin_frame", id, is }));
        this.frames.start(message.id, message.handed, message.port);
        break;
      case "end_plugin":
        this.frames?.end(message.id);
        break;
      case "failed":
        this.stop("failed", message.why);
    }
  }

  private stop(stage: "failed" | "ended", why: string | null): void {
    if (!this.runs()) return;
    this.worker.terminate();
    clearTimeout(this.forgets);
    this.frames?.endAll(); // a plugin never outlives its reader, whose clock is the only one that it knows
    if (typeof document !== "undefined") document.removeEventListener("visibilitychange", this.tellHidden);
    this.set({ stage, why });
    for (const settle of this.asked.values()) settle({ taken: false, reason: NOT_RUNNING });
    this.asked.clear();
    const handed = [...this.handed.values()];
    this.handed.clear();
    for (const answered of handed) answered("not running");
    for (const ask of [...this.wanted.keys()]) this.answer(ask, { taken: false, why: "not running" });
    if (this.pending) this.ending!.settle(why ?? NOT_RUNNING);
    this.pending = false;
    this.shareOver(why);
    this.show();
  }

  private shareOver(error: string | null): void {
    this.over?.(error);
    this.over = null;
    this.set({ sharing: false });
  }

  private showNewest(): void {
    const { notices = [], ...view } = (this.newest ?? {}) as { notices?: unknown[] };
    this.shown = this.newest !== null && this.state.restarted ? { ...view, notices: [{ text: RESTARTED, tone: "warning" }, ...notices] } : this.newest;
    this.show();
  }

  /** The pages get the view from the first share on, and keep it after its end: the values grow old in it by themselves. Those of a reader that looks get it at once and until it ends, and go on hearing that nothing is shared. */
  private show(): void {
    const state: ConnectionState = !this.runs() ? "lost" : !this.shared ? "not_shared" : this.state.stage === "ready" && this.newest !== null ? "connected" : "connecting";
    const view = this.shared || (this.looking && this.runs()) ? this.shown : null;
    if (state === this.snapshot.state && view === this.snapshot.view) return;
    this.snapshot = { view, state, failures: 0 };
    this.views.tell();
  }

  private set(change: Partial<ReaderState>): void {
    this.state = { ...this.state, ...change };
    this.fromFiles.changed(this.state);
    this.changes.tell();
  }

  private readonly tellHidden = (): void => this.post({ type: "hidden", hidden: document.hidden });

  private post(message: ToReader, handedOver: Transferable[] = []): void {
    this.worker.postMessage(message, handedOver);
  }
}
