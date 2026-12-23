// The share kit, the page's half: the player chooses the game's window, and the page gets its pictures.
// The kit (this folder) is the only code of the library that touches a shared window. The owner reviews each change to it (docs/design.md, section 2).
//
// WHAT IT ASKS OF THE BROWSER: one window, which the player chooses in the browser's own chooser; no sound; at most 8192 x 8192, so that the browser does not
// make a large window smaller; 10 pictures a second; and that the page stays in front after the choice.
// WHAT IT NEVER DOES: open the chooser by itself, take sound, send anything anywhere, keep or copy a picture, change a share after it began, touch the game.

/** The kind of share, in the browser's words: a window, a whole screen, a tab. `unknown` when the browser says nothing, or something else. */
export type Surface = "window" | "monitor" | "browser" | "unknown";

/** What the browser says of the share now. */
export interface Source {
  surface: Surface;
  /** How many pixels of the shared screen stand for one: 2 on a Retina screen. Null when the browser does not say (Chrome does from 136).
   * It changes when the window goes to another screen, and Chrome tells nobody: ask again when the pictures' size changes. */
  scale: number | null;
}

export interface Share {
  /** The pictures, to be handed to a worker once (`postMessage(…, [share.pictures])`) and read there with `NewestPicture`. Each says its own size. */
  pictures: ReadableStream<VideoFrame>;
  /** The browser and its system, "Google Chrome 159 on Win32": LeafPeek's reader takes the system from the end. */
  browser: string;
  source(): Source;
  /** Settled once, when the share has ended: by `stop()` ("page"), or by anything else ("browser"): "Stop sharing", the window closed.
   * The worker may still be reading the last picture then: `NewestPicture` says what to wait for. */
  ended: Promise<"page" | "browser">;
  stop(): void;
}

const WISHES = { displaySurface: "window", frameRate: 10, width: { max: 8192 }, height: { max: 8192 } };

// What TypeScript's own list of the browser's functions does not have.
type Processor = new (init: { track: MediaStreamTrack }) => { readable: ReadableStream<VideoFrame> };
type Controller = new () => { setFocusBehavior(behaviour: string): void };
interface Browser {
  navigator?: { mediaDevices?: Partial<MediaDevices>; userAgentData?: { brands?: { brand: string; version: string }[] } };
  MediaStreamTrackProcessor?: Processor;
  CaptureController?: Controller;
}
const here = (): Browser => globalThis as unknown as Browser;

/** The browser's functions that the kit needs and this page does not have, by name: empty when it can share. It asks the player nothing.
 * A page opened over plain http from another computer has no `getDisplayMedia` either. */
export function missing(): string[] {
  const found = [];
  if (typeof here().navigator?.mediaDevices?.getDisplayMedia !== "function") found.push("getDisplayMedia");
  if (typeof here().MediaStreamTrackProcessor !== "function") found.push("MediaStreamTrackProcessor");
  return found;
}

/** Opens the browser's chooser. Call it in the player's press: the browser allows it only shortly after one.
 * When it fails, nothing is shared; the error is the browser's own (`NotAllowedError`: the player closed the chooser, or the system refuses the browser). */
export async function chooseWindow(): Promise<Share> {
  const lacking = missing();
  if (lacking.length > 0) throw new Error(`This browser has no ${lacking.join(" and no ")}.`);
  const stream = await navigator.mediaDevices.getDisplayMedia({ video: WISHES, audio: false, ...pageInFront() });
  try {
    return shareOf(stream);
  } catch (error) {
    stopAll(stream);
    throw error;
  }
}

/** The wish that the browser does not bring the chosen window to the front; none where it does not know such a wish. */
function pageInFront(): object {
  try {
    const controller = new (here().CaptureController as Controller)();
    controller.setFocusBehavior("no-focus-change");
    return { controller };
  } catch {
    return {};
  }
}

function shareOf(stream: MediaStream): Share {
  const [track] = stream.getVideoTracks();
  const Processor = here().MediaStreamTrackProcessor as Processor;
  let end: (by: "page" | "browser") => void = () => undefined;
  const ended = new Promise<"page" | "browser">((settle) => {
    end = (by) => {
      settle(by); // only the first call counts
      stopAll(stream);
    };
  });
  track.addEventListener("ended", () => end("browser"));
  const { readable } = new Processor({ track }); // Chrome refuses a track that has already ended
  return { pictures: readable, browser: browserName(), source: () => sourceOf(track), ended, stop: () => end("page") };
}

function stopAll(stream: MediaStream): void {
  for (const track of stream.getTracks()) track.stop();
}

function sourceOf(track: MediaStreamTrack): Source {
  const { displaySurface, screenPixelRatio } = track.getSettings() as { displaySurface?: string; screenPixelRatio?: number };
  const known = displaySurface === "window" || displaySurface === "monitor" || displaySurface === "browser";
  return {
    surface: known ? displaySurface : "unknown",
    scale: typeof screenPixelRatio === "number" && screenPixelRatio > 0 ? screenPixelRatio : null,
  };
}

function browserName(): string {
  const brands = here().navigator?.userAgentData?.brands;
  const known = brands?.find(({ brand }) => !/Not.A.Brand|Chromium/.test(brand)); // Chrome adds a made-up brand to the list
  return `${known ? `${known.brand} ${known.version}` : navigator.userAgent} on ${navigator.platform}`;
}
