// @vitest-environment node
// The page's end of the connection with the overlay. The numbers of the criteria are those of the spec of "The overlay beside the web app on the same computer".
import { inspect } from "node:util";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { OverlayLink, SAYS } from "../../src/overlay/index.js";
import { secretOf } from "../../src/overlay/proof.js";
import { made, PAGE, Playing, secretText, until, VIEW, why } from "./stand-ins.js";

let allowed: string, asked: ReturnType<typeof vi.fn>, status: EventTarget;
const failed = vi.fn(); // errors that nobody caught
let playing: Playing[] = [];

/** A page whose link is ended after the test. */
function plays(...given: ConstructorParameters<typeof Playing>): Playing {
  playing.push(new Playing(...given));
  return playing.at(-1)!;
}

beforeEach(() => {
  allowed = "granted";
  status = Object.defineProperty(new EventTarget(), "state", { get: () => allowed });
  asked = vi.fn(async () => status);
  vi.stubGlobal("navigator", { permissions: { query: asked } });
  vi.stubGlobal("reportError", failed);
});

afterEach(() => {
  for (const { link } of playing) link.end();
  vi.restoreAllMocks();
  playing = [];
  vi.useRealTimers();
  vi.unstubAllGlobals();
  expect(failed.mock.calls).toEqual([]);
  failed.mockReset();
});

/** The clock that a test moves. Proofs still take their real time. */
const clock = () => vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "performance"] });
/** The player answers the browser's question, or changes the site's settings. */
function decides(now: string): void {
  allowed = now;
  status.dispatchEvent(new Event("change"));
}
/** After the browser's word on the permission, which the made-up browser gives at once. */
const answered = () => new Promise((done) => setImmediate(done));
/** Does something in the moment in which the page makes its next proof or key. */
function whileItProves(what: () => void): void {
  const sign = crypto.subtle.sign.bind(crypto.subtle);
  vi.spyOn(crypto.subtle, "sign").mockImplementationOnce(async (...given: Parameters<typeof sign>) => {
    what();
    return sign(...given);
  });
}
/** After every proof that was begun before: this makes more of them, one after another, than any step of the link does. */
async function proofsAreMade(): Promise<void> {
  for (let one = 0; one < 20; one += 1) await crypto.subtle.verify("HMAC", await secretOf(secretText()), new Uint8Array(32), new Uint8Array(200));
  await answered();
}
const tries = async (page: Playing) => {
  page.link.look();
  await answered();
  return page.sockets.length;
};

describe("joining", () => {
  it("asks this computer alone, and connects at the press", () => {
    const page = plays("code");
    expect([page.sockets.length, page.link.current()]).toEqual([0, { stage: "apart", why: null, overlay: null, leavesOutFiles: false, reached: false }]);
    page.link.connect();
    expect([page.socket.address, page.link.current().stage]).toEqual(["ws://127.0.0.1:8773/", "connecting"]);
  });

  it("proves itself, and has the same key as the overlay afterwards (criteria 4 and 6)", async () => {
    const page = plays("code"), { n, m } = await page.joins();
    expect(page.socket.sent).toEqual([{ type: "hello", link: 1, by: "code", n }, { type: "proof", proof: made(page.secret, "page", n, m) }, { type: "nothing" }]);
    const key = made(page.secret, "key", n, m);
    expect(page.kept).toEqual([key]);
    expect(page.link.current()).toEqual({ stage: "joined", why: null, overlay: "0.9.0", leavesOutFiles: true, reached: false });
    // The next connection is made with the key, since the code is used up.
    page.socket.onclose!();
    expect(await why(page.link)).toBe("lost");
    await page.joins(key);
    expect([page.socket.sent[0].by, page.kept.length]).toEqual(["key", 1]);
  });

  it("greets with other random bytes each time", async () => {
    const page = plays(), first = await page.joins();
    page.socket.onclose!();
    await why(page.link);
    expect((await page.joins()).n).not.toBe(first.n);
  });

  it("gives the key on only when the overlay says that the page has joined", async () => {
    const page = plays("code");
    page.link.connect();
    await page.greets();
    await page.socket.message(1);
    page.socket.onclose!();
    expect([await why(page.link), page.kept, page.link.current().stage]).toEqual(["not taken", [], "apart"]);
  });

  it("saves the key also when the overlay goes in the moment after its word", async () => {
    const page = plays("code");
    page.link.connect();
    await page.greets();
    await page.socket.message(1);
    page.socket.says({ type: "joined", leafpeek: "0.9.0" });
    page.socket.onclose!();
    expect([await why(page.link), page.kept.length]).toEqual(["lost", 1]);
  });

  it("is over when the page ends the link as it gets the key", async () => {
    const page: Playing = plays("code", { keep: () => page.link.end() });
    page.link.connect();
    await page.greets();
    await page.socket.message(1);
    page.socket.says({ type: "joined", leafpeek: "0.9.0" });
    await until(page.link, ({ stage }) => stage === "ended");
    await answered();
    expect([page.link.current().stage, page.socket.sent.length]).toEqual(["ended", 2]);
  });

  it("goes on when a listener of the page fails", async () => {
    allowed = "prompt";
    const broken = new Error("the page is broken"), page = plays();
    page.link.connect();
    const stop = page.link.subscribe(() => { throw broken; }); // hears that the browser let the page through without a question
    page.socket.onopen!();
    await vi.waitFor(() => expect(failed.mock.calls).toEqual([[broken]]));
    failed.mockReset();
    stop();
    page.socket.says("no JSON");
    expect(await why(page.link)).toBe("stranger");
  });

  it("has no limit of time any more once it is done", async () => {
    clock();
    const page = plays();
    await page.joins();
    vi.advanceTimersByTime(60_000);
    expect(page.link.current().stage).toBe("joined");
  });

  it("is not ended when the player's Allow is told late, or given again", async () => {
    clock();
    allowed = "prompt";
    const page = plays();
    await page.joins();
    for (const state of ["granted", "prompt", "granted"]) decides(state);
    vi.advanceTimersByTime(60_000);
    expect(page.link.current().stage).toBe("joined");
  });

  it("goes on when the page cannot keep the key, and says so to the browser's console", async () => {
    const full = new Error("the quota is used up"), page = plays("code", { keep: () => { throw full; } });
    await page.joins();
    expect(failed.mock.calls).toEqual([[full]]);
    failed.mockReset();
  });
});

describe("a stranger at the port (criterion 3)", () => {
  /** What the page sent to a program that answers its greeting so, once the page has given it up. */
  async function to(answer: (n: string, secret: string) => unknown, shared = true) {
    const page = plays("code");
    if (shared) page.link.look();
    page.link.connect();
    page.socket.onopen!();
    const { n } = await page.socket.message(0);
    page.socket.says(answer(n, page.secret));
    const reason = await why(page.link);
    page.link.look();
    page.link.nothing();
    expect([page.socket.closed, page.kept, page.toHost.mock.calls]).toEqual([true, [], []]);
    expect(Object.keys(page.socket.sent[0]).sort()).toEqual(["by", "link", "n", "type"]);
    return [reason, page.socket.sent.length];
  }
  const m = secretText();
  const hello = (proof: unknown, other = {}) => ({ type: "hello", link: 1, m, proof, ...other });

  it("gets the greeting and nothing else", async () => {
    const older = made(secretText(), "overlay", secretText(), m);
    for (const answer of [
      () => hello(made(secretText(), "overlay", "n", m)), () => hello(undefined), () => hello(older), // a wrong proof, none, a repeated one
      (n: string, secret: string) => hello(made(secret, "page", n, m)), (n: string, secret: string) => hello(made(secret, "key", n, m)),
      (n: string, secret: string) => hello(made(secret, "overlay", n, m, { port: 8774 })), // criterion 23: passed on from an overlay at another port
      (n: string, secret: string) => hello(made(secret, "overlay", n, m, { address: "https://example.com" })),
      (n: string, secret: string) => hello(made(secret, "overlay", n, m), { type: "greeting" }), (n: string, secret: string) => hello(made(secret, "overlay", n, m), { link: "1" }),
      (n: string, secret: string) => hello(made(secret, "overlay", n, `${m}\n`), { m: `${m}\n` }),
      () => ({ type: "joined", leafpeek: "0.9.0" }), () => ({ type: "send", message: { type: "text_size", size: 1 } }), () => ({ type: "replaced" }), () => "no JSON", () => "[]", () => "null",
    ]) expect(await to(answer), String(answer)).toEqual(["stranger", 1]);
  });

  it("gets no more when a number of the connection of its own comes with a wrong proof (criterion 16)", async () => {
    expect(await to(() => hello(made(secretText(), "overlay", "n", m), { link: 2 }))).toEqual(["stranger", 1]);
  });

  it("is given up after 5 seconds when it answers nothing", async () => {
    clock();
    allowed = "prompt";
    const page = plays("code");
    page.link.connect();
    await answered();
    vi.advanceTimersByTime(3_600_000); // while the player reads the browser's question, nothing ends
    expect(page.link.current().stage).toBe("connecting");
    page.socket.onopen!();
    await page.socket.message(0);
    vi.advanceTimersByTime(4999);
    expect(page.link.current().stage).toBe("connecting");
    vi.advanceTimersByTime(1);
    expect([page.link.current().why, page.socket.closed, page.socket.sent.length]).toEqual(["stranger", true, 1]);
  });

  it("is given up after 5 seconds when it takes the connection and never opens it, once the browser asks nobody", async () => {
    clock();
    const page = plays();
    page.link.connect();
    await answered();
    vi.advanceTimersByTime(4999);
    expect(page.link.current().stage).toBe("connecting");
    vi.advanceTimersByTime(1);
    expect([page.link.current(), page.socket.closed]).toMatchObject([{ stage: "apart", why: "stranger" }, true]);
    page.link.connect(); // the next press does something again
    expect([page.sockets.length, page.link.current().stage]).toEqual([2, "connecting"]);
    await answered();
    vi.advanceTimersByTime(5000); // which has as long
    expect(page.link.current().why).toBe("stranger");
  });

  it("is waited for no more once the try is over, whatever the player allows then", async () => {
    clock();
    const ended = plays();
    ended.link.connect();
    ended.link.end(); // before the browser has said anything of the permission
    allowed = "prompt";
    const closed = plays();
    closed.link.connect();
    closed.socket.onclose!();
    expect(await why(closed.link)).toBe("unanswered");
    decides("granted");
    await answered();
    vi.advanceTimersByTime(5000);
    expect([ended.link.current().stage, closed.link.current().why]).toEqual(["ended", "unanswered"]);
  });

  it("has 5 seconds from the player's Allow, and none of the time before it", async () => {
    clock();
    allowed = "prompt";
    const page = plays();
    page.link.connect();
    await answered();
    status.dispatchEvent(new Event("change")); // no answer yet
    vi.advanceTimersByTime(3_600_000);
    expect(page.link.current().stage).toBe("connecting");
    decides("granted");
    vi.advanceTimersByTime(4999);
    expect(page.link.current().stage).toBe("connecting");
    vi.advanceTimersByTime(1);
    expect(page.link.current().why).toBe("stranger");
  });

  it("has 5 seconds for all together, also when it opens the connection late", async () => {
    clock();
    const page = plays();
    page.link.connect();
    await answered();
    vi.advanceTimersByTime(4000);
    page.socket.onopen!();
    await page.socket.message(0);
    await answered();
    vi.advanceTimersByTime(1000);
    expect(page.link.current().why).toBe("stranger");
  });

  it("costs the next try none of its time", async () => {
    clock();
    const page = plays();
    page.link.connect();
    await page.greets({ proof: "wrong" });
    await why(page.link);
    page.link.connect();
    vi.advanceTimersByTime(5000);
    expect(page.link.current().stage).toBe("connecting");
  });

  it("is told from an overlay that proves itself and then says nothing", async () => {
    clock();
    const page = plays();
    page.link.connect();
    await page.greets();
    await page.socket.message(1);
    vi.advanceTimersByTime(5000);
    expect(page.link.current().why).toBe("not taken");
  });

  it("gets no proof that was made for the connection before", async () => {
    vi.stubGlobal("addEventListener", vi.fn());
    vi.stubGlobal("removeEventListener", vi.fn());
    const page = plays();
    page.link.connect();
    const hidden = vi.mocked(addEventListener).mock.calls[0][1] as unknown as () => void;
    whileItProves(() => {
      hidden();
      page.link.connect();
    });
    await page.greets();
    await vi.waitFor(() => expect(page.sockets).toHaveLength(2));
    await proofsAreMade();
    expect([page.sockets[0].sent.length, page.sockets[1].sent, page.link.current().stage]).toEqual([1, [], "connecting"]);
  });

  it("is not heard any more once it is given up", async () => {
    const page = plays("code");
    page.link.connect();
    const { n, m: random } = await page.greets({ proof: "wrong" });
    await why(page.link);
    page.socket.says({ type: "hello", link: 1, m: random, proof: made(page.secret, "overlay", n, random) });
    page.socket.onclose!();
    await proofsAreMade();
    expect([page.link.current().why, page.socket.sent.length]).toEqual(["stranger", 1]);
  });

  it("that says after the page's proof anything but that it has joined gets no view", async () => {
    const page = plays();
    page.link.look();
    page.link.connect();
    await page.greets();
    await page.socket.message(1);
    page.socket.says({ type: "send", message: { type: "click", plugin: "a", id: "b" } });
    expect([await why(page.link), page.toHost.mock.calls.length, page.socket.sent.length]).toEqual(["stranger", 0, 2]);
  });

  it("has not joined by any other word than that one after the page's proof, and the page keeps no key", async () => {
    for (const other of [{ type: "hello", link: 1 }, { type: "proof" }, { type: "replaced" }, { type: "later" }, { type: "Joined" }, { type: ["joined"] }, { leafpeek: "0.9.0" }, "no JSON", '"joined"', "[]"]) {
      const page = plays("code");
      page.link.connect();
      await page.greets();
      await page.socket.message(1);
      page.socket.says(other);
      expect([await why(page.link), page.socket.closed, page.kept, page.socket.sent.length], JSON.stringify(other)).toEqual(["stranger", true, [], 2]);
    }
  });
});

it("says which of the two is too old, once both have proved themselves, and does not join (criterion 16)", async () => {
  for (const [link, says] of [[2, "page too old"], [0, "overlay too old"]] as const) {
    const page = plays("code");
    page.link.connect();
    const { n, m } = await page.greets({ link });
    expect((await page.socket.message(1)).proof).toBe(made(page.secret, "page", n, m)); // so the overlay says it too
    expect([await why(page.link), page.socket.closed, page.kept]).toEqual([says, true, []]);
  }
});

describe("the browser's question", () => {
  const ends = async (page: Playing) => {
    page.link.connect();
    page.socket.onclose!(); // code 1006 without a reason, whatever the player pressed
    return why(page.link);
  };

  it("tells Block from X by the permission alone, and the closed program where it can", async () => {
    allowed = "denied";
    expect(await ends(plays())).toBe("blocked");
    allowed = "prompt";
    expect(await ends(plays())).toBe("unanswered");
    expect(await ends(plays("key", { reached: true }))).toBe("none");
    allowed = "granted";
    expect(await ends(plays())).toBe("none");
  });

  it("can be asked again by another press", async () => {
    allowed = "prompt";
    const page = plays();
    await ends(page);
    page.link.connect();
    expect([page.sockets.length, page.link.current()]).toMatchObject([2, { stage: "connecting", why: null }]);
  });

  it("stays unanswered while the game is read, and is not looked up while a try waits for it", async () => {
    clock();
    allowed = "prompt";
    const page = plays();
    await ends(page);
    vi.advanceTimersByTime(5000);
    expect([await tries(page), page.link.current().why]).toEqual([1, "unanswered"]);
    page.link.connect();
    asked.mockClear();
    vi.advanceTimersByTime(5000);
    expect([await tries(page), asked.mock.calls.length]).toEqual([2, 0]);
  });

  it("a browser that refuses the address at once is told like one that finds nobody", () => {
    const page = plays("key", { open: () => { throw new Error("SecurityError"); } });
    page.link.connect();
    expect(page.link.current()).toMatchObject({ stage: "apart", why: "none" });
  });

  it("is never brought up by a look, only by a press", async () => {
    clock();
    const page = plays();
    for (const [state, says] of [["prompt", "ask"], ["denied", "blocked"], ["prompt", "ask"]]) {
      allowed = state;
      vi.advanceTimersByTime(5000);
      expect([await tries(page), page.link.current().why]).toEqual([0, says]);
    }
    allowed = "granted"; // the player has allowed it in the settings
    vi.advanceTimersByTime(5000);
    expect(await tries(page)).toBe(1);
  });

  it("is not brought up by a look either when the player has taken the permission back", async () => {
    clock();
    const page = plays("code");
    await page.joins();
    decides("prompt");
    page.socket.onclose!();
    await why(page.link);
    for (let look = 0; look < 3; look += 1) {
      vi.advanceTimersByTime(5000);
      expect([await tries(page), page.link.current().why]).toEqual([1, "ask"]);
    }
    page.link.connect(); // the player closes the question of this press
    page.socket.onclose!();
    expect(await why(page.link)).toBe("unanswered");
    expect(page.link.current().reached).toBe(false); // what the page keeps for the next time
  });

  it("is told apart by what the browser says while the page is connected, and not by an earlier belief", async () => {
    allowed = "prompt";
    const asks = plays(), before: Playing = plays("code", { keep: () => expect(before.link.current().reached).toBe(true) }); // so the page can keep both together
    await asks.joins();
    await before.joins();
    expect(asks.link.current().reached).toBe(true);
    allowed = "granted";
    const later = plays("key", { reached: true });
    await later.joins();
    expect(later.link.current().reached).toBe(false);
  });

  it("does not hold up a browser that let the page through once and still says that it would ask", async () => {
    allowed = "prompt";
    expect(await tries(plays("key", { reached: true }))).toBe(1);
    allowed = "denied";
    expect(await tries(plays("key", { reached: true }))).toBe(0);
  });

  it("has a sentence for every end", () => {
    for (const says of Object.values(SAYS)) expect(says).toMatch(/^[A-Z].*\.$/);
    expect(new Set(Object.values(SAYS)).size).toBe(Object.keys(SAYS).length);
    expect(SAYS["overlay too old"]).toContain("Update the overlay"); // it is a program of its own, and LeafPeek itself is not on the player's computer
  });
});

describe("trying again", () => {
  it("hangs on the looks, at most every 5 seconds", async () => {
    clock();
    const page = plays();
    expect(await tries(page)).toBe(1);
    page.socket.onclose!();
    await why(page.link);
    vi.advanceTimersByTime(4999);
    expect(await tries(page)).toBe(1);
    vi.advanceTimersByTime(1);
    await answered();
    expect(page.sockets).toHaveLength(1); // no timer of its own
    expect(await tries(page)).toBe(2);
  });

  it("says nothing of a try that nobody pressed for, until it succeeds", async () => {
    clock();
    const page = plays(), heard = vi.fn();
    await tries(page);
    page.socket.onclose!();
    await why(page.link);
    page.link.subscribe(heard);
    vi.advanceTimersByTime(5000);
    await tries(page);
    page.socket.onclose!();
    await answered();
    expect([heard.mock.calls.length, page.link.current()]).toMatchObject([0, { stage: "apart", why: "none" }]);
  });

  it("is not done with a code, which waits for the press", async () => {
    expect(await tries(plays("code"))).toBe(0);
  });

  it("is given up when the share ends meanwhile", async () => {
    const page = plays();
    page.link.look();
    page.link.nothing();
    await answered();
    expect(page.sockets).toHaveLength(0);
  });

  it("is not done after another page has the overlay, until somebody presses (criterion 10)", async () => {
    clock();
    const page = plays();
    await page.joins();
    page.socket.says({ type: "replaced" });
    page.socket.onclose!();
    await answered();
    expect(await why(page.link)).toBe("replaced");
    vi.advanceTimersByTime(60_000);
    expect(await tries(page)).toBe(1);
    await page.joins();
    expect(page.sockets).toHaveLength(2);
  });
});

describe("what a joined page sends", () => {
  const after = (page: Playing) => page.socket.sent.slice(2); // the greeting and the proof

  async function joined(sharing = true) {
    const page = plays();
    page.link.connect();
    if (sharing) page.link.look();
    await page.joins();
    return page;
  }

  it("is the view when it is another one, else that it still holds (criterion 18)", async () => {
    const page = await joined(), other = { ...VIEW, status_bar: 5 };
    expect(after(page)).toEqual([]); // an old view is no sign of life
    for (const view of [VIEW, structuredClone(VIEW), { ...VIEW, values: { level: 5 } }, other, VIEW]) page.shows(view).link.look();
    expect(after(page)).toEqual([{ type: "view", view: VIEW }, { type: "same" }, { type: "same" }, { type: "view", view: other }, { type: "view", view: VIEW }]);
  });

  it("is what the overlay knows, by the number that it gave as the page joined", async () => {
    const page = plays(), panel = [{ type: "later part" }], view = { ...VIEW, elements: 2, plugins: [{ name: "tracker", from: "leafpeek", shapes: [], panel }] };
    const gets = async (more: object) => {
      await page.joins(undefined, more);
      page.shows(view).link.look();
      const { elements, plugins } = page.socket.sent.at(-1)!.view;
      page.socket.onclose!();
      await why(page.link);
      return [elements, plugins[0].panel[0].type];
    };
    expect(await gets({ elements: 2 })).toEqual([2, "later part"]);
    expect(await gets({})).toEqual([1, "notice"]); // an overlay of 0.4.0, also after a newer one
    for (const odd of [0, -1, 1.5, "2", null, [2]]) expect(await gets({ elements: odd }), JSON.stringify(odd)).toEqual([1, "notice"]);
  });

  it("is nothing without a look", async () => {
    clock();
    const page = await joined();
    page.link.look();
    page.shows({ ...VIEW, status_bar: 5 });
    vi.advanceTimersByTime(3_600_000);
    expect(after(page)).toHaveLength(1);
  });

  it("says once that nothing is shared, and then the whole view again", async () => {
    const page = await joined(false);
    expect(after(page)).toEqual([{ type: "nothing" }]);
    page.link.nothing();
    page.link.look();
    page.link.nothing();
    page.link.nothing();
    page.link.look();
    page.link.look();
    expect(after(page).map(({ type }) => type)).toEqual(["nothing", "view", "nothing", "view", "same"]);
    expect(page.link.current().stage).toBe("joined");
  });

  it("leaves out a view that does not fit, and says of it neither that it holds", async () => {
    const page = await joined();
    page.link.look();
    page.shows({ ...VIEW, scale: 20 }).link.look();
    expect(after(page)).toHaveLength(1);
    page.shows(VIEW).link.look();
    expect(after(page).at(-1)).toEqual({ type: "same" });
  });

  it("is nothing while the host has no view, or does not hold for it", async () => {
    const page = await joined();
    for (const snapshot of [{ view: null, state: "connected" }, { view: VIEW, state: "not_shared" }, { view: VIEW, state: "lost" }, { view: VIEW, state: "reconnecting" }] as const) {
      page.snapshot = { ...snapshot, failures: 0 };
      page.link.look();
    }
    expect(after(page)).toEqual([]);
  });

  it("does not pile up before an overlay that takes nothing", async () => {
    const page = await joined();
    page.socket.bufferedAmount = 2 ** 20 + 1;
    page.link.look();
    expect(after(page)).toEqual([]);
    page.socket.bufferedAmount = 0;
    page.link.look();
    expect(after(page)).toHaveLength(1);
  });

  it("is the whole view to the next overlay", async () => {
    const page = await joined();
    page.link.look();
    page.socket.onclose!();
    await why(page.link);
    await page.joins();
    page.link.look();
    expect(after(page)).toEqual([{ type: "view", view: VIEW }]);
  });
});

describe("what the overlay sends", () => {
  it("reaches the page's host when it may, and nothing else does (criterion 7)", async () => {
    const page = plays(), click = { type: "click", plugin: "tracker", id: "reset" };
    await page.joins();
    for (const message of [{ type: "setting", owner: "core", name: "font_set", value: "windows" }, { type: "input", plugin: "tracker", id: "a", text: "b" }, click]) page.socket.says({ type: "send", message });
    for (const odd of ["no JSON", { type: "later" }, click, { type: "send" }]) page.socket.says(odd);
    await vi.waitFor(() => expect(page.toHost).toHaveBeenCalled());
    await answered();
    expect([page.toHost.mock.calls, page.link.current().stage]).toEqual([[[click]], "joined"]);
  });

  it("does not end the connection when the host fails", async () => {
    const page = plays(), broken = new Error("the host is broken");
    await page.joins();
    page.toHost.mockRejectedValueOnce(broken);
    page.socket.says({ type: "send", message: { type: "text_size", size: 1 } });
    await vi.waitFor(() => expect(failed).toHaveBeenCalledWith(broken));
    failed.mockReset();
    expect(page.link.current().stage).toBe("joined");
  });
});

describe("the end", () => {
  const FORGET = [{ type: "text_size", size: null }];

  it("of the overlay takes its text size back, and only once it had joined", async () => {
    const page = plays();
    page.link.connect();
    page.socket.onclose!();
    await why(page.link);
    expect(page.toHost).not.toHaveBeenCalled();
    await page.joins();
    page.socket.onclose!();
    await until(page.link, (state) => state.why === "lost");
    expect([page.toHost.mock.calls, page.link.current().overlay]).toEqual([[FORGET], null]);
    // The next one finds nobody: that is another reason, and the host has heard it already.
    page.link.connect();
    page.socket.onclose!();
    expect(await why(page.link)).toBe("none");
    page.link.end();
    expect(page.toHost).toHaveBeenCalledTimes(1);
  });

  it("by the player stays the end when the browser closes the connection in the same moment", async () => {
    const page = plays();
    page.link.connect();
    page.socket.onclose!();
    await Promise.resolve();
    page.link.end();
    await answered();
    expect(page.link.current().stage).toBe("ended");
  });

  it("is told to the host once, also when the player ends the link afterwards", async () => {
    const page = plays();
    await page.joins();
    page.socket.onclose!();
    await why(page.link);
    page.link.end();
    expect(page.toHost).toHaveBeenCalledTimes(1);
  });

  it("by the player takes the drawings away first, and is for good", async () => {
    clock();
    const page = plays();
    await page.joins();
    page.link.look();
    page.link.end();
    expect([page.socket.sent.at(-1), page.socket.closed, page.toHost.mock.calls]).toEqual([{ type: "nothing" }, true, [FORGET]]);
    page.link.connect();
    page.link.end();
    vi.advanceTimersByTime(5000);
    expect([await tries(page), page.link.current()]).toEqual([1, { stage: "ended", why: null, overlay: null, leavesOutFiles: false, reached: false }]);
  });

  it("comes with the page's", async () => {
    vi.stubGlobal("addEventListener", vi.fn());
    vi.stubGlobal("removeEventListener", vi.fn());
    const page = plays();
    await page.joins();
    const [event, hidden] = vi.mocked(addEventListener).mock.calls[0] as unknown as [string, () => void];
    hidden();
    expect([event, page.socket.closed, page.link.current().stage]).toEqual(["pagehide", true, "apart"]);
    expect(vi.mocked(removeEventListener).mock.calls).toEqual([["pagehide", hidden]]);
  });

  it("by a listener that hears of the connecting comes before anything is connected", () => {
    const page = plays();
    page.link.subscribe(() => page.link.end());
    page.link.connect();
    expect([page.sockets.length, page.link.current().stage]).toEqual([0, "ended"]);
  });

  it("while a proof is made leaves nothing behind", async () => {
    const page = plays("code");
    page.link.connect();
    await page.greets();
    page.link.end();
    await proofsAreMade();
    expect([page.socket.sent.length, page.link.current().stage, page.kept]).toEqual([1, "ended", []]);
    // The same in the moment after the overlay's last word, before the key is made.
    const later = plays("code");
    later.link.connect();
    await later.greets();
    await later.socket.message(1);
    whileItProves(() => later.link.end());
    later.socket.says({ type: "joined", leafpeek: "0.9.0" });
    await until(later.link, ({ stage }) => stage === "ended");
    await proofsAreMade();
    expect([later.link.current().stage, later.kept]).toEqual(["ended", []]);
  });
});

describe("one connection of a page", () => {
  it("is all there is, however often somebody presses or the reader looks", async () => {
    const page = plays();
    page.link.connect();
    page.link.connect();
    expect(await tries(page)).toBe(1);
    await page.joins();
    page.link.connect();
    expect(await tries(page)).toBe(1);
  });

  it("is one also when a listener presses once more as it hears of the connecting", () => {
    const page = plays();
    page.link.subscribe(() => page.link.connect());
    page.link.connect();
    expect(page.sockets).toHaveLength(1);
  });

  /** Two links of one page with one host, as after a new code: the older one has joined. */
  async function two(by: "code" | "key" = "code") {
    const older = plays(), newer = plays(by);
    await older.joins();
    expect(older.link.current().stage).toBe("joined"); // a link that was only made changes nothing
    older.link.look();
    return { older, newer };
  }
  /** The newer one's joining up to the overlay's last word. */
  async function proves(newer: Playing): Promise<void> {
    newer.link.connect();
    await newer.greets();
    await newer.socket.message(1);
  }

  it("goes on until a newer link has joined, and is ended then, once", async () => {
    const { older, newer } = await two(), stages: string[] = [];
    older.link.subscribe(() => stages.push(older.link.current().stage));
    await proves(newer);
    older.link.look();
    expect([older.link.current().stage, older.socket.closed, older.socket.sent.at(-1)]).toEqual(["joined", false, { type: "same" }]);
    newer.link.subscribe(() => stages.push(`newer ${newer.link.current().stage}`));
    newer.socket.says({ type: "joined", leafpeek: "0.9.0" });
    await until(newer.link, ({ stage }) => stage === "joined");
    older.socket.says({ type: "replaced" }); // the overlay's word to the older one comes after its word to the newer one
    older.socket.onclose!();
    await answered();
    expect([stages, older.socket.closed, older.toHost.mock.calls]).toEqual([["ended", "newer joined"], true, [[{ type: "text_size", size: null }]]]);
  });

  it("is ended once, and tries no more, also when the overlay tells the older link first", async () => {
    clock();
    const { older, newer } = await two();
    await proves(newer);
    older.socket.says({ type: "replaced" });
    older.socket.onclose!();
    expect(await why(older.link)).toBe("replaced");
    vi.advanceTimersByTime(5000 - 1);
    expect(await tries(older)).toBe(1);
    newer.socket.says({ type: "joined", leafpeek: "0.9.0" });
    await until(newer.link, ({ stage }) => stage === "joined");
    vi.advanceTimersByTime(60_000);
    expect([await tries(older), older.link.current(), older.toHost.mock.calls.length]).toMatchObject([1, { stage: "ended", why: null }, 1]);
  });

  it("is not lost by a newer link that does not join: a wrong code, no overlay, or the player's end", async () => {
    const { older, newer } = await two();
    newer.link.connect();
    await newer.greets({ proof: "wrong" });
    expect(await why(newer.link)).toBe("stranger");
    newer.link.connect();
    newer.socket.onclose!();
    expect(await why(newer.link)).toBe("none");
    newer.link.connect();
    newer.link.end();
    older.link.look();
    expect([older.link.current().stage, older.socket.closed, older.socket.sent.at(-1)]).toEqual(["joined", false, { type: "same" }]);
  });

  it("is that of the last of two newer links, which ends both before it", async () => {
    const { older, newer } = await two(), last = plays("code");
    await proves(newer);
    await last.joins();
    expect([older, newer, last].map(({ link }) => link.current().stage)).toEqual(["ended", "ended", "joined"]);
    newer.socket.says({ type: "joined", leafpeek: "0.9.0" }); // too late
    await proofsAreMade();
    expect([newer.kept, newer.link.current().stage, last.link.current().stage]).toEqual([[], "ended", "joined"]);
  });

  it("is that of each newer link in turn", async () => {
    const { older, newer } = await two(), last = plays("code");
    await newer.joins();
    expect([older, newer, last].map(({ link }) => link.current().stage)).toEqual(["ended", "joined", "apart"]);
    await last.joins();
    expect([older, newer, last].map(({ link }) => link.current().stage)).toEqual(["ended", "ended", "joined"]);
  });

  it("does not come from an older link by itself while the player connects a newer one, but does once that has failed", async () => {
    clock();
    const older = plays(), newer = plays("code");
    expect(await tries(older)).toBe(1);
    older.socket.onclose!();
    await why(older.link);
    newer.link.connect();
    vi.advanceTimersByTime(5000);
    expect(await tries(older)).toBe(1);
    newer.socket.onclose!();
    await why(newer.link);
    expect(await tries(older)).toBe(2);
    await older.joins();
    expect([older.link.current().stage, newer.link.current().stage]).toEqual(["joined", "apart"]); // the older one takes nothing from the newer one
    await newer.joins();
    expect([older.link.current().stage, newer.link.current().stage]).toEqual(["ended", "joined"]);
  });

  it("is taken by a press alone from a link that has it, whichever was made first, and never by a look", async () => {
    clock();
    const one = plays(), joined = plays("code"), other = plays();
    await joined.joins();
    vi.advanceTimersByTime(5000);
    expect([await tries(one), await tries(other), joined.link.current().stage]).toEqual([0, 0, "joined"]);
    await one.joins();
    expect([one, joined, other].map(({ link }) => link.current().stage)).toEqual(["joined", "ended", "apart"]);
  });

  it("leaves a code that waits for the player's press as it is, when another link joins", async () => {
    clock();
    const waits = plays("code"), failedOnce = plays("code"), byLook = plays();
    failedOnce.link.connect();
    failedOnce.socket.onclose!();
    await why(failedOnce.link);
    expect(await tries(byLook)).toBe(1);
    await byLook.joins();
    expect([waits, failedOnce].map(({ link }) => link.current().stage)).toEqual(["apart", "apart"]);
    await failedOnce.joins();
    expect([waits, byLook].map(({ link }) => link.current().stage)).toEqual(["apart", "ended"]);
    await waits.joins();
    expect([waits, failedOnce].map(({ link }) => link.current().stage)).toEqual(["joined", "ended"]);
  });

  it("gets the view by the newer link as soon as that has joined, when the looks go to both", async () => {
    const { older, newer } = await two();
    const looks = () => { for (const { link } of [older, newer]) link.look(); };
    looks();
    await proves(newer);
    looks();
    newer.socket.says({ type: "joined", leafpeek: "0.9.0" });
    await until(newer.link, ({ stage }) => stage === "joined");
    looks();
    expect(newer.socket.sent.slice(2)).toEqual([{ type: "view", view: VIEW }]);
    expect(older.socket.sent.slice(-3)).toEqual([{ type: "same" }, { type: "same" }, { type: "nothing" }]);
  });

  it("stays whole when a listener of the older link fails, or ends the newer one", async () => {
    const broken = new Error("the page is broken"), { older, newer } = await two();
    older.link.subscribe(() => { throw broken; });
    await newer.joins();
    expect([failed.mock.calls, newer.link.current().stage]).toEqual([[[broken]], "joined"]);
    failed.mockReset();
    const later = plays("code"), untouched = plays("code");
    newer.link.subscribe(() => later.link.end());
    await proves(later);
    later.socket.says({ type: "joined", leafpeek: "0.9.0" });
    await until(later.link, ({ stage }) => stage === "ended");
    await answered();
    expect([later.link.current().stage, untouched.link.current().stage]).toEqual(["ended", "apart"]);
  });
});

describe("the secret", () => {
  it("stands in no error, no state and nothing that a console shows", async () => {
    const short = secretText().slice(1), connection = plays().snapshot as never;
    let error: unknown;
    try {
      new OverlayLink({ connection, page: PAGE, by: "key", secret: short });
    } catch (caught) {
      error = caught;
    }
    expect(error).toBeInstanceOf(Error);
    expect(inspect(error)).not.toContain(short);
    const page = plays("code"), said = ["log", "info", "warn", "error", "debug"].map((name) => vi.spyOn(console, name as "log").mockImplementation(() => undefined));
    await page.joins();
    for (const secret of [page.secret, page.kept[0]]) expect(inspect([page.link, page.link.current()], { depth: 9, showHidden: true })).not.toContain(secret);
    expect(JSON.stringify(page.socket.sent)).not.toContain(page.secret);
    expect(JSON.stringify([page.socket.sent, page.toHost.mock.calls])).not.toContain(page.kept[0]);
    for (const spy of said) {
      expect(spy).not.toHaveBeenCalled();
      spy.mockRestore();
    }
  });

  it("goes to no other address, whatever port is named", () => {
    for (const port of [0, 65536, 1.5, "80@example.com/" as unknown as number]) expect(() => plays("key", { port })).toThrow("whole number");
  });

  it("needs a page on which the browser can make proofs", () => {
    vi.stubGlobal("crypto", {});
    expect(() => plays("key", { secret: "a".repeat(43) })).toThrow("https");
  });
});
