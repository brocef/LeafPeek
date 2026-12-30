// @vitest-environment node
// What is left out for an overlay that is older than the page. A whole made-up version 2 is in tests/node/older-overlay.test.mjs, since `cargo dev elements` writes its list. Here is what needs none: a view
// of a host that is newer than this page, whose new things the page's list does not name.
import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { older } from "../../src/overlay/older.js";

const NEWER = { type: "notice", text: "Needs a newer overlay", tone: "unknown" };
const view = (panel: unknown, shapes: unknown = []) => ({ elements: 2, scale: 1, picture: null, plugins: [{ name: "tracker", title: "Tracker", panel, shapes }] });
const drawn = (panel: unknown, shapes?: unknown) => {
  const { elements, plugins } = older(view(panel, shapes), 1) as ReturnType<typeof view>;
  expect(elements).toBe(1);
  return plugins[0];
};
const ROW = { type: "row", pieces: [{ text: "a" }] }, GAUGE = { type: "gauge", value: 5 };

describe("a view of a host that is newer than this page", () => {
  it("has the notice for each part with something that this page's list does not name, whatever it is", () => {
    for (const part of [GAUGE, { ...ROW, indent: 2 }, { ...ROW, tone: "shining" }, { type: "row", pieces: [{ text: "744K", about: true }] }, { type: "stat", label: "L", value: { distance: 5, unit: "m" } }, { type: "toString" }]) {
      expect(drawn([ROW, part, ROW]).panel, JSON.stringify(part)).toEqual([ROW, NEWER, ROW]);
    }
  });

  it("lacks each such shape whole", () => {
    const line = { shape: "line", x1: 1, y1: 2, x2: 3, y2: 4 };
    expect(drawn([], [{ shape: "circle", x: 1 }, line, { ...line, tone: "shining" }, { ...line, dashed: true }]).shapes).toEqual([line]);
  });

  it("has one notice for such parts beside each other, unless they are shown and hidden apart", () => {
    const a = { when: { a: true } }, b = { when: { a: false } };
    expect(drawn(Array(1500).fill(GAUGE)).panel).toEqual([NEWER]);
    expect(drawn([GAUGE, GAUGE, ROW, GAUGE]).panel).toEqual([NEWER, ROW, NEWER]);
    expect(drawn([{ ...GAUGE, ...a }, { ...GAUGE, ...a }, { ...GAUGE, ...b }, GAUGE]).panel).toEqual([{ ...NEWER, ...a }, { ...NEWER, ...b }, NEWER]);
  });

  it("has at most 20 notices in a panel, with those inside its parts, and keeps every part that the overlay knows", () => {
    const inTurn = Array.from({ length: 1500 }, (_, n) => ({ ...GAUGE, when: { a: n % 2 === 0 } })), notices = (parts: unknown) => JSON.stringify(parts).split(NEWER.text).length - 1;
    const alone = drawn([...inTurn, ROW]).panel as unknown[];
    expect([alone.length, notices(alone), alone.at(-1)]).toEqual([21, 20, ROW]);
    const section = (parts: unknown[], more = {}) => ({ type: "section", title: "S", parts, ...more });
    const inside = drawn([...Array(30).fill(section([GAUGE])), GAUGE, ROW]).panel as unknown[];
    expect([inside.length, notices(inside), inside.at(-1)]).toEqual([31, 20, ROW]);
    // Those inside a part that goes whole itself do not count
    expect(notices(drawn([section(inTurn, { indent: 2 }), ...Array(30).fill([ROW, GAUGE]).flat()]).panel)).toBe(20);
    // Each panel has its own
    const two = older({ elements: 2, plugins: [{ name: "a", panel: inTurn }, { name: "b", panel: inTurn }] }, 1).plugins as { panel: unknown }[];
    expect(two.map(({ panel }) => notices(panel))).toEqual([20, 20]);
  });

  it("names the parts that tell what does not read by their new places, and none that became the notice", () => {
    const teller = (plugin: string, at: unknown) => ({ now: [{ panel: "shop", unread: [{ short: "x", told_by: [{ plugin, at }] }] }] });
    const told = (plugin: string, at: unknown) => (older({ ...view([GAUGE, GAUGE, ROW, GAUGE, ROW]), ...teller(plugin, at) }, 1) as ReturnType<typeof teller>).now;
    expect(told("tracker", [[2], [4, 0], [3], [9]])).toEqual(teller("tracker", [[1], [3], [], []]).now);
    expect(told("another", [[2], [4]])).toEqual(teller("another", [[2], [4]]).now);
    for (const odd of [undefined, null, 5, {}, [5, null]]) expect(told("tracker", odd)).toEqual(teller("tracker", odd).now);
    for (const odd of [undefined, null, 5, [null, 5, {}, { unread: 5 }, { unread: [5, { told_by: [5] }] }]]) expect(older({ ...view([]), now: odd }, 1).now).toEqual(odd);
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
      const { plugins } = older({ elements: 2, plugins: [{ panel: odd, shapes: odd }, { name: "a" }] }, 1);
      expect(plugins).toEqual([{ panel: odd, shapes: odd }, { name: "a" }]);
    }
    for (const plugins of [undefined, null, 5, [null, 5]]) expect(older({ elements: 2, plugins }, 1)).toEqual({ elements: 1, plugins });
  });
});
