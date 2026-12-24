// Whether a reader that says nothing is told (app/(player)/quiet.ts), with made-up times.
import { describe, expect, it } from "vitest";
import { Quiet } from "../../app/(player)/quiet.ts";

/** What each look says, for looks at these seconds with a reader that spoke last at `spoke`. */
const looks = (quiet: Quiet, at: number[], spoke = 0) => at.map((second) => quiet.look(second * 1000, (second - spoke) * 1000));
const upTo = (from: number, to: number) => Array.from({ length: to - from + 1 }, (_, nth) => from + nth);

describe("a silence", () => {
  it("is told from 20 seconds on, for as long as it lasts, and no more once the reader speaks", () => {
    const quiet = new Quiet(0);
    expect(looks(quiet, upTo(1, 19))).not.toContain(true);
    expect(looks(quiet, upTo(20, 60))).not.toContain(false);
    expect(looks(quiet, [61], 60.5)).toEqual([false]);
  });

  it("in which the page itself stood still is told only after 3 more looks, and not at all when the reader speaks before", () => {
    const [stuck, healthy] = [new Quiet(0), new Quiet(0)];
    looks(stuck, [1, 2, 3]);
    looks(healthy, [1, 2, 3], 1);
    expect(looks(stuck, [63, 64, 65, 66, 67])).toEqual([false, false, false, true, true]);
    expect([...looks(healthy, [63, 64], 3), ...looks(healthy, [65, 66, 67, 68], 64.5)]).not.toContain(true);
  });

  it("in which the computer slept before the first look is told only after 3 more looks too", () => {
    expect(looks(new Quiet(0), [60, 61, 62, 63])).toEqual([false, false, false, true]);
  });

  it("is not told while the browser holds the page's clock back, as in a hidden tab", () => {
    expect(looks(new Quiet(0), [1, 61, 121, 181, 241])).not.toContain(true);
  });

  it("is not hidden by looks that come a little late", () => {
    expect(looks(new Quiet(0), [1, 2.9, 4.8, 20.5 - 14, 8, 9.9, 11.8, 13.7, 15.6, 17.5, 19.4, 21.3]).at(-1)).toBe(true);
  });
});
