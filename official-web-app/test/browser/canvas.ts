// A canvas in the place of the game's window. The browser's own `getDisplayMedia` is taken away before the page's first script runs, so no test can
// ever open a chooser or take anything of a screen. In its place stands a function that gives the canvas's pictures.
import { readFileSync } from "node:fs";
import type { BrowserContext, Page } from "@playwright/test";

/** What the canvas shows: the game with its interface at double or at normal size, or a plain window in which there is no game. */
export type Shown = "double" | "normal" | "plain";

/** How the made-up chooser answers: with the canvas, as when the player closes it, with an error of another kind, or not before `choose()`. */
export type Chooser = "canvas" | "closed" | "broken" | "waits";

/** What stands in the page as `window.stand`, for the test alone. */
type Stand = {
  shows: Shown;
  /** Which of the pictures of the game it shows, by its place among them. */
  picture: number;
  chooser: Chooser;
  /** What the browser says is shared: a window, a tab ("browser"), a whole screen, or nothing at all. */
  surface: "window" | "browser" | "monitor" | undefined;
  /** Each call of `getDisplayMedia`: whether it came while the browser still handled the press, and how many readers had been made by then. */
  calls: { inPress: boolean; readers: number }[];
  /** Answers a chooser that waits. */
  choose(how: Exclude<Chooser, "waits">): void;
  /** Ends the share as the browser's own "Stop sharing" does. */
  endShare(): void;
  /** How many shares run. */
  running(): number;
  readers: Worker[];
  /** What the newest reader loads, as it said last. */
  loading: string | null;
  /** The newest view that the reader gave the page, whatever the page draws of it. */
  view: { plugins: { name: string; on: boolean }[] } | null;
  /** Stands in each look from now on as the reason why the newest picture was not read. */
  problem: string | null;
  /** Stands in each look from now on as what the reader found of the computer's pace. */
  slow: "fewer" | "too slow" | null;
  /** Has the reader say that it cannot go on. */
  failReader(why: string): void;
};
declare global {
  interface Window { stand: Stand }
}

/** `scene(WITH_A_PLAYER_SHOP)` of version 0.3's tests, 1280 × 720: made of the repository's own pieces, with made-up names; with the borders that the game draws round rows and slots. */
const GAME = `data:image/png;base64,${readFileSync(new URL("game.png", import.meta.url)).toString("base64")}`;

type Options = {
  shows?: Shown;
  /** Other pictures of the game, as large as the usual one, as addresses that hold them. */
  pictures?: string[];
  /** The system that the browser names. The picture holds a Mac's letters, and the reader takes those of the system. */
  platform?: string;
  /** What this browser is to lack. */
  without?: "getDisplayMedia" | "MediaStreamTrackProcessor";
};

/** Puts the canvas into every page that this context opens from now on. */
export async function standIn(context: BrowserContext, { shows = "double", pictures = [GAME], platform = "MacIntel", without }: Options = {}): Promise<void> {
  await context.addInitScript(({ pictures, shows, platform, without }) => {
    if (window !== window.top) return; // a plugin's frame, which this script reaches too: nothing is shared there, and its policy allows no picture
    Object.defineProperty(navigator, "platform", { get: () => platform });
    delete (window as { MediaDevices?: { prototype: { getDisplayMedia?: unknown } } }).MediaDevices?.prototype.getDisplayMedia;
    if (without === "MediaStreamTrackProcessor") delete (window as { MediaStreamTrackProcessor?: unknown }).MediaStreamTrackProcessor;

    const canvas = document.createElement("canvas");
    const pen = canvas.getContext("2d", { colorSpace: "srgb" })!;
    const games = pictures.map((address) => Object.assign(new Image(), { src: address }));
    const draw = () => {
      const times = stand.shows === "normal" ? 1 : 2;
      if (canvas.width !== 1280 * times) Object.assign(canvas, { width: 1280 * times, height: 720 * times });
      pen.imageSmoothingEnabled = false; // a new size sets it back
      pen.fillStyle = "#5a5a5a";
      pen.fillRect(0, 0, canvas.width, canvas.height);
      if (stand.shows !== "plain") pen.drawImage(games[stand.picture]!, 0, 0, canvas.width, canvas.height);
    };

    let tracks: MediaStreamTrack[] = [];
    let settle: Stand["choose"] | undefined;
    const stand: Stand = window.stand = {
      shows, picture: 0, chooser: "canvas", surface: "window", calls: [], readers: [], loading: null, view: null, problem: null, slow: null,
      choose: (how) => settle!(how),
      endShare: () => {
        for (const track of tracks.filter(({ readyState }) => readyState === "live")) {
          track.stop();
          track.dispatchEvent(new Event("ended")); // the browser sends none to the page that calls stop()
        }
      },
      running: () => tracks.filter(({ readyState }) => readyState === "live").length,
      failReader: (why) => void stand.readers.at(-1)!.dispatchEvent(new MessageEvent("message", { data: { type: "failed", why } })),
    };
    // A canvas gives a picture only when something is drawn, so it is drawn anew although nothing changed.
    const ready = Promise.all(games.map((game) => game.decode())).then(() => { draw(); setInterval(draw, 100); });

    if (without !== "getDisplayMedia" && navigator.mediaDevices) {
      navigator.mediaDevices.getDisplayMedia = () => new Promise((give, refuse) => {
        stand.calls.push({ inPress: window.event?.type === "click", readers: stand.readers.length });
        settle = (how) => {
          if (how === "closed") return refuse(new DOMException("Permission denied", "NotAllowedError"));
          if (how === "broken") return refuse(new DOMException("Could not start video source", "NotReadableError"));
          void ready.then(() => {
            const stream = canvas.captureStream();
            for (const track of stream.getTracks()) {
              const settings = track.getSettings.bind(track), { surface } = stand;
              track.getSettings = () => ({ ...settings(), ...(surface && { displaySurface: surface }) });
              tracks.push(track);
            }
            give(stream);
          });
        };
        if (stand.chooser !== "waits") settle(stand.chooser);
      });
    }

    // The page's workers as they are, but that the test sees what the reader says, and can put something into it.
    window.Worker = class extends Worker {
      constructor(address: string | URL, options?: WorkerOptions) {
        super(address, options);
        stand.readers.push(this);
        this.addEventListener("message", (event) => {
          if (event.data.type === "loading") stand.loading = event.data.part;
          if (event.data.type === "view") stand.view = JSON.parse(event.data.view);
          if (event.isTrusted && event.data.type === "look" && (stand.problem !== null || stand.slow !== null)) {
            event.stopImmediatePropagation();
            this.dispatchEvent(new MessageEvent("message", { data: { ...event.data, problem: stand.problem ?? event.data.problem, slow: stand.slow ?? event.data.slow } }));
          }
        });
      }
    };
  }, { pictures, shows, platform, without });
}

/** Changes what the canvas shows, how the chooser answers, or what the reader says of its pictures. */
export const set = (page: Page, change: Partial<Pick<Stand, "shows" | "picture" | "chooser" | "surface" | "problem" | "slow">>): Promise<void> =>
  page.evaluate((change) => void Object.assign(window.stand, change), change);
