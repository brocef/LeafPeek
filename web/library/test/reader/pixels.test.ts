// @vitest-environment node
// How the reader gets a picture's pixels, with made-up frames, canvases and a made-up program: which way it chooses, and what it does where the copy cannot be had. tests/browser/pixels.test.mjs has the
// colours of a real browser.
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { Broke } from "../../src/reader/broke.js";
import { type Pen, Pixels, type Way, sameColours } from "../../src/reader/pixels.js";

const WIDTH = 4, HEIGHT = 2, SIZE = 4 * WIDTH * HEIGHT;
/** A matrix that LeafPeek's program does not know, so that the other ways are tried at once. */
const SPACE = { primaries: "bt709", transfer: "bt709", matrix: "bt2020-ncl", fullRange: false };
const KNOWN = { ...SPACE, matrix: "bt709" };
/** Red, green, blue and alpha, with a colour in each pixel. `n` makes one picture unlike the others. */
const rgba = (n = 0) => Uint8ClampedArray.from({ length: SIZE }, (_, at) => [200, 20 + (at >> 2), n, 255][at & 3]);
const swapped = (pixels: Uint8ClampedArray) => pixels.map((_, at) => ((at & 3) === 3 ? 77 : pixels[(at & ~3) + 2 - (at & 3)]));

let clock: number, took: Record<Exclude<Way, "own">, number>, log: ReturnType<typeof vi.spyOn>, warn: ReturnType<typeof vi.spyOn>;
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
    as_it_is: vi.fn((how: string) => `held ${how}`),
    off_the_last: vi.fn((_how: string) => "[0, 0]"),
    forget_room: vi.fn(),
  };
  const pen = vi.fn((way: Way, width: number, height: number): Pen => {
    const canvas = { way, width, height };
    canvases.push(canvas);
    let drawn: Uint8ClampedArray = new Uint8ClampedArray();
    return {
      canvas,
      drawImage: (picture: { pixels: Uint8ClampedArray }) => {
        clock += took[way as "plain"];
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

test.each<[Way, typeof took, string]>([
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

/** A frame that the program can take as it is. Its bytes are 9. */
function held(made: Made = {}) {
  const copyTo = vi.fn(async (into: Uint8Array, _how: unknown): Promise<unknown> => (into.fill(9), [{ offset: 0, stride: 6 }, { offset: 24, stride: 6 }]));
  return { ...frame({ colorSpace: KNOWN, codedWidth: WIDTH, codedHeight: HEIGHT, copyTo, ...made }), allocationSize: vi.fn(() => 12) } as unknown as VideoFrame & { copyTo: typeof copyTo; allocationSize: ReturnType<typeof vi.fn> };
}
/** A reader for which blocks, or smoothing, are off by this. */
function comparing(blocks: string, smooth: string) {
  const made = reader();
  made.reads.off_the_last.mockImplementation((how) => (JSON.parse(how).smooth ? smooth : blocks));
  return made;
}
const HOW = { format: "NV12", layout: [[0, 6], [24, 6]], size: [WIDTH, HEIGHT], shown: [0, 0, WIDTH, HEIGHT], matrix: "bt709", full: false };

test("the program makes the colours itself once three pictures were the canvas's", async () => {
  const smooth = true, { pixels, reads, kept, pen } = comparing("[5, 90]", "[0, 0]");
  for (let n = 0; n < 3; n += 1) {
    expect(pixels.way).toBeNull();
    expect((await pixels.of(held({ n })))()).toBe(`drawn ${right(n)}`);
    expect(reads.picture.mock.invocationCallOrder[n]).toBeLessThan(reads.off_the_last.mock.invocationCallOrder.at(-1)!); // it is compared with the picture just read
  }
  expect([pixels.way, kept(), pen.mock.calls.length]).toEqual(["own", [], 1]);
  const next = held({ n: 3 });
  expect(JSON.parse((await pixels.of(next))().slice(5))).toEqual({ ...HOW, smooth });
  expect(next.copyTo.mock.calls[0][1]).toEqual({ rect: { x: 0, y: 0, width: WIDTH, height: HEIGHT } }); // no form is asked for
  expect(pen.mock.calls.length).toBe(1); // and nothing is drawn any more
  expect(log.mock.calls[0][0]).toContain(`(NV12, 4 × 2) by "own", with the colour smoothed`);
});

test.each<[string, typeof took, Way]>([
  ["the browser's own copy is taken where it is quick", { copy: 1, graphics: 3, plain: 5 }, "copy"],
  ["the program makes them where a canvas in the graphics chip would be the quickest", { copy: 9, graphics: 3, plain: 5 }, "own"],
])("with the colour in blocks %s", async (_, times, way) => {
  const { pixels, reads, kept } = comparing("[0, 0]", "[5, 90]");
  took = times;
  // Such a frame gives both copies
  const both = (n: number) => { const made = held({ n }), own = made.copyTo.getMockImplementation()!, other = frame({ n }).copyTo as unknown as typeof own; return Object.assign(made, { copyTo: vi.fn((into: Uint8Array, how: { format?: string }) => (how.format ? other(into, how) : own(into, how))) }) as unknown as VideoFrame; };
  for (let n = 0; n < 6; n += 1) {
    expect(pixels.way).toBeNull();
    expect((await pixels.of(both(n)))()).toBe(`drawn ${right(n)}`);
  }
  expect([pixels.way, kept(), reads.off_the_last.mock.calls.length]).toEqual([way, [], 4]); // the smoothing was out at once
  const said = (await pixels.of(both(6)))();
  if (way === "own") expect(JSON.parse(said.slice(5))).toEqual({ ...HOW, smooth: false });
  else expect(said).toMatch(/^copied/);
  // What fitted this kind of picture says nothing of another, which the program does not know
  took = { copy: 9, graphics: 3, plain: 5 };
  for (let n = 0; n < 3; n += 1) (await pixels.of(frame({ n })))();
  expect(pixels.way).toBe("graphics");
});

test.each<[string, string, Way | null]>([["[2, 1]", "a pixel in four is off by one", "copy"], ["[1, 2]", "one is off by two", "copy"]])("%s off with the colour smoothed is too much, since %s", async (smoothed, _, way) => {
  const { pixels } = comparing("[5, 90]", smoothed);
  (await pixels.of(held()))();
  expect(pixels.way).toBeNull(); // from here on the other ways
  for (let n = 0; n < 3; n += 1) (await pixels.of(frame({ n, colorSpace: KNOWN, codedWidth: WIDTH, codedHeight: HEIGHT })))();
  expect(pixels.way).toBe(way);
});

test("with the colour smoothed one pixel in a hundred may be off by one and none by two, and with blocks none", async () => {
  const big = { displayWidth: 40, displayHeight: 40, visibleRect: { x: 0, y: 0, width: 40, height: 40 } };
  for (const [blocks, smooth, way] of [["[1, 1]", "[16, 1]", "own"], ["[1, 1]", "[17, 1]", null], ["[1, 1]", "[1, 2]", null]] as const) {
    const { pixels } = comparing(blocks, smooth);
    for (let n = 0; n < 3; n += 1) (await pixels.of(held({ ...big, n })))();
    expect(pixels.way).toBe(way);
  }
});

test("a picture that fits both ways decides nothing yet", async () => {
  const { pixels, reads } = comparing("[0, 0]", "[0, 0]");
  for (let n = 0; n < 5; n += 1) (await pixels.of(held({ n })))();
  expect(pixels.way).toBeNull();
  reads.off_the_last.mockImplementation((how) => (JSON.parse(how).smooth ? "[0, 0]" : "[1, 9]"));
  (await pixels.of(held()))();
  expect(pixels.way).toBe("own");
});

test("a picture that the program cannot compare decides nothing, but after three of them the other ways are tried", async () => {
  const { pixels, reads } = comparing("", "");
  reads.off_the_last.mockImplementation(() => { throw new Error("there is no picture"); });
  for (let n = 0; n < 2; n += 1) expect((await pixels.of(held({ n })))()).toBe(`drawn ${right(n)}`);
  expect(pixels.way).toBeNull();
  (await pixels.of(held({ n: 2 })))();
  for (let n = 3; n < 6; n += 1) (await pixels.of(frame({ n, colorSpace: KNOWN, codedWidth: WIDTH, codedHeight: HEIGHT })))();
  expect([pixels.way, reads.off_the_last.mock.calls.length]).toEqual(["copy", 3]);
});

test("a program that broke while it compared has broken", async () => {
  const { pixels, reads } = comparing("", "");
  reads.off_the_last.mockImplementation(() => { throw new Broke("", "unreachable"); });
  expect(await pixels.of(held())).toThrow(Broke);
});

test.each([
  ["at an even place", { x: 4, y: 2, width: 6, height: 4 }, { x: 2, y: 0, width: 10, height: 8 }, [2, 2, 6, 4]],
  ["at an uneven place, with an uneven end", { x: 1, y: 3, width: 6, height: 4 }, { x: 0, y: 0, width: 10, height: 10 }, [1, 3, 6, 4]],
  ["up to the stored picture's end", { x: 6, y: 6, width: 14, height: 6 }, { x: 4, y: 4, width: 16, height: 8 }, [2, 2, 14, 6]],
])("a cut-off frame %s is copied with one block more on each side, from whole blocks on", async (_, seen, rect, shown) => {
  const { pixels, reads } = comparing("[0, 0]", "[9, 9]"), size = { displayWidth: seen.width, displayHeight: seen.height, visibleRect: seen, codedWidth: 20, codedHeight: 12 };
  const cut = held(size);
  (await pixels.of(cut))();
  expect(cut.copyTo.mock.calls[0][1]).toEqual({ rect });
  expect(cut.allocationSize).toHaveBeenCalledWith({ rect });
  expect(JSON.parse(reads.off_the_last.mock.calls[0][0])).toMatchObject({ size: [rect.width, rect.height], shown });
});

test("four bytes for a pixel are copied as they are, and only what is shown", async () => {
  const { pixels, reads } = reader(), seen = { x: 3, y: 1, width: 5, height: 2 };
  const made = (n: number) => held({ n, format: "BGRA", displayWidth: 5, displayHeight: 2, visibleRect: seen, codedWidth: 20, codedHeight: 12, colorSpace: { ...KNOWN, matrix: "rgb", fullRange: true } });
  for (let n = 0; n < 3; n += 1) (await pixels.of(made(n)))();
  expect(pixels.way).toBe("own");
  const next = made(3);
  (await pixels.of(next))();
  expect(next.copyTo.mock.calls[0][1]).toEqual({ rect: seen });
  expect(reads.off_the_last).toHaveBeenCalledTimes(3); // there is no colour to smooth
  expect(JSON.parse(reads.as_it_is.mock.calls[0][0])).toMatchObject({ format: "BGRA", shown: [0, 0, 5, 2], full: true });
});

test("a copy as it is that fails, or comes late, is drawn", async () => {
  const { pixels, reads, grow, kept } = comparing("[9, 9]", "[0, 0]");
  for (let n = 0; n < 3; n += 1) (await pixels.of(held({ n })))();
  const grows = held({ n: 4 });
  grows.copyTo.mockImplementation(async () => (grow(), []));
  expect((await pixels.of(grows))()).toBe(`drawn ${right(4)}`);
  expect([pixels.way, kept()]).toEqual(["own", []]);
  const bad = held({ n: 5 });
  bad.copyTo.mockImplementation(async () => { throw new Error("a made-up reason"); });
  expect((await pixels.of(bad))()).toBe(`drawn ${right(5)}`);
  expect([pixels.way, reads.as_it_is.mock.calls.length]).toEqual(["plain", 0]);
});

test("where a copy as it is fails from the start, the other ways are tried", async () => {
  const { pixels, read } = reader(), broken = () => { throw new Error("a made-up reason"); };
  const picture = held();
  picture.allocationSize.mockImplementation(broken);
  expect(await read(picture)).toBe(right(0));
  for (let n = 0; n < 3; n += 1) await read(frame({ n, colorSpace: KNOWN }));
  expect(pixels.way).toBe("copy");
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
