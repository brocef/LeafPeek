// Plays whole evenings of one player by chance, in one or two tabs: looking up prices, sharing the game, another tab that takes over, saves that fail or hang, readers that break, pages that are left. After each step it looks whether
// something happened that never may (`Evening.wrong`). The page's `Sharing`, the library's `BrowserReader` and its lock are the real ones. Made up are the browser's locks and channels, the disk, and the reader's worker, which does what
// web/library/src/reader/work.ts does, in its order. The clock is the test's, so an evening takes some milliseconds.
//
// The number of an evening decides all of its chances, so the same one is played each time. For more of them, or to play one again that failed:
//   FIRST_EVENING=420 EVENINGS=1 npx vitest run --project plain test/plain/evenings-by-chance.test.ts
import { BROKE_AT_ITS_END, BrowserReader } from "@leafpeek/web/reader";
import type { Share } from "@leafpeek/web/share";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { Sharing } from "../../app/(player)/sharing.ts";
// The package does not give out the class that holds the lock: only the worker uses it
import { heldElsewhere, Hold, onTaken, whenFree, type Channel, type Locks } from "../../node_modules/@leafpeek/web/dist/reader/hold.js";
import { GAME, OPENING } from "../made-up-reader.ts";

/** In two of the 300 evenings from this one on, 4385 and 4493, another tab asks the share's reader while the question after a fault of the one that looked still stands. That comes about once in a thousand. */
const FIRST = Number(process.env.FIRST_EVENING ?? 4301), EVENINGS = Number(process.env.EVENINGS ?? 300);
const STEPS = 45; // of an evening
const PART = "a-part-of-this-player", LOCK = `leafpeek:${PART}`;
const KEPT = { plugins: [{ name: "market_analyzer", without_game: true }] };
const BLIND = 5000; // milliseconds after which the check may say that it cannot see the game

/** By the test's clock. */
const wait = (milliseconds: number) => new Promise<void>((over) => setTimeout(over, milliseconds));
const pass = (milliseconds: number) => vi.advanceTimersByTimeAsync(milliseconds);

/** A lock that is held, or one that stands in line for it. The pages' own have no worker. */
type Lock = { name: string; mode: LockMode; worker: MadeUpWorker | null };
type Waiting = Lock & { grant: () => void };
type MadeUpShare = Share & { over: boolean };
type Press = [name: string, does: () => void];

class Evening {
  /** The first thing that went wrong. Nothing is played after it. */
  fault: string | null = null;
  /** What the player did and what happened to them, for whoever looks for the reason of a fault. */
  readonly steps: string[] = [];
  readonly workers: MadeUpWorker[] = [];
  /** What lies on the disk: the changes that the player made, by their numbers. */
  store = { version: 0, changes: new Set<number>() };
  disk: "works" | "fails" | "hangs" = "works";
  /** How many changes readers have taken. */
  taken = 0;
  /** Changes that are gone because the player went on without saving, or because a reader broke. */
  readonly given = new Set<number>();
  /** At the end nothing new goes wrong. */
  quiet = false;
  #held: Lock[] = [];
  #line: Waiting[] = [];
  readonly #channels = new Set<Channel & { name: string; worker: MadeUpWorker | null }>();
  #hanging: (() => void)[] = [];
  #seed: number;

  constructor(number: number) {
    this.#seed = number * 7919 + 17;
  }

  chance(): number {
    this.#seed = (this.#seed * 1664525 + 1013904223) >>> 0;
    this.#seed = (this.#seed ^ (this.#seed >>> 15)) >>> 0;
    return (this.#seed % 1000003) / 1000003;
  }
  /** Whether something happens that does so this often, from 0 to 1. Nothing does at the end. */
  happens = (often: number) => this.chance() < often && !this.quiet;
  pick = <T>(from: readonly T[]): T => from[Math.floor(this.chance() * from.length)]!;

  wrong(what: string): void {
    this.fault ??= what;
  }

  /** The browser's locks, as this worker or a page uses them. */
  locks(worker: MadeUpWorker | null): Locks {
    const request = (name: string, ...rest: unknown[]) => {
      const does = rest.pop() as (lock: { name: string } | null) => unknown, { mode = "exclusive", ifAvailable, signal } = (rest[0] ?? {}) as LockOptions;
      return new Promise((done, fail) => {
        const grant = () => {
          if (worker && !worker.alive) return; // it has ended since it asked
          const lock = { name, mode, worker };
          this.#held.push(lock);
          void Promise.resolve(does({ name })).then((value) => {
            this.#held = this.#held.filter((one) => one !== lock);
            this.#nextInLine();
            done(value);
          }, fail);
        };
        if (ifAvailable) return void setTimeout(() => (this.#isFree(name, mode) ? grant() : void Promise.resolve(does(null)).then(done)), 2 * this.chance());
        const waits = { name, mode, worker, grant };
        this.#line.push(waits);
        signal?.addEventListener("abort", () => {
          this.#line = this.#line.filter((one) => one !== waits);
          fail(signal.reason);
        });
        setTimeout(() => this.#nextInLine(), 2 * this.chance());
      });
    };
    const query = async () => {
      await wait(3 * this.chance());
      return { held: this.#held.map(({ name, mode }) => ({ name, mode })) };
    };
    return { request, query } as unknown as Locks;
  }
  #isFree(name: string, mode: LockMode): boolean {
    return !this.#held.some((lock) => lock.name === name && (mode === "exclusive" || lock.mode === "exclusive"));
  }
  #nextInLine(): void {
    for (const waits of [...this.#line]) {
      if (this.#line.find(({ name }) => name === waits.name) !== waits || !this.#isFree(waits.name, waits.mode)) continue;
      this.#line = this.#line.filter((one) => one !== waits);
      waits.grant();
    }
  }
  /** Who holds the player's data: a worker, or nobody. */
  get holder(): MadeUpWorker | null {
    return this.#held.find(({ name, mode }) => name === LOCK && mode === "exclusive")?.worker ?? null;
  }
  /** The browser clears up after a worker that has ended. */
  forget(worker: MadeUpWorker): void {
    this.#held = this.#held.filter((lock) => lock.worker !== worker);
    this.#line = this.#line.filter((lock) => lock.worker !== worker);
    this.#nextInLine();
  }

  readonly channel = (worker: MadeUpWorker | null) => (name: string): Channel => {
    const channel = {
      name, worker, onmessage: null as BroadcastChannel["onmessage"],
      postMessage: (data: unknown) => {
        for (const other of this.#channels) if (this.#channels.has(channel) && other !== channel && other.name === name) setTimeout(() => this.#channels.has(other) && (other.onmessage as ((event: { data: unknown }) => void) | null)?.({ data }), 4 * this.chance());
      },
      close: () => void this.#channels.delete(channel),
    };
    if (!worker || worker.alive) this.#channels.add(channel);
    return channel;
  };
  closeChannels(worker: MadeUpWorker): void {
    for (const channel of [...this.#channels]) if (channel.worker === worker) channel.close();
  }

  setDisk(disk: Evening["disk"]): void {
    this.disk = disk;
    this.steps.push(`the disk ${disk}`);
    if (disk !== "hangs") this.#hanging.splice(0).forEach((goOn) => goOn());
  }
  /** Settled once the disk does something again. */
  hangs = () => new Promise<void>((goOn) => void this.#hanging.push(goOn));
}

/** The worker of a reader. What it keeps are the numbers of the changes that it has taken. */
class MadeUpWorker {
  onmessage: ((event: { data: unknown }) => void) | null = null;
  onerror = null;
  alive = true;
  looks = false;
  share: MadeUpShare | null = null;
  /** Whether the player, or a break, lets it end with something that is not saved. */
  mayLose = false;
  /** Since when LeafPeek runs in it. */
  readyAt: number | null = null;
  readonly changes = new Set<number>();
  readonly #unsaved = new Set<number>();
  readonly #evening: Evening;
  readonly page: Page;
  #version = -1; // of what it read
  #began = false;
  #closed = false; // it has ended by itself, and the page has perhaps not heard so yet
  #ended = false; // LeafPeek in it
  #finishing = false;
  #breaks = false; // over its end
  #saving: Promise<string | null> | null = null;
  #hold: Hold | null = null;
  #take!: () => void;
  readonly #asked = new Promise<void>((take) => { this.#take = take; });
  #answer: () => void = () => undefined;
  #told = 0; // when the last message arrives at the page, and below when the last one of the page arrives here: they stay in order
  #heard = 0;

  constructor(evening: Evening, page: Page) {
    [this.#evening, this.page] = [evening, page];
    evening.workers.push(this);
  }

  get runs(): boolean {
    return this.alive && this.readyAt !== null && !this.#ended;
  }

  postMessage(message: { type: string } & Record<string, unknown>): void {
    this.#heard = Math.max(this.#heard, Date.now() + 4 * this.#evening.chance());
    setTimeout(() => { if (this.alive && !this.#closed) this.#hear(message); }, this.#heard - Date.now());
  }
  #tell(message: { type: string } & Record<string, unknown>): void {
    this.#told = Math.max(this.#told, Date.now() + 4 * this.#evening.chance());
    setTimeout(() => { if (this.alive) this.onmessage?.({ data: message }); }, this.#told - Date.now());
  }
  readonly #keeps = (state: string, more = {}) => this.#tell({ type: "keeping", ...OPENING, state, ...more });

  terminate(): void {
    if (!this.alive) return;
    this.alive = false;
    if (this.#unsaved.size > 0 && !this.mayLose) this.#evening.wrong("a reader was ended with changes that are not saved, and the player did not say so");
    for (const change of this.#unsaved) this.#evening.given.add(change);
    this.#evening.closeChannels(this);
    setTimeout(() => this.#evening.forget(this), this.#evening.chance() < 0.2 ? 2000 : 5 * this.#evening.chance()); // one in an endless loop holds its lock longer
  }

  fail(why: string): void {
    this.mayLose = this.#ended = true;
    this.#tell({ type: "failed", why });
  }

  #hear({ type, ...given }: { type: string } & Record<string, unknown>): void {
    if (type === "load") {
      this.looks = given.looking === true;
      void this.#load(given.waits === true);
    } else if (type === "take") this.#take();
    else if (type === "go_on") this.#answer();
    else if (type === "begin") this.#began = true;
    else if (type === "finish") void this.#finish();
    else if (type === "share") {
      this.share = given.pictures as unknown as MadeUpShare; // `madeUpShare` gives itself as its pictures
      if (this.#ended) this.#shareOver();
      else void this.share.ended.then(() => wait(1)).then(() => this.#shareOver());
    } else if (type === "send" && this.runs) {
      if (!this.looks && !this.#began) this.#evening.wrong("a change reached a reader before Start");
      const change = (this.#evening.taken += 1);
      this.changes.add(change);
      this.#unsaved.add(change);
      this.#tell({ type: "answer", ask: given.ask, reason: null });
    }
  }
  #shareOver(): void {
    if (!this.share) return;
    this.share = null;
    this.#tell({ type: "ended", error: null });
  }

  /** LeafPeek's program is loaded; false when that failed. */
  async #program(): Promise<boolean> {
    await wait(this.#evening.chance() * (this.#evening.chance() < 0.2 ? 4000 : 300));
    if (!this.#evening.happens(0.05)) return true;
    this.fail("a file is missing");
    return false;
  }

  async #load(waits: boolean): Promise<void> {
    const evening = this.#evening;
    if (waits) {
      if (!await this.#program()) return;
      await this.#asked;
    }
    const letGo = () => {
      this.#tell({ type: "leaving" });
      void this.#finish();
    };
    this.#hold = new Hold(PART, { elsewhere: () => this.#keeps("elsewhere"), unanswered: () => this.#keeps("unanswered"), letGo }, evening.locks(this), evening.channel(this));
    if (waits) this.#keeps("asking");
    await this.#hold.take(waits);
    this.#keeps("opening");
    if (!waits && !await this.#program()) return;
    await wait(100 * evening.chance());
    if (!this.alive || this.#closed) return;
    this.#version = evening.store.version;
    for (const change of evening.store.changes) this.changes.add(change);
    if (evening.happens(0.08)) {
      this.#keeps("damaged", { lost: ["a file"], files: 3 });
      await new Promise<void>((answer) => { this.#answer = answer; });
    }
    this.#keeps("on", { savedAt: 5 });
    this.readyAt = Date.now();
    this.#tell({ type: "ready" });
    while (this.runs) {
      if (this.share || this.looks) this.#tell({ type: "view", view: JSON.stringify(this.share ? GAME : KEPT) });
      if (this.share) this.#tell({ type: "look", width: 1, height: 1, took: 1, perSecond: 2, again: false, slow: null, problem: null });
      if (this.#unsaved.size > 0) void this.#save();
      await wait(400);
    }
  }

  #save(): Promise<string | null> {
    return (this.#saving ??= this.#saveNow().finally(() => { this.#saving = null; }));
  }
  async #saveNow(): Promise<string | null> {
    const evening = this.#evening, changes = new Set(this.changes);
    await wait(50 * evening.chance());
    if (evening.disk === "hangs") await evening.hangs();
    if (!this.alive) return "It has ended.";
    if (evening.disk === "fails") {
      this.#keeps("failing", { why: "the disk is full" });
      return "The disk is full.";
    }
    if (this.#unsaved.size === 0) return null;
    if (evening.holder !== this) evening.wrong("a reader saves without the lock");
    if (this.#version !== evening.store.version) evening.wrong("a reader saves over something newer than what it read");
    this.#version += 1;
    evening.store = { version: this.#version, changes };
    for (const change of changes) this.#unsaved.delete(change);
    this.#keeps("on", { savedAt: this.#version });
    return null;
  }

  async #finish(): Promise<void> {
    if (this.#finishing) return;
    this.#finishing = true;
    const why = await this.#lastSave();
    this.#finishing = false;
    this.#tell({ type: "finished", why });
    if (why !== null || !this.alive) return;
    this.#closed = true;
    setTimeout(() => {
      this.#evening.closeChannels(this);
      this.#evening.forget(this);
    }, 1);
  }
  async #lastSave(): Promise<string | null> {
    if (this.readyAt === null) return null; // one that still loads has nothing
    if (!this.#ended) {
      this.#ended = true;
      this.#breaks = this.#evening.happens(0.05);
      this.#shareOver();
      await wait(100 * this.#evening.chance());
    }
    await this.#saving;
    const why = await this.#save();
    if (why !== null || !this.alive) return why;
    const broke = this.#breaks;
    this.#breaks = false; // told once
    this.#hold!.free(); // also then: all that can be saved is saved
    return broke ? BROKE_AT_ITS_END : null;
  }
}

function madeUpShare(): MadeUpShare {
  let end: (by: "page") => void;
  const ended = new Promise<"page">((settle) => { end = settle; });
  const share = { over: false, browser: "A browser", source: () => ({ surface: "window", scale: 2 }), ended, stop: () => { share.over = true; end("page"); } } as unknown as MadeUpShare;
  return Object.assign(share, { pictures: share });
}

/** One tab. */
class Page {
  readonly sharing: Sharing;
  /** The windows that were chosen here. */
  readonly shares: MadeUpShare[] = [];
  readonly #evening: Evening;
  readonly #unwatch: () => void;
  #chooser: { give: (share: Share) => void; refuse: (error: Error) => void } | null = null;
  #gone = false;

  constructor(evening: Evening) {
    this.#evening = evening;
    const locks = evening.locks(null);
    this.sharing = new Sharing({
      version: "v1", part: PART, missing: () => [], mark: { isThere: () => false, set: () => undefined },
      tabs: {
        heldElsewhere: (part) => heldElsewhere(part, locks), whenFree: (part, signal) => whenFree(part, signal, locks),
        onTaken: (part, listener) => onTaken(part, listener, evening.channel(null)),
      },
      make: (address, options) => new BrowserReader(`https://a.site${address}`, options, () => new MadeUpWorker(evening, this) as unknown as Worker),
      choose: () => new Promise((give, refuse) => { this.#chooser = { give, refuse }; }),
    });
    this.#unwatch = this.sharing.watch();
    this.sharing.subscribe(() => this.#look());
  }

  get workers(): MadeUpWorker[] {
    return this.#evening.workers.filter((worker) => worker.page === this && worker.alive);
  }

  /** What the page shows is looked at after each change of it. */
  #look(): void {
    if (this.#gone) return;
    const { stage, blind, trouble } = this.sharing.current(), view = this.sharing.connection.current().view, { workers } = this;
    const evening = this.#evening;
    if (trouble && "why" in trouble && trouble.why === "") evening.wrong(`the page says "${trouble.what}" without a reason`);
    if (stage === "checking" && blind && !workers.some(({ looks, readyAt }) => !looks && readyAt !== null && Date.now() - readyAt >= BLIND)) evening.wrong("the check says too early that it cannot see the game");
    if (stage !== "reading" && stage !== "ended" && (view as { status_bar?: unknown } | null)?.status_bar !== undefined) evening.wrong("the game is drawn before Start");
    if (workers.filter(({ runs }) => runs).length > 1) evening.wrong("two readers run on one page");
  }

  /** What the player can press now, as ShareCard.tsx, LeaveCard and ShareStrip.tsx draw it, and the browser's chooser. */
  buttons(): Press[] {
    const { sharing } = this, { leaving, keeping, choosing, stage, waitsFor, canBegin, looks, elsewhere } = sharing.current(), chooser = this.#chooser;
    const share: Press = ["Share the game", () => void sharing.share()], stop: Press = ["Stop sharing", () => sharing.stop()];
    const presses: Press[] = [];
    if (chooser) {
      const close = (does: () => void) => () => { this.#chooser = null; does(); };
      presses.push(["close the chooser", close(() => chooser.refuse(Object.assign(new Error("Permission denied"), { name: "NotAllowedError" })))]);
      presses.push(["choose a window", close(() => { this.shares.push(madeUpShare()); chooser.give(this.shares.at(-1)!); })]);
    }
    if (leaving) {
      if (!leaving.asks) return presses;
      if (leaving.why !== null && leaving.why !== BROKE_AT_ITS_END) presses.push(["Try again", () => sharing.save()]);
      return [...presses, ["go on without saving", () => { this.#mayLose(); sharing.leaveNow(); }]];
    }
    if (keeping?.state === "damaged") return [...presses, ...(choosing ? [] : [["read again", () => void sharing.again()] satisfies Press]), ["Go on without them", () => sharing.goOn("without the lost files")]];
    if (stage === "loading") return waitsFor ? [...presses, stop] : presses;
    if (stage === "checking" && canBegin) presses.push(["Start", () => sharing.begin()]);
    if (stage === "checking" || stage === "reading") presses.push(stop);
    if (stage !== "reading" && !choosing) presses.push(share);
    if (stage === "before" && looks === null && !elsewhere && !choosing) presses.push(["Look up prices", () => sharing.lookUp()]);
    return presses;
  }
  /** Presses the first of these that is there. */
  press(...names: string[]): boolean {
    const found = names.flatMap((name) => this.buttons().filter(([one]) => one === name))[0];
    found?.[1]();
    return found !== undefined;
  }
  #mayLose(): void {
    for (const worker of this.workers) worker.mayLose = true;
  }

  /** The player signs out, and answers what the page asks. */
  async signOut(): Promise<void> {
    let left = false;
    void this.sharing.leave().then(() => { left = true; });
    for (let second = 0; second < 40 && !left; second++) {
      if (second === 10) this.#evening.setDisk("works");
      if (this.sharing.current().leaving?.why === BROKE_AT_ITS_END) this.sharing.leaveNow();
      else this.press("Try again", "choose a window");
      await pass(1000);
    }
    if (!left) this.#evening.wrong("the page cannot be left");
    this.#nothingIsLeft();
  }
  /** The player has deleted their data. */
  async drop(): Promise<void> {
    this.#mayLose();
    this.sharing.drop();
    this.press("choose a window");
    await pass(20);
    this.#nothingIsLeft();
  }
  #nothingIsLeft(): void {
    if (this.workers.length > 0) this.#evening.wrong("a reader is left on a page that was left");
    if (this.shares.some(({ over }) => !over)) this.#evening.wrong("a window is still shared on a page that was left");
  }
  /** The tab is closed. */
  close(): void {
    this.#gone = true;
    this.#mayLose();
    for (const worker of this.workers) worker.terminate();
    this.#unwatch();
  }
}

/** Gives back what went wrong, or null. */
async function play(number: number): Promise<string | null> {
  vi.clearAllTimers(); // of the evening before
  const events = new EventTarget();
  vi.stubGlobal("addEventListener", events.addEventListener.bind(events));
  vi.stubGlobal("removeEventListener", events.removeEventListener.bind(events));
  const evening = new Evening(number), { pick, steps } = evening;
  const pages = evening.chance() < 0.6 ? [new Page(evening), new Page(evening)] : [new Page(evening)];
  await pass(20);
  for (let step = 0; step < STEPS && evening.fault === null; step++) {
    const at = Math.floor(evening.chance() * pages.length), page = pages[at]!, what = evening.chance();
    const notes = (did: string) => steps.push(`tab ${at + 1}: ${did}`);
    if (what < 0.55) {
      const buttons = page.buttons();
      if (buttons.length > 0) {
        const [name, does] = pick(buttons);
        notes(name);
        does();
      }
    } else if (what < 0.72) void page.sharing.connection.send({ typed: "a change" });
    else if (what < 0.8) evening.setDisk(pick(["works", "works", "fails", "hangs"]));
    else if (what < 0.84) {
      notes("the browser ends the share");
      page.shares.at(-1)?.stop();
    } else if (what < 0.87) {
      if (page.workers.length > 0) {
        notes("a reader breaks");
        pick(page.workers).fail("out of memory");
      }
    } else if (what < 0.895) { // the page goes, and the player opens another one
      const how = pick(["signs out", "deletes the data", "closes the tab"]);
      notes(how);
      if (how === "signs out") await page.signOut();
      if (how === "deletes the data") await page.drop();
      page.close();
      pages[at] = new Page(evening);
    }
    await pass(pick([0, 1, 2, 3, 5, 20, 200, 1000, 3000, 11_000]));
  }

  steps.push("from here on everything works, and the player answers what is asked");
  evening.quiet = true;
  evening.setDisk("works");
  for (let round = 0; round < 6; round++) {
    await pass(16_000);
    for (const page of pages) {
      if (page.sharing.current().leaving?.why === BROKE_AT_ITS_END) page.sharing.leaveNow();
      else page.press("close the chooser", "Try again", "Go on without them");
    }
  }
  await pass(16_000);
  for (const page of pages) {
    const { leaving, elsewhere } = page.sharing.current(), { workers } = page, { holder } = evening;
    if (leaving || page.buttons().length === 0) evening.wrong("a page is stuck");
    if (page.shares.some((share) => !share.over && !workers.some((worker) => worker.share === share))) evening.wrong("a window is shared that nobody reads");
    if (workers.length > 1) evening.wrong("a page has two readers");
    if (elsewhere !== (holder !== null && holder.page !== page)) evening.wrong("a page is wrong about whether LeafPeek runs in another tab");
  }
  for (const page of pages) {
    const isThere = () => {
      const { stage, canBegin, blind } = page.sharing.current();
      return (stage === "checking" && canBegin) || (stage === "reading" && !blind);
    };
    for (let tries = 0; tries < 10 && !isThere() && evening.fault === null; tries++) {
      if (page.press("Share the game")) page.press("choose a window");
      await pass(8000);
    }
    if (!isThere()) evening.wrong("a page does not come to the check any more");
  }
  for (let change = 1; change <= evening.taken; change++) {
    if (!evening.store.changes.has(change) && !evening.given.has(change) && !evening.workers.some(({ alive, changes }) => alive && changes.has(change))) evening.wrong("a change is lost, and the player did not say so");
  }
  for (const page of pages) page.close();
  return evening.fault === null ? null : `evening ${number}: ${evening.fault}\n  ${steps.join("\n  ")}`;
}

beforeEach(() => {
  vi.useFakeTimers({ now: 1e12, toFake: ["setTimeout", "clearTimeout", "setInterval", "clearInterval", "Date", "performance"] });
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

it(`${EVENINGS} evenings by chance, from number ${FIRST} on: no change is lost, no page is stuck, and none says what is not so`, async () => {
  const faults: string[] = [];
  for (let number = FIRST; number < FIRST + EVENINGS && faults.length < 3; number++) {
    const fault = await play(number);
    if (fault !== null) faults.push(fault);
  }
  expect(faults.join("\n\n")).toBe("");
}, 60_000 + 200 * EVENINGS);
