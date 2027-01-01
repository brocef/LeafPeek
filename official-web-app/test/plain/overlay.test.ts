// This page and the overlay on the same computer (app/(player)/overlay.ts), with the library's real connection, a made-up overlay and reader, and a clock that the test moves. test/browser/overlay.test.ts
// shows it in a browser. The numbers of the criteria are those of the spec of "The overlay beside the web app on the same computer", and with "first joining"
// those of "Connect the overlay for the first time from the tab that already shares the game".
import { readFileSync } from "node:fs";
import { OverlayLink, PORT, SAYS, type OverlayOptions, type OverlayState, type Why } from "@leafpeek/web/overlay";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Overlay, type OverlayNow } from "../../app/(player)/overlay.ts";
import type { Kept } from "../../app/(player)/overlay-key.ts";
import { OverlayPage } from "../../app/(player)/OverlayPage.tsx";
import { CONNECT, CONNECT_WITH, doubleClick, DOWNLOAD, FORGET, getIt, NOT_HERE, NOT_NOW, overlaySays, REFUSED, startLine, stripSays, TAKE_BACK, typeIt, UPDATE_IT, warned } from "../../app/(player)/overlay-words.ts";
import { Sharing } from "../../app/(player)/sharing.ts";
import { OVERLAY } from "../../shared/policy.ts";
import { GAME, MadeUpReader, madeUpShare } from "../made-up-reader.ts";
import { MadeUpOverlay, newSecret } from "../overlay-program.ts";

const SITE = "https://play.example";
const VIEW = { ...GAME, picture: [2560, 1440], plugins: [{ name: "a", on: true }] };

let program: MadeUpOverlay;
let sockets: { address: string; end(): void }[];
let runs: boolean; // whether the overlay runs
let allowed: "granted" | "prompt" | "denied";
let kept: Kept | null;
let keptAs: Kept[]; // each time that something was kept
let otherTab: () => void;
let code: string | null;
let codeCame: Set<() => void>;
let reader: MadeUpReader;
let give: (share: ReturnType<typeof madeUpShare>) => void;
let sharing: Sharing;
let overlay: Overlay;
let stop: () => void = () => undefined;
let made: OverlayOptions[];

const codes = {
  current: () => code,
  put: comes,
  drop: () => { if (code !== null) comes(null); },
  subscribe: (listener: () => void) => { codeCame.add(listener); return () => void codeCame.delete(listener); },
};
function comes(next: string | null): void {
  code = next;
  codeCame.forEach((listener) => listener());
}

/** A WebSocket that leads to the made-up overlay, when it runs. */
function open(address: string): WebSocket {
  const socket = { bufferedAmount: 0, onopen: () => undefined, onmessage: (_: object) => undefined, onclose: () => undefined, close: () => undefined, send: (_: string): void => undefined };
  const later = (does: () => void) => setImmediate(does);
  sockets.push({ address, end: () => socket.onclose() });
  if (runs) {
    socket.send = program.meets((message) => later(() => socket.onmessage({ data: JSON.stringify(message) })), () => later(() => socket.onclose()));
    later(() => socket.onopen());
  } else later(() => socket.onclose());
  return socket as unknown as WebSocket;
}

function make(lacks: string[] = []): void {
  sharing = new Sharing({
    version: "v1", part: "part", missing: () => lacks, mark: { isThere: () => false, set: () => undefined },
    tabs: { heldElsewhere: async () => false, whenFree: async () => undefined, onTaken: () => () => undefined },
    make: (_, options) => (reader = new MadeUpReader("looking" in options)), choose: () => new Promise((settle) => { give = settle; }),
  });
  overlay = new Overlay({
    sharing, codes, make: (options) => { made.push(options); return new OverlayLink({ ...options, page: SITE, open }); },
    key: { kept: () => kept, keep: (next) => { kept = next; keptAs.push(next); }, forget: () => { kept = null; }, onChanged: (listener) => { otherTab = listener; return () => { otherTab = () => undefined; }; } },
  });
  stop = overlay.watch();
}

/** Settled when the overlay's state is so. */
const becomes = (is: (now: OverlayNow) => boolean) => new Promise<void>((done) => {
  const look = () => { if (is(overlay.current())) { end(); done(); } };
  const end = overlay.subscribe(look);
  look();
});
const joined = () => becomes(({ link }) => link?.stage === "joined");
const why = (wanted: Why) => becomes(({ link, fresh }) => (fresh ?? link)?.why === wanted);
const pass = (seconds: number) => vi.advanceTimersByTimeAsync(seconds * 1000);
/** After the browser's word on the permission, and what follows at once. */
const answered = () => new Promise((done) => setImmediate(() => setImmediate(done)));

/** Shares the game, up to Start. */
async function reads(): Promise<void> {
  void sharing.share();
  give(madeUpShare());
  await pass(0);
  reader.set({ stage: "ready" });
  reader.looks(VIEW);
  sharing.begin();
}
const says = () => overlaySays(overlay.current(), sharing.current().stage === "reading");
const drawn = (official = true) => renderToStaticMarkup(createElement(OverlayPage, { overlay, now: overlay.current(), sharing: sharing.current(), official }));
/** This browser and the overlay know each other. */
function know(asks = true): void {
  kept = { key: program.secret, asks };
}

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["Date", "performance", "setInterval", "clearInterval", "setTimeout", "clearTimeout"] });
  vi.stubGlobal("navigator", { platform: "Win32", userAgent: "A browser", permissions: { query: async () => Object.defineProperty(new EventTarget(), "state", { get: () => allowed }) } });
  vi.stubGlobal("location", { origin: SITE });
  vi.stubGlobal("addEventListener", () => undefined);
  vi.stubGlobal("removeEventListener", () => undefined);
  program = new MadeUpOverlay(SITE);
  [sockets, runs, allowed, kept, keptAs, code, codeCame, made] = [[], true, "granted", null, [], null, new Set(), []];
});
afterEach(() => {
  stop();
  stop = () => undefined;
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

it("the made-up overlay makes the proofs that LeafPeek's own makes", () => {
  const { examples } = JSON.parse(readFileSync(new URL("../../../tests/overlay_link/examples.json", import.meta.url), "utf8")) as { examples: Record<string, string>[] };
  const ofThisPort = examples.filter(({ port }) => Number(port) === PORT);
  expect(ofThisPort.length).toBeGreaterThan(1);
  for (const { address, secret, n, m, overlay, page, key } of ofThisPort) {
    const known = new MadeUpOverlay(address!, secret), said: object[] = [], close = vi.fn();
    const hear = known.meets((message) => said.push(message), close, m);
    hear(JSON.stringify({ type: "hello", link: 1, by: "code", n }));
    hear(JSON.stringify({ type: "proof", proof: page }));
    expect([said, known.secret]).toEqual([[{ type: "hello", link: 1, m, proof: overlay }, { type: "joined", leafpeek: "9.8.7" }], key]);
  }
});

it("the policy lets a page reach the very place where the library looks for the overlay", () => {
  expect(OVERLAY).toBe(`ws://127.0.0.1:${PORT}`);
});

describe("joining by a code", () => {
  it("waits for the player's press, keeps the key, and uses the code up", async () => {
    make();
    comes(program.secret);
    await answered();
    expect([sockets.length, overlay.current().fresh?.stage, overlay.current().known]).toEqual([0, "apart", false]);
    overlay.connect();
    await joined();
    expect(overlay.current()).toMatchObject({ known: true, fresh: null, link: { overlay: "9.8.7" } });
    expect([kept, code, sockets.map(({ address }) => address)]).toEqual([{ key: program.secret, asks: true }, null, [`${OVERLAY}/`]]);
  });

  it("takes a code that was there before the page was drawn, and a later one in its place", async () => {
    code = newSecret();
    make();
    expect(overlay.current().fresh?.stage).toBe("apart");
    comes(program.secret);
    overlay.connect();
    await joined();
  });

  it("leaves the connection that works as it is, until the overlay has taken the code", async () => {
    know();
    make();
    await reads();
    reader.looks();
    await joined();
    comes(newSecret()); // a wrong one
    overlay.connect();
    await why("stranger");
    expect([overlay.current().link?.stage, kept!.key]).toEqual(["joined", program.secret]);
    reader.looks();
    await program.until((heard) => heard.at(-1)!.type === "view");
    // The page goes on saying that it is joined, and the player puts the code away.
    expect(says()).toMatchObject({ says: ["Joined. The overlay is connected, LeafPeek 9.8.7.", "The code in the address did not work. You do not need it, since the two are joined."], warns: null, press: false, drops: true });
    expect(drawn()).toContain(`>${NOT_NOW}</button>`);
    overlay.dropCode();
    expect([code, overlay.current().fresh, says()]).toMatchObject([null, null, { says: ["Joined. The overlay is connected, LeafPeek 9.8.7."], drops: false }]);
  });

  it("a code that waits is asked about beside the connection that works", async () => {
    know();
    make();
    await reads();
    reader.looks();
    await joined();
    comes(newSecret());
    expect(says()).toMatchObject({ press: true, drops: true });
    expect(says().says.slice(0, 2)).toEqual(["Joined. The overlay is connected, LeafPeek 9.8.7.", expect.stringMatching(/^LeafPeek's overlay on this computer wants to draw/)]);
  });

  it("a page that is joined says so also while a code connects", async () => {
    know();
    make();
    await reads();
    reader.looks();
    await joined();
    comes(newSecret());
    overlay.connect();
    await becomes(({ fresh }) => fresh?.stage === "connecting");
    expect(says().says.slice(0, 2)).toEqual(["Joined. The overlay is connected, LeafPeek 9.8.7.", "Connecting."]);
  });

  it("a used code in a browser that knows the overlay asks for no new joining", async () => {
    know();
    make();
    comes(newSecret()); // the address was opened once more, in a tab that does not read
    overlay.connect();
    await why("stranger");
    expect(says()).toEqual({ says: ["The code in the address did not work.", expect.stringMatching(/^This browser and the overlay know each other\./)], warns: null, press: false, busy: false, drops: true, joins: false, updates: false, field: true });
    // Where the key does not help either, a new code is what they need.
    expect(overlaySays({ ...overlay.current(), refused: true, link: { ...overlay.current().link!, why: "stranger" } }, false)).toMatchObject({ warns: SAYS.stranger, joins: true });
  });

  it("the button stays while the two connect, and a second press does nothing", async () => {
    make();
    comes(program.secret);
    overlay.connect();
    expect(overlay.current().fresh?.stage).toBe("connecting");
    expect(drawn()).toMatch(new RegExp(`<button[^>]* aria-disabled="true"[^>]*>${CONNECT}</button>`));
    expect(drawn()).not.toMatch(/<button[^>]* disabled/);
    overlay.connect();
    await joined();
    expect([sockets.length, program.kinds()]).toEqual([1, ["hello", "proof", "nothing"]]);
    expect(drawn()).not.toContain(`>${CONNECT}</button>`);
  });

  it("where the tab that reads has got the overlay, this one says that it is done and can be closed", async () => {
    make();
    comes(program.secret);
    overlay.connect();
    await joined();
    program.says({ type: "replaced" }); // the other tab has the key by now, and has connected
    await why("replaced");
    expect(says()).toMatchObject({ says: ["Joined. Another tab or browser has the overlay now, so you can close this one.", "Or share the game here, to have the overlay here."], warns: null, press: false });
  });

  it("remembers that this browser asks nobody, as at localhost, and then connects by itself", async () => {
    allowed = "prompt";
    make();
    comes(program.secret);
    overlay.connect();
    await joined();
    expect(keptAs).toEqual([{ key: program.secret, asks: false }]); // together, since another tab reads it as soon as the key is there
    stop();
    make(); // the page is loaded again
    await reads();
    reader.looks();
    await joined();
  });
});

describe("an address that the player pastes", () => {
  it("joins with one press, also with a space and a line break inside (first joining 2)", async () => {
    make();
    await reads();
    const { address } = program;
    expect(overlay.connectWith(` ${address.slice(0, 30)}\r\n${address.slice(30, 50)} ${address.slice(50)}\n`)).toBeNull();
    await joined();
    expect([kept?.key, code, overlay.current().fresh, sharing.current().stage]).toEqual([program.secret, null, null, "reading"]);
    reader.looks();
    await program.until((heard) => heard.at(-1)!.type === "view");
  });

  it("anything else is refused in the page, and the overlay hears nothing (first joining 3)", async () => {
    make();
    const { address, secret } = program;
    const others = ["", " \n", "hello", secret, address.slice(0, -1), `${address}a`, address.replace("#/overlay/", "#/profile/"), address.replace("/#", "/other#"), `see ${address}`, `${SITE}/#/overlay`, `javascript:${address}`];
    expect(others.filter((text) => overlay.connectWith(text) !== "no address")).toEqual([]);
    const elsewhere = ["https://other.example", `${SITE}:8443`, "http://play.example", "http://localhost:3000"];
    expect(elsewhere.filter((site) => overlay.connectWith(`${site}/#/overlay/${secret}`) !== "another site")).toEqual([]);
    await answered();
    expect([sockets, program.heard, code, overlay.current()]).toEqual([[], [], null, { known: false, refused: false, link: null, fresh: null }]);
    expect(REFUSED["no address"](SITE)).toBe("This is not the address that the overlay printed. It begins with https://play.example/#/overlay/ and is followed by 43 letters, digits and signs.");
    expect(REFUSED["another site"](SITE)).toBe("This address is for another site. Start the overlay with the line above, and paste the address that it prints then.");
  });

  it("a refused text leaves a code that failed as it was", async () => {
    runs = false;
    make();
    overlay.connectWith(program.address);
    await why("none");
    expect(overlay.connectWith("hello")).toBe("no address");
    expect([code, overlay.current().fresh?.why]).toEqual([program.secret, "none"]);
    runs = true;
    overlay.connect(); // the same code once more
    await joined();
  });

  it("a code that was used, and one that is too old, give the sentence that names --join (first joining 6)", async () => {
    make();
    const { address } = program;
    overlay.connectWith(address);
    await joined();
    overlay.forget();
    overlay.connectWith(address);
    await why("stranger");
    expect(says()).toMatchObject({ warns: expect.stringContaining("start it with --join"), joins: true, field: true });
    overlay.dropCode();
    const old = program.address; // the overlay makes the same greeting for a code that is too old as for one that it never had
    program.secret = newSecret();
    overlay.connectWith(old);
    await why("stranger");
    expect(says().warns).toBe(SAYS.stranger);
    expect(overlay.connectWith(program.address)).toBeNull(); // the right one, in the failed one's place
    await joined();
  });

  it("where the overlay refuses this browser's old key, the line ends in --join until a new code joins the two (first joining 7)", async () => {
    kept = { key: newSecret(), asks: true };
    make();
    await reads();
    reader.looks();
    await why("stranger");
    expect(says()).toMatchObject({ field: true, joins: true });
    runs = false; // the player closes it, as the page says
    overlay.connectWith(program.address);
    await why("none");
    expect(says()).toMatchObject({ field: true, joins: true });
    overlay.dropCode();
    await pass(5);
    reader.looks();
    await why("none"); // by the key, too
    expect(says()).toMatchObject({ says: [SAYS.none], field: true, joins: true });
    runs = true;
    overlay.connectWith(program.address);
    await joined();
    expect([says().joins, overlay.current().refused, kept?.key]).toEqual([false, false, program.secret]);
  });

  it("a key that the overlay takes after all ends the --join", async () => {
    know();
    const right = program.secret;
    program.secret = newSecret(); // another overlay's
    make();
    await reads();
    reader.looks();
    await why("stranger");
    program.secret = right;
    await pass(5);
    reader.looks();
    await joined();
    expect(says().joins).toBe(false);
  });
});

describe("while the page reads", () => {
  it("connects by itself, and says each new look at the game once and nothing else (criterion 18)", async () => {
    know();
    make();
    await answered();
    expect(sockets).toEqual([]); // nothing is read yet
    await reads();
    reader.looks();
    await joined();
    program.heard = [];
    reader.looks();
    await program.until((heard) => heard.length === 1);
    expect(program.heard[0]).toMatchObject({ type: "view", view: { scale: 2, plugins: [{ name: "a", on: true }] } });
    // The reader hangs: the page tells itself each second for how long.
    const told: (number | null)[] = [];
    const end = sharing.subscribe(() => told.push(sharing.current().silent));
    reader.hang();
    await pass(40);
    end();
    expect(new Set(told).size).toBeGreaterThan(15);
    reader.hangs = null;
    reader.looks();
    await program.until((heard) => heard.length > 1);
    await answered();
    expect(program.kinds()).toEqual(["view", "same"]);
  });

  it("does not take a view for a look", async () => {
    know();
    make();
    await reads();
    reader.looks();
    await joined();
    program.heard = [];
    reader.sees({ ...VIEW, scale: 1 });
    reader.keeps({ savedAt: 1 });
    reader.looks(reader.view);
    await program.until((heard) => heard.length > 0);
    expect(program.kinds()).toEqual(["view"]);
  });

  it("gets nothing of what the player looks at without a game, also where it was joined before", async () => {
    know();
    make();
    await reads();
    reader.looks();
    await joined();
    reader.looks();
    await program.until((heard) => heard.at(-1)!.type === "view"); // so that there is something to take away
    program.heard = [];
    reader.stopAs("failed", "it broke");
    await program.until((heard) => heard.length > 0);
    await pass(0);
    sharing.lookUp();
    reader.set({ stage: "ready" });
    for (const scale of [1, 2]) {
      reader.sees({ ...VIEW, scale });
      reader.keeps({ savedAt: scale });
      await pass(30);
      await answered();
    }
    expect(sharing.connection.current().view).toMatchObject({ scale: 2 });
    expect(program.kinds()).toEqual(["nothing"]);
  });

  it("says once that nothing is shared any more, and draws again with the next share", async () => {
    know();
    make();
    await reads();
    reader.looks();
    await joined();
    reader.looks();
    await program.until((heard) => heard.at(-1)!.type === "view");
    program.heard = [];
    sharing.stop();
    await pass(0);
    expect(sharing.current().stage).toBe("ended");
    await program.until((heard) => heard.length > 0);
    void sharing.share();
    give(madeUpShare());
    await pass(0);
    reader.looks();
    await program.until((heard) => heard.length > 1);
    expect([program.kinds(), sockets.length]).toEqual([["nothing", "view"], 1]);
  });

  it("never brings up the browser's question by itself, and says so in the strip", async () => {
    know();
    allowed = "prompt";
    make();
    await reads();
    reader.looks();
    await why("ask");
    expect([sockets, stripSays(overlay.current())]).toEqual([[], "The overlay on the game is not connected."]);
    overlay.connect();
    await joined();
    expect(stripSays(overlay.current())).toBeNull();
  });

  it("only a page that reads takes the overlay by its key: after the share has ended there is no button, and a press does nothing", async () => {
    know();
    allowed = "prompt";
    make();
    await reads();
    reader.looks();
    await why("ask");
    expect(says().press).toBe(true);
    sharing.stop();
    await pass(0);
    expect(says()).toMatchObject({ says: [expect.stringMatching(/Share the game here first/)], warns: null, press: false });
    overlay.connect();
    await answered();
    expect([sockets, overlay.current().link?.stage]).toEqual([[], "apart"]);
    comes(program.secret); // a new code goes on working
    overlay.connect();
    await joined();
  });

  it("does not come back by itself after another page got the overlay, but with the next share here", async () => {
    know();
    make();
    await reads();
    reader.looks();
    await joined();
    program.says({ type: "replaced" });
    await why("replaced");
    expect(says().says).toEqual([SAYS.replaced, "To have it here, share the game here again."]);
    await pass(30);
    reader.looks();
    await answered();
    expect(sockets.length).toBe(1);
    sharing.stop();
    await pass(0);
    void sharing.share();
    give(madeUpShare());
    await pass(0);
    reader.looks();
    await joined();
    expect(sockets.length).toBe(2);
  });
});

it("a tab that reads takes the key over that another tab has got, and lets go when it was deleted", async () => {
  make();
  await reads();
  know();
  otherTab();
  reader.looks();
  await joined();
  otherTab(); // something else of it has changed
  expect(overlay.current().link?.stage).toBe("joined");
  kept = null;
  otherTab();
  expect(overlay.current()).toEqual({ known: false, refused: false, link: null, fresh: null });
  expect(keptAs.map(({ asks }) => asks)).toEqual([]); // and it writes nothing back
});

it("the player has this browser forget the overlay: the key and the connection go, and the page says how the two are joined anew", async () => {
  make();
  expect(drawn()).not.toContain(FORGET);
  know();
  otherTab();
  await reads();
  reader.looks();
  await joined();
  reader.looks();
  await program.until((heard) => heard.at(-1)!.type === "view");
  expect(drawn()).toContain(`>${FORGET}</button>`);
  overlay.forget();
  expect([kept, overlay.current()]).toEqual([null, { known: false, refused: false, link: null, fresh: null }]);
  await program.until((heard) => heard.at(-1)!.type === "nothing"); // the drawings go at once
  expect(says()).toMatchObject({ says: [expect.stringMatching(/^This browser and the overlay are not joined\. Start the overlay as it says above\./), expect.stringMatching(/^Does an overlay run already that printed no address\? Close its window first\.$/)], joins: true });
  expect(drawn()).not.toContain(FORGET);
  reader.looks();
  await pass(30);
  expect([sockets.length, keptAs]).toEqual([1, []]);
});

it("a code that is connecting when the player forgets the overlay brings no key back, and one that waits still does", async () => {
  know();
  make();
  comes(program.secret);
  overlay.forget(); // it waits for the press
  expect([code, overlay.current().fresh?.stage]).toEqual([program.secret, "apart"]);
  know();
  otherTab();
  overlay.connect();
  await becomes(({ fresh }) => fresh?.stage === "connecting");
  overlay.forget();
  await answered();
  await pass(30);
  expect([kept, keptAs, code, overlay.current()]).toEqual([null, [], null, { known: false, refused: false, link: null, fresh: null }]);
});

describe("a browser that cannot share the game (criterion 22)", () => {
  it("joins nothing, drops the code, also a later one, and has no button", async () => {
    know();
    code = newSecret();
    make(["getDisplayMedia"]);
    expect(code).toBeNull();
    comes(program.secret);
    expect(code).toBeNull();
    overlay.connect();
    await pass(30);
    expect([made, sockets, program.heard]).toEqual([[], [], []]);
    expect(drawn()).toContain(NOT_HERE);
    expect(drawn()).not.toContain("<button");
  });

  it("but any other has the button once a code is there", () => {
    code = program.secret;
    make();
    expect(drawn()).toContain(`>${CONNECT}</button>`);
    expect(drawn()).not.toContain(program.secret);
  });
});

describe("the field on the page", () => {
  const field = () => /<form.*<\/form>/s.exec(drawn())?.[0] ?? null;

  it("has a name, an explanation and a button, and no browser checks or remembers what stands in it", () => {
    make();
    expect(field()).toContain(`>${CONNECT_WITH}</button>`);
    expect(field()).toMatch(/<label[^>]*>Address from the overlay<\/label>/);
    const input = /<input[^>]*>/.exec(field()!)![0];
    expect(input).toContain('spellCheck="false"');
    expect(input).toContain('writingsuggestions="false"');
    expect(input).toContain('autoComplete="off"');
    expect(input).not.toMatch(/ (name|value)=/);
    expect(field()).toContain("To copy it, mark it and press the right mouse button. Ctrl+C can close the overlay.");
    vi.stubGlobal("navigator", { platform: "MacIntel" });
    expect(field()).not.toContain("right mouse button");
    expect(field()).toContain("Did the overlay open another browser, or did you close the new tab? Paste the address here that it printed in its window. It works once, for at most 10 minutes, and only while the overlay that printed it runs.");
  });

  it("is not there where the game cannot be shared, nor while a code waits", () => {
    make(["getDisplayMedia"]);
    expect(field()).toBeNull();
    stop();
    make();
    comes(program.secret);
    expect(field()).toBeNull();
  });
});

describe("the words", () => {
  const program = (file: string) => readFileSync(new URL(`../../../rust/overlay-program/${file}`, import.meta.url), "utf8");
  const state = (stage: OverlayState["stage"], why: Why | null = null): OverlayState => ({ stage, why, overlay: stage === "joined" ? "0.9.0" : null, leavesOutFiles: false, reached: false });
  const link = (one: OverlayState): OverlayNow => ({ known: true, refused: false, link: one, fresh: null });
  const fresh = (one: OverlayState): OverlayNow => ({ known: false, refused: false, link: null, fresh: one });

  it("the line to start the overlay ends in --join until this browser has a key, and where only a new code helps (criterion 19)", () => {
    expect(startLine("https://leafpeek.app", true, true)).toBe("./leafpeek-overlay --page https://leafpeek.app --join");
    expect(startLine("https://leafpeek.app", false, false)).toBe(".\\leafpeek-overlay --page https://leafpeek.app");
    expect(overlaySays({ known: false, refused: false, link: null, fresh: null }, false).joins).toBe(true);
    expect(overlaySays(fresh(state("apart")), false).joins).toBe(true);
    expect((Object.keys(SAYS) as Why[]).filter((why) => overlaySays(link(state("apart", why)), true).joins)).toEqual(["stranger", "not taken"]);
    expect([overlaySays(link(state("apart")), false).joins, overlaySays(link(state("joined")), true).joins]).toEqual([false, false]);
  });

  it("the button stands there while a press helps", () => {
    const pressed = (as: typeof link) => (Object.keys(SAYS) as Why[]).filter((why) => overlaySays(as(state("apart", why)), true).press);
    expect(pressed(link)).toEqual(["ask", "blocked", "unanswered", "stranger"]);
    expect(pressed(fresh)).toEqual(["ask", "blocked", "unanswered", "none", "stranger", "lost"]);
    expect((Object.keys(SAYS) as Why[]).filter((why) => overlaySays(link(state("apart", why)), false).press)).toEqual([]); // a page that does not read
    expect([overlaySays(fresh(state("apart")), false).press, overlaySays(link(state("apart")), false).press, overlaySays(link(state("joined")), false).press]).toEqual([true, false, false]);
  });

  it("field and button are there as in the table of the spec's Design 3 (first joining 4)", () => {
    const at = (now: Partial<OverlayNow>, reading: boolean) => { const { field, press } = overlaySays({ known: false, refused: false, link: null, fresh: null, ...now }, reading); return [field, press]; };
    const both = (now: Partial<OverlayNow>) => [at(now, true), at(now, false)];
    const apart = (why: Why | null = null) => state("apart", why);
    const same = (field: boolean, press: boolean) => [[field, press], [field, press]];
    expect(both({}), "no key and no code").toEqual(same(true, false));
    expect(both({ fresh: apart() }), "a code waits").toEqual(same(false, true));
    expect(overlaySays(fresh(state("apart")), true).drops).toBe(true);
    expect(both({ fresh: state("connecting") }), "a code connects").toEqual(same(false, true));
    expect(both({ known: true, link: state("connecting") }), "the key connects").toEqual(same(false, true));
    expect(both({ known: true, link: state("joined") }), "joined").toEqual(same(false, false));
    expect(both({ known: true, link: state("joined"), fresh: apart() }), "joined, and another code waits").toEqual(same(false, true));
    expect(both({ known: true, link: state("joined"), fresh: apart("stranger") }), "joined, and another code failed").toEqual(same(false, false));
    for (const why of ["blocked", "unanswered", "none", "lost", "stranger"] as const) expect(both({ fresh: apart(why) }), `a code: ${why}`).toEqual(same(true, true));
    expect(both({ known: true, link: apart(), fresh: apart("stranger") }), "a code: stranger, and the key may be good").toEqual(same(true, false));
    expect(both({ known: true, refused: true, link: apart("stranger"), fresh: apart("stranger") }), "a code: stranger, and the key was refused").toEqual(same(true, true));
    for (const why of ["not taken", "overlay too old", "page too old"] as const) {
      expect(both({ fresh: apart(why) }), `a code: ${why}`).toEqual(same(true, false));
      expect(both({ known: true, link: apart(why) }), `the key: ${why}`).toEqual(same(true, false));
    }
    for (const why of [null, "none", "lost"] as const) expect(both({ known: true, link: apart(why) }), `the key: ${why}`).toEqual(same(true, false));
    for (const why of ["ask", "blocked", "unanswered", "stranger"] as const) expect(both({ known: true, link: apart(why) }), `the key: ${why}`).toEqual([[true, true], [true, false]]);
    expect(both({ known: true, link: apart("replaced") }), "the key: replaced").toEqual([[true, false], [false, false]]);
  });

  it("what to do when another browser shares the game is told only while this page does not read (first joining 10)", () => {
    const BEFORE = "If you share the game in another browser, do not press here. Paste the address there, under Overlay on the game.";
    const AFTER = "If you share the game in another browser, close the overlay and start it again with the line above and --join at its end. Then paste the new address there, under Overlay on the game.";
    const told = (now: OverlayNow) => [false, true].map((reading) => overlaySays(now, reading).says.filter((one) => one.includes("another browser")));
    expect(told(fresh(state("apart")))).toEqual([[BEFORE], []]);
    expect(told(link(state("joined")))).toEqual([[AFTER], []]);
  });

  it("whoever pressed in a browser that is not joined, with a code that another one has used, is told that they may need nothing", () => {
    const NOTHING = "If the overlay works with another browser already, you need nothing here.";
    expect(overlaySays(fresh(state("apart", "stranger")), false)).toMatchObject({ says: [NOTHING], warns: SAYS.stranger });
    expect(overlaySays({ ...fresh(state("apart", "stranger")), known: true, refused: true }, false).says).toEqual([]);
    expect(overlaySays(fresh(state("apart", "none")), false).says).toEqual([]);
  });

  it("whoever pressed Block is told where it is changed, and whoever closed the question that they can be asked again", () => {
    expect(overlaySays(fresh(state("apart", "blocked")), false).warns).toMatch(/Open the site's settings beside the address.+press Connect the overlay again/);
    expect(overlaySays(fresh(state("apart", "unanswered")), false).warns).toMatch(/press Connect the overlay again, and choose Allow/);
  });

  it("an overlay that is too old is told with the way to update it", () => {
    expect(overlaySays(link(state("apart", "overlay too old")), true)).toMatchObject({ updates: true, warns: "This overlay is too old for this site.", press: false });
    expect(UPDATE_IT).toMatch(/^To update the overlay, close it\. Download the newest version, .+ start the overlay in the new folder\./);
    expect(DOWNLOAD).toBe("https://github.com/brocef/LeafPeek/releases/latest");
  });

  it("the line names the program and the options that the program itself has", () => {
    const [name] = [...program("Cargo.toml").matchAll(/^\[\[bin\]\]\nname = "([^"]+)"/gm)].map(([, one]) => one!);
    const usage = /const USAGE: &str = "usage: (.+)";/.exec(program("src/words.rs"))![1]!;
    for (const onMac of [false, true]) {
      const [typed, ...options] = startLine("https://leafpeek.app", true, onMac).split(" ");
      expect(typed).toBe(`${onMac ? "./" : ".\\"}${name}`);
      expect(options).toEqual(["--page", "https://leafpeek.app", "--join"]);
    }
    expect(usage).toMatch(new RegExp(`^${name} \\[--page ADDRESS\\] \\[--join\\] `));
  });

  it("a double click comes before the line on the official site, and on another one the page says that it does not serve", () => {
    for (const [platform, onMac] of [["MacIntel", true], ["Win32", false]] as const) {
      vi.stubGlobal("navigator", { platform });
      make();
      const text = (official: boolean) => drawn(official).replace(/<[^>]+>/g, "").replaceAll("&quot;", '"').replaceAll("&#x27;", "'").replaceAll("&gt;", ">").replaceAll("&amp;", "&");
      const line = startLine(location.origin, true, onMac), ours = text(true), other = text(false);
      const places = [getIt(onMac), doubleClick(onMac), warned(onMac), typeIt(true, true, onMac), line].map((one) => ours.indexOf(one));
      expect(places.every((place, at) => place > (places[at - 1] ?? -1)), `${platform}: ${places}`).toBe(true);
      expect(ours.includes(TAKE_BACK), platform).toBe(onMac);
      expect(other).not.toContain(doubleClick(onMac));
      expect(other).toContain(`A double click would start it for LeafPeek's own site, and not for this one.`);
      expect(other).toContain(line);
    }
  });

  it("a browser that is joined reads no more where the overlay is found, but still how it is started", () => {
    know();
    make();
    expect(drawn()).not.toContain(`href="${DOWNLOAD}"`);
    expect(drawn()).toContain("Double-click");
    expect(drawn()).toContain("You can also start it with a line that you type.");
  });

  it("the strip says nothing of an overlay that does not run, or that another page has", () => {
    expect((Object.keys(SAYS) as Why[]).filter((why) => stripSays(link(state("apart", why))) === null)).toEqual(["none", "replaced", "lost"]);
    expect([stripSays({ known: false, refused: false, link: null, fresh: state("apart", "blocked") }), stripSays(link(state("joined")))]).toEqual([null, null]);
  });
});
