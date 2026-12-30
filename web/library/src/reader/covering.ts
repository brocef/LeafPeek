// A picture of the game for somebody else, without the names that LeafPeek knows the place of (docs/displays.md, "A picture for somebody else").
// It works on the pixels alone, so the tests run it in Node.

/** x, y, width and height in the picture's own pixels, inside the picture. */
export type Place = readonly [number, number, number, number];

/** What LeafPeek says of a picture (`BrowserReader::showable` in rust/host/src/in_browser.rs). */
export interface Showable {
  shown: readonly Place[];
  /** Covered last, over everything else. */
  hidden: readonly Place[];
  /** The colour of all that is covered: red, green and blue. */
  cover: readonly [number, number, number];
}

/** Both pictures are as large as the game's: red, green, blue and alpha, row by row. */
export interface TakenPixels {
  width: number;
  height: number;
  /** One flat colour, with only the parts in it that LeafPeek knows to be harmless. */
  covered: Uint8ClampedArray<ArrayBuffer>;
  /** The whole picture, with only the names covered that LeafPeek knows the place of. **Others can be in it:** nobody may get more of it than the player chose and saw. */
  nearlyWhole: Uint8ClampedArray<ArrayBuffer>;
  /** Whether LeafPeek knew any part of the picture. Without one, `covered` is one flat colour. */
  found: boolean;
}

/** Makes both pictures. `pixels` becomes the nearly whole one. */
export function cover(pixels: Uint8ClampedArray<ArrayBuffer>, width: number, height: number, { shown, hidden, cover: colour }: Showable): TakenPixels {
  const row = new Uint8ClampedArray(4 * width);
  for (let at = 0; at < row.length; at += 4) row.set([...colour, 255], at);
  const covered = new Uint8ClampedArray(4 * width * height);
  for (let y = 0; y < height; y += 1) covered.set(row, 4 * width * y);
  const each = ([x, y, across, down]: Place, work: (from: number, to: number) => void) => {
    for (let line = y; line < y + down; line += 1) work(4 * (width * line + x), 4 * (width * line + x + across));
  };
  for (const place of shown) each(place, (from, to) => covered.set(pixels.subarray(from, to), from));
  for (const place of hidden) {
    each(place, (from, to) => {
      covered.set(row.subarray(0, to - from), from);
      pixels.set(row.subarray(0, to - from), from);
    });
  }
  return { width, height, covered, nearlyWhole: pixels, found: shown.length > 0 };
}
