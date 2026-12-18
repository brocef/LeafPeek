import { describe, expect, it } from "vitest";
import { inTimeOrder, nearest, placePoints, scale, stepped, valueSpan, windowOf } from "../../src/parts/chart-geometry.js";
import { readPart } from "../../src/read/parts.js";
import type { ReadChart } from "../../src/read/types.js";

const chart = (fields: Record<string, unknown>) => readPart({ type: "chart", series: [], ...fields }) as ReadChart;
const BOX = { left: 0, top: 0, right: 100, bottom: 100 };

describe("chart geometry", () => {
  it("counts the chosen range back from end, or else from the latest time; a range with no seconds shows all", () => {
    const ranges = [{ text: "1 h", seconds: 3600 }, { text: "All" }];
    const points = [[1000, 1], [9000, 2]];
    expect(windowOf(chart({ series: [{ name: "a", points }], ranges }), 0)).toEqual({ start: 5400, end: 9000 });
    expect(windowOf(chart({ series: [{ name: "a", points }], ranges, end: 5000 }), 0)).toEqual({ start: 1400, end: 5000 });
    expect(windowOf(chart({ series: [{ name: "a", points }], ranges }), 1)).toEqual({ start: -Infinity, end: Infinity });
  });

  it("places only the window's points, and a point beyond the clip at the edge it passed", () => {
    const c = chart({ series: [{ name: "a", points: [[0, 5], [10, 50], [20, 500], [30, -40]] }], clip: { low: 0, high: 100 } });
    const { placed, values } = placePoints(c, { start: 5, end: 40 }, BOX);
    expect(placed.map((p) => p.time)).toEqual([10, 20, 30]);
    expect(values).toEqual({ low: 0, high: 100 });
    expect(placed.map((p) => p.clipped)).toEqual([null, "above", "below"]);
    expect(placed[1].y).toBe(0);
    expect(placed[2].y).toBe(100);
    expect(placed[1].value).toBe(500);
  });

  it("scales into the box, to the middle when the span is empty", () => {
    expect(scale(5, 0, 10, 0, 100)).toBe(50);
    expect(scale(5, 5, 5, 0, 100)).toBe(50);
    expect(valueSpan([], null)).toEqual({ low: 0, high: 1 });
  });

  it("finds the nearest point and steps through time order, held at the ends", () => {
    const c = chart({ series: [{ name: "a", points: [[0, 1], [20, 2]] }, { name: "b", points: [[10, 3]] }] });
    const ordered = inTimeOrder(placePoints(c, { start: -Infinity, end: Infinity }, BOX).placed);
    expect(ordered.map((p) => p.time)).toEqual([0, 10, 20]);
    expect(nearest(ordered, 60)?.time).toBe(10);
    expect(stepped(2, 1, 3)).toBe(2);
    expect(stepped(0, -1, 3)).toBe(0);
    expect(stepped(1, 1, 3)).toBe(2);
  });
});
