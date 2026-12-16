// @vitest-environment node
// Every part draws with react-dom/server in Node's own environment, with no DOM, as a server page would draw it.
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Value } from "../src/parts/Value.js";
import { readValue } from "../src/read/values.js";
import { PARTS } from "../src/read/parts.js";
import { partsElement, within } from "./helpers.js";

describe("drawing on a server", () => {
  it("has no DOM", () => {
    expect(typeof window).toBe("undefined");
    expect(typeof document).toBe("undefined");
  });

  it("draws a value", () => {
    const html = renderToString(within(<Value value={readValue({ price: 1380000, tone: "good" })} />));
    expect(html).toContain("1.38M");
    expect(html).toContain("✓");
  });

  const parts: [string, unknown, string][] = [
    ["row", { type: "row", pieces: [{ text: "Kills  12" }], mono: true }, "Kills  12"],
    ["pairs", { type: "pairs", pairs: [{ label: "Map", value: "Henesys" }] }, "Henesys"],
    ["stat", { type: "stat", label: "EXP", value: { number: 1234 } }, "1,234"],
    ["progress", { type: "progress", label: "Level", fraction: 0.5, text: "50%" }, "50%"],
    ["notice", { type: "notice", tone: "bad", text: "Lost" }, "Lost"],
    ["section", { type: "section", title: "More", parts: [{ type: "row", pieces: [{ text: "inside" }] }] }, "inside"],
    ["chips", { type: "chips", choices: [{ id: "a", text: "All", count: 3 }], chosen: "a" }, "aria-pressed=\"true\""],
    ["input", { type: "input", id: "q", button: "Search", value: "Hat" }, "value=\"Hat\""],
    ["table", { type: "table", id: "t", columns: ["Item"], rows: [{ cells: ["Hat"] }], total: 3, offset: 0 }, "1–1 of 3"],
    ["chart", { type: "chart", series: [{ name: "Sold", tone: "good", points: [[0, 1], [60, 2]] }] }, "Sold"],
  ];
  it("draws one of each of the ten types", () => {
    expect(new Set(parts.map(([type]) => type))).toEqual(new Set(PARTS));
  });

  for (const [type, part, shown] of parts) {
    it(`draws a ${type}`, () => {
      expect(renderToString(partsElement([part]))).toContain(shown);
    });
  }
});
