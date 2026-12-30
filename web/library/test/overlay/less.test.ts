// @vitest-environment node
import { describe, expect, it } from "vitest";
import { LARGEST, passed, viewMessage } from "../../src/overlay/less.js";
import { VIEW } from "./stand-ins.js";

const sent = (view: unknown, known: number | null = 1) => {
  const text = viewMessage(view, known);
  return text === null ? null : JSON.parse(text);
};

describe("what goes to the overlay", () => {
  it("lacks what the overlay does not draw, and keeps all else, also what nobody knows yet", () => {
    const plugin = { name: "tracker", on: true, shapes: [{ type: "line" }], panel: [], groups: [], own_page: false, later: 1 };
    const kept = { ...VIEW, areas: {}, reading: {}, notices: [], icons: null, text_size: null, earlier: {}, later: { values: 1, settings: 2 } };
    const whole = { ...kept, values: { character_name: { value: "Somebody" } }, declarations: {}, settings: {}, unsaved: {}, plugins: [{ ...plugin, data: {}, settings: {}, web_panel: [] }, "odd"] };
    const before = structuredClone(whole);
    expect(sent(whole)).toEqual({ type: "view", view: { ...kept, plugins: [plugin, "odd"] } });
    expect(whole).toEqual(before);
  });

  it("fits, or is not sent", () => {
    const plugins = (count: number) => Array.from({ length: count }, () => ({}));
    for (const right of [{ scale: 0.25 }, { scale: 16 }, { picture: null }, { picture: undefined }, { picture: [1, 16_384] }, { plugins: plugins(200) }]) expect(sent({ ...VIEW, ...right })).not.toBeNull();
    for (const wrong of [{ scale: 0.2 }, { scale: 17 }, { scale: "2" }, { scale: NaN }, { scale: undefined }, { picture: [0, 5] }, { picture: [5, 16_385] }, { picture: [5] }, { picture: [5, 5, 5] }, { picture: "ab" },
      { plugins: plugins(201) }, { plugins: undefined }, { plugins: {} }]) expect(sent({ ...VIEW, ...wrong })).toBeNull();
    for (const none of [null, undefined, [], "view", 5]) expect(sent(none)).toBeNull();
  });

  it("holds to an overlay with a number what that overlay knows, and to one without what the first description has", () => {
    const later = { type: "later part" }, view = { ...VIEW, elements: 3, plugins: [{ name: "tracker", from: "leafpeek", panel: [later], shapes: [] }] };
    const parts = (known: number | null) => { const { elements, plugins } = sent(view, known).view; return [elements, plugins[0].panel[0].type]; };
    expect([parts(3), parts(4), parts(2), parts(null)]).toEqual([[3, "later part"], [3, "later part"], [2, "notice"], [1, "notice"]]);
    // A view of version 1, or of a host that says no version, goes to every overlay as it is
    for (const known of [null, 1, 2]) for (const old of [{ ...VIEW, elements: 1, plugins: [{ ...VIEW.plugins[0], from: "leafpeek" }] }, VIEW]) expect(sent(old, known).view).toEqual(old);
  });

  it("holds no plugin from a file for an overlay without a number, nor what the view says of it elsewhere", () => {
    const own = { name: "tracker", title: "Tracker", from: "leafpeek", panel: [], shapes: [] }, stranger = { ...own, name: "market_analyzer", title: "Market Analyzer", from: "file" };
    const told = (plugins: string[]) => [{ panel: "shop", unread: [{ short: "a price", told_by: plugins.map((plugin) => ({ plugin, at: [[0]] })) }, { short: "a name" }] }, "odd"];
    const earlier = { core: { text_size: 1.2 }, tracker: { shown: false } };
    const view = { ...VIEW, elements: 1, plugins: [stranger, own, "odd"], silent: ["market_analyzer", "tracker"], now: told(["market_analyzer", "tracker"]), earlier: { ...earlier, market_analyzer: { shown: true } } };
    const before = structuredClone(view);
    expect(sent(view, null).view).toEqual({ ...view, plugins: [own, "odd"], silent: ["tracker"], now: told(["tracker"]), earlier });
    expect(viewMessage(view, null)).not.toMatch(/market.?analyzer/i);
    expect(sent(view, 1).view).toEqual(view);
    expect(view).toEqual(before);
    // What is not said to be LeafPeek's counts as from a file, but in a view of 0.4.0, which says nothing of it and no number
    const names = (from: unknown, elements?: number) => sent({ ...VIEW, elements, plugins: [{ ...own, from }] }, null).view.plugins.length;
    expect([names(undefined, 1), names("elsewhere", 1), names("file"), names(undefined), names("leafpeek", 1)]).toEqual([0, 0, 0, 1, 1]);
  });

  it("is never larger than the overlay takes, counted in bytes", () => {
    const empty = viewMessage({ ...VIEW, later: "" }, 1)!.length;
    expect(viewMessage({ ...VIEW, later: "a".repeat(LARGEST - empty) }, 1)).toHaveLength(LARGEST);
    expect(viewMessage({ ...VIEW, later: "a".repeat(LARGEST - empty + 1) }, 1)).toBeNull();
    expect(viewMessage({ ...VIEW, later: "é".repeat(LARGEST / 2) }, 1)).toBeNull();
  });
});

describe("what comes from the overlay (criterion 7)", () => {
  it("passes a click, a plugin's start and stop, and the text size, with nothing beside them", () => {
    for (const right of [{ type: "click", plugin: "tracker", id: "reset" }, { type: "setting", owner: "tracker", name: "started", value: false }, { type: "text_size", size: 1.2 }, { type: "text_size", size: null }]) {
      expect(passed({ ...right, more: 1 })).toEqual(right);
    }
  });

  it("drops all else", () => {
    for (const wrong of [{ type: "setting", owner: "core", name: "font_set", value: "windows" }, { type: "setting", owner: "core", name: "started", value: true }, { type: "setting", owner: "tracker", name: "rows", value: true },
      { type: "setting", owner: "tracker", name: "started", value: "true" }, { type: "input", plugin: "tracker", id: "a", text: "b" }, { type: "page", plugin: "tracker", id: "a", offset: 1 }, { type: "turn", plugin: "tracker", on: true },
      { type: "icons", ids: [1] }, { type: "click", plugin: "tracker" }, { type: "click", id: "a" }, { type: "text_size" }, { type: "text_size", size: "1" }, { type: "later" }, {}, [], null, "click"]) {
      expect(passed(wrong), JSON.stringify(wrong)).toBeNull();
    }
  });
});
