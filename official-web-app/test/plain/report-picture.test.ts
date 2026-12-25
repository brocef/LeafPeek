// The picture that a player can add to a problem (app/(player)/report-picture.ts), with a made-up reader.
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { PictureAnswer, PictureWish, TakenPicture } from "@leafpeek/web/reader";
import { boxBetween, canBeSent, largestFrame, pixelsOf, ReportPicture, type Box, type PictureState } from "../../app/(player)/report-picture.ts";

const COVERED = 120, REST = 200, HIDDEN = 7; // of the covered picture, of the rest of the game, and where LeafPeek covered a name in both
const flat = (width: number, height: number, grey: number) => new Uint8ClampedArray(4 * width * height).fill(grey).map((value, at) => (at % 4 === 3 ? 255 : value));

function taken(width = 40, height = 30, found = true): TakenPicture {
  const [covered, nearlyWhole] = [flat(width, height, COVERED), flat(width, height, REST)];
  for (const pixels of [covered, nearlyWhole]) for (let x = 0; x < 5; x += 1) pixels.set([HIDDEN, HIDDEN, HIDDEN, 255], 4 * (width * 2 + x)); // a name's place, at row 2
  return { taken: true, width, height, covered, nearlyWhole, found, view: null, look: null };
}

let asked: { wish: PictureWish; settle: (answer: PictureAnswer) => void; fail: (error: Error) => void }[];
let shares: boolean;
let picture: ReportPicture;
let told: boolean[]; // each time that the player was told of a picture, with a sound or without
beforeEach(() => {
  vi.useFakeTimers();
  [asked, shares, told] = [[], true, []];
  picture = new ReportPicture({ sharing: () => shares, takePicture: (wish) => new Promise((settle, fail) => void asked.push({ wish, settle, fail })), tellTaken: (sound) => void told.push(sound), png: async (shown) => new Blob([pixelsOf(shown)]) });
});
afterEach(() => void vi.useRealTimers());

const shown = () => picture.current() as Extract<PictureState, { step: "taken" }>;
/** The places at which a picture has this grey, as "x,y". */
const places = (pixels: Uint8ClampedArray, width: number, grey: number) => new Set(Array.from({ length: pixels.length / 4 }, (_, at) => at).filter((at) => pixels[4 * at] === grey).map((at) => `${at % width},${Math.floor(at / width)}`));
const inBox = (...[x, y, across, down]: Box) => new Set(Array.from({ length: across * down }, (_, at) => `${x + (at % across)},${y + Math.floor(at / across)}`));
async function take(answer: PictureAnswer) {
  const over = picture.take({ seconds: 0, sound: true });
  asked.at(-1)!.settle(answer);
  await over;
}

describe("the countdown", () => {
  it("is the reader's, and the page only draws it", async () => {
    const over = picture.take({ seconds: 3, sound: true });
    expect(asked[0]!.wish.after).toBe(3);
    const left = [];
    for (let passed = 0; passed < 4; passed += 1) { left.push(picture.current()); await vi.advanceTimersByTimeAsync(1000); }
    expect(left).toEqual([3, 2, 1, 0].map((left) => ({ step: "counts", left })));
    asked[0]!.settle(taken());
    await over;
    expect(picture.current()).toMatchObject({ step: "taken", frame: null, covers: [], adds: false });
    expect(vi.getTimerCount()).toBe(0);
    expect(told).toEqual([true]);
  });

  it("tells the player of a picture without a sound when they do not want one, and of none at all when there is none", async () => {
    const over = picture.take({ seconds: 0, sound: false });
    asked[0]!.settle(taken());
    await over;
    await take({ taken: false, why: "none" });
    expect(told).toEqual([false]);
  });

  it("begins when the player has asked for it, and ends when they leave the page", async () => {
    expect(picture.current()).toEqual({ step: "closed" });
    picture.open();
    expect(picture.current()).toEqual({ step: "asks", wrong: null });
    void picture.take({ seconds: 5, sound: true });
    picture.open(); // changes nothing now
    expect(picture.current()).toMatchObject({ step: "counts" });
    picture.drop();
    expect([asked[0]!.wish.signal!.aborted, picture.current(), vi.getTimerCount()]).toEqual([true, { step: "closed" }, 0]);
  });

  it.each([[-1, 0], [31, 30], [2.4, 2], [Number.NaN, 5]])("of %d seconds is one of %d", async (seconds, after) => {
    void picture.take({ seconds: seconds, sound: true });
    expect(asked[0]!.wish.after).toBe(after);
  });

  it("does not begin while nothing is shared", async () => {
    shares = false;
    await picture.take({ seconds: 0, sound: true });
    expect([picture.current(), asked.length]).toEqual([{ step: "asks", wrong: "nothing shared" }, 0]);
  });

  it.each([["not a window", "not a window"], ["share over", "share over"], ["none", "none"], ["late", "no answer"], ["not running", "no answer"], ["cancelled", "no answer"]] as const)("ends without a picture: %s", async (why, wrong) => {
    await take({ taken: false, why });
    expect(picture.current()).toEqual({ step: "asks", wrong });
  });

  it("ends without a picture when the reader breaks", async () => {
    const over = picture.take({ seconds: 0, sound: true });
    asked[0]!.fail(new Error("it broke"));
    await over;
    expect(picture.current()).toEqual({ step: "asks", wrong: "no answer" });
  });

  it("that was cancelled gives none, also when its picture was on its way", async () => {
    const over = picture.take({ seconds: 5, sound: true });
    picture.cancel();
    expect([asked[0]!.wish.signal!.aborted, picture.current(), vi.getTimerCount()]).toEqual([true, { step: "asks", wrong: null }, 0]);
    asked[0]!.settle(taken());
    await over;
    expect(picture.current()).toEqual({ step: "asks", wrong: null });
  });

  it("that a second one follows gives none", async () => {
    const first = picture.take({ seconds: 5, sound: true }), second = picture.take({ seconds: 1, sound: true });
    asked[0]!.settle(taken(10, 10));
    await first;
    expect(picture.current()).toMatchObject({ step: "counts" });
    asked[1]!.settle(taken(20, 10));
    await second;
    expect(shown().picture.width).toBe(20);
  });
});

describe("the picture", () => {
  it("is the covered one, until the player adds a part", async () => {
    await take(taken());
    expect(pixelsOf(shown())).toEqual(shown().picture.covered);
    picture.add(true);
    expect([pixelsOf(shown()), canBeSent(shown())]).toEqual([shown().picture.nearlyWhole, false]); // looked at, and never sent like that
    picture.add(false);
    expect([pixelsOf(shown()), canBeSent(shown())]).toEqual([shown().picture.covered, true]);
  });

  it("gets only what is inside the frame, without the names that LeafPeek knows, and one frame at a time", async () => {
    await take(taken());
    for (const [from, to, box] of [[[3, 1], [8, 6], [3, 1, 6, 6]], [[30, 20], [20, 25], [20, 20, 11, 6]]] as const) {
      picture.add(true);
      picture.draw(from, to);
      const pixels = pixelsOf(shown()), name = inBox(0, 2, 5, 1);
      expect(shown()).toMatchObject({ frame: box, adds: false });
      expect(places(pixels, 40, REST)).toEqual(new Set([...inBox(...(box as Box))].filter((place) => !name.has(place))));
      expect(places(pixels, 40, HIDDEN)).toEqual(name);
    }
  });

  it("is covered where the player draws, also over the frame, until they take the last cover away", async () => {
    await take(taken());
    picture.add(true);
    picture.draw([10, 10], [19, 19]);
    const before = pixelsOf(shown());
    picture.draw([15, 15], [12.7, 12.2]);
    picture.draw([0, 0], [39, 29]);
    expect(places(pixelsOf(shown()), 40, COVERED).size).toBe(40 * 30);
    picture.undo();
    expect(places(pixelsOf(shown()), 40, REST)).toEqual(new Set([...inBox(10, 10, 10, 10)].filter((place) => !inBox(12, 12, 4, 4).has(place))));
    picture.add(true); // a cover holds here too, and over the next frame
    expect(places(pixelsOf(shown()), 40, COVERED)).toEqual(inBox(12, 12, 4, 4));
    picture.draw([10, 10], [19, 19]);
    picture.undo();
    expect(pixelsOf(shown())).toEqual(before);
    picture.undo();
    expect(pixelsOf(shown())).toEqual(before);
  });

  it("of which LeafPeek knew nothing begins with the frame, and cannot be sent without one", async () => {
    await take(taken(40, 30, false));
    expect([shown().adds, canBeSent(shown())]).toEqual([true, false]);
    picture.add(false);
    expect(canBeSent(shown())).toBe(false);
    picture.add(true);
    picture.draw([1, 10], [5, 12]);
    expect(canBeSent(shown())).toBe(true);
  });

  it.each([[1439, [600, 400]], [1440, [1200, 800]]])("%i pixels high gets a frame of %j at most", async (height, most) => {
    await take({ ...taken(), width: 2560, height });
    picture.add(true);
    picture.draw([0, 0], [2559, height - 1]);
    expect(shown().frame).toEqual([0, 0, ...most]);
  });

  it("as a file holds what the page shows; there is none without a picture, while a part is chosen, or when LeafPeek knew nothing and there is no frame", async () => {
    const bytes = async () => { const file = await picture.file(); return file && new Uint8ClampedArray(await file.arrayBuffer()); };
    expect(await bytes()).toBeNull();
    await take(taken());
    picture.draw([3, 3], [6, 6]);
    expect(await bytes()).toEqual(pixelsOf(shown()));
    picture.add(true);
    expect(await bytes()).toBeNull();
    await take(taken(40, 30, false));
    picture.add(false);
    expect(await bytes()).toBeNull();
    picture.drop();
    expect(await bytes()).toBeNull();
  });

  it("does not change the reader's own pixels", async () => {
    const given = taken(), before = [given.covered, given.nearlyWhole].map((pixels) => pixels.slice());
    await take(given);
    picture.draw([0, 0], [39, 29]);
    pixelsOf(shown());
    picture.add(true);
    pixelsOf(shown());
    expect([given.covered, given.nearlyWhole]).toEqual(before);
  });

  it("is gone when it is dropped, and when another is taken", async () => {
    for (const end of [() => picture.drop(), () => void picture.take({ seconds: 9, sound: true })]) {
      await take(taken());
      end();
      expect(picture.current()).not.toHaveProperty("picture");
    }
  });
});

describe("a frame", () => {
  it("is as large as the widest panel needs, at double size and in a lower window", () => {
    expect([largestFrame(1440), largestFrame(1439)]).toEqual([[1200, 800], [600, 400]]);
    const [bar, height] = [557, 1440];
    expect(boxBetween([10, 1300], [10 + 2 * bar - 1, 1379], { width: 2560, height }, largestFrame(height))).toEqual([10, 1300, 2 * bar, 80]);
  });

  it("begins where the player began, whichever way they draw, and ends at its largest and at the picture's edge", () => {
    const size = { width: 2560, height: 1440 };
    expect(boxBetween([100, 100], [2000, 1400], size, [1200, 800])).toEqual([100, 100, 1200, 800]);
    expect(boxBetween([2000, 1400], [100, 100], size, [1200, 800])).toEqual([801, 601, 1200, 800]);
    expect(boxBetween([-5, 1430], [20, 9999], size)).toEqual([0, 1430, 21, 10]);
    expect(boxBetween([2570, 0], [2559, 0], size)).toEqual([2559, 0, 1, 1]);
    expect(boxBetween([5, 5], [5, 5], size)).toEqual([5, 5, 1, 1]);
  });
});
