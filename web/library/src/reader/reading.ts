// The loop of the reader in its worker: takes the newest picture of a share when one is due, has LeafPeek read it, and tells the page. What it needs of
// the browser and of LeafPeek is given to it, so the tests run it in Node.
import { NewestPicture } from "../share/newest.js";
import type { Surface } from "../share/share.js";
import { Broke, RESTARTS } from "./broke.js";
import type { TakenPixels } from "./covering.js";
import type { FromReader, NoPicture, NotHanded } from "./messages.js";
import { median, Pace } from "./pace.js";

/** What one step of LeafPeek's host gave (`BrowserReader` in rust/host/src/in_browser.rs). */
export interface Step {
  /** The new view as JSON text, or null when it did not change. */
  view: string | null;
  /** Why the picture was not taken, or null. */
  refused: string | null;
  /** The error with which reading the picture ended, or null. LeafPeek has logged it. */
  error: string | null;
  /** The most pictures a second that the player wants. */
  per_second: number;
  /** There is no view yet: it waits for the drawings of plugins that run shut in, for `WAITS` milliseconds at most. */
  waits?: boolean;
}

/** LeafPeek's program. Each call but `picture` does all of its work before it returns. */
export interface Core {
  sharedFrom(browser: string, surface?: Surface): void;
  /** Fetches the picture's pixels, which the browser may need a while for. Other calls can come meanwhile, but no other picture. What it gives reads them, all at once. */
  picture(picture: VideoFrame): Promise<() => Step>;
  again(): Step;
  /** A step without a picture. When none came for some seconds, the view says so. */
  step(): Step;
  /** Handles what was sent, and looks for no picture. */
  handle(): Step;
  shareOver(): void;
  /** The picture that was read last, without the names that LeafPeek knows the place of; null when there is none, or when it was not read to its end. */
  covered(): TakenPixels | null;
  /** Ends the checking: the plugins start, which can take a second or more. */
  begin(): Step;
  /** Ends it in another way: only the plugins start that are of use without a game. */
  look(): Step;
  /** Null when the host took the message, else its reason. */
  send(message: unknown): string | null;
  /** Hands a plugin something to show, as JSON text. False when it did not get it. */
  /** Null when the plugin has it. */
  hand(plugin: string, data: string): NotHanded | null;
  /** The view as it is now, whatever it waited for. */
  view(): Step;
  /** Tells the plugins that run shut in that they end. Kept once all have saved, or after 2 seconds; null when none runs. It fails when LeafPeek breaks over it. */
  goodbye(): Promise<void> | null;
  /** Each other plugin saves, and LeafPeek ends. */
  close(): void;
}

/** What is done once LeafPeek broke off in the middle of a call (broke.ts). */
export interface Recovery {
  /** Takes its files out of it, whole as they are, and has them saved. */
  rescue(): void;
  /** Makes LeafPeek anew with those files. */
  make(checking: boolean): Core;
  /** The last save, for when it is not made anew any more: null, or why it could not be made. */
  last(): Promise<string | null>;
}

const QUIET = 1000; // milliseconds without a look after which the last picture is given again, or the host makes a step alone
const LATE = 250; // more than a turn, before a picture that should have come counts as none
const LOADED = 250; // milliseconds after the last long step of loading, in which the pictures of that time arrive
const WINDOW = 10_000; // over which pictures a second are counted
const MINUTE = 60_000;
const LAST = 10_000; // milliseconds that the last save may take before the page is told that LeafPeek has failed
export const WAITS = 50; // milliseconds that the view waits for the drawings of plugins that run shut in
const BROKEN = 5; // looks in a row that threw, after which LeafPeek itself is taken to be broken

const words = (error: unknown): string => String((error as Error | null)?.message ?? error).trim().split("\n").at(-1) as string; // the last line of an error says what it was

interface Share {
  newest: NewestPicture;
  browser: string;
  surface: Surface | undefined;
  pace: Pace;
  began: number;
  /** When each new picture of the last 10 seconds was taken. */
  taken: number[];
  width: number;
  height: number;
  problem: string | null;
  /** The problem is an error that LeafPeek caught. */
  caught: boolean;
  /** For the log's line each minute. */
  minute: { since: number; count: number; looked: number | null; gap: number; took: number[]; hidden: boolean };
}

export class Reading {
  private core: Core | null = null;
  private share: Share | null = null;
  private recovery: Recovery | undefined;
  private checking = false;
  private looking = false;
  private restarts: number[] = []; // when LeafPeek was made anew
  private readonly handed = new Map<string, string>(); // the last thing that each plugin was handed, for one that is made anew
  private broken = 0;
  private failed = false; // or has ended: nothing runs any more
  private hidden = false;
  private begins = false; // the page has said so
  private busy = false; // with a picture, also while its pixels are fetched
  private turn: ReturnType<typeof setTimeout> | undefined; // for a picture that waits until it is due
  private quiet: ReturnType<typeof setTimeout> | undefined;
  private late: ReturnType<typeof setTimeout> | undefined; // while the view waits for plugins
  private viewed: (() => void) | null = null; // for who waits until it does not
  /** The picture that the page asked for, and when it is due. */
  private wanted: { ask: number; due: number; timer: ReturnType<typeof setTimeout> | undefined } | null = null;

  /** @param stepped is called after each step, when nothing of LeafPeek runs. It may fail with `Broke`, as a step can */
  constructor(private readonly tell: (message: FromReader) => void, private readonly stepped: () => void = () => undefined) {}

  /** LeafPeek is there. A share may have begun before: its older pictures were thrown away meanwhile.
   * @param looking it was made as one that checks, and never begins: it looks at what is kept */
  start(core: Core, recovery?: Recovery, checking = false, looking = false): void {
    this.core = core;
    this.recovery = recovery;
    [this.checking, this.looking] = [checking, looking];
    this.tell({ type: "ready" });
    const share = this.share;
    if (share) this.try(() => core.sharedFrom(share.browser, share.surface));
    if (this.begins) this.begin();
    if (looking) this.try(() => this.pass(core.look()));
    this.rest();
    if (share) {
      share.began = share.minute.since = performance.now(); // the time to load is no slow reading
      share.pace.rest(LOADED, share.began);
    }
    this.wake();
  }

  /** Reads a share until it ends. A page hands over one at a time. */
  follow(pictures: ReadableStream<VideoFrame>, browser: string, surface?: Surface): void {
    const now = performance.now();
    const newest = new NewestPicture(pictures, { arrived: () => this.wake(), ended: (error) => this.over(error) });
    this.share = { newest, browser, surface, pace: new Pace(), began: now, taken: [], width: 0, height: 0, problem: null, caught: false,
      minute: { since: now, count: 0, looked: null, gap: 0, took: [], hidden: this.hidden } };
    if (this.core) this.try(() => this.core!.sharedFrom(browser, surface));
  }

  /** Whether this LeafPeek is there and does what it is asked. */
  runs(core: Core): boolean {
    return this.core === core && !this.failed;
  }

  send(ask: number, message: unknown): void {
    if (!this.core || this.failed) return; // the page answers for a reader that does not run
    this.try(() => {
      let reason: string | null;
      try {
        reason = this.core!.send(message);
      } catch (error) {
        this.tell({ type: "answer", ask, reason: words(error) });
        throw error;
      }
      this.tell({ type: "answer", ask, reason });
      if (reason === null) this.pass(this.core!.handle()); // also a new pace, by which the next picture that comes is taken
    });
  }

  /** Something for a plugin to show, which is drawn at once. The page is told whether the plugin has it. */
  hand(ask: number, plugin: string, data: string): void {
    let why: NotHanded | null = "not running"; // also when LeafPeek breaks over it: it is not handed over again then
    if (this.core && !this.failed) this.try(() => {
      const refused = this.core!.hand(plugin, data);
      if (refused === null) this.pass(this.core!.handle());
      if (refused === "not running") this.handed.delete(plugin); // what it had before is out of date
      else if (this.recovery) this.handed.set(plugin, data); // with "names" LeafPeek keeps it for its own plugin, which can get its place back
      why = refused;
    });
    this.tell({ type: "handed", ask, why });
  }

  /** Lets the plugins of a reader that checks start: now, or as soon as LeafPeek is there. */
  begin(): void {
    if (this.failed) return;
    this.begins = true;
    if (!this.core) return;
    this.try(() => this.pass(this.core!.begin()));
    this.share?.pace.rest(LOADED, performance.now()); // the pictures of that time still wait, the oldest first
    this.sleep(QUIET);
  }

  /** A picture for somebody else, so many seconds from now. The countdown is here and not in the page, whose timers the browser slows while it is hidden, as it is behind the game. What counts is the
   * moment: it is looked at when the timer fires and with each arriving picture, so the picture can come a little late, and never early. */
  picture(ask: number, seconds: number): void {
    if (this.failed) return; // the page answers for a reader that does not run
    this.unwanted("cancelled");
    this.wanted = { ask, due: performance.now() + 1000 * seconds, timer: undefined };
    if (!this.share) this.unwanted("share over");
    else if (this.share.surface !== "window") this.unwanted("not a window");
    else if (!this.busy) this.take(this.share);
  }

  noPicture(ask: number): void {
    if (this.wanted?.ask === ask) this.unwanted("cancelled");
  }

  private unwanted(why: NoPicture): void {
    const wanted = this.wanted;
    if (!wanted) return;
    clearTimeout(wanted.timer);
    this.wanted = null;
    this.tell({ type: "picture", ask: wanted.ask, picture: null, why });
  }

  /** Takes the picture that the page asked for, if it is due. Else it sets the timer anew. Says which. */
  private take(share: Share): boolean {
    const wanted = this.wanted!, now = performance.now();
    clearTimeout(wanted.timer);
    // The rest is waited for too: the pictures that came during a long look arrive in it, the oldest first. The next turn of the pace is not.
    const wait = Math.max(wanted.due - now, share.pace.resting(now));
    if (wait > 0) {
      wanted.timer = setTimeout(() => this.wanted === wanted && !this.busy && this.take(share), Math.ceil(wait));
      return false;
    }
    void this.during(() => this.taken(share, wanted));
    return true;
  }

  private async taken(share: Share, wanted: NonNullable<Reading["wanted"]>): Promise<void> {
    const newest = this.core && share.newest.take();
    if (newest) await this.look(share, newest); // it tells the view and the look first
    if (this.late !== undefined) await new Promise<void>((settle) => (this.viewed = settle)); // the view still waits for plugins, and is to be of this picture
    if (this.wanted !== wanted) return; // the reader has failed over it, the share has ended, or the page wants another one
    const began = performance.now();
    this.try(() => {
      const picture = this.core?.covered();
      if (!picture) return;
      this.wanted = null;
      this.tell({ type: "picture", ask: wanted.ask, picture });
    });
    if (this.wanted === wanted) this.unwanted("none");
    share.pace.alsoTook(performance.now() - began, performance.now());
  }

  setHidden(hidden: boolean): void {
    this.hidden = hidden;
    if (hidden && this.share) this.share.minute.hidden = true;
  }

  /** Ends the share and LeafPeek, whose plugins save then. Nothing is read or handled any more. Says whether LeafPeek ran, and whether it broke over it: then what the plugins wanted to save last can be missing. */
  async finish(): Promise<"did not run" | "ended" | "broke"> {
    const { core, share } = this;
    if (!core || this.failed) return "did not run";
    this.halt();
    if (share) this.tell({ type: "ended", error: null });
    try {
      const plugins = core.goodbye();
      if (plugins) await plugins;
      core.close();
    } catch (error) {
      console.error(error); // what it has written so far is saved all the same
      if (error instanceof Broke) this.rescue();
      return "broke";
    }
    return "ended";
  }

  private halt(): void {
    this.unwanted("share over");
    this.failed = true;
    clearTimeout(this.turn);
    clearTimeout(this.quiet);
    this.waitsNoMore();
    this.share?.newest.stop();
    this.share = null;
  }

  /** Ends everything that goes on here. The page is told why. */
  fail(error: unknown): void {
    if (this.failed) return;
    this.halt();
    console.error("LeafPeek's reader has failed.", error);
    const tell = (more = "") => this.tell({ type: "failed", why: words(error) + more });
    if (error instanceof Broke && this.recovery) void this.last().then((why) => tell(why === null ? "" : ` The last save could not be made: ${why}.`));
    else tell(); // the page ends the worker then
  }

  private last(): Promise<string | null> {
    let late: ReturnType<typeof setTimeout> | undefined;
    const waited = new Promise<string>((settle) => (late = setTimeout(() => settle("the browser has not finished it"), LAST)));
    return Promise.race([this.recovery!.last().catch(words), waited]).finally(() => clearTimeout(late));
  }

  private rescue(): void {
    try {
      this.recovery?.rescue();
    } catch (error) {
      console.error(error); // the files are still in the program that broke
    }
  }

  /** LeafPeek broke off. It goes on from what it had written, unless it broke too often. What broke it, such as a picture or a click, is not given to it again. */
  private anew(broke: Broke): void {
    for (let error = broke; ;) {
      this.waitsNoMore(); // that view never comes
      this.rescue();
      const now = performance.now();
      this.restarts = this.restarts.filter((at) => at > now - RESTARTS.within);
      if (!this.recovery || this.restarts.length >= RESTARTS.most) return this.fail(error);
      this.restarts.push(now);
      try {
        const core = this.core = this.recovery.make(this.looking || this.checking && !this.begins);
        if (this.looking) this.pass(core.look()); // all other plugins stay held in this one too
        if (this.share) core.sharedFrom(this.share.browser, this.share.surface);
        this.pass(core.step()); // its plugins start
        for (const [plugin, data] of this.handed) core.hand(plugin, data);
        if (this.handed.size > 0) this.pass(core.handle());
        return this.tell({ type: "restarted" });
      } catch (again) {
        if (!(again instanceof Broke)) return this.fail(again);
        console.error(again);
        error = again;
      }
    }
  }

  /** One picture at a time. What came while its pixels were fetched is looked at after it. */
  private async during(work: () => Promise<void>): Promise<void> {
    this.busy = true;
    try {
      await work();
    } finally {
      this.busy = false;
    }
    this.wake();
  }

  /** Called after each picture, by each arriving one, and by a timer for one that came too early. If the browser holds the timer back, the next picture is there first. */
  private wake(): void {
    clearTimeout(this.turn);
    const share = this.share;
    if (!share || !this.core || this.failed || this.busy) return;
    if (this.wanted && this.take(share)) return;
    const wait = share.pace.wait(performance.now());
    if (wait > 0) {
      this.turn = setTimeout(() => this.wake(), Math.ceil(wait));
      return;
    }
    const picture = share.newest.take();
    if (picture) void this.during(() => this.look(share, picture));
  }

  /** One look at the shared window: at a new picture, or at the last one again. */
  private async look(share: Share, picture: VideoFrame | null): Promise<void> {
    const began = performance.now(), core = this.core!;
    if (picture) {
      share.pace.take(began);
      share.taken = [...share.taken.filter((at) => at > began - WINDOW), began];
      [share.width, share.height, share.problem] = [picture.displayWidth, picture.displayHeight, null];
    }
    try {
      let read = () => core.again();
      if (picture) {
        read = await core.picture(picture);
        // While the pixels were fetched the share can have ended, or LeafPeek itself, or it was made anew
        if (this.share !== share || this.core !== core) return;
      }
      const step = read();
      this.pass(step);
      // An error that LeafPeek caught ends nothing, however often it comes: one screen of the game may cause it, and LeafPeek itself works.
      share.problem = step.error ?? step.refused ?? (share.caught ? null : share.problem);
      share.caught = step.error !== null;
      this.broken = 0;
    } catch (error) {
      share.problem = words(error);
      console.error(error);
      if (this.core !== core || this.failed) return; // it is over with that one anyway
      if (this.isBroken(error) || this.share !== share) return;
    } finally {
      picture?.close();
    }
    const now = performance.now(), took = now - began;
    share.pace.took(took, now, picture === null);
    this.tell({ type: "look", width: share.width, height: share.height, took, perSecond: this.rate(share, now), again: picture === null, slow: share.pace.slow, problem: share.problem });
    this.line(share, began, took, now);
    this.sleep(Math.max(QUIET, share.pace.wait(now) + LATE));
  }

  /** Nothing new came: ages, notices and what was sent go on all the same. */
  private rest(): void {
    if (!this.core || this.failed) return;
    if (this.busy) return this.sleep(QUIET);
    if (this.share && this.share.taken.length > 0) {
      void this.look(this.share, null);
      return;
    }
    this.try(() => this.pass(this.core!.step()));
    this.sleep(QUIET);
  }

  private sleep(milliseconds: number): void {
    clearTimeout(this.quiet);
    if (!this.failed) this.quiet = setTimeout(() => this.rest(), milliseconds);
  }

  /** The share has ended. No reading is under way: each is finished before anything else here runs. Pixels may still be fetched, and are dropped then (`look`). */
  private over(error: unknown): void {
    clearTimeout(this.turn);
    if (this.failed) return;
    this.unwanted("share over");
    this.share = null;
    if (this.core) this.try(() => this.core!.shareOver());
    this.tell({ type: "ended", error: error === null ? null : words(error) });
  }

  private pass(step: Step): void {
    if (this.share) this.share.pace.perSecond = step.per_second;
    this.show(step);
    this.stepped();
  }

  /** Something came from outside of LeafPeek, as a plugin's drawing does. That for a LeafPeek which has ended, or in whose place another one was made, is dropped.
   * @param asks tells it, and gives what follows for the page, or null for nothing */
  heard(core: Core, asks: () => Step | null): void {
    if (this.core !== core || this.failed) return;
    try {
      const step = asks();
      if (step) this.show(step);
    } catch (error) {
      console.error(error);
      this.isBroken(error); // and one that went well says nothing of the looks, which may throw each time
    }
  }

  /** Tells the page the view. When it waits for plugins, it is asked for after `WAITS` at the latest, counted from the first step that waits. */
  private show({ view, waits }: Step): void {
    if (view !== null) this.tell({ type: "view", view });
    if (!waits) return this.waitsNoMore();
    const core = this.core!;
    this.late ??= setTimeout(() => {
      this.late = undefined;
      this.heard(core, () => core.view());
      this.nobodyWaits(); // also when it could not be made
    }, WAITS);
  }

  private waitsNoMore(): void {
    clearTimeout(this.late);
    this.late = undefined;
    this.nobodyWaits();
  }

  private nobodyWaits(): void {
    this.viewed?.();
    this.viewed = null;
  }

  private try(work: () => void): void {
    try {
      work();
      this.broken = 0;
    } catch (error) {
      console.error(error);
      this.isBroken(error);
    }
  }

  private isBroken(error: unknown): boolean {
    if (error instanceof Broke) this.anew(error);
    else if (++this.broken >= BROKEN) this.fail(error);
    return this.failed;
  }

  private rate(share: Share, now: number): number {
    const since = Math.max(share.began, now - WINDOW);
    return share.taken.filter((at) => at >= since).length / (Math.max(1000, now - since) / 1000);
  }

  /** One line a minute in the browser's console. */
  private line(share: Share, began: number, took: number, now: number): void {
    const minute = share.minute;
    minute.gap = Math.max(minute.gap, began - (minute.looked ?? began));
    minute.looked = began;
    minute.count += 1;
    minute.took.push(took);
    if (now - minute.since < MINUTE) return;
    const seconds = (now - minute.since) / 1000;
    // With the time of day: lines that are missing, and a clock of this worker that stood still, show by it alone
    console.log(`${new Date().toTimeString().slice(0, 8)} LeafPeek looked ${minute.count} times in ${Math.round(seconds)} seconds, ${(minute.count / seconds).toFixed(2)} a second. The longest gap was ${Math.round(minute.gap)} ms, ` +
      `a look usually took ${Math.round(median(minute.took))} ms, and the page was ${minute.hidden ? "hidden, at least for a while" : "in front"}.`);
    share.minute = { since: now, count: 0, looked: began, gap: 0, took: [], hidden: this.hidden };
  }
}
