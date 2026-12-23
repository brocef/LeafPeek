// The way of the player from "Share the game" to reading, as a state without React. It opens the browser's chooser, makes and ends LeafPeek's readers, and is
// the connection for the library's `App`: until the player presses Start it says that no game is shared, so no page can draw the game or a plugin before.
import { readView, type Connection, type Snapshot } from "@leafpeek/web";
import type { Share } from "@leafpeek/web/share";

/** What is needed of the library's `BrowserReader`. */
export interface Reader {
  readonly connection: Connection;
  current(): { stage: "loading" | "ready" | "failed" | "ended"; loading: Loading; why: string | null; keeping: { state: string } | null; look: { problem: string | null } | null };
  subscribe(listener: () => void): () => void;
  /** Settled when the share is over and nothing of it is read any more. */
  read(share: Share): Promise<string | null>;
  /** Lets the plugins start. */
  begin(): void;
  /** What the reader wrote into the browser's console. */
  lines(): string[];
  end(): void;
}
export type Loading = "python" | "packages" | "leafpeek";

export type Trouble =
  | { what: "no window" | "ended before Start" }
  /** The chooser's own words. */
  | { what: "not shared"; why: string }
  | { what: "not loaded" | "reader stopped"; why: string };

/** What the last look at the shared window showed. */
export type Seen = {
  /** Null while no status bar is seen. A value that could not be read is null too. */
  bar: { level: number | null; hp: number | null; most: number | null } | null;
  /** The map's name, "" for a map without one, null while no minimap is seen. */
  map: string | null;
  /** Whether the game draws its interface at double size; null while no status bar is seen. */
  double: boolean | null;
};
const NOTHING_SEEN: Seen = { bar: null, map: null, double: null };

export type SharingState = {
  /** `before`: the first card, with the button. `loading`: a window is chosen, and the reader is not there yet. `checking`: until Start. */
  stage: "before" | "loading" | "checking" | "reading" | "ended";
  /** Why no game can be shared here at all. */
  cannot: "browser" | "site" | null;
  /** Whether LeafPeek runs in another tab of this browser, so that it cannot run here. */
  elsewhere: boolean;
  /** Whether the browser's chooser is open. */
  choosing: boolean;
  loading: Loading;
  trouble: Trouble | null;
  seen: Seen;
  /** Whether no status bar has been seen for 5 seconds, or no picture came. */
  blind: boolean;
  /** Whether Start can be pressed. Not while the chooser is open: the window chosen there would then be read without a check. */
  canBegin: boolean;
  /** Why the newest picture was not read. */
  problem: string | null;
  /** Whether there is a log to save. */
  hasLog: boolean;
};

type Given = {
  /** Of the reader's files on this site, or null when it has none. */
  version: string | null;
  /** This player's part of the browser's storage. One tab of a browser holds it at a time. */
  part: string;
  /** What the library says of who holds a part. This page's own reader counts too. */
  tabs: { heldElsewhere(part: string): Promise<boolean>; whenFree(part: string, signal: AbortSignal): Promise<void>; onTaken(part: string, listener: () => void): () => void };
  make: (address: string, options: { checking: true; keep: string }) => Reader;
  /** Opens the browser's chooser. */
  choose: () => Promise<Share>;
  /** What this browser lacks for sharing. */
  missing: () => string[];
  /** Milliseconds since 1970. */
  now?: () => number;
};

const BLIND = 5000; // milliseconds
const NOT_SHARED: Snapshot = { view: null, state: "not_shared", failures: 0 };

const words = (error: unknown) => (error instanceof Error ? error.message : String(error));
const seconds = (milliseconds: number) => `${(Math.max(0, milliseconds) / 1000).toFixed(1)} s`;

/** Has the browser ask whether to leave the page, in words of its own. */
const askFirst = (event: Event) => event.preventDefault();

function seenIn(view: unknown): Seen {
  const { status_bar: bar, scale } = (view ?? {}) as { status_bar?: unknown; scale?: unknown };
  const { values, areas } = readView(view);
  // The view keeps the last value of each, with an age. Only one without an age is of the newest picture, and so of this window.
  const value = (name: string) => (values?.[name]?.age === null ? values[name].value : undefined);
  const number = (name: string) => { const found = value(name); return typeof found === "number" ? found : null; };
  const map = value("map");
  return {
    bar: typeof bar === "number" ? { level: number("level"), hp: number("hp"), most: number("hp_max") } : null,
    map: areas.includes("minimap") ? (typeof map === "string" ? map : "") : null,
    double: typeof bar === "number" ? scale !== 1 : null,
  };
}

/** One reader, from the press that made it. */
type Run = {
  reader: Reader;
  began: boolean;
  /** Whether it failed or was ended. Its log can still be saved. */
  gone: boolean;
  readyAt: number | null;
  /** When a status bar was first seen, with the press and the choice that led to it. */
  start: string | null;
  /** How shares ended that did not end well. The reader's own lines do not hold it. */
  broken: string[];
};

/** One share that is being read. */
type Read = {
  share: Share;
  pressedAt: number;
  chosenAt: number;
  /** Settled when nothing of it is read any more. */
  over: Promise<void>;
  /** When it could first be read; null while the reader loads. */
  since: number | null;
  seenAt: number | null;
  look: object | null;
  seen: Seen;
};

export class Sharing {
  /** For the library's `App`. */
  readonly connection: Connection = {
    current: () => this.#begun?.connection.current() ?? NOT_SHARED,
    subscribe: (listener) => this.subscribe(listener),
    send: async (message) => this.#begun?.connection.send(message) ?? { taken: false, reason: "No game is shared." },
    close: () => this.leave(),
  };
  readonly #given: Required<Given>;
  readonly #cannot: SharingState["cannot"];
  readonly #listeners = new Set<() => void>();
  #state: SharingState;
  #run: Run | null = null; // the last one, also after it has failed
  #read: Read | null = null;
  #next: Share | null = null; // the window that takes the place of the one that is read, until nothing of that is read any more
  #choosing = false;
  #elsewhere = false;
  #trouble: Trouble | null = null;
  #left = false;
  #lookAgain: () => void = () => undefined; // while it watches
  #asks = false; // whether the browser asks before the page is left
  #timer: ReturnType<typeof setTimeout> | undefined;

  constructor(given: Given) {
    this.#given = { now: Date.now, ...given };
    this.#cannot = given.missing().length > 0 ? "browser" : given.version === null ? "site" : null;
    this.#state = this.#look();
  }

  /** The same object until something in it changes. */
  readonly current = (): SharingState => this.#state;

  /** Calls the listener after each change of the state or of what the connection holds; gives back what stops it. */
  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  /** Begins to watch whether LeafPeek runs in another tab; gives back what stops it. Only in the browser: the server draws this page too. */
  watch(): () => void {
    if (this.#cannot) return () => undefined;
    const { part, tabs } = this.#given;
    const over = new AbortController();
    let [looking, asked] = [false, false];
    const look = async () => {
      asked = true; // also while it looks: what the browser says then can be old already
      if (looking) return;
      looking = true;
      while (asked && !over.signal.aborted) {
        asked = false;
        try {
          // While this page has a reader the part is its own, or that reader says that it is not (#hear).
          while (!this.#runs && await tabs.heldElsewhere(part) && !this.#runs && !over.signal.aborted) {
            this.#setElsewhere(true);
            await tabs.whenFree(part, over.signal); // and then again, since another tab can stand in line
          }
        } catch {
          // The watching was stopped, or the browser does not say. Then the press finds out.
        }
      }
      looking = false;
      if (!over.signal.aborted) this.#setElsewhere(false);
    };
    this.#lookAgain = () => void look();
    const stop = tabs.onTaken(part, this.#lookAgain);
    this.#lookAgain();
    return () => {
      over.abort();
      stop();
      this.#lookAgain = () => undefined;
    };
  }

  /** The press of "Share the game", "Choose another window" and "Share again". The browser opens its chooser only shortly after a press, so nothing is
   * waited for before it; and the reader is made first, so that it loads meanwhile. */
  async share(): Promise<void> {
    if (this.#cannot || this.#elsewhere || this.#choosing || this.#left) return;
    const pressedAt = this.#given.now();
    this.#trouble = null;
    let run: Run;
    let chosen: Promise<Share>;
    try {
      run = this.#run && !this.#run.gone ? this.#run : this.#make();
    } catch (error) {
      this.#trouble = { what: "not loaded", why: words(error) };
      return this.#update();
    }
    try {
      chosen = this.#given.choose();
    } catch (error) {
      chosen = Promise.reject(error);
    }
    this.#choosing = true;
    this.#update();
    let share: Share;
    try {
      share = await chosen;
    } catch (error) {
      this.#choosing = false;
      // The browser says the same when the player closes the chooser and when the system refuses. A reader that failed meanwhile is the worse news.
      if (!run.gone) this.#trouble = (error as Error | null)?.name === "NotAllowedError" ? { what: "no window" } : { what: "not shared", why: words(error) };
      return this.#update();
    }
    const chosenAt = this.#given.now();
    this.#next = share;
    if (this.#read) {
      this.#read.share.stop();
      await this.#read.over;
    }
    const wanted = this.#next === share; // the player can have pressed Stop meanwhile
    this.#next = null;
    this.#choosing = false;
    if (run.gone || !wanted) share.stop(); // gone: it failed meanwhile, or the player left
    else {
      this.#trouble = null;
      this.#follow(run, share, pressedAt, chosenAt);
    }
    this.#update();
  }

  /** The press of Start. */
  begin(): void {
    if (!this.#state.canBegin) return;
    this.#run!.began = true;
    this.#run!.reader.begin();
    this.#update();
  }

  /** Ends the share. The reader stays, with what it has read. */
  stop(): void {
    this.#next?.stop();
    this.#next = null;
    this.#read?.share.stop();
  }

  /** The log of the last reader as a file, also after it has failed; null when there was none. */
  log(): { name: string; text: string } | null {
    if (!this.#run) return null;
    const two = (number: number) => String(number).padStart(2, "0");
    const at = new Date(this.#given.now());
    const day = [at.getFullYear(), two(at.getMonth() + 1), two(at.getDate())].join("-");
    const time = [at.getHours(), at.getMinutes(), at.getSeconds()].map(two).join("");
    const { start, reader, broken } = this.#run;
    return { name: `leafpeek-log-${day}-${time}.txt`, text: [navigator.userAgent, start ?? "No status bar was seen.", ...reader.lines(), ...broken, ""].join("\n") };
  }

  /** Ends everything, because the page is about to be left: the browser does not ask then. */
  leave(): void {
    if (this.#left) return;
    this.#left = true;
    this.stop();
    if (this.#run && !this.#run.gone) {
      this.#run.gone = true;
      this.#run.reader.end();
    }
    this.#update();
  }

  /** The reader that the pages draw: from Start on, and until it is gone. */
  get #begun(): Reader | undefined {
    return this.#run?.began && !this.#run.gone ? this.#run.reader : undefined;
  }

  /** Whether this page has a reader. */
  get #runs(): boolean {
    return this.#run !== null && !this.#run.gone;
  }

  #setElsewhere(is: boolean): void {
    if (is === this.#elsewhere) return;
    this.#elsewhere = is;
    if (is && this.#trouble?.what !== "reader stopped" && this.#trouble?.what !== "not loaded") this.#trouble = null; // those two say what happened here
    this.#update();
  }

  #make(): Run {
    const reader = this.#given.make(`/reader/${this.#given.version}/worker.js`, { checking: true, keep: this.#given.part });
    const run: Run = { reader, began: false, gone: false, readyAt: null, start: null, broken: [] };
    this.#run = run;
    reader.subscribe(() => this.#hear(run));
    reader.connection.subscribe(() => { if (run === this.#run && run.began) this.#tell(); });
    this.#hear(run); // it can have failed at once
    return run;
  }

  /** Reads a share, until it ends in any way. */
  #follow(run: Run, share: Share, pressedAt: number, chosenAt: number): void {
    const read: Read = { share, pressedAt, chosenAt, over: Promise.resolve(), since: run.readyAt === null ? null : this.#given.now(), seenAt: null, look: null, seen: NOTHING_SEEN };
    this.#read = read;
    read.over = run.reader.read(share).catch((error) => {
      share.stop();
      return words(error);
    }).then((error) => {
      this.#read = null;
      if (error !== null) run.broken.push(`A share ended with an error: ${error}`);
      if (!run.gone && !run.began && !this.#next) this.#trouble = { what: "ended before Start" };
      this.#update();
    });
  }

  /** The reader's state has changed. */
  #hear(run: Run): void {
    if (run.gone) return;
    const { stage, why, look, keeping } = run.reader.current();
    if (keeping?.state === "elsewhere") return this.#giveWay(run);
    const now = this.#given.now();
    if (stage === "failed" || stage === "ended") {
      run.gone = true;
      this.#trouble = { what: run.readyAt === null ? "not loaded" : "reader stopped", why: why ?? "" };
      if (keeping?.state === "opening") this.#lookAgain(); // it never had the part, so perhaps another tab has it, of which this one heard nothing while it had a reader
    } else if (stage === "ready") {
      run.readyAt ??= now;
      if (this.#read) this.#read.since ??= now;
    }
    // The view comes before the look that it belongs to. A view alone can still be of the share before, or of no picture at all.
    if (this.#read && look !== null && look !== this.#read.look) {
      this.#read.look = look;
      // Beside a picture that could not be read stands the view of the one before, which can be of another window.
      const seen = look.problem === null ? seenIn(run.reader.connection.current().view) : null;
      if (seen) this.#read.seen = seen;
      if (seen?.bar) {
        this.#read.seenAt = now;
        const { pressedAt, chosenAt } = this.#read;
        run.start ??= `First values ${seconds(now - pressedAt)} after the press; window chosen after ${seconds(chosenAt - pressedAt)}, LeafPeek loaded after ${seconds(run.readyAt! - pressedAt)}.`;
      }
    }
    this.#update();
  }

  /** Another tab was quicker. This reader has read nothing, and goes with its share. */
  #giveWay(run: Run): void {
    run.gone = true;
    this.#elsewhere = true;
    this.#trouble = null;
    this.stop();
    run.reader.end();
    this.#update();
    this.#lookAgain();
  }

  /** How long until the shared window counts as not seen; null while nothing is read. */
  #untilBlind(): number | null {
    const from = this.#read && (this.#read.seenAt ?? this.#read.since);
    return from === null ? null : from + BLIND - this.#given.now();
  }

  #look(): SharingState {
    const run = this.#run && !this.#run.gone ? this.#run : null;
    const read = run && this.#read;
    const left = run && this.#untilBlind();
    const blind = left !== null && left <= 0;
    const stage = !run ? "before" : run.began ? (read || this.#next ? "reading" : "ended") : !(read || this.#next) ? "before" : run.readyAt === null ? "loading" : "checking";
    return {
      stage, cannot: this.#cannot, elsewhere: this.#elsewhere, choosing: this.#choosing, loading: run?.reader.current().loading ?? "python", trouble: this.#trouble,
      seen: read?.seen ?? NOTHING_SEEN, blind, canBegin: stage === "checking" && !this.#choosing && read !== null && read.seenAt !== null && !blind,
      problem: (read && run.reader.current().look?.problem) ?? null, hasLog: this.#run !== null,
    };
  }

  #update(): void {
    clearTimeout(this.#timer);
    const left = this.#left ? null : this.#untilBlind();
    if (left !== null && left > 0) this.#timer = setTimeout(() => this.#update(), left); // for the case that no picture comes
    const state = this.#look();
    // From the check until the reader is gone. A listener that always stands would keep browsers from storing the page.
    const asks = this.#run !== null && !this.#run.gone && (this.#asks || state.stage === "checking");
    if (asks !== this.#asks) (asks ? addEventListener : removeEventListener)("beforeunload", askFirst);
    this.#asks = asks;
    if (JSON.stringify(state) !== JSON.stringify(this.#state)) this.#state = state;
    this.#tell();
  }

  #tell(): void {
    for (const listener of [...this.#listeners]) listener();
  }
}
