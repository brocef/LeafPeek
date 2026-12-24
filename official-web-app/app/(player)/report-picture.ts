// The picture of the game that a player can add to a reported problem, as a state without React: the countdown, what the player adds to the covered picture and what they cover in it.
// No page shows it yet, and nothing can send it (test/plain/report-picture.test.ts). That comes together with the privacy notice that says so.
import type { PictureAnswer, PictureWish, TakenPicture } from "@leafpeek/web/reader";

/** x, y, width and height in the picture's own pixels. */
export type Box = readonly [number, number, number, number];
/** A place in the picture, in its own pixels. */
export type Point = readonly [number, number];

/** Why there is no picture, as the page says it. */
export type NoPicture = "nothing shared" | "not a window" | "share over" | "none" | "no answer";

export type PictureState =
  | { step: "asks"; wrong: NoPicture | null }
  /** `left`: whole seconds until it is taken. */
  | { step: "counts"; left: number }
  /** `adds`: the player looks at the rest of the picture, to draw the frame. */
  | { step: "taken"; picture: TakenPicture; frame: Box | null; covers: readonly Box[]; adds: boolean };

export const SECONDS = { most: 30, first: 5 } as const;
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

type Shown = Extract<PictureState, { step: "taken" }>;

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
export const canBeSent = ({ picture, frame, adds }: Shown): boolean => !adds && (picture.found || frame !== null);

type Given = {
  /** Whether a game is shared now. */
  sharing: () => boolean;
  /** The reader's (`BrowserReader` of the library). */
  takePicture: (wish: PictureWish) => Promise<PictureAnswer>;
};

export class ReportPicture {
  readonly #given: Given;
  readonly #listeners = new Set<() => void>();
  #state: PictureState = { step: "asks", wrong: null };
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

  /** Takes a picture so many seconds from now. One that is there already is gone from here on. */
  async take(seconds: number): Promise<void> {
    this.drop();
    if (!this.#given.sharing()) return this.#set({ step: "asks", wrong: "nothing shared" });
    const after = Number.isFinite(seconds) ? Math.min(SECONDS.most, Math.max(0, Math.round(seconds))) : SECONDS.first;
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
    if (answer?.taken) return this.#set({ step: "taken", picture: answer, frame: null, covers: [], adds: !answer.found });
    const why = answer?.why;
    this.#set({ step: "asks", wrong: why === "not a window" || why === "share over" || why === "none" ? why : "no answer" });
  }

  /** Forgets the picture, or ends the countdown: the player cancels, leaves it out, goes to another page or signs out. */
  drop(): void {
    this.#stop();
    if (this.#state.step !== "asks" || this.#state.wrong !== null) this.#set({ step: "asks", wrong: null });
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
