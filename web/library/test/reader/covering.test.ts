// @vitest-environment node
import { describe, expect, it } from "vitest";
import { cover } from "../../src/reader/covering.js";

const COVER = [120, 121, 122, 255];

/** A picture in which each pixel says where it is. */
const picture = (width: number, height: number) => new Uint8ClampedArray(Array.from({ length: width * height }, (_, n) => [n % width, Math.floor(n / width), 7, 255]).flat());
const shows = (pixels: Uint8ClampedArray, width: number) =>
  Array.from({ length: pixels.length / 4 }, (_, n) => {
    const pixel = [...pixels.subarray(4 * n, 4 * n + 4)];
    return pixel.join() === COVER.join() ? "." : pixel.join() === [n % width, Math.floor(n / width), 7, 255].join() ? "o" : "?";
  }).join("").match(new RegExp(`.{${width}}`, "g"));

describe("cover", () => {
  it("shows only the parts that may be shown, and covers what holds names last in both pictures", () => {
    const made = cover(picture(6, 5), 6, 5, { shown: [[0, 0, 3, 3], [4, 4, 2, 1]], hidden: [[2, 1, 2, 2], [5, 4, 1, 1]], cover: [120, 121, 122] });
    expect(shows(made.covered, 6)).toEqual(["ooo...", "oo....", "oo....", "......", "....o."]);
    expect(shows(made.nearlyWhole, 6)).toEqual(["oooooo", "oo..oo", "oo..oo", "oooooo", "ooooo."]);
    expect([made.width, made.height, made.found]).toEqual([6, 5, true]);
  });

  it("is one flat colour, and says so, when no part of it is known", () => {
    const made = cover(picture(3, 2), 3, 2, { shown: [], hidden: [], cover: [120, 121, 122] });
    expect([shows(made.covered, 3), shows(made.nearlyWhole, 3), made.found]).toEqual([["...", "..."], ["ooo", "ooo"], false]);
  });
});
