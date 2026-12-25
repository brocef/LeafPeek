// This page and the overlay on the same computer (app/(player)/overlay.ts), with the library's real connection, a made-up overlay and reader, and a clock that the test moves. test/browser/overlay.test.ts
// shows it in a browser. The numbers of the criteria are those of the spec of "The overlay beside the web app on the same computer".
import { readFileSync } from "node:fs";
import { OverlayLink, PORT, SAYS, type OverlayOptions, type OverlayState, type Why } from "@leafpeek/web/overlay";
import { createElement } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Overlay, type OverlayNow } from "../../app/(player)/overlay.ts";
import type { Kept } from "../../app/(player)/overlay-key.ts";
import { OverlayPage } from "../../app/(player)/OverlayPage.tsx";
import { CONNECT, NOT_HERE, overlaySays, startLine, stripSays, updateLines } from "../../app/(player)/overlay-words.ts";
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
    make: () => (reader = new MadeUpReader()), choose: () => new Promise((settle) => { give = settle; }),
  });
  overlay = new Overlay({
    sharing, codes, make: (options) => { made.push(options); return new OverlayLink({ ...options, page: SITE, open }); },
    key: { kept: () => kept, keep: (next) => { kept = next; keptAs.push(next); }, onChanged: (listener) => { otherTab = listener; return () => { otherTab = () => undefined; }; } },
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

  it("does not come back by itself after another page got the overlay, but with the next share here", async () => {
    know();
    make();
    await reads();
    reader.looks();
    await joined();
    program.says({ type: "replaced" });
    await why("replaced");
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
  expect(overlay.current()).toEqual({ known: false, link: null, fresh: null });
  expect(keptAs.map(({ asks }) => asks)).toEqual([]); // and it writes nothing back
});

describe("a browser that cannot share the game (criterion 22)", () => {
  const drawn = () => renderToStaticMarkup(createElement(OverlayPage, { overlay, now: overlay.current(), sharing: sharing.current() }));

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

describe("the words", () => {
  const state = (stage: OverlayState["stage"], why: Why | null = null): OverlayState => ({ stage, why, overlay: stage === "joined" ? "0.9.0" : null, reached: false });
  const link = (one: OverlayState): OverlayNow => ({ known: true, link: one, fresh: null });
  const fresh = (one: OverlayState): OverlayNow => ({ known: false, link: null, fresh: one });

  it("the line to start the overlay ends in --join until this browser has a key, and where only a new code helps (criterion 19)", () => {
    expect(startLine("https://leafpeek.app", true)).toBe("leafpeek overlay --page https://leafpeek.app --join");
    expect(startLine("https://leafpeek.app", false)).toBe("leafpeek overlay --page https://leafpeek.app");
    expect(overlaySays({ known: false, link: null, fresh: null }, false).joins).toBe(true);
    expect(overlaySays(fresh(state("apart")), false).joins).toBe(true);
    expect((Object.keys(SAYS) as Why[]).filter((why) => overlaySays(link(state("apart", why)), true).joins)).toEqual(["stranger", "not taken"]);
    expect([overlaySays(link(state("apart")), false).joins, overlaySays(link(state("joined")), true).joins]).toEqual([false, false]);
  });

  it("the button stands there while a press helps", () => {
    const pressed = (as: typeof link) => (Object.keys(SAYS) as Why[]).filter((why) => overlaySays(as(state("apart", why)), true).press);
    expect(pressed(link)).toEqual(["ask", "blocked", "unanswered", "stranger"]);
    expect(pressed(fresh)).toEqual(["ask", "blocked", "unanswered", "none", "stranger", "lost"]);
    expect([overlaySays(fresh(state("apart")), false).press, overlaySays(link(state("apart")), false).press, overlaySays(link(state("joined")), false).press]).toEqual([true, false, false]);
  });

  it("whoever pressed Block is told where it is changed, and whoever closed the question that they can be asked again", () => {
    expect(overlaySays(fresh(state("apart", "blocked")), false).says.join()).toMatch(/Open the site's settings beside the address.+press Connect the overlay again/);
    expect(overlaySays(fresh(state("apart", "unanswered")), false).says.join()).toMatch(/press Connect the overlay again, and choose Allow/);
  });

  it("an overlay that is too old is told with the lines that update it", () => {
    expect(overlaySays(link(state("apart", "overlay too old")), true)).toMatchObject({ updates: true, wrong: true, press: false });
    expect(updateLines(false)).toEqual(["git pull", '.venv\\Scripts\\python -m pip install -e ".[windows]"']);
    const readme = readFileSync(new URL("../../../README.md", import.meta.url), "utf8");
    for (const line of [...updateLines(false), ...updateLines(true)]) expect(readme).toContain(line);
  });

  it("the strip says nothing of an overlay that does not run, or that another page has", () => {
    expect((Object.keys(SAYS) as Why[]).filter((why) => stripSays(link(state("apart", why))) === null)).toEqual(["none", "replaced", "lost"]);
    expect([stripSays({ known: false, link: null, fresh: state("apart", "blocked") }), stripSays(link(state("joined")))]).toEqual([null, null]);
  });
});
