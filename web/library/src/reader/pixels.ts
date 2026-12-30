// A shared picture's pixels, by the way that is quickest here (docs/browser-reader.md, "How a picture reaches the program").
//
// The plain canvas is there in every browser, and what it gives is right by definition. But it is slow, and for some pictures the browser keeps what was drawn on it, some 550 MB. The best is to copy the
// picture as the browser holds it, mostly as video, and to have the program make the colours (rust/picture/src/video.rs). A browser makes them in one of two ways and does not say which. So the first
// pictures of a share are drawn and copied, and compared. Where neither way fits, other ways are tried: the browser makes the colours and copies them, or a canvas in the graphics chip.
// The browser may move the pictures between the graphics chip and ordinary memory during a share, and its way with the colours changes with that. So they are compared again from time to time.
import { Broke } from "./broke.js";

/** What the program does with a picture. Both reading calls answer with a step as JSON text. */
export interface Reads {
  /** Red, green, blue and alpha, row by row. */
  picture(pixels: Uint8ClampedArray, width: number, height: number): string;
  /** Room in the program's own memory. It has no length any more once that memory has grown. */
  room(bytes: number): Uint8Array;
  /** Reads what the browser copied into the room: blue, green, red and a byte without meaning. */
  copied(width: number, height: number): string;
  /** The same with the bytes as the browser holds them. `how` says how they lie (`described` in rust/web/src/page.rs). */
  as_it_is(how: string): string;
  /** How far that would be off the picture that was read last: how many pixels differ, and by how much at most, as a JSON list. Nothing is read. */
  off_the_last(how: string): string;
  forget_room(): void;
}

export type Way = "own" | "copy" | "graphics" | "plain";
export type Pen = Pick<OffscreenCanvasRenderingContext2D, "drawImage" | "getImageData" | "canvas">;

const TRIALS = 3; // pictures that are compared
const ROUNDED = 0.01; // of the pixels may be off by one where the colour is smoothed: each graphics chip rounds a little otherwise
/** The formats that the program knows, and whether they hold one colour for each block of 2 x 2 pixels. */
const KNOWN: Record<string, boolean> = { NV12: true, I420: true, BGRA: false, BGRX: false, RGBA: false, RGBX: false };
const MATRICES = ["bt709", "smpte170m", "bt470bg"];
/** Until the colours are compared again, or a copy that failed is tried again: two minutes of the pictures' own time, in its microseconds. A comparison makes one look some 15 ms longer
 * (2560 x 1440, Apple M5 Max), which is one look in 120 or more and holds up no other; and wrong colours last about two minutes at most. */
const AGAIN = 120_000_000;
const SOON = 10_000_000; // the same after a picture that told nothing, such as a grey one
const LATE = 5000; // milliseconds after which a copy counts as lost
const DEARER = 1.5; // so many times as long as the quickest way may the copy take, for the memory that it spares
const COLOURED = 0.01; // of the pixels must have a colour, or the picture tells nothing of how colours come out
const PALE = 32; // a pixel whose channels differ by less counts as grey
/** The formats whose colours the graphics chip gave exactly, in a trial of each (tests/browser/pixels.test.mjs). With I420 and I422 it mixes the colours of neighbours, which shows only where they differ. */
const SAME_IN_GRAPHICS = ["NV12", "BGRA", "BGRX", "RGBA", "RGBX"];

const penOf = (way: Way, width: number, height: number): Pen | null => new OffscreenCanvas(width, height).getContext("2d", { willReadFrequently: way === "plain", colorSpace: "srgb" });

/** What the choice depends on. Another one is another kind of picture, whose choice begins anew. */
const kindOf = (frame: VideoFrame): string => {
  const { format, displayWidth, displayHeight, visibleRect: seen, colorSpace: { primaries, transfer, matrix, fullRange } } = frame, { rotation, flip } = frame as { rotation?: number; flip?: boolean };
  return JSON.stringify([format, displayWidth, displayHeight, seen?.x, seen?.y, seen?.width, seen?.height, rotation, flip, primaries, transfer, matrix, fullRange]);
};

/** Whether the frame is shown pixel for pixel. The copy neither scales nor turns, as a canvas does, and in the graphics chip each scales in a way of its own. */
function isAsShown(frame: VideoFrame): boolean {
  const { visibleRect: seen, displayWidth, displayHeight } = frame, { rotation, flip } = frame as { rotation?: number; flip?: boolean };
  return seen?.width === displayWidth && seen.height === displayHeight && !rotation && !flip;
}

function hasColour(pixels: Uint8ClampedArray): boolean {
  let left = COLOURED * pixels.length / 4;
  for (let at = 0; at < pixels.length && left > 0; at += 4) {
    const red = pixels[at], green = pixels[at + 1], blue = pixels[at + 2];
    if (Math.max(red, green, blue) - Math.min(red, green, blue) >= PALE) left -= 1;
  }
  return left <= 0;
}

/** Whether both hold the same colours. `red` is where a pixel of the second one has its red: 0, or 2 when it begins with blue. */
export function sameColours(plain: Uint8ClampedArray, other: Uint8Array | Uint8ClampedArray, red: 0 | 2): boolean {
  if (plain.length !== other.length) return false;
  for (let at = 0; at < plain.length; at += 4) if (plain[at] !== other[at + red] || plain[at + 1] !== other[at + 1] || plain[at + 2] !== other[at + 2 - red]) return false;
  return true;
}

/** What is given for a picture whose share ended while it was copied. Nobody reads it. */
const nothing = (): string => { throw new Error("the share has ended"); };

/** A picture that lies in the program's room as the browser holds it. */
type Held = Record<string, unknown>;

/** The part to copy. With blocks of colour it begins and ends with whole ones, and has one more on each side where there is one, since their colour reaches over. */
function pieceOf({ format, visibleRect, codedWidth, codedHeight }: VideoFrame): { x: number; y: number; width: number; height: number } {
  const { x, y, width, height } = visibleRect!;
  if (!KNOWN[format!]) return { x, y, width, height };
  const [left, top] = [x, y].map((at) => Math.max(0, at - (at % 2) - 2));
  const end = (at: number, most: number) => Math.min(most, at + (at % 2) + 2);
  return { x: left, y: top, width: end(x + width, codedWidth) - left, height: end(y + height, codedHeight) - top };
}

export class Pixels {
  /** The way for this kind of picture; null while it is still tried. */
  way: Way | null = null;
  /** Whether the program is to smooth the colour: what is still possible. */
  private smooths: boolean[] = [];
  private inBlocks = false; // the program can make the colours, but the browser's own copy may be quicker
  private failed = 0; // pictures that could not be compared
  private off: [number, number] = [0, 0]; // the most that the program's colours were off
  private kind = "";
  private best = new Map<Way, number>(); // the shortest time of each way that is still possible
  private tried = 0;
  private due = Infinity; // the time of the picture from which on the choice is looked at again
  private retried = false; // after a copy that failed: that is done once
  private readonly pens = new Map<Way, Pen>();
  private copying = false;
  private lost = false; // a copy never answered. The browser may still write into the room, so nothing is copied any more and nobody touches it. It stays so
  private over = false;

  /** @param pen makes a canvas of this size and gives its pen */
  constructor(private readonly reads: Reads, private readonly pen = penOf) {}

  /** Fetches the pixels. What it gives has the program read them, and must be called before anything else is fetched. The frame is not needed any more then; whoever gave it closes it. */
  async of(frame: VideoFrame): Promise<() => string> {
    this.over = false;
    const kind = kindOf(frame), { displayWidth: width, displayHeight: height } = frame;
    if (kind !== this.kind) {
      this.retried = false;
      this.begin(kind, frame);
    } else if (this.way !== null && frame.timestamp >= this.due) {
      if (this.way === "own") return this.checks(frame);
      this.retried = true;
      this.begin(kind, frame);
    }
    if (this.way === null) return this.tries(frame);
    if (this.way === "own" || this.way === "copy") {
      try {
        if (this.way === "own") {
          const held = await this.hold(frame);
          if (this.over) return nothing;
          if (held) return () => this.reads.as_it_is(JSON.stringify({ ...held, smooth: this.smooths[0] }));
        } else {
          const copied = await this.copy(frame);
          if (this.over) return nothing;
          if (copied) return () => this.reads.copied(width, height);
        }
      } catch (error) {
        if (this.over) return nothing;
        console.warn("LeafPeek could not copy a picture, and draws it.", error);
        this.way = "plain";
        this.noCopy(frame);
      }
    }
    const pixels = this.draw(frame, this.way === "graphics" ? "graphics" : "plain");
    if (this.way === "own" || this.way === "copy") this.drop("plain"); // the memory grew during the copy, which is rare
    return () => this.reads.picture(pixels, width, height);
  }

  /** The share has ended: nothing of its pictures stays here. */
  end(): void {
    [this.kind, this.way, this.over] = ["", null, true];
    for (const way of [...this.pens.keys()]) this.drop(way);
    if (!this.copying && !this.lost) this.reads.forget_room();
  }

  private begin(kind: string, frame: VideoFrame): void {
    for (const way of [...this.pens.keys()]) this.drop(way); // they have the old size
    [this.kind, this.tried, this.due] = [kind, 0, Infinity];
    const { format, colorSpace: { matrix } } = frame, ways: Way[] = ["plain"];
    [this.smooths, this.off, this.failed, this.inBlocks] = [[], [0, 0], 0, false];
    if (format && isAsShown(frame)) {
      if (format in KNOWN && typeof frame.copyTo === "function" && !this.lost) this.smooths = !KNOWN[format] ? [false] : MATRICES.includes(matrix ?? "") ? [false, true] : [];
      if (typeof frame.copyTo === "function" && !this.lost) ways.push("copy");
      if (SAME_IN_GRAPHICS.includes(format)) ways.push("graphics");
    }
    this.best = new Map(ways.map((way) => [way, Infinity]));
    this.way = this.best.size > 1 || this.smooths.length > 0 ? null : "plain";
  }

  /** A copy failed. The next one is tried after a while, once. After one that never answered there is none. */
  private noCopy({ timestamp }: VideoFrame): void {
    if (this.lost) {
      this.smooths = [];
      this.best.delete("own");
      this.best.delete("copy");
    }
    this.due = this.lost || this.retried ? Infinity : timestamp + AGAIN;
  }

  /** Reads one picture from the plain canvas while the program makes the colours otherwise, and sees whether they are still the canvas's. If not, the choice begins anew. */
  private async checks(frame: VideoFrame): Promise<() => string> {
    const { displayWidth: width, displayHeight: height, timestamp } = frame;
    this.due = timestamp + AGAIN;
    const plain = this.draw(frame, "plain"), read = () => this.reads.picture(plain, width, height);
    this.drop("plain");
    if (!hasColour(plain)) {
      this.due = timestamp + SOON;
      return read;
    }
    let held: Held | null;
    try {
      held = await this.hold(frame);
    } catch (error) {
      if (this.over) return nothing;
      console.warn("LeafPeek could not copy a picture, and draws it.", error);
      this.way = "plain";
      this.noCopy(frame);
      return read;
    }
    if (this.over) return nothing;
    return () => {
      const step = read();
      let off: [number, number] | null = null;
      try {
        off = held && this.offBy(held, this.smooths[0]);
      } catch (error) {
        if (error instanceof Broke) throw error;
      }
      if (off === null) this.due = timestamp + SOON; // there was nothing to compare
      else if (!this.fits(off, this.smooths[0], frame)) {
        console.log(`The browser makes the colours of this share's pictures in another way than before: LeafPeek's were ${off[1]} off at most, in ${(100 * off[0] / (width * height)).toFixed(2)}% of the pixels. LeafPeek chooses its way anew.`);
        this.begin(this.kind, frame);
      }
      return step;
    };
  }

  /** How many pixels the program's own colours are off the picture that was read last, and by how much at most. */
  private offBy(held: Held, smooth: boolean): [number, number] {
    return JSON.parse(this.reads.off_the_last(JSON.stringify({ ...held, smooth }))) as [number, number];
  }

  private fits([count, most]: [number, number], smooth: boolean, { displayWidth, displayHeight }: VideoFrame): boolean {
    return count === 0 || (smooth && most <= 1 && count <= ROUNDED * displayWidth * displayHeight);
  }

  /** Reads one picture from the plain canvas, and has the program make it from the browser's own bytes as well. */
  private async triesOwn(frame: VideoFrame): Promise<() => string> {
    const { displayWidth: width, displayHeight: height } = frame, plain = this.draw(frame, "plain"), read = () => this.reads.picture(plain, width, height);
    if (!hasColour(plain)) return read;
    const began = performance.now();
    let held: Held | null = null;
    try {
      held = await this.hold(frame);
      this.took("own", performance.now() - began);
    } catch (error) {
      if (this.over) return nothing;
      console.warn("LeafPeek cannot copy this share's pictures as they are.", error);
      this.smooths = [];
      this.noCopy(frame);
    }
    if (this.over) return nothing;
    return held ? () => {
      const step = read();
      this.compare(held, frame);
      return step;
    } : read;
  }

  /** Which way the program makes the same colours as the canvas, whose picture it has just read. */
  private compare(held: Held, frame: VideoFrame): void {
    const { displayWidth: width, displayHeight: height } = frame, left: boolean[] = [];
    try {
      for (const smooth of this.smooths) {
        const off = this.offBy(held, smooth);
        if (!this.fits(off, smooth, frame)) continue;
        left.push(smooth);
        if (smooth) this.off = [Math.max(this.off[0], off[0]), Math.max(this.off[1], off[1])];
      }
    } catch (error) {
      if (error instanceof Broke) throw error;
      // The picture was refused, and there is nothing to compare with. Or the program does not understand how these bytes lie, and never will
      this.failed += 1;
      if (this.failed < TRIALS) return;
      left.length = 0;
    }
    this.smooths = left;
    this.tried += 1;
    if (left.length === 0) { // the other ways, from the next picture on
      this.best.delete("own");
      [this.tried, this.way] = [0, this.best.size > 1 ? null : "plain"];
    }
    if (this.tried < TRIALS || left.length !== 1) return; // a picture without a coloured edge fits both ways
    const { format } = frame;
    if (KNOWN[format!] && !left[0] && this.best.has("copy")) { // such a picture lies in ordinary memory, where the browser is mostly quicker. So the other ways are tried too
      [this.inBlocks, this.smooths, this.tried] = [true, [], 0];
      return;
    }
    this.way = "own";
    // Red, green and blue have no such rule that could change, and of each frame in ordinary memory that is drawn the browser keeps 15 MB
    if (KNOWN[format!]) this.due = frame.timestamp + AGAIN;
    this.drop("plain");
    const [count, most] = left[0] ? this.off : [0, 0];
    console.log(`LeafPeek gets this share's pictures (${format}, ${width} × ${height}) by "own"${KNOWN[format!] ? `, with the colour ${left[0] ? "smoothed" : "in blocks"}` : ""}. A copy took ${(this.best.get("own") ?? 0).toFixed(1)} ms. ` +
      `The colours are ${count ? `${most} off at most, in ${(100 * count / (width * height)).toFixed(2)}% of the pixels` : "the canvas's own"}.`);
  }

  /** One picture by every other way. The plain canvas's pixels are read. */
  private async tries(frame: VideoFrame): Promise<() => string> {
    if (this.smooths.length > 0) return this.triesOwn(frame);
    const { displayWidth: width, displayHeight: height } = frame, clock = () => performance.now();
    let began = clock();
    const plain = this.draw(frame, "plain"), took = clock() - began;
    if (hasColour(plain)) {
      this.took("plain", took);
      for (const way of ["copy", "graphics"] as const) {
        if (!this.best.has(way)) continue;
        began = clock();
        try {
          const other = way === "copy" ? await this.copy(frame) : this.draw(frame, way);
          const ended = clock();
          if (this.over) return nothing;
          if (!other) continue; // tried again with the next picture
          if (sameColours(plain, other, way === "copy" ? 2 : 0)) this.took(way, ended - began);
          else this.best.delete(way);
        } catch (error) {
          if (this.over) return nothing;
          console.warn(`LeafPeek cannot get this share's pictures by "${way}".`, error);
          this.best.delete(way);
          if (way === "copy") this.noCopy(frame);
        }
      }
      if (++this.tried === TRIALS) this.choose(frame);
    }
    return () => this.reads.picture(plain, width, height);
  }

  private took(way: Way, milliseconds: number): void {
    this.best.set(way, Math.min(this.best.get(way) ?? Infinity, milliseconds));
  }

  private choose({ format, displayWidth, displayHeight, timestamp }: VideoFrame): void {
    const time = (way: Way) => this.best.get(way) ?? Infinity, copy = time("copy"), graphics = time("graphics"), plain = time("plain");
    this.way = copy <= DEARER * Math.min(graphics, plain) ? "copy" : graphics < plain ? "graphics" : "plain";
    if (this.inBlocks && this.way !== "copy" && !this.lost) [this.way, this.smooths, this.due] = ["own", [false], timestamp + AGAIN];
    for (const way of [...this.pens.keys()]) if (way !== this.way) this.drop(way);
    const times = [...this.best].filter(([way]) => way !== "own").map(([way, best]) => `${way} ${best.toFixed(1)} ms`).join(", ");
    console.log(`LeafPeek gets this share's pictures (${format}, ${displayWidth} × ${displayHeight}) by "${this.way}". The ways with the right colours: ${times}.`);
  }

  private draw(frame: VideoFrame, way: "graphics" | "plain"): Uint8ClampedArray {
    const { displayWidth: width, displayHeight: height } = frame;
    let pen = this.pens.get(way);
    if (!pen) {
      const made = this.pen(way, width, height);
      if (!made) throw new Error("The browser gave no canvas for the picture.");
      this.pens.set(way, pen = made);
    }
    // The picture is whole, with the window's title bar: the browser does not say how high that is, and the readers do not mind it
    pen.drawImage(frame, 0, 0);
    return pen.getImageData(0, 0, width, height).data;
  }

  /** A canvas goes at once, and not when the browser next tidies up. */
  private drop(way: Way): void {
    const canvas = this.pens.get(way)?.canvas;
    if (canvas) canvas.width = canvas.height = 1;
    this.pens.delete(way);
  }

  /** Copies the picture as the browser holds it, and says how it lies there. Null when the room went elsewhere meanwhile. */
  private async hold(frame: VideoFrame): Promise<Held | null> {
    const rect = pieceOf(frame), { visibleRect: seen, format, displayWidth, displayHeight, colorSpace: { matrix, fullRange } } = frame;
    const found = await this.into(frame, frame.allocationSize({ rect }), { rect });
    return found && { format, layout: found.layout.map(({ offset, stride }) => [offset, stride]), size: [rect.width, rect.height], shown: [seen!.x - rect.x, seen!.y - rect.y, displayWidth, displayHeight], matrix: matrix ?? "", full: fullRange === true };
  }

  /** Has the browser make the colours. The pixels where they lie in the program's room, or null when the room went elsewhere meanwhile. */
  private async copy(frame: VideoFrame): Promise<Uint8Array | null> {
    const { displayWidth: width, displayHeight: height } = frame;
    // The form is not in TypeScript's own list of what the browser takes
    const found = await this.into(frame, 4 * width * height, { format: "BGRX", colorSpace: "srgb", layout: [{ offset: 0, stride: 4 * width }] } as VideoFrameCopyToOptions);
    return found && found.bytes;
  }

  private async into(frame: VideoFrame, bytes: number, how: VideoFrameCopyToOptions): Promise<{ bytes: Uint8Array; layout: PlaneLayout[] } | null> {
    if (this.lost) throw new Error("an earlier copy never answered");
    const into = this.reads.room(bytes);
    let timer: ReturnType<typeof setTimeout> | undefined;
    const late = new Promise<null>((settle) => (timer = setTimeout(() => settle(null), LATE)));
    let layout: PlaneLayout[] | null;
    this.copying = true;
    try {
      layout = await Promise.race([frame.copyTo(into, how), late]);
      if (!layout) this.lost = true;
    } finally {
      clearTimeout(timer);
      this.copying = false;
      if (this.over && !this.lost) this.reads.forget_room();
    }
    if (!layout) throw new Error(`the browser did not finish within ${LATE / 1000} seconds`);
    return into.length > 0 ? { bytes: into, layout } : null;
  }
}
