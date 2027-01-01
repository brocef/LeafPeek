// The player's party on the page (app/(player)/party.ts), with made-up looks at the game, a made-up site and a clock that the test moves.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { type Answer, ownIn, PartySharing } from "../../app/(player)/party.ts";
import { noCode, PARTY_NEWS, REFUSED, SHORT, WHAT_THEY_SEE } from "../../app/(player)/party-words.ts";
import { ITEMS, noCount, PLUGIN, type Count, type Party } from "../../shared/party.ts";

const [DUST, COUPON, PASS] = ITEMS;
type Asked = { path: string; fields: Record<string, string>; at: number };
let asked: Asked[];
/** What the site answers from now on, by the address; a function can wait. */
let site: (path: string, fields: Record<string, string>) => Answer | Promise<Answer>;
let handed: { party: Pick<Party, "members" | "ends_in"> | null; note: string | null }[];
let page: PartySharing;
let stops: () => void;

/** A sharing of the game in which the test makes the looks. */
const sharing = {
  stage: "before", handsOver: false, tookOver: false, look: null as object | null, listeners: new Set<() => void>(), numbers: [null, null, null] as (Partial<Count> | null)[], asks: [DUST] as number[] | null, on: true, name: "Ann" as string | null,
  /** Whether the page looks at what is kept without a game: then there is a view at once, in which Party Quester is off. */
  looks: false,
  view: () => sharing.stage === "before" && !sharing.looks ? null : ({
    values: { ...(sharing.name && { character_name: { value: sharing.name, age: null } }), level: { value: 41 } },
    plugins: [{ name: "other", on: true, data: 1 }, { name: PLUGIN, on: sharing.on, data: sharing.on ? { party_quest: { asked: sharing.asks,
      counts: ITEMS.map((item, at) => ({ item, name: "MARKER", ...(sharing.numbers[at] ? { count: 12, age: 0, how: "read", at_least: false, ...sharing.numbers[at] } : { count: null, age: null, how: null, at_least: false }) })) } } : null }],
  }),
  tell: () => sharing.listeners.forEach((listener) => listener()),
};
const given = {
  subscribe: (listener: () => void) => { sharing.listeners.add(listener); return () => void sharing.listeners.delete(listener); },
  current: () => ({ stage: sharing.stage, handsOver: sharing.handsOver, tookOver: sharing.tookOver }) as never,
  connection: { current: () => ({ view: sharing.view(), state: "connected", failures: 0 }) } as never,
  lastLook: () => sharing.look,
  hand: vi.fn((plugin: string, data: unknown) => { expect(plugin).toBe(PLUGIN); handed.push(structuredClone(data) as never); return true; }),
};
/** So many seconds in which the game is looked at twice a second, or in which nothing is seen of it. */
async function pass(seconds: number, looks = true): Promise<void> {
  for (let half = 0; half < seconds * 2; half += 1) {
    await vi.advanceTimersByTimeAsync(500);
    if (!looks) continue;
    sharing.look = {};
    sharing.tell();
    await vi.advanceTimersByTimeAsync(0);
  }
}
const set = (change: Partial<typeof sharing>) => { Object.assign(sharing, change); sharing.tell(); };
const start = async () => { set({ stage: "reading" }); await pass(1); };
const read = (count: number, more: Partial<Count> = {}) => [{ count, ...more }, null, null];
const none = ITEMS.map(noCount);
const partyOf = (names: string[] = ["Ann", "Ben"], more: Partial<Party> = {}): Party => ({ members: names.map((name, at) => ({ name, you: at === 0, counts: [{ item: DUST, count: 9, age: 10, how: "read", at_least: false }, noCount(COUPON), noCount(PASS)] })), open: true, maker: true, ends_in: 5400, ...more });
const ok = (body: unknown): Answer => ({ status: 200, body });
const inParty = ok({ party: partyOf() });
const newest = () => handed.at(-1);
/** Started, and in a party that was just made. */
async function made(): Promise<void> {
  await start();
  site = (path) => path === "/party/make" ? ok({ party: partyOf(["Ann"]), code: "K7QM3XWD" }) : path === "/party/leave" ? { status: 204, body: null } : inParty;
  await page.make();
  asked.length = 0;
}
const make = (endsIn?: number | null) => {
  stops?.();
  page = new PartySharing({ sharing: given, account: "an-account", endsIn, post: async (path, fields) => { asked.push({ path, fields, at: Date.now() }); return site(path, fields); } });
  stops = page.watch();
};

beforeEach(() => {
  vi.useFakeTimers({ now: new Date(2026, 11, 26, 20) });
  [asked, handed, site] = [[], [], () => ok({ party: null })];
  Object.assign(sharing, { stage: "before", handsOver: false, tookOver: false, look: null, numbers: read(12), asks: [DUST], on: true, name: "Ann", looks: false });
  sharing.listeners.clear();
  given.hand.mockClear();
  make();
});
afterEach(() => { stops(); vi.useRealTimers(); });

describe("before the player presses a button", () => {
  it("the page asks once, at Start, whether there is a party, and says nothing of the player but the account", async () => {
    await pass(60);
    expect(asked).toEqual([]);
    await start();
    await pass(300);
    expect(asked).toMatchObject([{ path: "/party", fields: { account: "an-account" } }]);
    expect(Object.keys(asked[0]!.fields)).toEqual(["account"]);
    expect(page.current()).toMatchObject({ name: "Ann", party: null, code: null, news: null, reads: true, counts: true });
    expect(handed).toEqual([]);
  });

  it("nothing is asked while the player looks at what is kept without a game, and Party Quester gets nothing", async () => {
    set({ looks: true, on: false });
    for (let minute = 0; minute < 10; minute += 1) { await pass(60, false); sharing.tell(); }
    expect([asked, handed, page.current().reads]).toEqual([[], [], false]);
  });

  it("the field holds the character's name until the player writes another", async () => {
    await start();
    expect(page.current().name).toBe("Ann");
    set({ name: "Bea" });
    await pass(1);
    expect(page.current().name).toBe("Bea");
    page.write("");
    await pass(1);
    expect(page.current().name).toBe("");
  });

  it("what is sent stands above the buttons", () => {
    expect(WHAT_THEY_SEE).toBe("Your party sees this name and how many of the quest's items you hold, until you leave or the party ends.");
  });

  it("a party from before the page was loaded anew is found, and goes on without a code", async () => {
    site = () => inParty;
    await start();
    expect(page.current()).toMatchObject({ party: { members: 2, maker: true }, code: null });
    await pass(15);
    expect(asked.map(({ fields }) => Object.keys(fields))).toEqual([["account"], ["account", "counts"]]);
  });
});

describe("what is sent", () => {
  it("making sends the name and the three numbers, and nothing else", async () => {
    set({ numbers: read(12, { age: 40, at_least: true }) });
    await start();
    page.write(" An\u202En ");
    site = () => ok({ party: partyOf(["Ann"]), code: "K7QM3XWD" });
    await page.make();
    const { path, fields } = asked.at(-1)!;
    expect([path, Object.keys(fields).sort()]).toEqual(["/party/make", ["account", "counts", "name"]]);
    expect(fields.name).toBe("Ann");
    expect(JSON.parse(fields.counts!)).toEqual([{ item: DUST, count: 12, age: 40, how: "read", at_least: true }, noCount(COUPON), noCount(PASS)]);
    expect(page.current()).toMatchObject({ code: "K7QM3XWD", party: { members: 1, open: true, maker: true, minutes: 90 }, doing: null });
  });

  it("a number that was typed just before the press goes along, also before the next look at the game", async () => {
    set({ numbers: [null, null, null] });
    await start();
    set({ numbers: read(7, { how: "typed" }) });
    await page.make();
    expect(JSON.parse(asked.at(-1)!.fields.counts!)[0]).toEqual({ item: DUST, count: 7, age: 0, how: "typed", at_least: false });
  });

  it("joining sends the code beside them, in the body alone", async () => {
    await start();
    site = () => inParty;
    await page.join(" k7qm-3xwd");
    const { path, fields } = asked.at(-1)!;
    expect([path, Object.keys(fields).sort(), fields.code]).toEqual(["/party/join", ["account", "code", "counts", "name"], "K7QM3XWD"]);
    expect(page.current().code).toBe("K7QM3XWD");
    await pass(20);
    expect(Object.keys(asked.at(-1)!.fields)).toEqual(["account", "counts"]);
  });

  it("\"I have none\" sends 0 as typed, and a number that is gone sends none", async () => {
    await made();
    set({ numbers: read(0, { how: "typed", age: 3 }) });
    await pass(15);
    expect(JSON.parse(asked.at(-1)!.fields.counts!)[0]).toEqual({ item: DUST, count: 0, age: 3, how: "typed", at_least: false });
    set({ numbers: [null, null, null], asks: [] });
    await pass(60);
    expect(JSON.parse(asked.at(-1)!.fields.counts!)).toEqual(none);
    set({ on: false });
    await pass(16);
    expect(JSON.parse(asked.at(-1)!.fields.counts!)).toEqual(none);
    expect(page.current().counts).toBe(false);
  });

  it("nothing that is no number of the three items is taken from the view", () => {
    for (const view of [null, 1, {}, { plugins: 1 }, { plugins: [null] }, { plugins: [{ name: PLUGIN, on: true, data: null }] }, { plugins: [{ name: PLUGIN, on: true, data: { party_quest: { counts: [{ item: 5 }], asked: 7 } } }], values: { character_name: { value: 7 } } }]) {
      expect(ownIn(view)).toMatchObject({ counts: none, seldom: false, name: "" });
    }
  });
});

describe("a press that cannot be done says why", () => {
  it("a name of nothing or of 21 letters, and what is no code, are not sent", async () => {
    await start();
    asked.length = 0;
    for (const name of ["", " \u200B", "x".repeat(21)]) {
      page.write(name);
      await page.make();
      expect(page.current().refused).toBe("name");
    }
    page.write("Ann");
    await page.join("K7QM");
    expect([page.current().refused, asked]).toEqual(["code", []]);
  });

  it.each(["unknown", "full"] as const)("%s", async (refused) => {
    await start();
    site = () => ok({ party: null, refused });
    await page.join("K7QM3XWD");
    expect(page.current()).toMatchObject({ refused, party: null, news: null });
    expect(REFUSED[refused]).toBe({ unknown: "No party can be joined with this code. Check it, or ask for a new one", full: "This party is full: it has 4 players" }[refused]);
  });

  it("an account that has still to agree", async () => {
    site = () => ({ status: 403, body: null });
    await start();
    expect([page.current().news, asked.length]).toEqual([null, 1]); // whoever has pressed nothing is not told
    await page.make();
    expect([page.current().news, asked.length]).toEqual(["agree", 2]);
  });

  it("a party of which nobody has the code is told apart from one in which the others can be asked", () => {
    expect(noCode(1)).toBe("This page does not know the party's code, and nobody else is in the party. If you have not told the code to anybody, leave the party and make a new one.");
    expect(noCode(2)).toBe("This page does not know the party's code. Ask the others: it stands on their pages, unless those were loaded anew too.");
  });

  it("without an answer it can have been done all the same: the page finds the party", async () => {
    await start();
    site = () => undefined;
    await page.make();
    expect(page.current()).toMatchObject({ news: "failed", party: null, doing: null });
    site = () => inParty;
    await pass(16);
    expect(page.current()).toMatchObject({ news: null, party: { members: 2 } });
  });
});

describe("when it asks", () => {
  it("every 15 seconds, and every 60 outside the stages with items; into a stage without a minute's wait; without a map as in a stage", async () => {
    await made();
    await pass(60);
    expect(asked.length).toBe(4);
    set({ asks: [] });
    asked.length = 0;
    await pass(180);
    expect(asked.length).toBeGreaterThanOrEqual(2);
    expect(asked.length).toBeLessThanOrEqual(3);
    asked.length = 0;
    while (asked.length === 0) await pass(1);
    await pass(20);
    asked.length = 0;
    set({ asks: [DUST] });
    await pass(1);
    expect(asked.length).toBe(1);
    set({ asks: null });
    await pass(60);
    expect(asked.length).toBe(5);
  });

  it("by the looks at the game: without any it asks nothing", async () => {
    await made();
    await pass(120, false);
    expect(asked).toEqual([]);
    await pass(1);
    expect(asked.length).toBe(1);
  });

  it("after a failure it waits 15, 30, 60 and 60 seconds, and after an answer it is as before", async () => {
    await made();
    site = () => ({ status: 503, body: null });
    await pass(15 + 15 + 30 + 60 + 60 + 5);
    const at = asked.map(({ at }) => at);
    expect(at.slice(1).map((one, before) => Math.round((one - at[before]!) / 1000))).toEqual([15, 30, 60, 60]);
    site = () => inParty;
    await pass(60);
    asked.length = 0;
    await pass(30);
    expect(asked.length).toBe(2);
  });

  it("an answer that does not come within 10 seconds counts as none", async () => {
    await made();
    stops();
    let signalled!: AbortSignal;
    page = new PartySharing({ sharing: given, account: "a", post: (_, __, signal) => { signalled = signal; return new Promise((settle) => { signal.addEventListener("abort", () => settle(undefined)); }); } });
    stops = page.watch();
    await pass(1);
    expect(signalled.aborted).toBe(false);
    await pass(10);
    expect(signalled.aborted).toBe(true);
  });

  it.each(["account", "site"] as const)("after a 429 of the %s it asks nothing until a button is pressed", async (limit) => {
    await made();
    site = () => ({ status: 429, body: { limit } });
    await pass(16);
    asked.length = 0;
    await pass(600);
    expect([asked, page.current().news]).toEqual([[], limit]);
    site = () => inParty;
    page.again();
    await pass(1);
    expect([asked.length, page.current().news, page.current().party?.members]).toEqual([1, null, 2]);
  });

  it("a used-up budget of the site is told to nobody who was in no party and pressed nothing; after a press it is, and can be put away", async () => {
    site = () => ({ status: 429, body: { limit: "site" } });
    await start();
    await pass(100);
    expect([page.current().news, asked.length, handed]).toEqual([null, 1, []]);
    await page.make();
    expect([page.current().news, asked.length]).toEqual(["site", 2]);
    page.seen();
    await pass(100);
    expect([page.current().news, asked.length]).toEqual([null, 2]);
    await page.make();
    page.again(); // asks once more, and does not bring the same news back
    await pass(100);
    expect([page.current().news, asked.length]).toEqual([null, 4]);
  });

  it("who was in a party when the page was loaded hears of it", async () => {
    make(3000);
    site = () => ({ status: 429, body: { limit: "site" } });
    await start();
    expect(page.current()).toMatchObject({ news: "site", was: true });
  });

  it.each<[string, Answer, string]>([["an account that has to agree", { status: 403, body: null }, "agree"], ["a used-up day", { status: 429, body: { limit: "account" } }, "account"], ["a used-up budget", { status: 429, body: { limit: "site" } }, "site"]])(
    "%s, in a party: it says so, and after 15 minutes without a word to the site that the player is out", async (_, answer, news) => {
      await made();
      site = () => answer;
      await pass(16);
      expect(page.current()).toMatchObject({ news, party: { members: 1 } });
      await pass(14 * 60);
      expect(page.current().party).not.toBeNull();
      await pass(75);
      expect([page.current().party, page.current().news, asked.length, newest()]).toEqual([null, "silent", 1, { party: null, note: SHORT.silent }]);
    }, 20_000);

  it("the account's used-up day is said after a reload too", async () => {
    site = () => ({ status: 429, body: { limit: "account" } });
    await start();
    await pass(100);
    expect([page.current().news, asked.length]).toEqual(["account", 1]);
  });
});

describe("the end", () => {
  it("Leave takes everything away at once, and asks no more", async () => {
    await made();
    let answers!: () => void;
    site = () => new Promise((settle) => { answers = () => settle({ status: 204, body: null }); });
    const left = page.leave();
    expect(page.current()).toMatchObject({ party: null, code: null, doing: "leaves" });
    expect(newest()).toEqual({ party: null, note: null });
    answers();
    await left;
    await pass(100);
    expect([asked.map(({ path }) => path), page.current().news]).toEqual([["/party/leave"], null]);
    await page.leave();
    expect(asked.length).toBe(1); // "Stop sharing" of a player who is in none
  });

  it("Leave without an answer says so, and can be tried again", async () => {
    await made();
    site = () => undefined;
    await page.leave();
    expect(page.current().news).toBe("not left");
    site = () => ({ status: 204, body: null });
    page.again();
    await pass(1);
    expect([asked.map(({ path }) => path), page.current().news]).toEqual([["/party/leave", "/party/leave"], null]);
  });

  it("a press that was not answered is over after 15 minutes, since the player is out by then", async () => {
    await made();
    site = () => undefined;
    await page.leave();
    await pass(14 * 60, false);
    expect(page.current().news).toBe("not left");
    await pass(70, false);
    expect([page.current().news, asked.length]).toEqual([null, 1]);
  });

  it("\"Stop sharing\" before Start leaves too, and says nothing of a party of which the page never heard, also when it fails", async () => {
    let answers!: (answer: Answer) => void;
    site = () => new Promise((settle) => { answers = settle; });
    for (const answer of [undefined, { status: 204, body: null }]) {
      const left = page.leave();
      expect(page.current()).toMatchObject({ doing: null, news: null });
      answers(answer);
      await left;
      expect(page.current()).toMatchObject({ doing: null, news: null });
    }
    await page.leave(); // there is none, as it knows by now
    expect(asked.map(({ path, fields }) => [path, Object.keys(fields)])).toEqual(Array(2).fill(["/party/leave", ["account"]]));
  });

  it("a page that is loaded in a party offers at once to leave it, until Start tells more, the party is over, or another tab goes on", async () => {
    make(3000);
    expect(page.current()).toMatchObject({ was: true, party: null, news: null });
    site = () => undefined;
    await page.leave();
    expect(page.current()).toMatchObject({ was: false, news: "not left" });
    make(3000);
    site = () => inParty;
    await start();
    expect(page.current()).toMatchObject({ was: false, party: { members: 2 } });
    site = () => ok({ party: null });
    make(3000);
    await pass(1);
    expect(page.current()).toMatchObject({ was: false, party: null, news: null });
    set({ stage: "before" });
    make(60);
    await pass(55, false);
    expect(page.current().was).toBe(true);
    await pass(10, false);
    expect(page.current().was).toBe(false);
    make(3000);
    set({ tookOver: true });
    expect(page.current().was).toBe(false);
    for (const none of [null, undefined]) {
      make(none);
      expect(page.current().was).toBe(false);
    }
  });

  it("who stops sharing while a party is being made leaves it afterwards", async () => {
    await start();
    let answers!: () => void;
    site = (path) => path === "/party/make" ? new Promise((settle) => { answers = () => settle(ok({ party: partyOf(["Ann"]), code: "K7QM3XWD" })); }) : { status: 204, body: null };
    const making = page.make();
    void page.leave();
    answers();
    await making;
    await pass(1);
    expect([asked.at(-1)!.path, page.current().party]).toEqual(["/party/leave", null]);
  });

  it("after 90 minutes it is over by the page's own clock, also while nothing answers", async () => {
    await made();
    site = () => undefined;
    await pass(5395);
    expect(page.current()).toMatchObject({ party: { minutes: 1 }, news: "no answer" });
    await pass(10);
    expect(page.current()).toMatchObject({ party: null, code: null, news: "over" });
    expect(newest()).toEqual({ party: null, note: "This party is over" });
    page.seen();
    expect(page.current().news).toBeNull();
  }, 20_000);

  it("a share that ends by itself does not leave, and says so; shared again within 15 minutes it goes on at once", async () => {
    await made();
    set({ stage: "ended" });
    await pass(600, false);
    expect([asked, page.current().news]).toEqual([[], "unshared"]);
    set({ stage: "reading" });
    await pass(1);
    expect([asked.length, page.current().news, page.current().party?.members]).toEqual([1, null, 2]);
  });

  it("after more than 15 silent minutes the player hears that they were taken out, also before they share again", async () => {
    await made();
    set({ stage: "ended" });
    await pass(16 * 60, false);
    expect(page.current()).toMatchObject({ party: null, was: false, news: "silent" });
    site = () => ok({ party: null });
    set({ stage: "reading" });
    await pass(1);
    expect(page.current()).toMatchObject({ party: null, news: "silent" });
  });

  it("a party that was left on another page is said to be so", async () => {
    await made();
    site = () => ok({ party: null });
    await pass(16);
    expect(page.current()).toMatchObject({ party: null, news: "elsewhere" });
  });

  it("in a tab that hands LeafPeek over nothing of the party is left, and it is not left at the site", async () => {
    await made();
    set({ handsOver: true });
    expect(page.current()).toMatchObject({ party: null, news: null });
    set({ handsOver: false, tookOver: true, stage: "before" });
    await pass(100, false);
    expect(asked).toEqual([]);
    site = () => inParty;
    set({ tookOver: false, stage: "reading" }); // and it comes back later
    await pass(1);
    expect([Object.keys(asked[0]!.fields), page.current().party?.members]).toEqual([["account"], 2]);
  });
});

describe("what Party Quester gets", () => {
  it("each new answer, with nothing in it but the members, the end and a short sentence", async () => {
    await made();
    await pass(15);
    expect(newest()).toEqual({ party: { members: partyOf().members, ends_in: 5400 }, note: null });
    const before = handed.length;
    await pass(10);
    expect(handed.length).toBe(before); // it lets the numbers grow old by itself
  });

  it("once more when it is turned on, by then as old as it is", async () => {
    await made();
    await pass(15);
    set({ on: false });
    await pass(5);
    const before = handed.length;
    set({ on: true });
    await pass(0.5);
    expect(handed.length).toBe(before + 1);
    expect(newest()!.party!.members[0]!.counts[0]!.age).toBeGreaterThanOrEqual(15);
    expect(newest()!.party!.ends_in).toBeLessThan(5400);
  });

  it("the news for 5 minutes, since nobody can press OK on the game, and that nothing answers after 45 seconds", async () => {
    await made();
    await pass(15);
    site = () => undefined;
    await pass(40);
    expect([page.current().news, newest()!.note]).toEqual([null, null]);
    await pass(10);
    expect([page.current().news, newest()!.note]).toEqual(["no answer", "The party does not answer"]);
    expect(newest()!.party!.members[1]!.counts[0]!.age).toBeGreaterThan(50);
    site = () => ok({ party: null });
    await pass(60);
    expect(newest()).toEqual({ party: null, note: SHORT.elsewhere });
    await pass(301);
    expect([newest(), page.current().news]).toEqual([{ party: null, note: null }, "elsewhere"]);
  });

  it("the longest party fits into what the reader takes", () => {
    const longest = partyOf(Array(4).fill("\u{1F341}".repeat(20)));
    for (const member of longest.members) member.counts = ITEMS.map((item) => ({ item, count: 9999, age: 86_400, how: "typed", at_least: false }));
    const note = Object.values(SHORT).reduce((a, b) => ((b?.length ?? 0) > (a?.length ?? 0) ? b : a));
    expect(new TextEncoder().encode(JSON.stringify({ party: { members: longest.members, ends_in: 5400 }, note })).length).toBeLessThan(4000);
  });
});

it("each sentence is the one of the spec", () => {
  expect(PARTY_NEWS).toMatchObject({
    over: "This party is over. Make a new one for the next run",
    silent: "You were taken out, since your page was silent for 15 minutes. Join again with the code, or ask for a new party",
    unshared: "Your party gets no new numbers. Share again within 15 minutes, or you are taken out",
    "no answer": "The party does not answer",
    account: "You have used up party sharing for today. Your own count goes on. Try again after midnight, UTC",
    site: "Party sharing has used up what this free site can give in 30 days. Your own count goes on. It can take days until there is room again",
  });
});
