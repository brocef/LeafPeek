// The grid groups of a plugin's page (the parent spec's "Laying out a plugin's parts").
import { describe, expect, it } from "vitest";
import { groups } from "../../src/pages/layout.js";
import { read } from "../../src/read/read.js";

const parts = (...panel: unknown[]) => read({ panel }).panel;
const stat = { type: "stat", label: "x", value: 1 };
const row = { type: "row", pieces: [{ text: "r" }] };
const notice = { type: "notice", text: "n" };
const table = { type: "table", columns: ["a"], rows: [] };
const shape = (panel: unknown[]) => groups(parts(...panel)).map((g) => [g.kind, g.width, g.start, g.parts.length]);

describe("groups", () => {
  it("puts a run of stats in tiles of 3 columns each", () => {
    expect(shape([stat, stat, stat, stat, stat])).toEqual([["tiles", 3, 0, 5]]);
  });

  it("puts a notice alone as a banner, between two runs of rows", () => {
    expect(shape([row, row, notice, row])).toEqual([["card", 12, 0, 2], ["banner", 12, 2, 1], ["card", 12, 3, 1]]);
  });

  it("gives a section 12 columns when it holds a table or a chart at any depth, otherwise 6", () => {
    const nested = { type: "section", title: "outer", parts: [{ type: "section", title: "inner", parts: [table] }] };
    const chart = { type: "section", title: "c", parts: [{ type: "chart", series: [] }] };
    const plain = { type: "section", title: "p", parts: [row] };
    expect(shape([nested, chart, plain])).toEqual([["section", 12, 0, 1], ["section", 12, 1, 1], ["section", 6, 2, 1]]);
  });

  it("gives each group its first part's place among the top-level parts", () => {
    const section = { type: "section", title: "s", parts: [row] };
    expect(shape([stat, stat, stat, section, row, table, stat])).toEqual([
      ["tiles", 3, 0, 3], ["section", 6, 3, 1], ["card", 12, 4, 2], ["tiles", 3, 6, 1],
    ]);
  });

  it("gives no group for no parts", () => {
    expect(groups([])).toEqual([]);
  });
});
