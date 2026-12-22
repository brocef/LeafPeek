import { describe, expect, it } from "vitest";
import { NAME_HEIGHT, byValue, piecesOf, placeNames } from "../../src/parts/chart-names.js";

const reference = (name: string, value: number, tone = "neutral") => ({ name, value, tone: tone as "neutral" });
const text = (...names: string[]) => piecesOf(names.map((name) => reference(name, 1))).map((p) => p.text).join("");

describe("a chart's names", () => {
  it("leaves names where their lines are when there is room for all", () => {
    expect(placeNames([12, 100, 188], 200)).toEqual([12, 100, 188]);
    expect(placeNames([], 200)).toEqual([]);
  });

  it("moves close names apart evenly, round the middle of their lines", () => {
    expect(placeNames([100, 100], 200)).toEqual([100 - NAME_HEIGHT / 2, 100 + NAME_HEIGHT / 2]);
    expect(placeNames([20, 99, 100, 101], 200)).toEqual([20, 100 - NAME_HEIGHT, 100, 100 + NAME_HEIGHT]);
  });

  it("never lets names overlap, change their order or leave the chart, whatever the lines' heights", () => {
    let seed = 7;
    const random = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    for (let round = 0; round < 500; round += 1) {
      const count = 1 + Math.floor(random() * 10); // 10 names of 19 are all that 200 holds
      const heights = Array.from({ length: count }, () => 12 + (random() < 0.5 ? random() * 176 : random() * 4)).sort((a, b) => a - b);
      const placed = placeNames(heights, 200);
      expect(placed[0]).toBeGreaterThanOrEqual(NAME_HEIGHT / 2 - 1e-6);
      expect(placed[count - 1]).toBeLessThanOrEqual(200 - NAME_HEIGHT / 2 + 1e-6);
      for (let i = 1; i < count; i += 1) expect(placed[i] - placed[i - 1]).toBeGreaterThanOrEqual(NAME_HEIGHT - 1e-6);
    }
  });

  it("puts the lines of one value together, the highest first", () => {
    const found = byValue([reference("Lowest", 5), reference("Highest", 9), reference("Usual", 5)]);
    expect(found.map((group) => group.map((r) => r.name))).toEqual([["Highest"], ["Lowest", "Usual"]]);
  });

  it("says every name of a value, and a figure they all end in once", () => {
    expect(text("Highest 45.82", "Lowest 45.82")).toBe("Highest and Lowest 45.82");
    expect(text("Highest 1.20K", "Usual 1.20K", "Lowest 1.20K")).toBe("Highest, Usual and Lowest 1.20K");
    expect(text("Shop", "Floor")).toBe("Shop and Floor");
    expect(text("My shop", "The shop")).toBe("My shop and The shop");
    expect(text("45.82", "Lowest 45.82")).toBe("45.82 and Lowest 45.82");
    expect(text("Shop 5", "Shop 5")).toBe("Shop 5");
    expect(text("Shop 5")).toBe("Shop 5");
  });

  it("keeps each name's own tone, and colours the rest only where all share one", () => {
    expect(piecesOf([reference("High 5", 5, "good"), reference("Low 5", 5, "bad")]))
      .toEqual([{ text: "High", tone: "good" }, { text: " and ", tone: "neutral" }, { text: "Low", tone: "bad" }, { text: " 5", tone: "neutral" }]);
    expect(piecesOf([reference("High 5", 5, "good"), reference("Low 5", 5, "good")])).toEqual([{ text: "High and Low 5", tone: "good" }]);
  });
});
