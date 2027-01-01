// The way of the player from "Share the game" to reading (app/(player)/sharing.ts), with a made-up reader and chooser and a clock that the test moves.
import { BROKE_AT_ITS_END, FILE_TOO_LARGE, MOST_FOR_RECORDS, MOST_KEPT, type Keeping } from "@leafpeek/web/reader";
import type { Share } from "@leafpeek/web/share";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { LeaveCard, ShareCard } from "../../app/(player)/ShareCard.tsx";
import { mustBeSeen, Sharing } from "../../app/(player)/sharing.ts";
import { AGAIN, CANNOT, CANNOT_SEE, elsewhereWords, keepingWords, keptQuestion, NO_ANSWER, NORMAL_SIZE, notSaved, seenWords, sideBarSays, silentWords, troubleWords, windowWords } from "../../app/(player)/sharing-words.ts";
import { GAME, MadeUpReader, madeUpShare, NOTHING, OPENING, value } from "../made-up-reader.ts";

let readers: MadeUpReader[];
let addresses: string[];
let events: string[];
let chooser: { give: (share: Share) => void; refuse: (error: Error) => void };
let page: EventTarget;
let sharing: Sharing;
/** The browser's other tabs: whether one of them holds the part, and whoever waits for the end of that. */
let tabs: { held: boolean; waiting: (() => void)[]; taken: Set<() => void> };
const PART = "a-part-of-this-player";
const theTabs = {
  heldElsewhere: async (part: string) => part === PART && tabs.held,
  whenFree: (_: string, signal: AbortSignal) => new Promise<void>((free, stopped) => { tabs.waiting.push(free); signal.addEventListener("abort", () => stopped(signal.reason)); }),
  onTaken: (_: string, listener: () => void) => { tabs.taken.add(listener); return () => void tabs.taken.delete(listener); },
};
/** Another tab gets the part, or lets it go. */
async function otherTab(held: boolean): Promise<void> {
  tabs.held = held;
  if (held) tabs.taken.forEach((listener) => listener());
  else tabs.waiting.splice(0).forEach((free) => free());
  await settled();
}

/** Whether something was once kept in this browser. */
/** Each reader's question for the mark. */
let asked: (() => boolean | undefined)[];
let marked: boolean | undefined; // undefined: the browser refuses to say
const mark = { isThere: (part: string) => part === PART && marked, set: vi.fn(() => { marked = true; }) };

const make = (version: string | null = "v1", lacks: string[] = []) => new Sharing({
  version,
  part: PART,
  tabs: theTabs,
  mark,
  missing: () => lacks,
  make: (address, options) => {
    events.push(`reader ${JSON.stringify(options)}`);
    addresses.push(address);
    asked.push(options.marked);
    readers.push(new MadeUpReader("looking" in options));
    const made = readers.at(-1)!;
    if ("waits" in options) made.keeps({ state: "waiting" });
    // Its asking reaches the one that looks a moment later
    made.take.mockImplementation(() => { for (const other of readers) if (other.looking) queueMicrotask(() => other.isAsked()); });
    return made;
  },
  choose: () => {
    events.push("chooser");
    return new Promise((give, refuse) => { chooser = { give, refuse }; });
  },
});
const settled = () => vi.advanceTimersByTimeAsync(0);
const pass = (seconds: number) => vi.advanceTimersByTimeAsync(seconds * 1000);
const reader = () => readers.at(-1)!;
const stage = () => sharing.current().stage;
/** Whether the browser would ask before the page is left. */
const asks = () => !page.dispatchEvent(new Event("beforeunload", { cancelable: true }));

/** Presses the button, and chooses a window. */
async function choose(share = madeUpShare()): Promise<Share> {
  void sharing.share();
  chooser.give(share);
  await settled();
  return share;
}
/** Up to the check, with the game in sight. */
async function check(): Promise<Share> {
  const share = await choose();
  reader().set({ stage: "ready" });
  reader().looks(GAME);
  return share;
}
async function start(): Promise<Share> {
  const share = await check();
  sharing.begin();
  return share;
}

beforeEach(() => {
  vi.useFakeTimers({ now: new Date(2026, 11, 23, 9, 5, 7) });
  [readers, addresses, events, page] = [[], [], [], new EventTarget()];
  [marked, asked] = [false, []];
  mark.set.mockClear();
  tabs = { held: false, waiting: [], taken: new Set() };
  vi.stubGlobal("addEventListener", page.addEventListener.bind(page));
  vi.stubGlobal("removeEventListener", page.removeEventListener.bind(page));
  sharing = make();
});
afterEach(async () => {
  void sharing.leave();
  await settled(); // a last save that fails is told a moment later
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("the press", () => {
  it("makes the reader and opens the chooser at once, in this order, and waits for nothing in between", async () => {
    void sharing.share();
    expect(events).toEqual([`reader {"checking":true,"keep":"${PART}"}`, "chooser"]); // with no turn in between
    expect(addresses).toEqual(["/reader/v1/worker.js"]);
    expect(sharing.current()).toMatchObject({ stage: "before", choosing: true });
    void sharing.share(); // a second press while the chooser is open
    expect(events).toHaveLength(2);
  });

  it("nothing is loaded before it", () => {
    expect(readers).toEqual([]);
    expect(sharing.current()).toMatchObject({ stage: "before", cannot: null, choosing: false, trouble: null, hasLog: false });
  });

  it.each([["browser", make.bind(null, "v1", ["getDisplayMedia"])], ["site", make.bind(null, null, [])], ["browser", make.bind(null, null, ["MediaStreamTrackProcessor"])]] as const)(
    "does nothing where the %s cannot, and the page can say so", async (what, made) => {
      sharing = made();
      expect(sharing.current().cannot).toBe(what);
      await sharing.share();
      expect(events).toEqual([]);
      expect(CANNOT[what]).toMatch(what === "browser" ? /Chrome or Edge/ : /without LeafPeek's reader/);
    });

  it("a reader that cannot even be made is told, and no chooser opens", async () => {
    sharing = new Sharing({ version: "v1", part: PART, tabs: theTabs, mark, missing: () => [], make: () => { throw new Error("refused"); }, choose: () => { throw new Error("not asked"); } });
    await sharing.share();
    expect(sharing.current()).toMatchObject({ stage: "before", choosing: false, trouble: { what: "not loaded", why: "refused" } });
  });
});

describe("another tab of this browser", () => {
  let unwatch: () => void;
  const watch = async () => { unwatch = sharing.watch(); await settled(); };
  afterEach(() => unwatch());

  it("that has LeafPeek takes the button away, also when it gets it later, and gives it back at its end", async () => {
    tabs.held = true;
    await watch();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, trouble: null });
    expect(elsewhereWords(sharing.current())).toBe("LeafPeek runs in another tab of this browser.");
    expect(events).toEqual([]);
    await otherTab(false);
    expect(sharing.current().elsewhere).toBe(false);
    await otherTab(true);
    expect(sharing.current().elsewhere).toBe(true);
    await otherTab(false);
    await check();
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, elsewhere: false });
  });

  it("is looked for again after its end, since a third one can stand in line", async () => {
    tabs.held = true;
    await watch();
    tabs.waiting.splice(0).forEach((free) => free()); // free for a moment, and held again when it looks
    await settled();
    expect(sharing.current().elsewhere).toBe(true);
    expect(tabs.waiting).toHaveLength(1);
  });

  it("that gets it while this one looks is not missed", async () => {
    unwatch = sharing.watch(); // it asks the browser, which says that nobody has it
    tabs.held = true;
    tabs.taken.forEach((listener) => listener());
    await settled();
    expect(sharing.current().elsewhere).toBe(true);
  });

  it("is not this page's own reader, which holds the part from its press on, also after the share", async () => {
    await watch();
    const share = await start();
    await otherTab(true); // the page hears of its own reader in the same way
    expect(sharing.current()).toMatchObject({ stage: "reading", elsewhere: false });
    share.stop();
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "ended", elsewhere: false });
  });

  it("that was quicker ends this reader and its share, without a word of trouble", async () => {
    await watch();
    const share = await choose();
    tabs.held = true;
    reader().keeps({ state: "elsewhere" });
    await settled();
    expect(share.stop).toHaveBeenCalled();
    expect(reader().end).toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, choosing: false, trouble: null });
    expect(asks()).toBe(false);
    await otherTab(false);
    expect(sharing.current().elsewhere).toBe(false);
    await check();
    expect([readers.length, sharing.current().canBegin]).toEqual([2, true]);
  });

  it("that was quicker while the chooser is still open: the window chosen then is not shared", async () => {
    await watch();
    void sharing.share();
    tabs.held = true;
    reader().keeps({ state: "elsewhere" });
    const share = madeUpShare();
    chooser.give(share);
    await settled();
    expect(share.stop).toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, choosing: false, trouble: null });
  });

  it("that was quicker is found also when this page's reader fails before it can say so, and why it failed stays", async () => {
    await watch();
    await choose();
    await otherTab(true);
    expect(sharing.current().elsewhere).toBe(false);
    reader().stopAs("failed", "a file is missing");
    await settled();
    expect(sharing.current()).toMatchObject({ elsewhere: true, trouble: { what: "not loaded", why: "a file is missing" } });
  });

  it("does not take away that a reader stopped here, which offers its log", async () => {
    await watch();
    await start();
    reader().keeps({ state: "on" });
    tabs.held = true; // by this page's own reader, which lets it go a moment after its end
    reader().stopAs("failed", "LeafPeek broke");
    await settled();
    expect(sharing.current().elsewhere).toBe(false);
    await otherTab(true);
    expect(sharing.current()).toMatchObject({ elsewhere: true, hasLog: true, trouble: { what: "reader stopped" } });
  });

  it("that got it before this page heard of its own reader's failure is found a little later, when that reader has let go for sure", async () => {
    await watch();
    await start();
    reader().keeps({ state: "on" });
    await otherTab(true); // it stood in line, and the page takes the word for that of its own reader
    reader().stopAs("failed", "LeafPeek broke");
    await pass(2.9);
    expect(sharing.current().elsewhere).toBe(false);
    await pass(0.2);
    expect(sharing.current()).toMatchObject({ elsewhere: true, trouble: { what: "reader stopped" } });
  });

  it.each(["visibilitychange", "focus"])("that got it while this one slept is found when the player comes back (%s)", async (event) => {
    await watch();
    tabs.held = true;
    await pass(60);
    expect(sharing.current().elsewhere).toBe(false);
    page.dispatchEvent(new Event(event));
    await settled();
    expect(sharing.current().elsewhere).toBe(true);
  });

  it("a browser that does not say leaves the button, and nothing is watched where no game can be shared", async () => {
    vi.spyOn(theTabs, "heldElsewhere").mockRejectedValue(new Error("no locks"));
    await watch();
    expect(sharing.current().elsewhere).toBe(false);
    unwatch();
    expect(tabs.taken.size).toBe(0);
    vi.restoreAllMocks();
    sharing = make("v1", ["getDisplayMedia"]);
    tabs.held = true;
    await watch();
    expect([sharing.current().elsewhere, tabs.taken.size]).toEqual([false, 0]);
  });
});

describe("`Use it here`", () => {
  let unwatch: () => void;
  beforeEach(async () => {
    tabs.held = true;
    unwatch = sharing.watch();
    await settled();
  });
  afterEach(() => unwatch());
  /** The reader has asked, and got the part. */
  const gets = () => { reader().keeps({ state: "asking" }); reader().keeps({ state: "opening" }); };

  it("makes a reader that waits and opens the chooser at once, and asks the other tab only once a window was chosen", async () => {
    void sharing.share();
    expect(events).toEqual([`reader {"checking":true,"keep":"${PART}","waits":true}`, "chooser"]); // with no turn in between
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, choosing: true });
    expect(reader().take).not.toHaveBeenCalled();
    const share = madeUpShare();
    chooser.give(share);
    await settled();
    expect(reader().take).toHaveBeenCalledOnce();
    expect(reader().reads).toBe(share);
    expect(sharing.current()).toMatchObject({ stage: "loading", waitsFor: null });
    reader().keeps({ state: "asking" });
    expect(sharing.current()).toMatchObject({ stage: "loading", waitsFor: "the save" });
    reader().keeps({ state: "opening" });
    expect(sharing.current()).toMatchObject({ stage: "loading", waitsFor: null, elsewhere: false });
    reader().keeps({ state: "on" });
    reader().set({ stage: "ready" });
    reader().looks(GAME);
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, elsewhere: false, trouble: null });
  });

  it("with the chooser closed changes nothing: the reader goes, and the button stays until the other tab is closed", async () => {
    void sharing.share();
    chooser.refuse(Object.assign(new Error("Permission denied"), { name: "NotAllowedError" }));
    await settled();
    expect([reader().take.mock.calls.length, reader().end.mock.calls.length]).toEqual([0, 1]);
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, choosing: false, trouble: { what: "no window" } });
    await otherTab(false);
    expect(sharing.current().elsewhere).toBe(false);
  });

  it("without an answer says so, holds the window, and goes on by itself as soon as the other tab is gone", async () => {
    const share = await choose();
    reader().keeps({ state: "asking" });
    reader().keeps({ state: "unanswered" });
    expect(sharing.current()).toMatchObject({ stage: "loading", waitsFor: "the player" });
    expect(NO_ANSWER).toBe("The other tab does not answer. It may not be able to save; look there first. Close it, and LeafPeek goes on here by itself.");
    expect(sideBarSays(sharing.current())).toMatchObject({ text: "The other tab does not answer", tone: "warning" });
    await pass(600);
    expect(share.stop).not.toHaveBeenCalled();
    expect(reader().end).not.toHaveBeenCalled();
    reader().keeps({ state: "opening" });
    reader().set({ stage: "ready" });
    reader().looks(GAME);
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, waitsFor: null });
  });

  it.each<[string, (share: Share) => void]>([["by the button", () => sharing.stop()], ["by the browser", (share) => share.stop()]])(
    "whose share ends before it has the data, %s, gives up: it must not get them later without a window", async (_, end) => {
      const share = await choose();
      reader().keeps({ state: "asking" });
      end(share);
      await settled();
      expect(reader().end).toHaveBeenCalled();
      expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, waitsFor: null, trouble: { what: "ended before Start" } });
    });

  it("a share that ends once it has the data ends no reader", async () => {
    await choose();
    gets();
    sharing.stop();
    await settled();
    expect(reader().end).not.toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: false, trouble: { what: "ended before Start" } });
  });

  it("in two tabs at once: the one that is not first gives its window back, and has the button again", async () => {
    const share = await choose();
    reader().keeps({ state: "elsewhere" });
    await settled();
    expect(share.stop).toHaveBeenCalled();
    expect(reader().end).toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, trouble: null });
  });

  it("whose reader fails before it asks says so, and the button is there again", async () => {
    await choose();
    reader().stopAs("failed", "a file is missing");
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, trouble: { what: "not loaded" } });
  });
});

describe("another tab that takes over", () => {
  let unwatch: () => void;
  beforeEach(() => { unwatch = sharing.watch(); });
  afterEach(() => unwatch());

  it.each([["reads", start], ["checks", check]] as const)("a tab that %s saves, and then says where LeafPeek runs now", async (_, until) => {
    const share = await until();
    let saved!: (why: null) => void;
    reader().letGo(new Promise((done) => { saved = done; }));
    await settled();
    expect(share.stop).toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ handsOver: true, leaving: { asks: false, why: null } });
    expect(sideBarSays(sharing.current())!.text).toBe("LeafPeek is saving");
    expect(reader().end).not.toHaveBeenCalled();
    expect(asks()).toBe(true); // closing it now would lose what is not saved yet
    await sharing.share(); // nothing begins meanwhile
    expect(readers).toHaveLength(1);
    tabs.held = true; // the other tab stands in line
    saved(null);
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "before", handsOver: false, leaving: null, elsewhere: true, trouble: null });
    expect(elsewhereWords(sharing.current())).toBe("LeafPeek runs in another tab of this browser now.");
    expect(sharing.connection.current()).toMatchObject({ state: "not_shared", view: null });
    expect(asks()).toBe(false);
    await pass(60);
    expect(sharing.current().leaving).toBeNull();

    // And back again.
    void sharing.share();
    expect(events.at(-2)).toContain('"waits":true');
    chooser.refuse(Object.assign(new Error(), { name: "NotAllowedError" }));
  });

  it("a tab that still loads has nothing to save", async () => {
    await choose();
    tabs.held = true;
    reader().letGo(Promise.resolve(null));
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, leaving: null, trouble: null });
  });

  it("a tab that cannot save keeps the last values, says why, and ends only when it could save or the player says so", async () => {
    await start();
    reader().letGo(Promise.resolve("The disk is full."));
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "ended", handsOver: true, elsewhere: false, leaving: { asks: true, why: "The disk is full." } });
    expect(sharing.connection.current().view).toBe(GAME);
    expect(mustBeSeen(sharing.current())).toBe(false); // it still draws the game, which another account must not see
    await pass(600);
    expect(reader().end).not.toHaveBeenCalled();
    expect(asks()).toBe(true);
    void sharing.again(); // nothing begins meanwhile
    expect(readers).toHaveLength(1);
    sharing.save();
    await settled();
    expect(sharing.current().leaving).toEqual({ asks: true, why: "The disk is full." });
    tabs.held = true;
    sharing.leaveNow();
    await settled();
    expect(reader().end).toHaveBeenCalledOnce();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, leaving: null, handsOver: false });
  });

  it("a tab whose save gives no answer asks after 10 seconds, and goes on by itself when it comes after all", async () => {
    await start();
    let saved!: (why: null) => void;
    reader().letGo(new Promise((done) => { saved = done; }));
    await pass(10.1);
    expect(sharing.current().leaving).toEqual({ asks: true, why: null });
    tabs.held = true;
    saved(null);
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, leaving: null });
  });

  it("a tab that let go says so for as long as LeafPeek runs nowhere, and no more once it has it again", async () => {
    await start();
    reader().letGo(Promise.resolve(null)); // and the tab that asked is closed
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: false, tookOver: true, trouble: null });
    expect(elsewhereWords(sharing.current())).toBe("LeafPeek stopped here to go on in another tab of this browser, but it does not run there now.");
    await otherTab(true);
    expect(elsewhereWords(sharing.current())).toBe("LeafPeek runs in another tab of this browser now.");
    await otherTab(false);
    expect(elsewhereWords(sharing.current())).toMatch(/^LeafPeek stopped here/);
    await check();
    expect(elsewhereWords(sharing.current())).toBeNull();
    sharing.stop();
    await settled();
    expect(elsewhereWords(sharing.current())).toBeNull();
  });

  it("a page that is left at the same time goes as soon as that save is done", async () => {
    await start();
    let saved!: (why: null) => void;
    reader().letGo(new Promise((done) => { saved = done; }));
    const gone = vi.fn();
    void sharing.leave().then(gone);
    await settled();
    expect(gone).not.toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ handsOver: false, leaving: { asks: false } });
    saved(null);
    await settled();
    expect(gone).toHaveBeenCalled();
  });

  it("a page that is left while its reader ends by another tab's asking goes too, though its own last answer was a failure", async () => {
    await start();
    reader().saves = async () => "The disk is full.";
    const gone = vi.fn();
    void sharing.leave().then(gone);
    await settled();
    expect(gone).not.toHaveBeenCalled();
    reader().letGo(Promise.resolve(null));
    await settled();
    expect(gone).toHaveBeenCalled();
  });
});

describe("no window", () => {
  const refuse = async (error: Error) => {
    void sharing.share();
    chooser.refuse(error);
    await settled();
  };

  it("a closed chooser is told, and the reader goes on loading for the next press", async () => {
    await refuse(Object.assign(new Error("Permission denied"), { name: "NotAllowedError" }));
    const { trouble, choosing } = sharing.current();
    expect([trouble, choosing, stage()]).toEqual([{ what: "no window" }, false, "before"]);
    expect(troubleWords(trouble!, false)).toEqual(["No window was shared. Press the button to choose one."]);
    expect(troubleWords(trouble!, true)[1]).toMatch(/Did no list of windows open\? Then macOS does not let.*open the browser again\./);
    void sharing.share();
    expect(sharing.current().trouble).toBeNull();
    expect(readers).toHaveLength(1);
    expect(reader().end).not.toHaveBeenCalled();
  });

  it("any other error is told in the browser's words", async () => {
    await refuse(new Error("Could not start video source"));
    expect(troubleWords(sharing.current().trouble!, true)).toEqual(["The browser could not share the window: Could not start video source."]);
  });

  it("closing the chooser of `Choose another window` changes nothing of the share", async () => {
    const share = await check();
    await refuse(Object.assign(new Error(), { name: "NotAllowedError" }));
    expect(share.stop).not.toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, trouble: { what: "no window" } });
  });
});

describe("loading and the check", () => {
  it("it is told that LeafPeek loads, and then the check begins", async () => {
    await choose();
    expect(sharing.current()).toMatchObject({ stage: "loading" });
    expect(sideBarSays(sharing.current())!.text).toBe("LeafPeek is loading");
    reader().set({ stage: "ready" });
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: false, blind: false });
    expect(sideBarSays(sharing.current())!.text).toBe("Checking the window");
  });

  it("Start comes with the first status bar, and what was seen is told", async () => {
    await check();
    const { canBegin, seen } = sharing.current();
    expect(canBegin).toBe(true);
    expect(seenWords(seen)).toEqual([["Status bar", "Level 41 · HP 1,381 of 1,381"], ["Map", "Kerning City"], ["Interface", "Double size: everything can be read"]]);
    expect(windowWords(sharing.current())).toEqual([]);
  });

  it("a map without a name, no minimap and values that were not read are told, and never hold up Start", async () => {
    await check();
    reader().looks({ ...GAME, values: {} });
    expect(seenWords(sharing.current().seen).map(([, seen]) => seen)).toEqual(["Seen", "Seen, without a name", "Double size: everything can be read"]);
    const old = Object.fromEntries(Object.entries(GAME.values).map(([name, { value: what }]) => [name, value(what, 3)])); // kept from a picture before
    reader().looks({ ...GAME, values: old });
    expect(seenWords(sharing.current().seen).map(([, seen]) => seen)).toEqual(["Seen", "Seen, without a name", "Double size: everything can be read"]);
    reader().looks({ ...GAME, areas: {} }); // the values still hold the name from before
    expect(seenWords(sharing.current().seen)[1]![1]).toBe("Not seen. The minimap may be closed; LeafPeek works without it.");
    expect(sharing.current().canBegin).toBe(true);
  });

  it("normal size is told, and only while there is a status bar: without one the scale says nothing", async () => {
    await check();
    reader().looks({ ...GAME, scale: 1 });
    expect(windowWords(sharing.current())).toEqual([NORMAL_SIZE]);
    expect(sharing.current().canBegin).toBe(true);
    reader().looks(NOTHING);
    expect(windowWords(sharing.current())).toEqual([]);
    expect(seenWords(sharing.current().seen).map(([, seen]) => seen)).toEqual(["Not seen", expect.stringContaining("Not seen"), "Not seen"]);
  });

  it("a picture that could not be read is told in the check and after Start", async () => {
    await check();
    reader().looks(GAME, "it is too large.");
    expect(windowWords(sharing.current())).toEqual(["The newest picture could not be read: it is too large."]);
    sharing.begin();
    expect(windowWords(sharing.current())).toEqual(["The newest picture could not be read: it is too large."]);
  });

  it("a picture that could not be read shows nothing of the window: the view beside it is of the one before", async () => {
    await check();
    await choose();
    for (let second = 0; second < 5; second++) { reader().looks(GAME, "it is too large"); await pass(1); }
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: false, blind: true, seen: { bar: null, map: null, double: null } });
    reader().looks(GAME);
    expect(sharing.current()).toMatchObject({ canBegin: true, blind: false });
  });

  it("without a status bar the game cannot be seen after 5 seconds, counted from when the reader could look", async () => {
    await choose();
    await pass(20);
    expect(sharing.current().blind).toBe(false); // it still loads
    reader().set({ stage: "ready" });
    for (let second = 0; second < 4; second++) { reader().looks(NOTHING); await pass(1); }
    expect(sharing.current()).toMatchObject({ blind: false, canBegin: false });
    await pass(1);
    expect(sharing.current()).toMatchObject({ blind: true, canBegin: false });
    expect(windowWords(sharing.current())).toEqual([CANNOT_SEE]);
    reader().looks(GAME);
    expect(sharing.current()).toMatchObject({ blind: false, canBegin: true });
  });

  it("the same when no picture comes at all, and when the views go on without one", async () => {
    await check();
    for (let second = 0; second < 5; second++) { reader().sees({ ...GAME, age: second }); await pass(1); }
    expect(sharing.current()).toMatchObject({ blind: true, canBegin: false });
    sharing.begin();
    expect(reader().begin).not.toHaveBeenCalled();
  });

  it("another window ends the old share only when it was chosen, and is checked from the beginning", async () => {
    const [first, second] = [await check(), madeUpShare()];
    void sharing.share();
    await pass(1);
    expect(first.stop).not.toHaveBeenCalled();
    const stages = new Set<string>();
    const stop = sharing.subscribe(() => stages.add(`${stage()} ${sharing.current().trouble?.what}`));
    chooser.give(second);
    await settled();
    stop();
    expect(first.stop).toHaveBeenCalled();
    expect(reader().reads).toBe(second);
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: false, trouble: null, seen: { bar: null } });
    expect([...stages]).toEqual(["checking undefined"]); // it never looked as if sharing had ended
    reader().sees({ ...GAME }); // a view alone may still be of the window before
    expect(sharing.current().canBegin).toBe(false);
    reader().looks(GAME);
    expect(sharing.current().canBegin).toBe(true);
    expect(readers).toHaveLength(1);
  });

  it("Start is off while the chooser for another window is open, so the window chosen there is never read without a check", async () => {
    await check();
    void sharing.share();
    expect(sharing.current()).toMatchObject({ stage: "checking", choosing: true, canBegin: false });
    sharing.begin();
    expect(reader().begin).not.toHaveBeenCalled();
    reader().lingers = true;
    chooser.give(madeUpShare());
    await settled();
    sharing.begin(); // the old window is still read, and the new one waits
    expect(reader().begin).not.toHaveBeenCalled();
    reader().shareOver(null);
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "checking", choosing: false, canBegin: false });
    expect(sharing.connection.current().state).toBe("not_shared");
    reader().looks(GAME);
    expect(sharing.current().canBegin).toBe(true);
  });

  it("a third window ends the second one, which still waits for a reader that hangs", async () => {
    const [first, second, third] = [await check(), madeUpShare(), madeUpShare()];
    reader().hang();
    for (const share of [second, third]) {
      void sharing.share();
      chooser.give(share);
      await settled();
    }
    expect([first, second, third].map(({ stop }) => vi.mocked(stop).mock.calls.length > 0)).toEqual([true, true, false]);
    sharing.stop();
    expect(third.stop).toHaveBeenCalled();
  });

  it.each([["Stop", () => sharing.stop()], ["leaving", () => sharing.leave()]])("%s while another window takes the old one's place ends both at once", async (how, end) => {
    const [first, second] = [await check(), madeUpShare()];
    reader().lingers = true;
    void sharing.share();
    chooser.give(second);
    await settled();
    expect(first.stop).toHaveBeenCalled();
    expect(second.stop).not.toHaveBeenCalled();
    end();
    expect(second.stop).toHaveBeenCalled();
    reader().shareOver(null);
    await settled();
    expect(reader().reads).toBeUndefined();
    expect(sharing.current()).toMatchObject({ stage: "before", choosing: false, trouble: how === "Stop" ? { what: "ended before Start" } : null });
  });

  it.each<[string, (share: Share) => void]>([["by the button", () => sharing.stop()], ["by the browser", (share) => share.stop()]])("a share that ends before Start, %s, leads back to the first card", async (_, end) => {
    end(await check());
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "before", trouble: { what: "ended before Start" } });
    expect(troubleWords(sharing.current().trouble!, false)).toEqual(["Sharing has ended. Share the game again."]);
    expect(sharing.connection.current().state).toBe("not_shared");
    await choose();
    reader().looks(GAME);
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, trouble: null });
    expect(readers).toHaveLength(1);
  });
});

describe("Start", () => {
  it("until then the pages get nothing of the game, and no message reaches the reader", async () => {
    const drawn = new Set<string>();
    sharing.subscribe(() => drawn.add(sharing.connection.current().state));
    await check();
    expect([...drawn]).toEqual(["not_shared"]);
    expect(sharing.connection.current().view).toBeNull();
    expect(await sharing.connection.send({ turn: "x" })).toEqual({ taken: false, reason: "No game is shared." });
    sharing.begin();
    expect(reader().begin).toHaveBeenCalledOnce();
    expect(sharing.connection.current()).toBe(reader().connection.current());
    expect(sharing.connection.current().view).toBe(GAME);
    expect(await sharing.connection.send({ turn: "x" })).toEqual({ taken: true });
    expect(sideBarSays(sharing.current())).toBeNull(); // the library's own sentence is right from here on
  });

  it("does nothing before a status bar was seen", async () => {
    await choose();
    reader().set({ stage: "ready" });
    reader().looks(NOTHING);
    sharing.begin();
    expect(reader().begin).not.toHaveBeenCalled();
    expect(stage()).toBe("checking");
  });

  it("afterwards each new view reaches the pages, and what is wrong with the window is told", async () => {
    await start();
    const heard = vi.fn();
    sharing.connection.subscribe(heard);
    reader().sees({ ...GAME });
    expect(heard).toHaveBeenCalled();
    reader().looks(GAME, "it is too large");
    expect(windowWords(sharing.current())).toEqual(["The newest picture could not be read: it is too large."]);
    reader().looks(NOTHING);
    await pass(5);
    expect(windowWords(sharing.current())).toEqual([CANNOT_SEE]);
    expect(stage()).toBe("reading");
  });

  it.each<[string, (share: Share) => void]>([["by the button", () => sharing.stop()], ["by the browser", (share) => share.stop()]])("a share that ends after it, %s, leaves the values, and `Share again` skips the check", async (_, end) => {
    end(await start());
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "ended", trouble: null });
    expect(sideBarSays(sharing.current())!.text).toBe("Sharing has ended");
    expect(sharing.connection.current().view).toBe(GAME);
    await pass(60);
    expect(sharing.current().blind).toBe(false);

    const again = await choose();
    expect(reader().reads).toBe(again);
    expect(stage()).toBe("reading");
    expect([readers.length, reader().begin.mock.calls.length, AGAIN]).toEqual([1, 1, "Share again"]);
    await pass(5);
    expect(sharing.current().blind).toBe(true); // on a wrong window
  });
});

describe("a reader that fails", () => {
  it("while it loads, also with the chooser open: the window that is chosen then is not kept", async () => {
    void sharing.share();
    reader().stopAs("failed", "worker.js could not be loaded.");
    expect(sharing.current()).toMatchObject({ stage: "before", trouble: { what: "not loaded" } });
    const share = madeUpShare();
    chooser.give(share);
    await settled();
    expect(share.stop).toHaveBeenCalled();
    expect(troubleWords(sharing.current().trouble!, false)).toEqual(["LeafPeek could not be loaded: worker.js could not be loaded. Reload the page and try again."]);
    expect(sharing.current().choosing).toBe(false);
  });

  it("a chooser that is closed after that does not hide it", async () => {
    void sharing.share();
    reader().stopAs("failed", "gone");
    chooser.refuse(Object.assign(new Error(), { name: "NotAllowedError" }));
    await settled();
    expect(sharing.current()).toMatchObject({ choosing: false, trouble: { what: "not loaded" } });
  });

  it.each([["in the check", check], ["after Start", start]])("%s: the first card says so, the pages draw nothing, the log can be saved, and the button makes a new one with a new check", async (_, until) => {
    const share = await until();
    reader().stopAs("failed", "out of memory");
    await settled();
    expect(share.stop).toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ stage: "before", trouble: { what: "reader stopped" }, hasLog: true });
    expect(troubleWords(sharing.current().trouble!, false)).toEqual(["LeafPeek's reader has stopped: out of memory. What it had saved is kept. Press a button to start it again."]);
    expect(sharing.connection.current()).toMatchObject({ state: "not_shared", view: null });
    expect(sharing.log()!.text).toContain("a line of the reader");
    expect(asks()).toBe(false);

    await check();
    expect(readers).toHaveLength(2);
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, trouble: null });
    expect(reader().begin).not.toHaveBeenCalled();
  });
});

describe("a slow computer", () => {
  it("is told for as long as the reader says so, and nothing is stopped", async () => {
    const share = await start();
    expect(sharing.current().slow).toBeNull();
    for (const slow of ["fewer", "too slow", null] as const) {
      reader().looks(GAME, null, slow);
      expect(sharing.current()).toMatchObject({ stage: "reading", slow });
    }
    reader().looks(GAME, null, "fewer");
    expect(share.stop).not.toHaveBeenCalled();
    share.stop();
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "ended", slow: null });
  });
});

describe("a reader that says nothing", () => {
  it("is told after 20 seconds, with seconds that count on, and no more once it speaks", async () => {
    await start();
    await pass(60);
    expect(sharing.current().silent).toBeNull();
    reader().hang();
    await pass(19.9);
    expect(sharing.current().silent).toBeNull();
    await pass(0.2);
    expect(sharing.current().silent).toBe(20);
    expect(silentWords(20, true)).toBe("LeafPeek has not answered for 20 seconds. A plugin may be stuck.");
    expect(silentWords(20, false)).toBe("LeafPeek has not answered for 20 seconds.");
    await pass(3);
    expect(sharing.current().silent).toBe(23);
    reader().hangs = null;
    reader().looks(GAME);
    expect(sharing.current().silent).toBeNull();
  });

  it("is ended by nothing but a press", async () => {
    const share = await start();
    reader().hang();
    await pass(300);
    expect(sharing.current()).toMatchObject({ stage: "reading", silent: 300 });
    expect([reader().end.mock.calls.length, vi.mocked(share.stop).mock.calls.length, readers.length]).toEqual([0, 0, 1]);
  });

  it("is not told after a sleep of the computer when it speaks again at once", async () => {
    await start();
    reader().hang();
    await pass(1);
    vi.setSystemTime(Date.now() + 60_000);
    const told: unknown[] = [];
    const stop = sharing.subscribe(() => told.push(sharing.current().silent));
    await pass(2);
    reader().hangs = null;
    reader().looks(GAME);
    await pass(5);
    stop();
    expect(told.filter((silent) => silent !== null)).toEqual([]);
  });

  it("is started again: the old one ends first, the chooser opens at once, and the window is checked anew", async () => {
    const share = await start();
    reader().hang();
    await pass(25);
    const [old] = readers;
    events = [];
    void sharing.again();
    expect(old!.end).toHaveBeenCalledOnce();
    expect(share.stop).toHaveBeenCalled();
    expect(events).toEqual([`reader {"checking":true,"keep":"${PART}"}`, "chooser"]);
    expect(sharing.current().silent).toBeNull();
    chooser.give(madeUpShare());
    await settled();
    reader().set({ stage: "ready" });
    reader().looks(GAME);
    expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, trouble: null });
    sharing.begin();
    expect(reader().begin).toHaveBeenCalledOnce();
    expect(sharing.current()).toMatchObject({ stage: "reading", withoutPlugins: false });
  });

  it("is ended also when the chooser is closed, and the first card stands", async () => {
    await start();
    reader().hang();
    await pass(25);
    void sharing.again();
    chooser.refuse(Object.assign(new Error(), { name: "NotAllowedError" }));
    await settled();
    expect(readers[0]!.end).toHaveBeenCalledOnce();
    expect(sharing.current()).toMatchObject({ stage: "before", choosing: false, silent: null, trouble: { what: "no window" } });
  });

  it("is started without plugins, which start with a press of their own; the next reader starts them with Start", async () => {
    await start();
    reader().hang();
    await pass(25);
    void sharing.again(false);
    chooser.give(madeUpShare());
    await settled();
    reader().set({ stage: "ready" });
    reader().looks(GAME);
    sharing.startPlugins(); // not before Start
    expect(sharing.current().withoutPlugins).toBe(false);
    sharing.begin();
    expect(reader().begin).not.toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ stage: "reading", withoutPlugins: true });
    expect(sharing.connection.current()).toMatchObject({ state: "connected", view: GAME });
    sharing.startPlugins();
    sharing.startPlugins();
    expect(reader().begin).toHaveBeenCalledOnce();
    expect(sharing.current().withoutPlugins).toBe(false);

    reader().stopAs("failed", "gone");
    await start();
    expect(reader().begin).toHaveBeenCalledOnce();
  });

  it("in the check does not keep the player: another window is waited for, and the reader can still be started again", async () => {
    await check();
    reader().hang();
    const second = await choose();
    expect(sharing.current()).toMatchObject({ stage: "checking", choosing: false, canBegin: false });
    await pass(25);
    expect(sharing.current().silent).toBe(25);
    void sharing.again();
    const third = madeUpShare();
    chooser.give(third);
    await settled();
    expect(second.stop).toHaveBeenCalled();
    expect(readers).toHaveLength(2);
    expect(reader().reads).toBe(third);
  });
});

describe("leaving the page", () => {
  it("the browser asks first only while something is not kept, and no more once the reader is gone", async () => {
    await choose();
    reader().keeps({ state: "off" });
    expect(asks()).toBe(false); // nothing was read yet
    reader().set({ stage: "ready" });
    for (const [state, does] of [["on", false], ["failing", true], ["full", true], ["on", false], ["off", true]] as const) {
      reader().keeps({ state });
      expect(asks(), state).toBe(does);
    }
    void sharing.leave();
    await settled();
    expect(asks()).toBe(false);
  });

  it("`leave` draws nothing of the game any more, saves, and only then lets the page go; nothing begins any more", async () => {
    const share = await start();
    reader().sees(GAME);
    let saved!: (why: null) => void;
    reader().saves = () => new Promise((done) => { saved = done; });
    const gone = vi.fn();
    void sharing.leave().then(gone);
    expect(sharing.connection.current()).toMatchObject({ state: "not_shared", view: null });
    expect(sharing.current()).toMatchObject({ stage: "before", leaving: { asks: false, why: null } });
    expect(sideBarSays(sharing.current())!.text).toBe("LeafPeek is saving");
    await settled();
    expect(share.stop).toHaveBeenCalled();
    expect(gone).not.toHaveBeenCalled();
    expect(reader().end).not.toHaveBeenCalled();
    saved(null);
    await settled();
    expect(gone).toHaveBeenCalled();
    void sharing.leave();
    await settled();
    expect(reader().finish).toHaveBeenCalledOnce();
    expect(sharing.current().trouble).toBeNull();
    await sharing.share();
    expect(readers).toHaveLength(1);
    expect(vi.getTimerCount()).toBe(0);
  });

  it("a save that failed is told, can be tried again, and ends nothing by itself", async () => {
    await start();
    reader().saves = async () => "The disk is full.";
    const gone = vi.fn();
    void sharing.leave().then(gone);
    await settled();
    expect(sharing.current().leaving).toEqual({ asks: true, why: "The disk is full." });
    expect([mustBeSeen(sharing.current()), sharing.connection.current().view]).toEqual([true, null]);
    expect(notSaved("The disk is full.")).toBe("LeafPeek could not save what is new: The disk is full.");
    expect(notSaved(BROKE_AT_ITS_END)).toBe(BROKE_AT_ITS_END);
    await pass(60);
    expect(sharing.current().leaving).toEqual({ asks: true, why: "The disk is full." });
    sharing.save();
    await settled();
    expect(reader().finish).toHaveBeenCalledTimes(2);
    expect(gone).not.toHaveBeenCalled();
    reader().saves = async () => null;
    sharing.save();
    await settled();
    expect(gone).toHaveBeenCalled();
    expect(vi.getTimerCount()).toBe(0);
  });

  it("a fault while it closed is told and leaves nothing to save: the player goes on, and the browser does not ask as well", async () => {
    await start();
    reader().keeps({ state: "failing", why: "the disk is full" });
    expect(asks()).toBe(true);
    reader().saves = async () => BROKE_AT_ITS_END;
    const gone = vi.fn();
    void sharing.leave().then(gone);
    await settled();
    expect(sharing.current().leaving).toEqual({ asks: true, why: BROKE_AT_ITS_END });
    expect([asks(), gone.mock.calls.length]).toEqual([false, 0]);
    sharing.leaveNow();
    await settled();
    expect(gone).toHaveBeenCalled();
  });

  it("a reader that is silent is asked about after 10 seconds, and ended only by the player", async () => {
    await start();
    reader().saves = () => new Promise(() => undefined);
    const gone = vi.fn();
    void sharing.leave().then(gone);
    await pass(9.9);
    expect(sharing.current().leaving).toEqual({ asks: false, why: null });
    await pass(0.2);
    expect(sharing.current().leaving).toEqual({ asks: true, why: null });
    expect(notSaved(null)).toBe("LeafPeek has not finished saving. A plugin may be stuck.");
    await pass(600);
    expect(reader().end).not.toHaveBeenCalled();
    sharing.leaveNow();
    await settled();
    expect(reader().end).toHaveBeenCalledOnce();
    expect(gone).toHaveBeenCalled();
  });

  it("a silent reader that saves after all lets the page go by itself", async () => {
    await start();
    let saved!: (why: null) => void;
    reader().saves = () => new Promise((done) => { saved = done; });
    const gone = vi.fn();
    void sharing.leave().then(gone);
    await pass(11);
    saved(null);
    await settled();
    expect(gone).toHaveBeenCalled();
  });

  it.each<[string, () => Promise<unknown>]>([["there is none", async () => undefined], ["it still loads", () => choose()], ["it waits for the player's answer", () => choose().then(() => reader().keeps({ state: "damaged" }))]])(
    "goes at once without a reader's save when %s", async (_, until) => {
      await until();
      const gone = vi.fn();
      void sharing.leave().then(gone);
      await settled();
      expect(gone).toHaveBeenCalled();
      expect(readers.flatMap((one) => one.finish.mock.calls)).toEqual([]);
    });

  it("a window that is chosen after `leave` is not kept", async () => {
    void sharing.share();
    sharing.leave();
    const share = madeUpShare();
    chooser.give(share);
    await settled();
    expect(share.stop).toHaveBeenCalled();
    expect(reader().reads).toBeUndefined();
  });
});

describe("ending without a save, since what is kept is deleted", () => {
  it("ends share and reader at once, draws nothing more, and lets the page go at any time", async () => {
    await start();
    const reader = readers.at(-1)!;
    sharing.drop();
    expect([reader.finish.mock.calls.length, reader.end.mock.calls.length, sharing.current().leaving, sharing.current().keeping, sharing.connection.current().view]).toEqual([0, 1, null, null, null]);
    await sharing.leave();
    await sharing.share();
    expect(readers.at(-1)).toBe(reader);
  });

  it("does nothing else where nothing was shared", async () => {
    sharing.drop();
    await sharing.leave();
    expect(readers).toEqual([]);
  });
});

describe("what is kept in this browser", () => {
  /** A reader that found nothing, or something. */
  const loaded = async (empty: boolean) => {
    await choose();
    reader().keeps({ state: "on", empty });
    reader().set({ stage: "ready" });
  };

  it("the mark is set once something is there or was saved, and not before", async () => {
    await loaded(true);
    expect(mark.set).not.toHaveBeenCalled();
    reader().keeps({ savedAt: 5 });
    reader().keeps({ savedAt: 6 });
    expect(mark.set.mock.calls).toEqual([[PART]]);
    expect(sharing.current().deleted).toBe(false);
  });

  it("data that are gone while their mark is there are told until the player has read it, and then no more", async () => {
    marked = true;
    await loaded(true);
    expect(sharing.current().deleted).toBe(true);
    reader().looks(GAME);
    sharing.seenDeleted();
    reader().looks(NOTHING);
    reader().keeps({ savedAt: 5 });
    expect(sharing.current().deleted).toBe(false);
  });

  it("the reader is told whether the mark is there at the moment when it asks", async () => {
    marked = true;
    await choose();
    for (const is of [true, false, undefined]) {
      marked = is;
      expect(asked.at(-1)!()).toBe(is);
    }
  });

  it("nothing is said of lost data when the browser refuses to show the mark", async () => {
    marked = undefined;
    await loaded(true);
    expect(sharing.current().deleted).toBe(false);
  });

  it("data that are there are no loss", async () => {
    marked = true;
    await loaded(false);
    expect(sharing.current().deleted).toBe(false);
  });

  it("what is known of the other copy reaches the page", async () => {
    await choose();
    const known: Keeping["other"][] = [{ savedAt: 5, newest: 9, has: ["a"] }, "did not open", null];
    for (const other of known) {
      reader().keeps({ state: "damaged", lost: ["a"], other, files: 2 });
      expect(sharing.current().keeping).toMatchObject({ state: "damaged", lost: ["a"], other });
    }
  });

  it("the older copy is an answer too, and goes to the reader", async () => {
    await choose();
    reader().keeps({ state: "damaged", lost: ["a"], other: { savedAt: 5, newest: 9, has: ["a"] } });
    sharing.goOn("the older copy");
    expect(reader().goOn.mock.calls).toEqual([["the older copy"]]);
  });

  describe("the card asks", () => {
    const DATABASE = "plugin-data/market_analyzer/scans.sqlite3", THEN = Date.UTC(2026, 11, 31, 14, 5), NEWEST = Date.UTC(2026, 11, 31, 16, 20);
    /** As the card is drawn while the reader says this. */
    const drawn = async (keeping: Partial<Keeping>): Promise<string> => {
      await choose();
      reader().keeps({ state: "damaged", lost: [DATABASE], files: 1200, ...keeping });
      return renderToStaticMarkup(createElement(ShareCard, { sharing, state: sharing.current(), stop: () => undefined, lookUp: () => undefined })).replaceAll("&#x27;", "'");
    };
    /** Each button with the text that describes it, in their order. */
    const choices = (html: string) => [...html.matchAll(/<button([^>]*)>([^<]*)<\/button>/g)].map(([, how, name]) => {
      const text = / aria-describedby="([^"]*)"/.exec(how!)?.[1];
      return [name, text === undefined ? null : html.split(` id="${text}">`)[1]!.split("<")[0]];
    });
    const TRY = ["Try again", "LeafPeek looks at both copies once more. Nothing is lost by it."];

    it("with an older whole copy: what is known of it, and beside each button what it does, Try again first", async () => {
      const html = await drawn({ other: { savedAt: THEN, newest: NEWEST, has: [DATABASE] } });
      const texts = ["LeafPeek cannot read 1 of the 1,200 files that it keeps here: plugin-data/market_analyzer/scans.sqlite3.", "It holds the Market Analyzer's records.",
        "There is an older copy, and LeafPeek can read every file in it. It is from ", ", 2 hours older than the newest one (", "Nothing changes until you choose.", "Try again"];
      expect(texts.map((text) => html.indexOf(text))).toEqual(texts.map((text) => html.indexOf(text)).sort((one, two) => one - two));
      for (const text of texts) expect(html).toContain(text);
      expect(choices(html)).toEqual([TRY, ["Use the older copy", expect.stringMatching(/^Everything is as it was then: .+ is back\.$/)], ["Go on without them", expect.stringMatching(/since the older copy is overwritten too/)]]);
    });

    it("with one that has only some of the files: which it does not have", async () => {
      const html = await drawn({ lost: [DATABASE, "settings/core.yaml"], other: { savedAt: THEN, newest: NEWEST, has: ["settings/core.yaml"] } });
      expect(html).toContain(`It has only 1 of these 2 files. Not in it: ${DATABASE}.`);
      expect(choices(html)[1]).toEqual(["Use the older copy", expect.stringMatching(/The files that it does not have stay lost\.$/)]);
    });

    it("with a second copy that did not open: a warning, and no button for an older one", async () => {
      const html = await drawn({ other: "did not open" });
      expect(html).toContain("LeafPeek may have a second copy here, but could not look into it now.");
      expect(choices(html)).toEqual([TRY, ["Go on without them", expect.stringMatching(/also if it is whole in the second copy/)]]);
    });

    it.each([["null", null], ["absent, as from a reader of before", undefined]])("as before when `other` is %s", async (_, other) => {
      expect(await drawn({ other: other as null })).toBe(
        '<div class="site-share"><div role="alert"><div class="lp-notice lp-tone-warning" role="status"><span class="lp-mark">!</span><span class="lp-notice-text">' +
        'LeafPeek cannot read 1 of the 1,200 files that it keeps here: plugin-data/market_analyzer/scans.sqlite3.</span></div></div><div class="site-buttons">' +
        '<button type="button" class="lp-button">Try again</button><button type="button" class="lp-button">Go on without them</button></div></div>');
    });

    it("as before when the files are of a newer LeafPeek", async () => {
      expect(choices(await drawn({ state: "newer", other: "did not open" }))).toEqual([["Reload", null], ["Go on, and keep nothing", null]]);
    });
  });

  it.each(["newer", "damaged"] as const)("%s: the player's answer goes to the reader", async (state) => {
    await choose();
    reader().keeps({ state });
    const answer = state === "newer" ? "keep nothing" : "without the lost files";
    sharing.goOn(answer);
    expect(reader().goOn.mock.calls).toEqual([[answer]]);
    expect(reader().end).not.toHaveBeenCalled();
  });

  it("`again` ends the reader that could not read, and makes another for a window chosen anew", async () => {
    const share = await choose();
    reader().keeps({ state: "damaged", lost: ["a"], files: 2 });
    void sharing.again();
    expect(readers).toHaveLength(2);
    expect(readers[0]!.end).toHaveBeenCalled();
    await settled();
    expect(share.stop).toHaveBeenCalled();
    chooser.give(madeUpShare());
    await settled();
    expect(sharing.current()).toMatchObject({ stage: "loading", trouble: null });
  });

  it("is told in words", () => {
    const kept = (change: Partial<Keeping>) => ({ ...OPENING, ...change });
    expect(keptQuestion(kept({ state: "newer" }))).toBe("What is kept here is from a newer LeafPeek. Reload this page.");
    expect(keptQuestion(kept({ state: "damaged", lost: ["a", "b"], files: 1200 }))).toBe("LeafPeek cannot read 2 of the 1,200 files that it keeps here: a, b.");
    expect(keptQuestion(kept({ state: "damaged", lost: [..."abcdefg"], files: 9 }))).toBe("LeafPeek cannot read 7 of the 9 files that it keeps here: a, b, c, d, e and 2 more.");
    expect([null, kept({ state: "on" }), kept({ state: "off" })].map(keptQuestion)).toEqual([null, null, null]);
    expect(keepingWords(kept({ state: "failing", why: "No room" }))).toEqual(["LeafPeek cannot save: No room. What is new is lost when this page closes. Free some space on the disk."]);
    expect(keepingWords(kept({ state: "failing", why: FILE_TOO_LARGE }))).toEqual(["LeafPeek cannot save: a file is too large for this browser. What is new is lost when this page closes."]); // more room would not help
    expect(keepingWords(kept({ state: "off", why: "The browser refused." }))).toEqual(["LeafPeek keeps nothing in this browser now: The browser refused."]);
    expect(keepingWords(kept({ state: "full", bytes: 221_000_000 }))).toEqual(["LeafPeek keeps at most 220 MB in this browser, and there are 221 MB now. Nothing new is kept."]);
    expect(keepingWords(kept({ state: "full", bytes: 219_000_000, files: 9 }))).toEqual(["LeafPeek has as much in this browser as it may keep. Nothing new is kept."]); // all together, with what plugins from files have
    expect(keepingWords(kept({ state: "on", bytes: MOST_FOR_RECORDS * 0.74, files: 9 }))).toEqual([]);
    expect(keepingWords(kept({ state: "on", bytes: MOST_FOR_RECORDS * 0.75, files: 9 }))).toEqual(["LeafPeek keeps 135 MB in this browser. At 180 it can save no new shop visits."]);
    expect(keepingWords(kept({ state: "on", files: 1650 }))).toEqual(["LeafPeek keeps 1,650 files in this browser. At 2,200 it can save no more."]);
    // Of what is full it says that alone, and what the player can do about it
    const heldBack = [{ what: "databases", plugin: "market_analyzer" }, { what: "pictures", plugin: null }] as const;
    expect(keepingWords(kept({ state: "on", bytes: 199_000_000, heldBack: [...heldBack] }))).toEqual([
      "The Market Analyzer's records are full and get no new ones. What is new counts only until this page closes. The old ones stay. Only deleting LeafPeek's data in this browser makes room now, and that takes your settings and sessions too. The button for that is in your profile.",
      "LeafPeek has no room for new small pictures of items, so it may not know some items again. Everything else is saved.",
    ]);
    expect(keepingWords(null)).toEqual([]);
  });
});

describe("looking at what is kept, without a game", () => {
  const KEPT = { plugins: [{ name: "market_analyzer", without_game: true }] };
  const closed = () => Object.assign(new Error("Permission denied"), { name: "NotAllowedError" });
  /** Pressed, loaded, and with its page there. */
  const look = (): MadeUpReader => {
    sharing.lookUp();
    const looking = reader();
    looking.keeps({ state: "on", savedAt: 5 });
    looking.set({ stage: "ready" });
    looking.sees(KEPT);
    return looking;
  };
  /** A save that the test ends. */
  const held = (looking: MadeUpReader) => {
    let ends!: (why: string | null) => void;
    const saves = new Promise<string | null>((done) => { ends = done; });
    looking.saves = () => saves;
    return async (why: string | null) => { ends(why); await settled(); };
  };
  /** A window is chosen while the page looks: the share's reader has asked, and the one that looks saves. */
  const shares = async () => {
    const share = await choose();
    reader().keeps({ state: "asking" });
    return { share, its: reader() };
  };
  /** The share's reader gets the data, loads and sees the game. */
  const goesOn = () => {
    reader().keeps({ state: "opening" });
    reader().keeps({ state: "on" });
    reader().set({ stage: "ready" });
    reader().looks(GAME);
  };
  const html = () => {
    const state = sharing.current(), nothing = () => undefined;
    return renderToStaticMarkup(state.leaving ? createElement(LeaveCard, { sharing, leaving: state.leaving, handsOver: state.handsOver, startsShare: state.startsShare })
      : createElement(ShareCard, { sharing, state, stop: nothing, lookUp: nothing })).replaceAll("&#x27;", "'");
  };
  const buttons = () => [...html().matchAll(/<button[^>]*>([^<]*)<\/button>/g)].map(([, name]) => name);
  const FIRST_CARD = ["Share the game", "Look up prices without the game"];
  /** Nothing of the share is left, and nothing of it comes later. */
  const noShare = (share: Share, its: MadeUpReader) => {
    expect(share.stop).toHaveBeenCalled();
    expect(its.state.stage).toMatch(/^(failed|ended)$/);
    expect(its.reads).toBeUndefined();
  };

  it("the press makes one reader that only looks, opens no chooser, and gives the pages what it has", async () => {
    expect(buttons()).toEqual(FIRST_CARD);
    sharing.lookUp();
    sharing.lookUp();
    expect(events).toEqual([`reader {"looking":true,"keep":"${PART}"}`]);
    expect(sharing.current()).toMatchObject({ stage: "before", looks: "loading", hasLog: true });
    expect(sideBarSays(sharing.current())!.text).toBe("LeafPeek is loading");
    const heard = vi.fn();
    sharing.connection.subscribe(heard);
    reader().set({ stage: "ready" });
    reader().sees(KEPT);
    expect(heard).toHaveBeenCalled();
    expect(sharing.current()).toMatchObject({ stage: "before", looks: "open", trouble: null, leaving: null });
    expect(sideBarSays(sharing.current())).toBeNull(); // the library says that no game is shared
    expect(sharing.connection.current()).toMatchObject({ state: "not_shared", view: KEPT });
    expect(await sharing.connection.send({ typed: "x" })).toEqual({ taken: true });
    expect(buttons()).toEqual(["Share the game"]);
    await pass(600);
    expect(reader().end).not.toHaveBeenCalled();
  });

  it("does nothing where no game can be shared, while the chooser is open, and while something is read or was read", async () => {
    sharing = make("v1", ["getDisplayMedia"]);
    sharing.lookUp();
    expect(buttons()).toEqual([]);
    sharing = make();
    void sharing.share();
    sharing.lookUp();
    chooser.give(madeUpShare());
    await settled();
    reader().set({ stage: "ready" });
    reader().looks(GAME);
    sharing.lookUp();
    sharing.begin();
    sharing.lookUp();
    sharing.stop();
    await settled();
    sharing.lookUp();
    expect(stage()).toBe("ended");
    expect(readers).toHaveLength(1);
  });

  it("takes the place of a reader that was left without a window before Start", async () => {
    const share = await check();
    share.stop();
    await settled();
    const [before] = readers;
    look();
    expect([before!.end.mock.calls.length, readers.length, readers[1]!.looking]).toEqual([1, 2, true]);
    expect(sharing.current()).toMatchObject({ looks: "open", trouble: null });
  });

  it("one that cannot be made, or not loaded, is told on the first card, and the next press makes another", async () => {
    sharing = new Sharing({ version: "v1", part: PART, tabs: theTabs, mark, missing: () => [], make: () => { throw new Error("refused"); }, choose: () => { throw new Error("not asked"); } });
    sharing.lookUp();
    expect(sharing.current()).toMatchObject({ looks: null, trouble: { what: "not loaded", why: "refused" } });
    sharing = make();
    sharing.lookUp();
    reader().stopAs("failed", "a file is missing");
    expect(sharing.current()).toMatchObject({ stage: "before", looks: null, trouble: { what: "not loaded" } });
    expect(buttons()).toEqual(FIRST_CARD);
    look();
    expect(sharing.current()).toMatchObject({ looks: "open", trouble: null });
    reader().stopAs("failed", "out of memory");
    expect(buttons()).toEqual([...FIRST_CARD, "Save the log"]);
    expect(html()).toContain("LeafPeek's reader has stopped: out of memory. What it had saved is kept. Press a button to start it again.");
    expect(sharing.connection.current()).toMatchObject({ state: "not_shared", view: null });
    expect(sharing.log()!.text).toContain("No game was shared.\na line of the reader");
  });

  describe("and then `Share the game`", () => {
    it("makes a reader that checks and waits, opens the chooser at once, and lets the page stay until a window is chosen", async () => {
      const looking = look();
      events = [];
      void sharing.share();
      expect(events).toEqual([`reader {"checking":true,"keep":"${PART}","waits":true}`, "chooser"]); // with no turn in between
      await pass(60);
      expect([reader().take.mock.calls.length, looking.finish.mock.calls.length, looking.end.mock.calls.length]).toEqual([0, 0, 0]);
      expect(sharing.current()).toMatchObject({ stage: "before", looks: "open", choosing: true });
      expect(sharing.connection.current().view).toBe(KEPT);
    });

    it("with the chooser closed ends only the reader of the share, and can be pressed again", async () => {
      const looking = look();
      void sharing.share();
      const its = reader();
      chooser.refuse(closed());
      await settled();
      expect([its.take.mock.calls.length, its.end.mock.calls.length, looking.end.mock.calls.length, looking.finish.mock.calls.length]).toEqual([0, 1, 0, 0]);
      expect(sharing.current()).toMatchObject({ looks: "open", choosing: false, elsewhere: false, trouble: { what: "no window" } });
      expect(sharing.connection.current().view).toBe(KEPT);
      await shares();
      expect(readers).toHaveLength(3);
      expect(looking.finish).toHaveBeenCalledOnce();
    });

    it("gives the share's reader the data only once the one that looked has saved, and no plugin starts and no page draws before Start", async () => {
      const looking = look(), saved = held(looking), drawn = new Set<unknown>();
      const { share, its } = await shares();
      sharing.subscribe(() => drawn.add(sharing.connection.current().view));
      expect([its.take.mock.calls.length, looking.finish.mock.calls.length, looking.end.mock.calls.length]).toEqual([1, 1, 0]);
      expect(sharing.current()).toMatchObject({ stage: "loading", looks: null, leaving: { asks: false, why: null }, startsShare: true, handsOver: false, waitsFor: null });
      expect([sideBarSays(sharing.current())!.text, asks()]).toEqual(["LeafPeek is saving", true]);
      await saved(null);
      expect(sharing.current()).toMatchObject({ stage: "loading", leaving: null, startsShare: false, waitsFor: null, elsewhere: false, tookOver: false });
      goesOn();
      expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, trouble: null });
      expect([...drawn]).toEqual([null]);
      expect([its.begin.mock.calls.length, its.reads]).toEqual([0, share]);
      sharing.begin();
      expect(its.begin).toHaveBeenCalledOnce();
      expect(sharing.connection.current().view).toBe(GAME);
      expect(readers).toHaveLength(2);
    });

    it("while it still loads ends it in the press, and goes on as if nobody had looked", async () => {
      sharing.lookUp();
      const looking = reader();
      events = [];
      await choose();
      expect(events).toEqual([`reader {"checking":true,"keep":"${PART}"}`, "chooser"]);
      expect([looking.end.mock.calls.length, looking.finish.mock.calls.length, reader().take.mock.calls.length]).toEqual([1, 0, 0]);
      goesOn();
      expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, leaving: null });
    });

    it("a last save that fails is told with its reason, tried again, and then the check begins", async () => {
      const looking = look();
      looking.saves = async () => "The disk is full.";
      const { share, its } = await shares();
      its.keeps({ state: "unanswered" });
      expect(html()).toContain("LeafPeek could not save what is new: The disk is full.");
      expect(html()).not.toMatch(/tab/);
      expect(buttons()).toEqual(["Try again", "Go on without saving"]);
      await pass(3600);
      expect(sharing.current()).toMatchObject({ leaving: { asks: true, why: "The disk is full." }, waitsFor: null });
      expect([looking.end.mock.calls.length, looking.state.stage, asks()]).toEqual([0, "ready", true]);
      looking.saves = async () => null;
      sharing.save();
      await settled();
      goesOn();
      expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, leaving: null });
      expect(its.reads).toBe(share);
    });

    it("a last save without an answer is asked about after 10 seconds, ends nothing by itself, and goes on once it is done", async () => {
      const looking = look(), saved = held(looking);
      const { its } = await shares();
      await pass(9.9);
      expect(sharing.current().leaving).toEqual({ asks: false, why: null });
      await pass(0.2);
      its.keeps({ state: "unanswered" });
      expect(html()).toContain("LeafPeek has not finished saving.");
      expect(html()).not.toMatch(/tab/);
      expect([buttons(), sideBarSays(sharing.current())!.text]).toEqual([["Go on without saving"], "LeafPeek is saving"]);
      await pass(3600);
      expect([looking.end.mock.calls.length, looking.state.stage]).toEqual([0, "ready"]);
      await saved(null);
      expect(sharing.current()).toMatchObject({ stage: "loading", leaving: null, waitsFor: null }); // also before the share's reader has said that it has the data
      goesOn();
      expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true });
    });

    it("a last save that takes 6 seconds does not count for the window: the check has its own 5 seconds until it says that it cannot see the game", async () => {
      const looking = look(), saved = held(looking);
      const { its } = await shares();
      expect(looking.state.leaving).toBe(true);
      await pass(6);
      expect(sharing.current().blind).toBe(false);
      await saved(null);
      its.keeps({ state: "on" });
      its.set({ stage: "ready" });
      expect(sharing.current()).toMatchObject({ stage: "checking", blind: false });
      expect(html()).not.toContain(CANNOT_SEE);
      await pass(4.9);
      expect(sharing.current().blind).toBe(false);
      await pass(0.2);
      expect(sharing.current().blind).toBe(true);
      its.looks(GAME);
      expect(sharing.current()).toMatchObject({ blind: false, canBegin: true });
    });

    it("without saving at the player's press: the one that looked is ended, and the check begins", async () => {
      const looking = look();
      looking.saves = async () => "The disk is full.";
      const { share, its } = await shares();
      sharing.leaveNow();
      await settled();
      expect(looking.end).toHaveBeenCalledOnce();
      expect(share.stop).not.toHaveBeenCalled();
      expect(sharing.current()).toMatchObject({ stage: "loading", leaving: null, elsewhere: false, tookOver: false, waitsFor: null });
      goesOn();
      expect([sharing.current().canBegin, its.reads, readers.length]).toEqual([true, share, 2]);
    });

    it("another tab that stood in line before it is told a little later, should that one not answer", async () => {
      look();
      const { its } = await shares();
      its.keeps({ state: "unanswered" });
      expect(sharing.current().waitsFor).toBeNull();
      await pass(3.1);
      expect(sharing.current()).toMatchObject({ stage: "loading", waitsFor: "the player" });
    });

    it("a fault while it closes is told, and the player goes on with one press", async () => {
      const looking = look();
      looking.saves = async () => BROKE_AT_ITS_END;
      await shares();
      expect(html()).toContain(BROKE_AT_ITS_END);
      expect([buttons(), asks()]).toEqual([["Go on"], false]);
      sharing.leaveNow();
      goesOn();
      expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, leaving: null });
    });

    it.each([["while the chooser is open", false], ["while it saves", true]])("the one that looked stops %s: the share goes on, and the player reads in the check that it stopped", async (_, later) => {
      const looking = look();
      held(looking);
      void sharing.share();
      if (!later) looking.stopAs("failed", "out of memory");
      const share = madeUpShare();
      chooser.give(share);
      await settled();
      if (later) looking.stopAs("failed", "out of memory");
      await settled();
      expect(reader().take).toHaveBeenCalledOnce();
      expect(sharing.current()).toMatchObject({ stage: "loading", leaving: null, looks: null });
      reader().keeps({ state: "asking" }); // the one that stopped may still be letting go: no other tab has to save
      expect(sharing.current().waitsFor).toBeNull();
      goesOn();
      expect(sharing.current()).toMatchObject({ stage: "checking", canBegin: true, trouble: { what: "reader stopped", why: "out of memory" } });
      expect(html()).toContain("LeafPeek's reader has stopped: out of memory. What it had saved is kept. It has started again for this check.");
      expect(html()).not.toContain("Press a button");
      expect(reader().reads).toBe(share);
      sharing.begin();
      expect(sharing.current()).toMatchObject({ stage: "reading", trouble: null });
      expect(sharing.log()!.text).toContain("First values");
    });

    it("the one that looked stops, and the chooser is closed then: the first card says so, and no reader is left that would take the data later", async () => {
      const looking = look();
      void sharing.share();
      looking.stopAs("failed", "out of memory");
      chooser.refuse(closed());
      await settled();
      expect(reader().end).toHaveBeenCalledOnce();
      expect(sharing.current()).toMatchObject({ stage: "before", looks: null, trouble: { what: "reader stopped" } });
      expect(buttons()).toEqual([...FIRST_CARD, "Save the log"]);
    });

    it("the share's reader fails while the chooser is open: the page that looks stays and says why, and the chosen window is given back", async () => {
      const looking = look();
      void sharing.share();
      reader().stopAs("failed", "a file is missing");
      const share = madeUpShare();
      chooser.give(share);
      await settled();
      noShare(share, reader());
      expect(sharing.current()).toMatchObject({ looks: "open", leaving: null, trouble: { what: "not loaded" } });
      expect(html()).toContain("LeafPeek could not be loaded: a file is missing.");
      expect([looking.end.mock.calls.length, looking.finish.mock.calls.length, sharing.connection.current().view]).toEqual([0, 0, KEPT]);
    });

    it("the share's reader cannot even be made: no chooser opens, and the page that looks stays", async () => {
      let made = 0;
      sharing = new Sharing({ version: "v1", part: PART, tabs: theTabs, mark, missing: () => [], choose: () => { throw new Error("not asked"); },
        make: () => { if (made++ > 0) throw new Error("refused"); readers.push(new MadeUpReader(true)); return reader(); } });
      const looking = look();
      await sharing.share();
      expect(sharing.current()).toMatchObject({ looks: "open", choosing: false, trouble: { what: "not loaded", why: "refused" } });
      expect(looking.end).not.toHaveBeenCalled();
    });

    const FAILS: [string, (share: Share, its: MadeUpReader) => void, string][] = [
      ["the share's reader fails", (_, its) => its.stopAs("failed", "a file is missing"), "not loaded"],
      ["the share ends", (share) => share.stop(), "ended before Start"],
      ["the player stops it", () => sharing.stop(), "ended before Start"],
    ];
    describe.each(FAILS)("%s after a window was chosen", (_, fails, trouble) => {
      it("before the one that looked has saved: the first card comes once it has", async () => {
        const looking = look(), saved = held(looking);
        const { share, its } = await shares();
        fails(share, its);
        await settled();
        noShare(share, its);
        expect(sharing.current()).toMatchObject({ stage: "before", leaving: { asks: false }, startsShare: true, handsOver: false });
        expect(looking.end).not.toHaveBeenCalled();
        await saved(null);
        expect(sharing.current()).toMatchObject({ stage: "before", looks: null, leaving: null, trouble: { what: trouble } });
        expect(buttons()).toEqual(FIRST_CARD);
      });

      describe.each([["fails", "The disk is full."], ["gives no answer", null]])("and the last save %s", (_, why) => {
        /** Whether the share goes before the save has failed, or after it. */
        const asked = async (first: boolean) => {
          const looking = look(), saved = held(looking);
          const { share, its } = await shares();
          if (first) { fails(share, its); await settled(); }
          if (why) await saved(why);
          else await pass(10.1);
          if (!first) { fails(share, its); await settled(); }
          noShare(share, its);
          await pass(3600);
          // The question, the reader and its data are there until the player has answered.
          expect(sharing.current()).toMatchObject({ stage: "before", leaving: { asks: true, why }, startsShare: true, handsOver: false });
          expect([looking.end.mock.calls.length, looking.state.stage, asks()]).toEqual([0, "ready", true]);
          expect(buttons()).toEqual(why ? ["Try again", "Go on without saving"] : ["Go on without saving"]);
          void sharing.share();
          sharing.lookUp();
          expect(readers).toHaveLength(2); // nothing begins beside it
          return { looking, share, its, saved };
        };
        const over = ({ share, its }: { share: Share; its: MadeUpReader }) => {
          noShare(share, its);
          expect(sharing.current()).toMatchObject({ stage: "before", looks: null, leaving: null, startsShare: false, choosing: false, trouble: { what: trouble } });
          expect([buttons(), readers.length, asks()]).toEqual([FIRST_CARD, 2, false]);
        };

        it.each([["before", true], ["after", false]])("%s that: a second try that works leads to the first card", async (_, first) => {
          const all = await asked(first);
          all.looking.saves = async () => null;
          sharing.save();
          await settled();
          expect(all.looking.end).not.toHaveBeenCalled(); // it ended by itself, with everything saved
          over(all);
        });

        it.each([["before", true], ["after", false]])("%s that: going on without saving leads to the first card", async (_, first) => {
          const all = await asked(first);
          sharing.leaveNow();
          await settled();
          expect(all.looking.end).toHaveBeenCalledOnce();
          over(all);
        });

        if (why === null) it("a save that ends by itself after the share has ended leads to the first card, without a press", async () => {
          const all = await asked(true);
          await all.saved(null);
          over(all);
        });
      });
    });

    it.each<[string, (share: Share) => void]>([["by the browser", (share) => share.stop()], ["by the button", () => sharing.stop()]])("a share that ends %s once its reader has the data ends no reader", async (_, end) => {
      look();
      const { share, its } = await shares();
      its.keeps({ state: "opening" });
      end(share);
      await settled();
      expect(its.end).not.toHaveBeenCalled();
      expect(sharing.current()).toMatchObject({ stage: "before", leaving: null, trouble: { what: "ended before Start" } });
    });
  });

  describe("with another tab", () => {
    let unwatch: () => void;
    beforeEach(async () => { unwatch = sharing.watch(); await settled(); });
    afterEach(() => unwatch());

    it("that has LeafPeek there is no button to look, and a press does nothing", async () => {
      await otherTab(true);
      expect(buttons()).toEqual(["Use it here"]);
      sharing.lookUp();
      expect(readers).toEqual([]);
    });

    it("that was quicker, the page says where LeafPeek runs", async () => {
      sharing.lookUp();
      tabs.held = true;
      reader().keeps({ state: "elsewhere" });
      await settled();
      expect(reader().end).toHaveBeenCalledOnce();
      expect(sharing.current()).toMatchObject({ looks: null, elsewhere: true, trouble: null });
    });

    it("that asks gets the data once all is saved, and this one says where LeafPeek runs now", async () => {
      const looking = look(), saved = held(looking);
      looking.letGo(looking.saves());
      await settled();
      expect(sharing.current()).toMatchObject({ handsOver: true, startsShare: false, leaving: { asks: false } });
      await pass(10.1);
      expect(html()).toContain("Another tab of this browser has asked for LeafPeek, so it has stopped here.");
      expect(buttons()).toEqual(["End it here without saving"]);
      expect(looking.end).not.toHaveBeenCalled();
      tabs.held = true;
      await saved(null);
      expect(sharing.current()).toMatchObject({ looks: null, elsewhere: true, tookOver: true, leaving: null });
      expect(buttons()).toEqual(["Use it here"]);
    });

    it("that asks while the chooser is open: the share's reader goes, and the chosen window is given back", async () => {
      const looking = look(), saved = held(looking);
      void sharing.share();
      const its = reader(), share = madeUpShare();
      looking.letGo(looking.saves());
      chooser.give(share);
      await settled();
      noShare(share, its);
      expect([its.end.mock.calls.length, its.take.mock.calls.length, sharing.current().handsOver, looking.end.mock.calls.length]).toEqual([1, 0, true, 0]);
      tabs.held = true;
      await saved(null);
      expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, tookOver: true, choosing: false, trouble: null });
    });

    it.each([["saves", false], ["cannot save", true]])("that is quicker after a window was chosen: the window is given back, and the one that looked %s first", async (_, fails) => {
      const looking = look(), saved = held(looking);
      const { share, its } = await shares();
      its.keeps({ state: "elsewhere" });
      await settled();
      noShare(share, its);
      expect(sharing.current()).toMatchObject({ handsOver: true, startsShare: false, leaving: { asks: false } });
      if (fails) {
        await saved("The disk is full.");
        await pass(600);
        expect(buttons()).toEqual(["Try again", "End it here without saving"]);
        expect(looking.end).not.toHaveBeenCalled();
        looking.saves = async () => null;
        sharing.save();
      }
      tabs.held = true;
      await saved(null);
      expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, tookOver: true, leaving: null, trouble: null });
    });
  });

  describe("with another tab that asks the share's reader, while the one that looked is not done", () => {
    let unwatch: () => void;
    beforeEach(async () => { unwatch = sharing.watch(); await settled(); });
    afterEach(() => unwatch());
    const ASKED = "Another tab of this browser has asked for LeafPeek, so it has stopped here.";
    /** The page says where LeafPeek runs, and `Use it here` makes a reader that takes the next window. */
    const over = async () => {
      expect(sharing.current()).toMatchObject({ stage: "before", elsewhere: true, tookOver: true, leaving: null, trouble: null });
      expect([buttons(), asks()]).toEqual([["Use it here"], false]);
      const next = await choose();
      expect([readers.length, reader().reads]).toEqual([3, next]);
    };

    it.each([["saves", null], ["cannot save", "The disk is full."]])("behind the question after a fault: the share and its reader go, also where that one %s, and the page says that the other tab asked", async (_, why) => {
      look().saves = async () => BROKE_AT_ITS_END; // all is saved by then, and the data are free
      const { share, its } = await shares();
      goesOn();
      tabs.held = true;
      its.letGo(Promise.resolve(why));
      await settled();
      noShare(share, its);
      expect(sharing.current()).toMatchObject({ stage: "before", handsOver: true, startsShare: false, trouble: null });
      expect(html()).toContain(ASKED);
      expect(html()).toContain(BROKE_AT_ITS_END);
      expect(buttons()).toEqual(["Go on"]);
      sharing.leaveNow();
      await settled();
      await over();
    });

    it("before the page has heard that the last save is done", async () => {
      const saved = held(look());
      const { share, its } = await shares();
      goesOn();
      tabs.held = true;
      its.letGo(Promise.resolve(null));
      await settled();
      noShare(share, its);
      expect(sharing.current()).toMatchObject({ handsOver: true, trouble: null });
      await saved(null);
      await over();
    });
  });

  describe("and the page is left", () => {
    it("saves first, draws nothing meanwhile, and asks as it does for one that reads", async () => {
      const looking = look();
      looking.saves = async () => "The disk is full.";
      const gone = vi.fn();
      void sharing.leave().then(gone);
      expect(sharing.connection.current()).toMatchObject({ state: "not_shared", view: null });
      await settled();
      expect([buttons(), gone.mock.calls.length, sharing.current().looks]).toEqual([["Try again", "Leave without saving"], 0, null]);
      looking.saves = async () => null;
      sharing.save();
      await settled();
      expect(gone).toHaveBeenCalled();
    });

    it("goes at once while it still loads", async () => {
      sharing.lookUp();
      await sharing.leave();
      expect([reader().end.mock.calls.length, reader().finish.mock.calls.length]).toEqual([1, 0]);
    });

    it.each([["while the chooser is open", false], ["while it saves for a share", true]])("%s: the window and the share's reader go at once, and the page once all is saved", async (_, chosen) => {
      const looking = look(), saved = held(looking), share = madeUpShare();
      void sharing.share();
      const its = reader();
      if (chosen) { chooser.give(share); await settled(); }
      const gone = vi.fn();
      void sharing.leave().then(gone);
      expect(its.end).toHaveBeenCalledOnce();
      if (!chosen) chooser.give(share);
      await pass(10.1);
      noShare(share, its);
      expect([gone.mock.calls.length, looking.end.mock.calls.length, buttons()]).toEqual([0, 0, ["Leave without saving"]]);
      await saved(null);
      expect(gone).toHaveBeenCalled();
      expect(readers).toHaveLength(2);
    });

    it.each([["while it looks", 0], ["while the chooser is open", 1], ["while it saves for a share", 2]])("the data are deleted %s: every reader ends at once, nothing is saved, and none is made afterwards", async (_, how) => {
      const looking = look(), share = madeUpShare();
      held(looking);
      if (how > 0) void sharing.share();
      if (how > 1) { chooser.give(share); await settled(); }
      sharing.drop();
      if (how === 1) { chooser.give(share); await settled(); }
      expect(readers.map(({ end }) => end.mock.calls.length)).toEqual(readers.map(() => 1));
      if (how > 0) noShare(share, reader());
      expect(sharing.current()).toMatchObject({ stage: "before", looks: null, leaving: null, startsShare: false });
      const made = readers.length;
      sharing.lookUp();
      await sharing.share();
      await sharing.leave();
      expect(readers).toHaveLength(made);
    });
  });

  describe("and something is wrong with what is kept", () => {
    const FILE = "settings/plugins/market_analyzer.yaml";
    const damaged = () => {
      sharing.lookUp();
      reader().keeps({ state: "damaged", lost: [FILE], files: 9, other: { savedAt: Date.UTC(2026, 11, 31, 14), newest: Date.UTC(2026, 11, 31, 16), has: [FILE] } });
    };

    it("the question is the one of a share, and `Try again` looks once more and opens no chooser", async () => {
      damaged();
      expect(buttons()).toEqual(["Try again", "Use the older copy", "Go on without them"]);
      expect(html()).toContain("LeafPeek cannot read 1 of the 9 files that it keeps here");
      events = [];
      await sharing.again();
      expect(events).toEqual([`reader {"looking":true,"keep":"${PART}"}`]);
      expect([readers[0]!.end.mock.calls.length, sharing.current().looks]).toEqual([1, "loading"]);
    });

    it.each(["the older copy", "without the lost files", "keep nothing"] as const)("the answer %j goes to the reader that looks, which goes on, and a share after it gets the data only once that is saved", async (answer) => {
      damaged();
      const looking = reader(), saved = held(looking);
      sharing.goOn(answer);
      expect(looking.goOn.mock.calls).toEqual([[answer]]);
      looking.keeps({ state: answer === "keep nothing" ? "off" : "on", lost: [], other: null });
      looking.set({ stage: "ready" });
      expect(sharing.current()).toMatchObject({ looks: "open" });
      await shares();
      expect(sharing.current()).toMatchObject({ startsShare: true, leaving: { asks: false } });
      await saved(null);
      goesOn();
      expect(sharing.current().canBegin).toBe(true);
    });

    it("that the browser has deleted it is said until the player has read it, and not again in the check", async () => {
      marked = true;
      sharing.lookUp();
      reader().keeps({ state: "on", empty: true });
      reader().set({ stage: "ready" });
      expect([buttons(), sharing.current().deleted]).toEqual([["OK", "Share the game"], true]);
      sharing.seenDeleted();
      expect(buttons()).toEqual(["Share the game"]);
      await shares();
      goesOn();
      reader().keeps({ empty: false });
      expect(sharing.current().deleted).toBe(false);
    });

    it("that it cannot save is said above the page, and the browser asks before the page is left", () => {
      const looking = look();
      looking.keeps({ state: "failing", why: "the disk is full" });
      expect(html()).toContain("LeafPeek cannot save: the disk is full.");
      expect(asks()).toBe(true);
    });
  });

  it("a reported problem gets no view and no look, and a plugin and a picture get nothing", async () => {
    const looking = look();
    expect(sharing.forFeedback()).toEqual({ stage: "before", trouble: null, view: null, look: null, lines: ["a line of the reader"] });
    expect([sharing.hand("party_quester", {}), sharing.isShared(), sharing.lastLook()]).toEqual([false, false, null]);
    expect(looking.hand).not.toHaveBeenCalled();
  });
});

describe("what a reported problem is told", () => {
  it("before a share: where the player is, and nothing else", () => {
    expect(sharing.forFeedback()).toEqual({ stage: "before", trouble: null, view: null, look: null, lines: [] });
  });

  it("the view before Start too, though no page draws it, and the last look and the lines", async () => {
    await check();
    expect(sharing.connection.current().view).toBeNull();
    expect(sharing.forFeedback()).toEqual({ stage: "checking", trouble: null, view: GAME, look: { problem: null, slow: null }, lines: ["a line of the reader"] });
  });

  it("after a reader that failed: what went wrong, without its words, and its lines", async () => {
    await start();
    reader().stopAs("failed", "a sentence with a name");
    await settled();
    expect(sharing.forFeedback()).toMatchObject({ trouble: "reader stopped", lines: ["a line of the reader"] });
    expect(JSON.stringify(sharing.forFeedback())).not.toContain("a sentence");
  });
});

describe("a picture for a reported problem", () => {
  it("comes from the reader of the window that is shared, and there is none without a share or after the reader has failed", async () => {
    const wish = { after: 3 };
    expect([sharing.isShared(), await sharing.picture(wish)]).toEqual([false, { taken: false, why: "share over" }]);
    await start();
    const { takePicture } = reader();
    expect([sharing.isShared(), await sharing.picture(wish)]).toEqual([true, { taken: false, why: "none" }]);
    expect(takePicture.mock.calls).toEqual([[wish]]);
    reader().stopAs("failed", "it broke");
    await settled();
    expect([sharing.isShared(), await sharing.picture(wish)]).toEqual([false, { taken: false, why: "share over" }]);
    expect(takePicture).toHaveBeenCalledTimes(1);
  });
});

describe("the log", () => {
  it("holds the browser's name, how long the start took, and the reader's lines", async () => {
    expect(sharing.log()).toBeNull();
    void sharing.share();
    await pass(2.9);
    chooser.give(madeUpShare());
    await pass(2.2);
    reader().set({ stage: "ready" });
    await pass(1.2);
    reader().looks(GAME);
    await pass(3);
    reader().looks(GAME);
    expect(sharing.log()).toEqual({ name: "leafpeek-log-2026-12-23-090516.txt", text:
      `${navigator.userAgent}\nFirst values 6.3 s after the press; window chosen after 2.9 s, LeafPeek loaded after 5.1 s.\na line of the reader\n` });
  });

  it("says that no status bar was seen, and how a share broke off", async () => {
    await choose();
    reader().set({ stage: "ready" });
    reader().shareOver("the pictures broke off");
    await settled();
    expect(sharing.log()!.text.split("\n").slice(1)).toEqual(["No status bar was seen.", "a line of the reader", "A share ended with an error: the pictures broke off", ""]);
  });
});

it("the state is the same object until something in it changes", async () => {
  await check();
  const before = sharing.current();
  reader().looks(GAME);
  expect(sharing.current()).toBe(before);
  reader().looks(NOTHING);
  expect(sharing.current()).not.toBe(before);
});
