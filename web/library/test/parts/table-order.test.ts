import { describe, expect, it } from "vitest";
import { clickedSort, compareCells, earlierOffset, laterOffset, pageSize, pagerText, sortRows } from "../../src/parts/table-order.js";
import { readValue } from "../../src/read/values.js";

const row = (cell: unknown, id: string) => ({ cells: [readValue(cell)], id, detail: [], tone: "neutral" as const });
const ids = (rows: { id: string | null }[]) => rows.map((r) => r.id);

describe("sorting a table", () => {
  const rows = [row("pear", "a"), row({ number: 10 }, "b"), row("", "c"), row({ price: 5 }, "d"), row("apple", "e"),
    row({ price_range: [7, 100] }, "f"), row({ time: 1 }, "g"), row({ number: 10 }, "h")];

  it("puts figures first by their figure (a range by its low end), then text, then empty cells, keeping equal ones in order", () => {
    expect(ids(sortRows(rows, { column: 0, descending: false }))).toEqual(["g", "d", "f", "b", "h", "e", "a", "c"]);
  });

  it("reverses each group when descending, still with empty cells last and equal ones in the order sent", () => {
    expect(ids(sortRows(rows, { column: 0, descending: true }))).toEqual(["b", "h", "f", "d", "g", "a", "e", "c"]);
  });

  it("leaves the rows as sent with no sort, and does not change the list it is given", () => {
    expect(sortRows(rows, null)).toBe(rows);
    sortRows(rows, { column: 0, descending: false });
    expect(ids(rows)).toEqual(["a", "b", "c", "d", "e", "f", "g", "h"]);
  });

  it("compares a number before text", () => {
    expect(compareCells(readValue({ number: 999 }), readValue("a"))).toBeLessThan(0);
  });

  it("sorts by a header, then the other way on a second click of the same one", () => {
    expect(clickedSort(null, 2)).toEqual({ column: 2, descending: false });
    expect(clickedSort({ column: 2, descending: false }, 2)).toEqual({ column: 2, descending: true });
    expect(clickedSort({ column: 2, descending: true }, 1)).toEqual({ column: 1, descending: false });
  });
});

describe("the pager", () => {
  it("writes the rows shown and the total with separators", () => {
    expect(pagerText(50, 50, 1240)).toBe("51–100 of 1,240");
    expect(pagerText(1200, 40, 1240)).toBe("1,201–1,240 of 1,240");
    expect(pagerText(0, 0, 0)).toBe("0 of 0");
  });

  it("steps Earlier by the largest page seen, never below 0, and Later to just after the last row shown", () => {
    const size = pageSize(pageSize(0, 50), 40);
    expect(size).toBe(50);
    expect(earlierOffset(1200, size)).toBe(1150);
    expect(laterOffset(50, 50)).toBe(100);
    expect(laterOffset(0, 10)).toBe(10);
    expect(earlierOffset(30, size)).toBe(0);
  });
});
