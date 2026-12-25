// The picture of the game that a player can add to a reported problem, as a state without React: the countdown, what the player adds to the covered picture and what they cover in it.
// It lies here, in the page's memory, and nowhere else until the player presses Send (send-feedback.ts): not in the browser's storage, the log or the details.
import type { PictureAnswer, PictureWish, TakenPicture } from "@leafpeek/web/reader";
import { readSeconds, type Wishes } from "./picture-wishes.ts";

/** x, y, width and height in the picture's own pixels. */
export type Box = readonly [number, number, number, number];
/** A place in the picture, in its own pixels. */
export type Point = readonly [number, number];

/** Why there is no picture, as the page says it. */
export type NoPicture = "nothing shared" | "not a window" | "share over" | "none" | "no answer";

export type PictureState =
  /** The player has not asked for one. */
  | { step: "closed" }
  /** How long to wait stands on the page, with why there was no picture last time. */
  | { step: "asks"; wrong: NoPicture | null }
  /** `left`: whole seconds until it is taken. */
  | { step: "counts"; left: number }
  /** `adds`: the player looks at the rest of the picture, to draw the frame. */
  | { step: "taken"; picture: TakenPicture; frame: Box | null; covers: readonly Box[]; adds: boolean };

const COVER = [120, 120, 120, 255] as const; // the grey that LeafPeek covers with (leafpeek/host/showable.py)
/** From this height on the game can draw its interface at double size (leafpeek/engine/analysis.py). */
const CAN_BE_DOUBLE = 1440;

/** The largest frame: the widest panel fits in, and no more of the scene than that needs. */
export const largestFrame = (height: number): Point => (height < CAN_BE_DOUBLE ? [600, 400] : [1200, 800]);

/** The box between two places, with the pixels under both. Cut at the picture's edge, and at `most` on the side away from the first place. */
export function boxBetween([x1, y1]: Point, [x2, y2]: Point, { width, height }: Pick<TakenPicture, "width" | "height">, most: Point = [width, height]): Box {
  const side = (from: number, to: number, end: number, longest: number): [number, number] => {
    const within = (place: number) => Math.min(end - 1, Math.max(0, Math.floor(place)));
    const [first, last] = [within(from), within(to)];
    return first <= last ? [first, Math.min(last - first + 1, longest)] : [Math.max(last, first - longest + 1), Math.min(first - last + 1, longest)];
  };
  const [x, across] = side(x1, x2, width, most[0]), [y, down] = side(y1, y2, height, most[1]);
  return [x, y, across, down];
}

export type Shown = Extract<PictureState, { step: "taken" }>;

/** The pixels that the page draws. While the player adds a part that is the whole picture without the names that LeafPeek knows the place of; else it is exactly what would be sent. */
export function pixelsOf({ picture, frame, covers, adds }: Shown): Uint8ClampedArray<ArrayBuffer> {
  const { width, covered, nearlyWhole } = picture;
  const pixels = new Uint8ClampedArray(adds ? nearlyWhole : covered);
  const eachRow = ([x, y, across, down]: Box, work: (from: number, to: number) => void) => {
    for (let line = y; line < y + down; line += 1) work(4 * (width * line + x), 4 * (width * line + x + across));
  };
  if (!adds && frame) eachRow(frame, (from, to) => pixels.set(nearlyWhole.subarray(from, to), from));
  // Last, so that nothing uncovers what the player has covered.
  for (const cover of covers) eachRow(cover, (from, to) => { for (let at = from; at < to; at += 4) pixels.set(COVER, at); });
  return pixels;
}

/** Whether there is something in it to send. Without a part that LeafPeek knows and without a frame it is one flat colour. */
export const hasSomething = ({ picture, frame }: Shown): boolean => picture.found || frame !== null;
/** While the player adds a part, they do not see what would be sent. */
export const canBeSent = (shown: Shown): boolean => !shown.adds && hasSomething(shown);

/** The file with exactly what the page shows. The canvas has no transparency, so the file holds red, green and blue alone (shared/png.ts). */
function pngOf(shown: Shown): Promise<Blob> {
  const { width, height } = shown.picture, canvas = new OffscreenCanvas(width, height);
  canvas.getContext("2d", { alpha: false, colorSpace: "srgb" })!.putImageData(new ImageData(pixelsOf(shown), width, height), 0, 0);
  return canvas.convertToBlob({ type: "image/png" });
}

type Given = {
  /** Whether a game is shared now. */
  sharing: () => boolean;
  /** The reader's (`BrowserReader` of the library). */
  takePicture: (wish: PictureWish) => Promise<PictureAnswer>;
  /** Tells the player, who may be looking at the game, that it was taken. */
  tellTaken?: (withSound: boolean) => void;
  /** Makes the file; a test gives another. */
  png?: (shown: Shown) => Promise<Blob>;
};

export class ReportPicture {
  readonly #given: Given;
  readonly #listeners = new Set<() => void>();
  #state: PictureState = { step: "closed" };
  /** Ends the countdown that runs. An answer to one that has ended is not taken. */
  #ends: AbortController | null = null;
  #ticks: ReturnType<typeof setInterval> | undefined;

  constructor(given: Given) {
    this.#given = given;
  }

  readonly current = (): PictureState => this.#state;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.#listeners.add(listener);
    return () => void this.#listeners.delete(listener);
  };

  /** Asks how long to wait. */
  open(): void {
    if (this.#state.step === "closed") this.#set({ step: "asks", wrong: null });
  }

  /** Takes a picture so many seconds from now. One that is there already is gone from here on. */
  async take({ seconds, sound }: Wishes): Promise<void> {
    this.#stop();
    if (!this.#given.sharing()) return this.#set({ step: "asks", wrong: "nothing shared" });
    const after = readSeconds(seconds);
    const ends = this.#ends = new AbortController(), due = performance.now() + 1000 * after;
    this.#set({ step: "counts", left: after });
    // It only draws: the reader counts by itself, since the browser slows this page while the game hides it.
    this.#ticks = setInterval(() => this.#set({ step: "counts", left: Math.max(0, Math.ceil((due - performance.now()) / 1000)) }), 250);
    let answer: PictureAnswer | null = null;
    try {
      answer = await this.#given.takePicture({ after, signal: ends.signal });
    } catch {
      // As one that does not answer.
    }
    if (this.#ends !== ends) return; // cancelled meanwhile
    this.#stop();
    if (answer?.taken) {
      this.#given.tellTaken?.(sound);
      return this.#set({ step: "taken", picture: answer, frame: null, covers: [], adds: !answer.found });
    }
    const why = answer?.why;
    this.#set({ step: "asks", wrong: why === "not a window" || why === "share over" || why === "none" ? why : "no answer" });
  }

  /** Ends the countdown, and asks again. */
  cancel(): void {
    this.#stop();
    if (this.#state.step === "counts") this.#set({ step: "asks", wrong: null });
  }

  /** Forgets the picture, and ends the countdown: the player leaves it out, goes to another page or signs out, or it was sent. */
  drop(): void {
    this.#stop();
    if (this.#state.step !== "closed") this.#set({ step: "closed" });
  }

  /** What would be sent, as a file; null when there is nothing. */
  async file(): Promise<Blob | null> {
    return this.#state.step === "taken" && canBeSent(this.#state) ? (this.#given.png ?? pngOf)(this.#state) : null;
  }

  /** Shows the rest of the picture, or goes back to what would be sent. */
  add(adds: boolean): void {
    if (this.#state.step === "taken") this.#set({ ...this.#state, adds });
  }

  /** What the player drew from one place to another: the frame while they add a part, in the place of the last one; else a cover. */
  draw(from: Point, to: Point): void {
    const state = this.#state;
    if (state.step !== "taken") return;
    if (state.adds) this.#set({ ...state, frame: boxBetween(from, to, state.picture, largestFrame(state.picture.height)), adds: false });
    else this.#set({ ...state, covers: [...state.covers, boxBetween(from, to, state.picture)] });
  }

  /** Takes away the last cover that the player drew. */
  undo(): void {
    if (this.#state.step === "taken") this.#set({ ...this.#state, covers: this.#state.covers.slice(0, -1) });
  }

  #stop(): void {
    const ends = this.#ends;
    this.#ends = null;
    clearInterval(this.#ticks);
    ends?.abort();
  }

  #set(state: PictureState): void {
    this.#state = state;
    for (const listener of [...this.#listeners]) listener();
  }
}
