// @vitest-environment node
// What is left out for an overlay that is older than the page. Version 2 is made up here and handed in as data: `older.ts` knows nothing of it.
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { ELEMENTS, type Elements } from "../../src/overlay/elements.js";
import { older } from "../../src/overlay/older.js";

const VERSION_2: Elements = structuredClone(ELEMENTS);
VERSION_2.version = 2;
VERSION_2.words.tones.shining = 2;
VERSION_2.words.chart_kinds.share = 2;
VERSION_2.top.fades = { since: 2 };
VERSION_2.parts.gauge = { since: 2, fields: { value: { since: 2, needed: true } } };
VERSION_2.parts.row.fields!.indent = { since: 2 };
VERSION_2.parts.chart.fields!.kind.needed = true;
VERSION_2.shapes.circle = { since: 2, fields: { x: { since: 2, needed: true } } };
VERSION_2.shapes.label.fields!.shadow = { since: 2 };
VERSION_2.objects.value.fields!.distance = { since: 2, needed: true };
VERSION_2.objects.value.fields!.underlined = { since: 2 };
VERSION_2.objects.piece.either!.push("icon_piece");
VERSION_2.objects.icon_piece = { since: 2, fields: { icon: { since: 2, needed: true } } };
VERSION_2.objects.text_piece.fields!.bold = { since: 2 };

const NEWER = { type: "notice", text: "Needs a newer overlay", tone: "unknown" };
const view = (panel: unknown, shapes: unknown = []) => ({ elements: 2, scale: 1, picture: null, plugins: [{ name: "tracker", title: "Tracker", panel, shapes }] });
const drawn = (panel: unknown, shapes?: unknown, known = 1, described = VERSION_2) => {
  const { elements, plugins } = older(view(panel, shapes), known, described) as ReturnType<typeof view>;
  expect(elements).toBe(known);
  return plugins[0];
};
/** What becomes of one part, of one shape. */
const part = (one: unknown, described = VERSION_2) => (drawn([one], [], 1, described).panel as unknown[])[0];
const shape = (one: unknown) => (drawn([], [one]).shapes as unknown[])[0];

describe("for an overlay of version 1, a page of version 2", () => {
  it("puts the notice in the place of a new part, at every depth, with the groups it belongs to", () => {
    const gauge = { type: "gauge", value: 5 }, row = { type: "row", pieces: [{ text: "a" }] };
    expect(drawn([row, { ...gauge, when: { details: true }, fades: true }, row]).panel).toEqual([row, { ...NEWER, when: { details: true } }, row]);
    expect(part({ type: "section", title: "S", parts: [row, gauge, { type: "section", title: "T", parts: [gauge] }] }))
      .toEqual({ type: "section", title: "S", parts: [row, NEWER, { type: "section", title: "T", parts: [NEWER] }] });
    expect(part({ type: "table", columns: ["A"], rows: [{ cells: ["a"], detail: [gauge] }] })).toEqual({ type: "table", columns: ["A"], rows: [{ cells: ["a"], detail: [NEWER] }] });
  });

  it("leaves out a new field, also at the top and deep inside", () => {
    expect(part({ type: "row", pieces: [{ text: "a", bold: true }], indent: 2, fades: true, when: { details: true } })).toEqual({ type: "row", pieces: [{ text: "a" }], when: { details: true } });
    expect(part({ type: "stat", label: "L", value: { number: 5, underlined: true } })).toEqual({ type: "stat", label: "L", value: { number: 5 } });
    expect(shape({ shape: "label", x: 1, y: 2, text: "a", shadow: 3, when: { details: true } })).toEqual({ shape: "label", x: 1, y: 2, text: "a", when: { details: true } });
  });

  it("leaves out a new word with its field, so that what is usual counts", () => {
    expect(part({ type: "row", pieces: [], tone: "shining", mark: "up" })).toEqual({ type: "row", pieces: [], mark: "up" });
    expect(shape({ shape: "outline", x: 1, y: 2, width: 3, height: 4, tone: "shining" })).toEqual({ shape: "outline", x: 1, y: 2, width: 3, height: 4 });
  });

  it("leaves out a new shape", () => {
    const line = { shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 };
    expect(drawn([], [{ shape: "circle", x: 1 }, line]).shapes).toEqual([line]);
  });

  it("puts the notice also where a part would say something wrong or nothing without what is new", () => {
    expect(part({ type: "row", pieces: [{ text: "costs" }, { icon: 5 }] })).toEqual(NEWER);
    expect(part({ type: "stat", label: "L", value: { distance: 5, unit: "m" } })).toEqual(NEWER);
    expect(part({ type: "table", columns: ["A", "B"], rows: [{ cells: ["a", { distance: 5 }] }] })).toEqual(NEWER);
    expect(part({ type: "chart", kind: "share", series: [] })).toEqual(NEWER);
  });

  it("changes nothing for an overlay of version 2 or later, and never what it was given", () => {
    const given = view([{ type: "gauge", value: 5 }], [{ shape: "circle", x: 1 }]), before = structuredClone(given);
    for (const known of [2, 3]) expect(older(given, known, VERSION_2)).toBe(given);
    older(given, 1, VERSION_2);
    expect(given).toEqual(before);
  });
});

describe("a view of a host that is newer than this page", () => {
  it("loses what this page's list does not name", () => {
    expect(part({ type: "gauge", value: 5 }, ELEMENTS)).toEqual(NEWER);
    expect(part({ type: "row", pieces: [{ text: "a" }], indent: 2, tone: "shining" }, ELEMENTS)).toEqual({ type: "row", pieces: [{ text: "a" }] });
    expect(part({ type: "stat", label: "L", value: { distance: 5, unit: "m" } }, ELEMENTS)).toEqual(NEWER); // the value has no figure any more
    expect(part({ type: "toString" }, ELEMENTS)).toEqual(NEWER);
  });
});

describe("what version 1 has", () => {
  const cases: { name: string; view: { panel?: unknown[]; shapes?: unknown[] } }[] = JSON.parse(readFileSync(new URL("../../../../tests/ui_parts/valid.json", import.meta.url), "utf8")).cases;

  it("stays as it is, every case of it, also what the core alone puts there", () => {
    expect(cases.length).toBeGreaterThan(20);
    for (const { name, view: { panel = [], shapes = [] } } of cases) {
      const found = drawn(panel, shapes);
      expect([found.panel, found.shapes], name).toEqual([panel, shapes]);
    }
  });

  it("stays, whatever is no drawing at all", () => {
    for (const odd of [undefined, null, 5, "a", {}, [null, 5, "a", [], {}]]) {
      const { plugins } = older({ elements: 2, plugins: [{ panel: odd, shapes: odd }, { name: "a" }] }, 1, VERSION_2);
      expect(plugins).toEqual([{ panel: odd, shapes: odd }, { name: "a" }]);
    }
    for (const plugins of [undefined, null, 5, [null, 5]]) expect(older({ elements: 2, plugins }, 1, VERSION_2)).toEqual({ elements: 1, plugins });
  });
});
