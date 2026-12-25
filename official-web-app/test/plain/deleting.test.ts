// The way from the button to the sign-in page (app/(player)/deleting.ts), with a made-up server and browser and a clock that the test moves. test/browser/delete.test.ts shows it with real ones.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Deleting, isUnderWay } from "../../app/(player)/deleting.ts";
import { doingWords, hereWords, questionWords, refusedWords } from "../../app/(player)/deleting-words.ts";

let done: string[]; // all that was done, in its order
let answer: (signal: AbortSignal) => Promise<number>;
let here: (waits: () => void) => Promise<void>;
let differs: (() => void) | null;
let deleting: Deleting;

beforeEach(() => {
  vi.useFakeTimers();
  [done, answer, here, differs] = [[], async () => 204, async () => undefined, null];
  deleting = new Deleting({
    ask: (signal) => {
      done.push("asks the server");
      if (signal.aborted) return Promise.reject(signal.reason);
      return Promise.race([answer(signal), new Promise<never>((_, fail) => signal.addEventListener("abort", () => fail(signal.reason)))]);
    },
    tellTabs: () => void done.push("tells the tabs"),
    hearTabs: (heard) => { differs = heard; return () => { differs = null; }; },
    drop: () => void done.push("ends the reader"),
    deleteHere: async (waits) => { done.push("deletes here"); await here(waits); },
    bytesHere: async () => 3_400_000,
    goTo: (to) => void done.push(to),
  });
});
afterEach(() => void vi.useRealTimers());

const never = () => new Promise<never>(() => undefined);
const step = () => deleting.current().step;

describe("the account", () => {
  it("goes at the server first, and only then what this browser keeps", async () => {
    let say!: (status: number) => void;
    answer = () => new Promise((settle) => { say = settle; });
    deleting.begin("account");
    expect([step(), done]).toEqual(["asks", []]);
    const over = deleting.goOn();
    expect([step(), isUnderWay(deleting.current()), done]).toEqual(["at the site", true, ["asks the server"]]);
    say(204);
    await over;
    expect(done).toEqual(["asks the server", "tells the tabs", "ends the reader", "deletes here", "/sign-in?problem=deleted"]);
    expect(differs).toBeNull(); // it hears the tabs no more
  });

  it.each([401, 409])("is untouched, and so is the browser, when the server answers %i to the first press", async (status) => {
    answer = async () => status;
    deleting.begin("account");
    await deleting.goOn();
    expect([done, step()]).toEqual([["asks the server", "/sign-in"], "none"]);
  });

  it.each<[string, () => Promise<number>]>([["503", async () => 503], ["500", async () => 500], ["200", async () => 200], ["nothing", async () => { throw new TypeError("Failed to fetch"); }]])(
    "may be there or not after the answer %s: nothing here is touched, and the question stays", async (_, given) => {
      answer = given;
      deleting.begin("account");
      await deleting.goOn();
      expect([done, deleting.current(), isUnderWay(deleting.current())]).toEqual([["asks the server"], { step: "asks", what: "account", noAnswer: true, bytes: null }, true]);
      answer = async () => 204; // it was gone, or goes now
      await deleting.goOn();
      expect(done.slice(1)).toEqual(["asks the server", "tells the tabs", "ends the reader", "deletes here", "/sign-in?problem=deleted"]);
    });

  it("is waited for 30 seconds", async () => {
    vi.useRealTimers(); // the browser's own limit does not go by the test's clock
    const limit = vi.spyOn(AbortSignal, "timeout").mockImplementation((time) => { expect(time).toBe(30_000); return AbortSignal.abort(); });
    answer = never;
    deleting.begin("account");
    await deleting.goOn();
    limit.mockRestore();
    expect(deleting.current()).toMatchObject({ step: "asks", noAnswer: true });
  });

  it("is given up when another tab has signed in or out meanwhile", async () => {
    answer = never;
    deleting.begin("account");
    const over = deleting.goOn();
    differs!();
    await over;
    expect([deleting.current(), done]).toEqual([{ step: "asks", what: "account", noAnswer: true, bytes: null }, ["asks the server"]]);
  });

  it.each([401, 409])("may be gone when a press without an answer is followed by %i: that is said, and nothing here is touched", async (status) => {
    answer = async () => 503;
    deleting.begin("account");
    await deleting.goOn();
    answer = async () => status;
    await deleting.goOn();
    expect(done).toEqual(["asks the server", "asks the server", "/sign-in?problem=perhaps_deleted"]);
  });

  it("may be gone also when the player kept it after that, and the news say that nobody is signed in", async () => {
    deleting.leave();
    answer = async () => 503;
    deleting.begin("account");
    await deleting.goOn();
    deleting.keep();
    expect([step(), isUnderWay(deleting.current())]).toEqual(["none", false]);
    deleting.leave();
    expect(done).toEqual(["/sign-in", "asks the server", "/sign-in?problem=perhaps_deleted"]);
  });
});

it("a question that is open when the page is left asks no more: a late yes does nothing", async () => {
  for (const [go, to] of [[() => deleting.signOut("/sign-out/everywhere"), "/sign-out/everywhere"], [() => deleting.leave(), "/sign-in"]] as const) {
    done = [];
    deleting.begin("account");
    go();
    await deleting.goOn();
    expect([step(), done]).toEqual(["none", [to]]);
  }
});

it("the data alone go without the server, and then it signs out", async () => {
  deleting.begin("data");
  await vi.advanceTimersByTimeAsync(0);
  expect(deleting.current()).toEqual({ step: "asks", what: "data", noAnswer: false, bytes: 3_400_000 });
  await deleting.goOn();
  expect(done).toEqual(["ends the reader", "deletes here", "/sign-out"]);
});

it.each(["account", "data"] as const)("keeping it deletes nothing (%s), also when the size comes later", async (what) => {
  deleting.begin(what);
  deleting.keep();
  await vi.advanceTimersByTimeAsync(0);
  expect([step(), done]).toEqual(["none", []]);
});

it("a second press, or the other button, does nothing while the first is under way", async () => {
  deleting.begin("account");
  deleting.begin("data");
  const both = [deleting.goOn(), deleting.goOn()];
  deleting.keep();
  deleting.begin("data");
  deleting.leaveThem();
  await Promise.all(both);
  void deleting.goOn();
  expect(done).toEqual(["asks the server", "tells the tabs", "ends the reader", "deletes here", "/sign-in?problem=deleted"]);
});

describe("a browser that does not delete", () => {
  it("because another tab holds on to the data: it says so, and goes on once that is over", async () => {
    let gone!: () => void;
    here = (waits) => { waits(); return new Promise((settle) => { gone = settle; }); };
    deleting.begin("account");
    const over = deleting.goOn();
    await vi.advanceTimersByTimeAsync(0);
    const state = deleting.current();
    expect(state).toEqual({ step: "in this browser", what: "account", waits: true });
    expect(doingWords(state as Parameters<typeof doingWords>[0])).toBe("Your account is deleted. Another tab of LeafPeek still uses the data. Close it.");
    gone();
    await over;
    expect(done.at(-1)).toBe("/sign-in?problem=deleted");
  });

  it.each([["account", "/sign-in?problem=deleted_not_here"], ["data", "/sign-out"]] as const)("because it refuses (%s): it says what is gone and what is not, can try again, and can go on", async (what, to) => {
    here = async () => { throw new Error("Internal error"); };
    deleting.begin(what);
    await deleting.goOn();
    expect(deleting.current()).toEqual({ step: "refused", what, why: "Internal error" });
    const before = done.length;
    await deleting.goOn();
    expect(done.slice(before)).toEqual(["ends the reader", "deletes here"]); // the server is not asked again
    deleting.leaveThem();
    expect(done.at(-1)).toBe(to);
  });
});

it("the words say what is gone and what is not", () => {
  expect(refusedWords("account", "Internal error")).toMatch(/^Your account is deleted\. This browser did not delete LeafPeek's data: Internal error\. /);
  expect(refusedWords("data", "Internal error")).not.toContain("account");
  for (const what of ["data", "account"] as const) expect(questionWords(what, null)).toContain("If you use the overlay on the game, you join it to this browser anew afterwards.");
  expect(questionWords("data", 3_400_000)[0]).toContain("in this browser (3 MB): settings");
  expect(questionWords("data", 0)[0]).toContain("(less than 1 MB)");
  expect(questionWords("data", null)[0]).toContain("in this browser: settings");
  expect([hereWords(1, 400), hereWords(2, 3e6), hereWords(1, null)]).toEqual(["LeafPeek keeps data of 1 player in this browser, less than 1 MB.", "LeafPeek keeps data of 2 players in this browser, 3 MB in all.",
    "LeafPeek keeps data of 1 player in this browser."]);
});
