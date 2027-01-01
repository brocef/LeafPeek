// The way of the player from "Share the game" to reading, as a state without React. It opens the browser's chooser, makes and ends LeafPeek's readers, and is
// the connection for the library's `App`: until the player presses Start it says that no game is shared, so no page can draw the game or a plugin before.
// Without a game it can have a reader that only looks at what this browser keeps. That one never gets a window, and the reader of a share gets the data only after it has saved and let go.
import { readView, type Connection, type Snapshot } from "@leafpeek/web";
import { BROKE_AT_ITS_END, type Answer, type Keeping, type PictureAnswer, type PictureWish, type Slow } from "@leafpeek/web/reader";
import type { Share } from "@leafpeek/web/share";
import type { Source, STAGES, TROUBLES } from "../../shared/feedback.ts";
import { Quiet } from "./quiet.ts";

/** What is needed of the library's `BrowserReader`. */
export interface Reader {
  readonly connection: Connection;
  current(): { stage: "loading" | "ready" | "failed" | "ended"; why: string | null; keeping: Keeping | null; leaving: boolean; look: { problem: string | null; slow: Slow | null } | null };
  subscribe(listener: () => void): () => void;
  /** Settled when the share is over and nothing of it is read any more. */
  read(share: Share): Promise<string | null>;
  /** Lets the plugins start. */
  begin(): void;
  /** Asks the reader of the other tab to let go. For a reader that was made with `waits`. */
  take(): void;
  /** The player's answer to what is newer or damaged. */
  goOn(answer: Answer): void;
  /** Ends LeafPeek, saves for the last time, and ends the reader: null, or why it could not be saved. */
  finish(): Promise<string | null>;
  /** For how many milliseconds it has said nothing although it should. */
  silent(): number;
  /** What the reader wrote into the browser's console. */
  lines(): string[];
  /** Takes a picture of the shared window, covered but for what LeafPeek knows to be harmless. */
  takePicture(wish: PictureWish): Promise<PictureAnswer>;
  /** Hands a plugin something to show, which is written nowhere. False when it could not. */
  hand(plugin: string, data: unknown): boolean;
  end(): void;
}
/** What a reported problem may name (shared/feedback.ts), so that no new one is forgotten there. */
type Named = (typeof TROUBLES)[number];

export type Trouble =
  | { what: Named & ("no window" | "ended before Start") }
  /** `why` holds the chooser's own words, or the reader's. */
  | { what: Exclude<Named, "no window" | "ended before Start">; why: string };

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
  stage: (typeof STAGES)[number];
  /** Why no game can be shared here at all. */
  cannot: "browser" | "site" | null;
  /** Whether LeafPeek runs in another tab of this browser. A press brings it here. */
  elsewhere: boolean;
  /** Whether this tab let it go for another one, until a reader of its own has it again. Without `elsewhere` it does not run there either. */
  tookOver: boolean;
  /** What a reader that is to take over waits for: that the other tab has saved, or, when that one does not answer, that the player closes it. */
  waitsFor: "the save" | "the player" | null;
  /** Whether the browser's chooser is open. */
  choosing: boolean;
  trouble: Trouble | null;
  seen: Seen;
  /** Whether no status bar has been seen for 5 seconds, or no picture came. */
  blind: boolean;
  /** Whether Start can be pressed. Not while the chooser is open: the window chosen there would then be read without a check. */
  canBegin: boolean;
  /** Why the newest picture was not read. */
  problem: string | null;
  /** Whether this computer is too slow for the share that is read. */
  slow: Slow | null;
  /** For how many seconds the reader has said nothing, once that is long enough to be told. */
  silent: number | null;
  /** Whether LeafPeek runs without its plugins, since the player asked for that. */
  withoutPlugins: boolean;
  /** How it stands with what LeafPeek keeps in this browser; null without a reader. */
  keeping: Omit<Keeping, "savedAt" | "empty"> | null;
  /** Whether the browser has deleted what was kept, until the player has read it. */
  deleted: boolean;
  /** Set once the page is about to be left: it saves, or it asks what to do, because the last save failed (`why`) or gives no answer (`why` is null). */
  leaving: { asks: boolean; why: string | null } | null;
  /** Whether that is for another tab, which takes over, and the page stays. */
  handsOver: boolean;
  /** Whether that is for a game that the player shares here, after they looked at what is kept. It stays so when that share ends before all is saved. */
  startsShare: boolean;
  /** Whether the pages get what this browser keeps, without a shared game: the reader for that loads, or is there. Null from the moment on in which it lets go for a share. */
  looks: "loading" | "open" | null;
  /** Whether there is a log to save. */
  hasLog: boolean;
};

/** Whether the page asks something before it is left. Then it draws nothing of the game any more, and must be seen, also as another account's page. One that asks for another tab still draws the last values. */
export const mustBeSeen = ({ leaving, handsOver }: Pick<SharingState, "leaving" | "handsOver">): boolean => leaving !== null && leaving.asks && !handsOver;

type Given = {
  /** Of the reader's files on this site, or null when it has none. */
  version: string | null;
  /** This player's part of the browser's storage. One tab of a browser holds it at a time. */
  part: string;
  /** What the library says of who holds a part. This page's own reader counts too. */
  tabs: { heldElsewhere(part: string): Promise<boolean>; whenFree(part: string, signal: AbortSignal): Promise<void>; onTaken(part: string, listener: () => void): () => void };
  /** Whether something was once kept here for this player (mark-of-data.ts). */
  mark: { isThere(part: string): boolean | undefined; set(part: string): void };
  make: (address: string, options: { keep: string; marked: () => boolean | undefined } & ({ checking: true; waits?: true } | { looking: true })) => Reader;
  /** Opens the browser's chooser. */
  choose: () => Promise<Share>;
  /** What this browser lacks for sharing. */
  missing: () => string[];
  /** Milliseconds since 1970. */
  now?: () => number;
};

const BLIND = 5000; // milliseconds
const LET_GO = 3000; // milliseconds until a reader that has ended has let go of its part for sure, also one that hung
const PATIENCE = 10_000; // milliseconds for the last save, before the player is asked
/** In these something is not kept. */
const NOT_KEPT = new Set<Keeping["state"]>(["failing", "full", "off"]);
/** In these a reader has not got the part yet, and is to take it over. */
const WITHOUT_THE_PART = new Set<Keeping["state"] | undefined>(["waiting", "asking", "unanswered"]);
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
  /** Whether it only looks at what is kept. */
  looks: boolean;
  /** Whether the pages draw it: from Start on, and one that looks from its press until it lets go for a share. */
  began: boolean;
  /** Whether its plugins start with Start. */
  plugins: boolean;
  /** Whether it failed or was ended. Its log can still be saved. */
  gone: boolean;
  readyAt: number | null;
  /** When a status bar was first seen, with the press and the choice that led to it. */
  start: string | null;
  /** Whether it was looked for the mark of data that are gone. Once: the player who has read of it is not told again. */
  looked: boolean;
  /** Whether the mark was set. */
  marked: boolean;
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
    close: () => void this.leave(),
  };
  readonly #given: Required<Given>;
  readonly #cannot: SharingState["cannot"];
  readonly #listeners = new Set<() => void>();
  #state: SharingState;
  #run: Run | null = null; // the last one for a share, also after it has failed
  #looking: Run | null = null; // the one that only looks, until it is gone. While it is there it has the player's data, and #run at most waits for them
  #last: Run | null = null; // whichever of the two was made or has failed last, for its log
  #read: Read | null = null;
  #next: Share | null = null; // the window that takes the place of the one that is read, until nothing of that is read any more
  #choosing = false;
  #elsewhere = false;
  #tookOver = false;
  #trouble: Trouble | null = null;
  #left: Promise<void> | null = null; // set when the page is about to be left, and settled when it may go
  #leaving: SharingState["leaving"] = null; // without #left, the reader goes and the page stays
  #startsShare = false; // what the one that looks saves for, as in the state
  #follows = false; // whether the share's reader has just been let go on by this page's own, and has perhaps not said so yet
  #following: ReturnType<typeof setTimeout> | undefined;
  #go: () => void = () => undefined;
  #deleted = false;
  #late: ReturnType<typeof setTimeout> | undefined;
  #lookAgain: () => void = () => undefined; // while it watches
  #asks = false; // whether the browser asks before the page is left
  #timer: ReturnType<typeof setTimeout> | undefined;
  #listens: ReturnType<typeof setInterval> | undefined; // looks each second whether the reader still speaks
  #silent: number | null = null;
  #lets: ReturnType<typeof setTimeout> | undefined;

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
    // What another tab said while this one or the computer slept can be lost.
    for (const event of ["visibilitychange", "focus"]) addEventListener(event, this.#lookAgain, over);
    this.#lookAgain();
    return () => {
      over.abort();
      clearTimeout(this.#lets);
      clearTimeout(this.#following);
      stop();
      this.#lookAgain = () => undefined;
    };
  }

  /** The press of "Share the game", "Choose another window", "Share again" and "Use it here". The browser opens its chooser only shortly after a press, so nothing is
   * waited for before it; and the reader is made first, so that it loads meanwhile. The other tab notices nothing of "Use it here" before a window was chosen.
   * `plugins` is for a reader that is made now: whether Start starts them. */
  async share(plugins = true): Promise<void> {
    if (this.#cannot || this.#choosing || this.#left || this.#leaving) return;
    if (this.#looking?.readyAt === null) this.#end(this.#looking); // it has nothing to save
    const takes = this.#elsewhere || this.#looking !== null;
    const pressedAt = this.#given.now();
    this.#trouble = null;
    let run: Run;
    let chosen: Promise<Share>;
    try {
      run = this.#run && !this.#run.gone ? this.#run : this.#make({ plugins, takes });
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
      if (!run.gone && !this.#stoppedMeanwhile) this.#trouble = (error as Error | null)?.name === "NotAllowedError" ? { what: "no window" } : { what: "not shared", why: words(error) };
      if (takes && !run.gone) this.#giveUp(run);
      return this.#update();
    }
    const chosenAt = this.#given.now();
    this.#choosing = false; // a reader that hangs never ends the share before, and the player must be able to press something else
    this.#next?.stop(); // one that still waits for the share before it, as with a reader that hangs
    this.#next = share;
    this.#update();
    if (this.#read) {
      this.#read.share.stop();
      await this.#read.over;
    }
    const wanted = this.#next === share; // the player can have pressed Stop meanwhile
    if (wanted) this.#next = null;
    if (run.gone || !wanted || this.#leaving) share.stop(); // gone: it failed meanwhile, or the player left
    else {
      if (!this.#stoppedMeanwhile) this.#trouble = null;
      this.#follow(run, share, pressedAt, chosenAt);
      if (takes) run.reader.take();
      this.#last = run; // the one that looked can have failed meanwhile
      if (this.#looking) {
        this.#looking.began = false;
        this.#startsShare = true;
        this.save();
      } else if (takes && !this.#elsewhere) this.#goesOn(); // that one has stopped meanwhile
    }
    this.#update();
  }

  /** The press of "Look up prices without the game": the pages get what this browser keeps, and a reader of its own for that, which never gets a window. */
  lookUp(): void {
    if (this.#cannot || this.#elsewhere || this.#choosing || this.#left || this.#leaving || this.#looking || this.#read || this.#next || this.#begun) return;
    if (this.#runs) this.#end(this.#run!); // one without a window, in which no plugin ever ran: it has nothing of the player's that is not saved
    this.#trouble = null;
    try {
      this.#make("looks");
    } catch (error) {
      this.#trouble = { what: "not loaded", why: words(error) };
    }
    this.#update();
  }

  /** Whether the reader that looked has stopped since the press. The player has to read that, though the share goes on. */
  get #stoppedMeanwhile(): boolean {
    return this.#trouble?.what === "reader stopped";
  }

  /** The press of Start. */
  begin(): void {
    if (!this.#state.canBegin) return;
    if (this.#stoppedMeanwhile) this.#trouble = null;
    const run = this.#run!;
    run.began = true;
    if (run.plugins) run.reader.begin();
    this.#update();
  }

  /** Starts the plugins of a reader that runs without them. */
  startPlugins(): void {
    if (!this.#state.withoutPlugins) return;
    this.#run!.plugins = true;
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
    if (!this.#last) return null;
    const two = (number: number) => String(number).padStart(2, "0");
    const at = new Date(this.#given.now());
    const day = [at.getFullYear(), two(at.getMonth() + 1), two(at.getDate())].join("-");
    const time = [at.getHours(), at.getMinutes(), at.getSeconds()].map(two).join("");
    const { start, reader, broken, looks } = this.#last;
    return { name: `leafpeek-log-${day}-${time}.txt`, text: [navigator.userAgent, start ?? (looks ? "No game was shared." : "No status bar was seen."), ...reader.lines(), ...broken, ""].join("\n") };
  }

  /** What a reported problem takes its details from: of the last reader, also after it has failed, and before Start too. Of one that only looks there are the lines alone. */
  forFeedback(): Pick<Source, "stage" | "trouble" | "view" | "look" | "lines"> {
    const reader = this.#last?.looks ? undefined : this.#last?.reader;
    return { stage: this.#state.stage, trouble: this.#trouble?.what ?? null, view: reader?.connection.current().view ?? null, look: reader?.current().look ?? null, lines: this.#last?.reader.lines() ?? [] };
  }

  /** The reader's last look at the shared window: another object after each look, and the same one until then, whatever else changes. */
  readonly lastLook = (): object | null => this.#run?.reader.current().look ?? null;

  /** Whether a game is shared now, so that a picture of it can be taken for a problem (report-picture.ts). */
  readonly isShared = (): boolean => this.#read !== null && this.#run !== null && !this.#run.gone;

  readonly picture = async (wish: PictureWish): Promise<PictureAnswer> => (this.isShared() ? this.#run!.reader.takePicture(wish) : { taken: false, why: "share over" });

  /** Hands a plugin something to draw, from Start on. */
  readonly hand = (plugin: string, data: unknown): boolean => (!this.#looking && this.#begun?.hand(plugin, data)) || false;

  /** The player's answer to what is newer or damaged. */
  goOn(answer: Answer): void {
    this.#holder?.reader.goOn(answer);
  }

  /** Ends the reader, whatever it does, and begins with a new one, which reads what is kept once more. The browser opens its chooser again, since the window was handed to the one before; but not for a reader that only looked. */
  async again(plugins = true): Promise<void> {
    const run = this.#holder;
    if (this.#choosing || this.#left || this.#leaving || !run) return;
    this.#end(run);
    if (run.looks) this.lookUp();
    else await this.share(plugins);
  }

  /** The player has read that the browser deleted what was kept. */
  seenDeleted(): void {
    this.#deleted = false;
    this.#update();
  }

  /** Ends everything, because the page is about to be left. At once the pages draw nothing of the game any more. Settled when the page may go: once all is saved, or the player leaves without that. */
  leave(): Promise<void> {
    if (this.#left) return this.#left;
    this.#left = new Promise((go) => { this.#go = go; });
    this.#next?.stop();
    this.#next = null;
    this.#startsShare = false;
    this.#endTheOneThatWaits();
    // A reader that still loads, or waits for the player's answer, has nothing to save.
    if (this.#holder && this.#holder.readyAt !== null) this.save();
    else this.leaveNow();
    return this.#left;
  }

  /** The last save before the page is left, or before another tab or a share goes on, also once more after one that failed. */
  save(): void {
    const run = this.#holder;
    if (!run) return;
    this.#leaving = { asks: false, why: null };
    clearTimeout(this.#late);
    this.#late = setTimeout(() => {
      this.#leaving = { asks: true, why: null }; // it goes on all the same, and so does the page as soon as it is done
      this.#update();
    }, PATIENCE);
    void run.reader.finish().then((why) => {
      if (run.gone) return; // it said so itself (#hear), or the player went on without it
      if (why === null) return this.leaveNow();
      clearTimeout(this.#late);
      this.#leaving = { asks: true, why };
      this.#update();
    });
    this.#update();
  }

  /** Leaves, or lets the other tab or the share go on, with whatever is not saved. */
  leaveNow(): void {
    if (!this.#left && !this.#leaving) return; // the other tab goes on already
    clearTimeout(this.#late);
    if (this.#startsShare) return this.#letShareGoOn(this.#looking !== null);
    if (this.#holder) this.#end(this.#holder);
    if (this.#left) this.#go();
    else {
      this.#leaving = this.#trouble = null;
      this.#elsewhere = this.#tookOver = true;
      this.#lookAgain();
    }
    this.#update();
  }

  /** Ends everything at once and saves nothing, because what is kept here is about to be deleted. The page shares no game any more, and may go at any time. */
  drop(): void {
    clearTimeout(this.#late);
    this.#leaving = null;
    this.#startsShare = false;
    this.#left = Promise.resolve();
    this.stop();
    this.#endTheOneThatWaits();
    if (this.#holder) this.#end(this.#holder);
    this.#update();
  }

  /** The one that looked has let go, or the player goes on without its last save. The share's reader gets the data by itself. Where it is gone already, no share begins.
   * @param soon as in `#lookForOthers` */
  #letShareGoOn(soon: boolean): void {
    if (this.#looking) this.#end(this.#looking);
    this.#startsShare = false;
    this.#leaving = null;
    if (this.#runs) {
      this.#last = this.#run;
      this.#goesOn();
    } else this.#lookForOthers(soon);
    this.#update();
  }

  /** The share's reader gets the data now that the one that looked is gone. What it still says of waiting is about that one, and about another tab only if it goes on saying so. */
  #goesOn(): void {
    this.#follows = true;
    clearTimeout(this.#following);
    this.#following = setTimeout(() => {
      this.#follows = false;
      this.#update();
    }, LET_GO);
  }

  /** Ends the share's reader where it only waits for the one that looks. */
  #endTheOneThatWaits(): void {
    if (this.#looking && this.#run && !this.#run.gone) this.#end(this.#run);
  }

  #end(run: Run): void {
    run.gone = true;
    if (run === this.#looking) this.#looking = null;
    else {
      this.stop();
      if (this.#looking) this.#last = this.#looking; // that one goes on
    }
    run.reader.end();
  }

  /** The reader that the pages draw, until it is gone. */
  get #begun(): Reader | undefined {
    return this.#holder?.began && !this.#left ? this.#holder.reader : undefined;
  }

  /** The reader of this page that has the player's data, or is to get them from another tab. */
  get #holder(): Run | null {
    return this.#looking ?? (this.#run?.gone ? null : this.#run);
  }

  /** Whether this page has a reader. */
  get #runs(): boolean {
    return this.#holder !== null;
  }

  /** Looks whether another tab has LeafPeek now. @param soon whether a reader of this page may still be letting go: at once it could still be found itself */
  #lookForOthers(soon: boolean): void {
    if (soon) this.#lets = setTimeout(() => this.#lookAgain(), LET_GO);
    else this.#lookAgain();
  }

  #setElsewhere(is: boolean): void {
    if (is === this.#elsewhere) return;
    this.#elsewhere = is;
    if (is && this.#trouble?.what !== "reader stopped" && this.#trouble?.what !== "not loaded") this.#trouble = null; // those two say what happened here
    this.#update();
  }

  /** @param how `looks`: it only looks at what is kept. Else it is for a share. `plugins`: whether Start starts them. `takes`: whether it is to take the part over, from another tab or from the one that looks here */
  #make(how: "looks" | { plugins: boolean; takes: boolean }): Run {
    const { version, part, mark } = this.#given, looks = how === "looks", kept = { keep: part, marked: () => mark.isThere(part) };
    const reader = this.#given.make(`/reader/${version}/worker.js`, looks ? { looking: true, ...kept } : { checking: true, ...kept, ...(how.takes && { waits: true }) });
    const run: Run = { reader, looks, began: looks, plugins: looks || how.plugins, gone: false, readyAt: null, start: null, looked: false, marked: false, broken: [] };
    this.#last = run;
    if (looks) this.#looking = run;
    else this.#run = run;
    reader.subscribe(() => this.#hear(run));
    reader.connection.subscribe(() => { if (run === this.#holder && run.began) this.#tell(); });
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
      if (!run.gone && WITHOUT_THE_PART.has(run.reader.current().keeping?.state)) this.#giveUp(run); // else it would have the part some day, and no window
      this.#update();
    });
  }

  /** The reader's state has changed. */
  #hear(run: Run): void {
    if (run.gone) return;
    this.#silent = null;
    const { stage, why, look, keeping, leaving } = run.reader.current();
    if (keeping?.state === "elsewhere") return this.#giveWay(run);
    if (leaving && run !== this.#holder) return this.#giveWay(run); // the one that looked has let go, and waits for the player or is not heard yet
    if (leaving && !this.#leaving && stage !== "failed" && stage !== "ended") return this.#handOver();
    if (!WITHOUT_THE_PART.has(keeping?.state)) this.#elsewhere = this.#tookOver = false;
    const now = this.#given.now();
    if (stage === "failed" || stage === "ended") {
      const beside = run !== this.#holder; // the one that looks has the data, and goes on with what it does
      run.gone = true;
      this.#last = run;
      if (run === this.#looking) this.#looking = null;
      if (!beside && (this.#left || (this.#leaving && stage === "ended"))) return this.leaveNow(); // it has finished
      this.#trouble = { what: run.readyAt === null ? "not loaded" : "reader stopped", why: why ?? "" };
      if (!beside) {
        clearTimeout(this.#late);
        if (this.#startsShare) return this.#letShareGoOn(true); // with what was saved before
        this.#leaving = null;
        // One that never had the part: perhaps another tab has it, of which this one heard nothing while it had a reader. Else a tab that stood in line can have got it before this one heard of the end.
        this.#lookForOthers(keeping?.state !== "opening" && !WITHOUT_THE_PART.has(keeping?.state));
      }
    } else if (stage === "ready") {
      run.readyAt ??= now;
      if (this.#read && run === this.#run) this.#read.since ??= now; // the one that looks reads no share
    }
    if (keeping?.state === "on" && !run.marked) {
      const { mark, part } = this.#given;
      if (!run.looked && keeping.empty && keeping.savedAt === null) this.#deleted ||= mark.isThere(part) === true;
      run.looked = true;
      if (!keeping.empty || keeping.savedAt !== null) {
        run.marked = true;
        mark.set(part);
      }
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

  /** Another tab was quicker, or asks for what the share's reader has got while the one that looked is not done. No plugin ran in this reader, so it has nothing of the player's that is not saved, and goes with its share. */
  #giveWay(run: Run): void {
    this.#end(run);
    if (this.#looking) { // what it still saves, or asks the player, is now for that tab
      this.#startsShare = false;
      return this.#update();
    }
    this.#elsewhere = true;
    this.#trouble = null;
    this.#update();
    this.#lookAgain();
  }

  /** This reader is not to take over any more. The other tab goes on, or lets go for nobody. */
  #giveUp(run: Run): void {
    this.#end(run);
    this.#lookAgain();
  }

  /** Another tab asks for what this one's reader holds. That one ends the share and saves by itself. */
  #handOver(): void {
    this.#endTheOneThatWaits();
    this.#next?.stop();
    this.#next = null;
    this.save();
  }

  get #handsOver(): boolean {
    return this.#leaving !== null && !this.#left && !this.#startsShare;
  }

  /** Looks each second, while a share is read, whether the reader still speaks. */
  #listen(): void {
    const should = this.#read !== null && !this.#looking && this.#runs && this.#run!.readyAt !== null && !this.#left;
    if (should === (this.#listens !== undefined)) return;
    clearInterval(this.#listens);
    this.#listens = undefined;
    this.#silent = null;
    if (!should) return;
    const quiet = new Quiet(this.#given.now());
    this.#listens = setInterval(() => {
      const silent = this.#run!.reader.silent();
      const told = quiet.look(this.#given.now(), silent) ? Math.floor(silent / 1000) : null;
      if (told === this.#silent) return;
      this.#silent = told;
      this.#update();
    }, 1000);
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
    const stage = !run || this.#left ? "before" : run.began ? (read || this.#next ? "reading" : "ended") : !(read || this.#next) ? "before" : run.readyAt === null ? "loading" : "checking";
    return {
      stage, cannot: this.#cannot, elsewhere: this.#elsewhere, tookOver: this.#tookOver, waitsFor: this.#waitsFor(run), choosing: this.#choosing, trouble: this.#trouble,
      keeping: this.#keeping(this.#holder), deleted: this.#deleted, leaving: this.#leaving, handsOver: this.#handsOver, startsShare: this.#startsShare,
      looks: !this.#looking?.began || this.#left ? null : this.#looking.readyAt === null ? "loading" : "open", seen: read?.seen ?? NOTHING_SEEN, blind,
      canBegin: stage === "checking" && !this.#choosing && !this.#next && read !== null && read.seenAt !== null && !blind,
      problem: (read && run.reader.current().look?.problem) ?? null, slow: (read && run.reader.current().look?.slow) ?? null, silent: this.#silent, withoutPlugins: run !== null && !this.#left && run.began && !run.plugins,
      hasLog: this.#last !== null,
    };
  }

  #waitsFor(run: Run | null): SharingState["waitsFor"] {
    if (this.#looking || this.#follows) return null; // for this page's own, and no other tab has anything to do with it
    const state = run?.reader.current().keeping?.state;
    return state === "asking" ? "the save" : state === "unanswered" ? "the player" : null;
  }

  #keeping(run: Run | null): SharingState["keeping"] {
    const keeping = run?.reader.current().keeping;
    if (!keeping) return null;
    const { state, why, lost, other, files, bytes, heldBack } = keeping;
    return { state, why, lost, other, files, bytes, heldBack };
  }

  #update(): void {
    clearTimeout(this.#timer);
    this.#listen();
    const left = this.#left ? null : this.#untilBlind();
    if (left !== null && left > 0) this.#timer = setTimeout(() => this.#update(), left); // for the case that no picture comes
    const state = this.#look();
    // Only while something is not kept, or while the last save for another tab or a share goes on: else a page that is closed loses seconds, and a question each time teaches players to press it away.
    // A listener that always stands would also keep browsers from storing the page.
    const holder = this.#holder;
    const asks = holder !== null && holder.readyAt !== null && this.#leaving?.why !== BROKE_AT_ITS_END && (this.#handsOver || this.#startsShare || (state.keeping !== null && NOT_KEPT.has(state.keeping.state)));
    if (asks !== this.#asks) (asks ? addEventListener : removeEventListener)("beforeunload", askFirst);
    this.#asks = asks;
    if (JSON.stringify(state) !== JSON.stringify(this.#state)) this.#state = state;
    this.#tell();
  }

  #tell(): void {
    for (const listener of [...this.#listeners]) listener();
  }
}
