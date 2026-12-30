// A shared picture's pixels, by the way that is quickest here (docs/browser-reader.md, "How a picture reaches the program").
//
// Three ways give them. The plain canvas is there in every browser, and what it gives is right by definition. But the browser keeps the pictures that were drawn on it, some 550 MB. The straight copy
// needs nothing of that and is much quicker for a picture in ordinary memory. For one in the graphics chip's memory a canvas in that chip is the quickest. Which it is, and whether the colours are the same,
// no browser says. So the first pictures of a share go every way, and are compared.

/** What the program does with a picture. Both reading calls answer with a step as JSON text. */
export interface Reads {
  /** Red, green, blue and alpha, row by row. */
  picture(pixels: Uint8ClampedArray, width: number, height: number): string;
  /** Room in the program's own memory. It has no length any more once that memory has grown. */
  room(bytes: number): Uint8Array;
  /** Reads what the browser copied into the room: blue, green, red and a byte without meaning. */
  copied(width: number, height: number): string;
  forget_room(): void;
}

export type Way = "copy" | "graphics" | "plain";
export type Pen = Pick<OffscreenCanvasRenderingContext2D, "drawImage" | "getImageData" | "canvas">;

const TRIALS = 3; // pictures that go every way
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

export class Pixels {
  /** The way for this kind of picture; null while it is still tried. */
  way: Way | null = null;
  private kind = "";
  private best = new Map<Way, number>(); // the shortest time of each way that is still possible
  private tried = 0;
  private readonly pens = new Map<Way, Pen>();
  private copying = false;
  private lost = false; // a copy never answered. The browser may still write into the room, so nobody uses it any more
  private over = false;

  /** @param pen makes a canvas of this size and gives its pen */
  constructor(private readonly reads: Reads, private readonly pen = penOf) {}

  /** Fetches the pixels. What it gives has the program read them, and must be called before anything else is fetched. The frame is not needed any more then; whoever gave it closes it. */
  async of(frame: VideoFrame): Promise<() => string> {
    this.over = false;
    const kind = kindOf(frame), { displayWidth: width, displayHeight: height } = frame;
    if (kind !== this.kind) this.begin(kind, frame);
    if (this.way === null) return this.tries(frame);
    if (this.way === "copy") {
      let there = false;
      try {
        there = (await this.copy(frame)) !== null;
      } catch (error) {
        console.warn("LeafPeek could not copy a picture, and draws it.", error);
        this.way = "plain";
      }
      if (there || this.over) return () => this.reads.copied(width, height); // after the share's end nobody reads it, and nothing is drawn any more
    }
    const pixels = this.draw(frame, this.way === "graphics" ? "graphics" : "plain");
    if (this.way === "copy") this.drop("plain"); // the memory grew during the copy, which is rare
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
    [this.kind, this.tried] = [kind, 0];
    const { format } = frame, ways: Way[] = ["plain"];
    if (format && isAsShown(frame)) {
      if (typeof frame.copyTo === "function" && !this.lost) ways.push("copy");
      if (SAME_IN_GRAPHICS.includes(format)) ways.push("graphics");
    }
    this.best = new Map(ways.map((way) => [way, Infinity]));
    this.way = this.best.size > 1 ? null : "plain";
  }

  /** One picture by every way. The plain canvas's pixels are read. */
  private async tries(frame: VideoFrame): Promise<() => string> {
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
          if (this.over) break;
          if (!other) continue; // tried again with the next picture
          if (sameColours(plain, other, way === "copy" ? 2 : 0)) this.took(way, ended - began);
          else this.best.delete(way);
        } catch (error) {
          console.warn(`LeafPeek cannot get this share's pictures by "${way}".`, error);
          this.best.delete(way);
        }
      }
      if (!this.over && ++this.tried === TRIALS) this.choose(frame);
    }
    return () => this.reads.picture(plain, width, height);
  }

  private took(way: Way, milliseconds: number): void {
    this.best.set(way, Math.min(this.best.get(way) ?? Infinity, milliseconds));
  }

  private choose({ format, displayWidth, displayHeight }: VideoFrame): void {
    const time = (way: Way) => this.best.get(way) ?? Infinity, copy = time("copy"), graphics = time("graphics"), plain = time("plain");
    this.way = copy <= DEARER * Math.min(graphics, plain) ? "copy" : graphics < plain ? "graphics" : "plain";
    for (const way of [...this.pens.keys()]) if (way !== this.way) this.drop(way);
    const times = [...this.best].map(([way, best]) => `${way} ${best.toFixed(1)} ms`).join(", ");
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

  /** The pixels where they lie in the program's room, or null when the room went elsewhere meanwhile. */
  private async copy(frame: VideoFrame): Promise<Uint8Array | null> {
    const { displayWidth: width, displayHeight: height } = frame, into = this.reads.room(4 * width * height);
    let timer: ReturnType<typeof setTimeout> | undefined;
    const late = new Promise<true>((settle) => (timer = setTimeout(() => settle(true), LATE)));
    this.copying = true;
    try {
      // The form is not in TypeScript's own list of what the browser takes
      const how = { format: "BGRX", colorSpace: "srgb", layout: [{ offset: 0, stride: 4 * width }] } as VideoFrameCopyToOptions;
      this.lost = (await Promise.race([frame.copyTo(into, how), late])) === true;
    } finally {
      clearTimeout(timer);
      this.copying = false;
      if (this.over && !this.lost) this.reads.forget_room();
    }
    if (this.lost) throw new Error(`the browser did not finish within ${LATE / 1000} seconds`);
    return into.length > 0 ? into : null;
  }
}
