// @vitest-environment node
// How the reader gets a picture's pixels, with made-up frames, canvases and a made-up program: which way it chooses, and what it does where the copy cannot be had. tests/browser/pixels.test.mjs has the
// colours of a real browser.
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { type Pen, Pixels, type Way, sameColours } from "../../src/reader/pixels.js";

const WIDTH = 4, HEIGHT = 2, SIZE = 4 * WIDTH * HEIGHT;
const SPACE = { primaries: "bt709", transfer: "bt709", matrix: "bt709", fullRange: false };
/** Red, green, blue and alpha, with a colour in each pixel. `n` makes one picture unlike the others. */
const rgba = (n = 0) => Uint8ClampedArray.from({ length: SIZE }, (_, at) => [200, 20 + (at >> 2), n, 255][at & 3]);
const swapped = (pixels: Uint8ClampedArray) => pixels.map((_, at) => ((at & 3) === 3 ? 77 : pixels[(at & ~3) + 2 - (at & 3)]));

let clock: number, took: Record<Way, number>, log: ReturnType<typeof vi.spyOn>, warn: ReturnType<typeof vi.spyOn>;
beforeEach(() => {
  vi.useFakeTimers();
  clock = 0;
  took = { copy: 1, graphics: 4, plain: 5 };
  vi.spyOn(performance, "now").mockImplementation(() => clock);
  log = vi.spyOn(console, "log").mockImplementation(() => undefined);
  warn = vi.spyOn(console, "warn").mockImplementation(() => undefined);
});
afterEach(() => {
  vi.useRealTimers();
  vi.restoreAllMocks();
});

interface Made { n?: number; pixels?: Uint8ClampedArray; [more: string]: unknown }
/** A frame. Its own copy goes as the browser's: into the view that it is given. */
function frame({ n = 0, pixels = rgba(n), ...more }: Made = {}) {
  const copyTo = vi.fn(async (into: Uint8Array, _how: unknown): Promise<unknown> => {
    clock += took.copy;
    into.set(swapped(pixels));
    return [];
  });
  return { pixels, format: "NV12", displayWidth: WIDTH, displayHeight: HEIGHT, visibleRect: { x: 0, y: 0, width: WIDTH, height: HEIGHT }, colorSpace: SPACE, copyTo, ...more } as unknown as VideoFrame & { copyTo: typeof copyTo };
}

function reader(changes: Partial<Record<"graphics" | "plain", (pixels: Uint8ClampedArray) => Uint8ClampedArray>> = {}) {
  let memory = new ArrayBuffer(SIZE);
  const canvases: { way: Way; width: number; height: number }[] = [];
  const reads = {
    picture: vi.fn((pixels: Uint8ClampedArray, width: number, height: number) => `drawn ${width}x${height} ${[...pixels]}`),
    room: vi.fn((bytes: number) => new Uint8Array(memory, 0, bytes)),
    copied: vi.fn((width: number, height: number) => `copied ${width}x${height} ${[...swapped(new Uint8ClampedArray(memory))].map((value, at) => ((at & 3) === 3 ? 255 : value))}`),
    forget_room: vi.fn(),
  };
  const pen = vi.fn((way: Way, width: number, height: number): Pen => {
    const canvas = { way, width, height };
    canvases.push(canvas);
    let drawn: Uint8ClampedArray = new Uint8ClampedArray();
    return {
      canvas,
      drawImage: (picture: { pixels: Uint8ClampedArray }) => {
        clock += took[way];
        drawn = (changes[way as "plain"] ?? ((same) => same))(picture.pixels);
      },
      getImageData: () => ({ data: drawn.slice() }),
    } as unknown as Pen;
  });
  const pixels = new Pixels(reads, pen);
  /** What the program is given for a picture, without the word how. */
  const read = async (picture: VideoFrame) => (await pixels.of(picture))().replace(/^\w+ /, "");
  const grow = () => { memory = structuredClone(memory, { transfer: [memory] }); };
  const chosen = async (made?: Made) => { for (let n = 0; n < 3; n += 1) await read(frame({ ...made, n })); return pixels.way; };
  /** The canvases that still hold a picture. */
  const kept = () => canvases.filter(({ width }) => width > 1).map(({ way }) => way);
  return { pixels, reads, pen, read, grow, chosen, kept };
}
const right = (n: number) => `${WIDTH}x${HEIGHT} ${[...rgba(n)]}`;

test.each<[Way, Record<Way, number>, string]>([
  ["copy", { copy: 1, graphics: 4, plain: 5 }, "it is the quickest"],
  ["copy", { copy: 5, graphics: 4, plain: 8 }, "it takes a little longer than the graphics chip, and spares memory"],
  ["copy", { copy: 7, graphics: 9, plain: 5 }, "it takes a little longer than the plain canvas, and spares memory"],
  ["graphics", { copy: 7, graphics: 4, plain: 8 }, "it is much quicker"],
  ["plain", { copy: 9, graphics: 6, plain: 5 }, "it is the quickest"],
])("takes %s when %o, since %s, and always reads the right pixels", async (way, times) => {
  took = times;
  const { pixels, read, reads, kept, pen } = reader();
  for (let n = 0; n < 6; n += 1) {
    expect(pixels.way).toBe(n < 3 ? null : way);
    expect(await read(frame({ n }))).toBe(right(n));
  }
  expect(reads.copied.mock.calls.length).toBe(way === "copy" ? 3 : 0);
  expect(kept()).toEqual(way === "copy" ? [] : [way]);
  expect(pen.mock.calls.length).toBe(2); // one canvas for each way, and not for each picture
  expect(log.mock.calls).toHaveLength(1);
  expect(log.mock.calls[0][0]).toContain(`(NV12, 4 × 2) by "${way}"`);
});

test.each(["copy", "graphics"] as const)("a way with one other value in one of the first three pictures is never taken: %s", async (way) => {
  took = { copy: way === "copy" ? 1 : 100, graphics: way === "copy" ? 100 : 1, plain: 5 };
  const other = (pixels: Uint8ClampedArray) => pixels.map((value, at) => (at === SIZE - 2 && pixels[2] === 2 ? value + 1 : value)); // the last blue of the third picture
  const { pixels, read } = reader(way === "graphics" ? { graphics: other } : {});
  for (let n = 0; n < 3; n += 1) {
    const picture = frame({ n });
    if (way === "copy") picture.copyTo.mockImplementation(async (into) => (into.set(swapped(other(rgba(n)))), []));
    expect(await read(picture)).toBe(right(n));
  }
  expect(pixels.way).toBe("plain");
  expect(await read(frame({ n: 9 }))).toBe(right(9));
});

test("a picture without colour proves nothing, and is drawn as ever", async () => {
  const { pixels, read, pen, reads } = reader(), grey = new Uint8ClampedArray(SIZE).fill(90);
  for (let n = 0; n < 5; n += 1) expect(await read(frame({ pixels: grey }))).toBe(`4x2 ${[...grey]}`);
  expect([pixels.way, pen.mock.calls.length, reads.room.mock.calls.length]).toEqual([null, 1, 0]);
  for (let n = 0; n < 3; n += 1) await read(frame({ n }));
  expect(pixels.way).toBe("copy");
});

test("the graphics chip is not tried for a format in which it mixes neighbours' colours", async () => {
  took = { copy: 90, graphics: 1, plain: 5 };
  const { chosen, pen } = reader();
  expect(await chosen({ format: "I420" })).toBe("plain");
  expect(pen.mock.calls.map(([way]) => way)).toEqual(["plain"]);
});

test.each<[string, Made]>([
  ["the browser has no copyTo", { copyTo: undefined }],
  ["the frame names no format", { format: null }],
  ["it is shown in another size", { visibleRect: { x: 0, y: 0, width: 2, height: 1 } }],
  ["no part of it is named", { visibleRect: null }],
  ["it is turned", { rotation: 180 }],
  ["it is mirrored", { flip: true }],
])("nothing is copied when %s", async (_, made) => {
  took = { copy: 1, graphics: 90, plain: 5 };
  const { chosen, read, reads } = reader();
  expect(await chosen(made)).toBe("plain");
  expect(await read(frame({ ...made, n: 5 }))).toBe(right(5));
  expect(reads.room).not.toHaveBeenCalled();
});

test("only the visible part is copied, in rows without gaps and in the right colour space", async () => {
  const { read } = reader(), cut = frame({ visibleRect: { x: 8, y: 6, width: WIDTH, height: HEIGHT } });
  expect(await read(cut)).toBe(right(0));
  expect(cut.copyTo.mock.calls[0][1]).toEqual({ format: "BGRX", colorSpace: "srgb", layout: [{ offset: 0, stride: 4 * WIDTH }] }); // without `rect` it is the visible part
});

test.each(["at once", "later"])("a copy that fails %s is drawn, and all others of its kind too", async (when) => {
  const { chosen, read, pixels } = reader(), bad = frame({ n: 7 });
  expect(await chosen()).toBe("copy");
  bad.copyTo.mockImplementation(when === "later" ? async () => { throw new Error("a made-up reason"); } : () => { throw new Error("a made-up reason"); });
  expect(await read(bad)).toBe(right(7));
  const next = frame({ n: 8 });
  expect(await read(next)).toBe(right(8));
  expect([pixels.way, next.copyTo.mock.calls.length, warn.mock.calls.length]).toEqual(["plain", 0, 1]);
});

test("a copy that fails among the first pictures leaves the others", async () => {
  const { chosen } = reader();
  expect(await chosen({ copyTo: async () => { throw new Error("a made-up reason"); } })).toBe("graphics");
});

test("a picture during whose copy the memory grew is drawn, and the next one copied again", async () => {
  const { chosen, read, reads, grow, pixels, kept } = reader(), grows = frame({ n: 7 });
  await chosen();
  grows.copyTo.mockImplementation(async () => (grow(), []));
  expect(await read(grows)).toBe(right(7));
  expect([pixels.way, reads.copied.mock.calls.length, kept()]).toEqual(["copy", 0, []]);
  expect(await read(frame({ n: 8 }))).toBe(right(8));
  expect(reads.copied).toHaveBeenCalledOnce();
});

test("a copy that never answers is drawn after five seconds, and its room is never used or given back", async () => {
  const { chosen, read, reads, pixels } = reader(), stuck = frame({ n: 7 });
  await chosen();
  stuck.copyTo.mockImplementation(() => new Promise(() => undefined));
  let done = false;
  const reading = read(stuck).finally(() => (done = true));
  await vi.advanceTimersByTimeAsync(4999);
  expect(done).toBe(false);
  await vi.advanceTimersByTimeAsync(1);
  expect(await reading).toBe(right(7));
  pixels.end();
  const rooms = reads.room.mock.calls.length;
  expect(await chosen()).toBe("graphics"); // another share
  expect([reads.room.mock.calls.length, reads.forget_room.mock.calls.length]).toEqual([rooms, 0]);
});

test("another size, or another colour space, is another kind, and is tried anew", async () => {
  const { chosen, read, pixels } = reader();
  await chosen();
  await read(frame({ colorSpace: { ...SPACE, fullRange: true } }));
  expect(pixels.way).toBeNull();
  expect(await chosen({ colorSpace: { ...SPACE, fullRange: true } })).toBe("copy");
  await read(frame({ visibleRect: { x: 1, y: 0, width: WIDTH, height: HEIGHT } }));
  expect(pixels.way).toBeNull();
});

test("the share's end leaves no picture, and gives the room back once no copy is under way", async () => {
  const { chosen, read, reads, pixels, kept } = reader();
  await read(frame());
  pixels.end();
  expect([kept(), reads.forget_room.mock.calls.length]).toEqual([[], 1]);
  await chosen();
  let finish!: () => void;
  const slow = frame();
  slow.copyTo.mockImplementation(() => new Promise((settle) => (finish = () => settle([]))));
  const fetched = pixels.of(slow);
  pixels.end();
  expect(reads.forget_room).toHaveBeenCalledTimes(1); // the browser still writes there
  finish();
  await fetched;
  expect([kept(), reads.forget_room.mock.calls.length, pixels.way]).toEqual([[], 2, null]);
});

test("the share's end during the first pictures draws nothing more", async () => {
  const { reads, pixels, kept } = reader(), slow = frame();
  let finish!: () => void;
  slow.copyTo.mockImplementation(() => new Promise((settle) => (finish = () => settle([]))));
  const fetched = pixels.of(slow);
  pixels.end();
  finish();
  await fetched;
  expect([kept(), reads.forget_room.mock.calls.length]).toEqual([[], 1]);
});

test("colours are compared in every pixel, and the byte without meaning is not", () => {
  const plain = rgba();
  expect([sameColours(plain, swapped(plain), 2), sameColours(plain, plain, 0), sameColours(plain, plain, 2), sameColours(plain, plain.slice(4), 0)]).toEqual([true, true, false, false]);
  for (let at = 0; at < SIZE; at += 1) {
    const other = plain.slice();
    other[at] ^= 1;
    expect(sameColours(plain, other, 0)).toBe((at & 3) === 3);
  }
});
