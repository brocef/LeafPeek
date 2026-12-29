// "What is read": what LeafPeek reads of each panel now, or which part does not read and why (the view's `now`).
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import { readView } from "../../src/read/view.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, view } from "./views.js";

const part = (text: string, more: object = {}) => ({ text, do: "", short: "Not read", told_by: [], ...more });
const entry = (panel: string, unread: object[] = [], more: object = {}) => ({ panel, title: panel, reads: null, unread, ...more });

/** What each line says, by the panel's name: its mark and its sentences. */
function lines(fields: Record<string, unknown>): Record<string, string[]> {
  const { unmount } = render(<App connection={new FakeConnection(view(fields))} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
  const found = [...screen.getByRole("region", { name: "What is read" }).querySelectorAll(".lp-read-line")].map((line) => [
    line.querySelector(".lp-read-name")!.textContent!, [line.querySelector(".lp-mark")!.textContent!, ...[...line.querySelector(".lp-read-state")!.children].map((one) => one.textContent!)]]);
  unmount();
  return Object.fromEntries(found) as Record<string, string[]>;
}

/** What the lines say after each of these views, one after another on one page. */
function inTurn(...views: Record<string, unknown>[]): string[][] {
  const connection = new FakeConnection(view(views[0]));
  const { unmount } = render(<App connection={connection} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
  const found = views.map((fields) => {
    connection.set(view(fields));
    return [...screen.getByRole("region", { name: "What is read" }).querySelectorAll(".lp-read-state")].map((line) => line.textContent!);
  });
  unmount();
  return found;
}

describe("What is read while no picture comes", () => {
  const reading = (more: object = {}) => ({ state: "reading", reason: null, per_second: 4, ...more });
  const shop = { areas: { shop: [0, 0, 1, 1] }, now: [entry("shop", [part("Row 1.")])], reading: reading({ missed: false }) };
  const nothing = { areas: {}, now: [], reading: reading({ missed: true }) };

  it("keeps its lines while a picture is missing, and until something is said again", () => {
    const after = { areas: { shop: [0, 0, 1, 1] }, now: [entry("shop")], reading: reading({ missed: true }) };
    const [before, ...later] = inTurn(shop, nothing, nothing, after, { ...after, reading: reading({ missed: false }) });
    expect(before).toContain("Row 1.");
    expect(later.slice(0, 3)).toEqual([before, before, before]);
    expect(later[3]).toContain("in the picture");
    expect(later[3]).not.toContain("Row 1.");
  });

  it("takes a picture that shows nothing for what it is", () => {
    const [, later] = inTurn(shop, { ...nothing, reading: reading({ missed: false }) });
    expect(new Set(later)).toEqual(new Set(["not in the picture"]));
  });

  it("does not say of a panel that it is not in the picture where there is none", () => {
    for (const state of [{ state: "no_picture", reason: "minimized" }, { state: "waiting", reason: null }]) {
      const [, later] = inTurn(shop, { areas: {}, now: [], reading: { ...state, per_second: null, missed: false } });
      expect(new Set(later)).toEqual(new Set(["no picture"]));
    }
    expect(new Set(inTurn(nothing)[0])).toEqual(new Set(["no picture"])); // the page was opened just then
  });

  it("forgets its lines once there is no picture", () => {
    const [, , later] = inTurn(shop, { areas: {}, now: [], reading: { state: "no_picture", reason: "minimized", per_second: null } }, nothing);
    expect(new Set(later)).toEqual(new Set(["no picture"]));
  });

  it("goes by the picture with an older host, which does not say", () => {
    const [, later] = inTurn(shop, { ...nothing, reading: reading() });
    expect(new Set(later)).toEqual(new Set(["not in the picture"]));
  });
});

describe("What is read", () => {
  it("says what is read, which part is not and what to do, and of a panel that is not open only that", () => {
    const said = lines({
      areas: { player_shop: [0, 0, 1, 1], minimap: [0, 0, 1, 1], inventory: [0, 0, 1, 1] },
      now: [entry("descriptions", [part("The mouse pointer lies on it.", { do: "Move the mouse." })]), entry("player_shop", [], { reads: "All is read." }), entry("minimap")],
    });
    expect(said).toEqual({
      "Status bar": ["?", "not in the picture"], Minimap: ["✓", "in the picture"], "Gain messages": ["?", "not in the picture"], Inventory: ["✓", "in the picture"],
      "Change channel": ["?", "not in the picture"], "NPC shop": ["?", "not in the picture"], "Player shop": ["✓", "All is read."], "Character Info": ["?", "not in the picture"], "To sell": ["?", "not in the picture"], "Dragged item": ["?", "not in the picture"], "Item descriptions": ["!", "The mouse pointer lies on it. Move the mouse."],
    });
  });

  it("says that a panel with an entry is in the picture, though it has no place there, such as item details of which nothing reads", () => {
    expect(lines({ now: [entry("descriptions")] })["Item descriptions"]).toEqual(["✓", "in the picture"]);
    expect(lines({ now: [entry("shop")] })["Item descriptions"]).toEqual(["?", "not in the picture"]);
  });

  it("marks what is no fault, such as a covered row, as not read, and warns only of a fault", () => {
    const covered = part("Something covers row 5.", { short: "" });
    expect(lines({ now: [entry("shop", [covered])] })["NPC shop"]).toEqual(["?", "Something covers row 5."]);
    expect(lines({ now: [entry("shop", [covered, part("Row 1.")])] })["NPC shop"]).toEqual(["!", "Something covers row 5.", "Row 1."]);
  });

  it("shows two sentences of a panel, and counts the rest", () => {
    const said = (count: number) => lines({ now: [entry("shop", Array.from({ length: count }, (_, n) => part(`Part ${n}.`)))] })["NPC shop"];
    expect(said(2)).toEqual(["!", "Part 0.", "Part 1."]);
    expect(said(3)).toEqual(["!", "Part 0.", "Part 1.", "One more thing does not read."]);
    expect(said(5)).toEqual(["!", "Part 0.", "Part 1.", "3 more things do not read."]);
  });

  it("adds a line for a panel of somebody's own reader", () => {
    const said = lines({ now: [entry("quest_log", [part("This part does not read.")], { title: "Quest log" })] });
    expect(Object.keys(said)).toHaveLength(12);
    expect(said["Quest log"]).toEqual(["!", "This part does not read."]);
  });

  it("says what it said before with an older host", () => {
    expect(lines({ areas: { shop: [0, 0, 1, 1] } })["NPC shop"]).toEqual(["✓", "in the picture"]);
    expect(lines({ now: "x" })["NPC shop"]).toEqual(["?", "not in the picture"]);
  });

  const UNNEEDED = "not read, since no plugin that is on needs it";
  const notes = (fields: Record<string, unknown>) => {
    const { unmount } = render(<App connection={new FakeConnection(view(fields))} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
    const found = [...screen.getByRole("region", { name: "What is read" }).querySelectorAll("p")].map((one) => one.textContent);
    unmount();
    return found;
  };

  it("says of a panel that no plugin needs that it is not read, open or not and whatever else is said, without a warning", () => {
    const fields = { areas: { shop: [0, 0, 1, 1], inventory: [0, 0, 1, 1], minimap: [0, 0, 1, 1] }, now: [entry("shop", [part("Row 1.")]), entry("inventory"), entry("minimap")] };
    const said = lines({ ...fields, not_needed: ["shop", "player_shop"] });
    expect(said).toMatchObject({ "NPC shop": ["?", UNNEEDED], "Player shop": ["?", UNNEEDED], Inventory: ["✓", "in the picture"], Minimap: ["✓", "in the picture"], "Item descriptions": ["?", "not in the picture"] });
    expect(lines(fields)["NPC shop"]).toEqual(["!", "Row 1."]); // an older host names none
    expect(lines({ now: [entry("quest_log")], not_needed: ["quest_log"] }).quest_log).toEqual(["?", UNNEEDED]);
  });

  it("says below the list for which plugins everything is read, by their titles", () => {
    const plugins = [pluginEntry("kills", { title: "Kill Counter" }), pluginEntry("market", { title: "Market Analyzer" })];
    expect(notes({ plugins, silent: ["kills"] })).toEqual(["Everything is read while Kill Counter is on, since LeafPeek cannot tell what it needs."]);
    expect(notes({ plugins, silent: ["market", "gone"] })).toEqual(["Market Analyzer", "gone"].map((title) => `Everything is read while ${title} is on, since LeafPeek cannot tell what it needs.`));
    expect(notes({ plugins })).toEqual([]);
  });

  it("keeps both while a picture is missing, and says neither without a picture", () => {
    const reading = (more: object) => ({ state: "reading", reason: null, per_second: 4, missed: false, ...more });
    const connection = new FakeConnection(view({ not_needed: ["shop"], silent: ["kills"], reading: reading({}) }));
    render(<App connection={connection} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
    const card = () => screen.getByRole("region", { name: "What is read" }).textContent;
    const before = card();
    expect(before).toContain(UNNEEDED);
    expect(before).toContain("Everything is read while kills is on");
    connection.set(view({ reading: reading({ missed: true }) }));
    expect(card()).toBe(before);
    connection.set(view({ not_needed: ["shop"], silent: ["kills"], reading: reading({ state: "no_picture", reason: "minimized" }) }));
    expect(card()).not.toContain("needs");
  });

  it("stands right after the status bar's values, before the plugins", () => {
    render(<App connection={new FakeConnection(view({ values: {}, plugins: [pluginEntry("a", { title: "A" })] }))} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
    expect([...document.querySelector(".lp-grid")!.children].map((card) => card.getAttribute("aria-label"))).toEqual(["Status bar", "What is read", "A"]);
  });

  it("is on the Overview alone: a plugin's own page says it in the plugin's words", () => {
    render(<App connection={new FakeConnection(view({ plugins: [pluginEntry("a")], now: [entry("shop", [part("Row 1.")])] }))} look={realLook()} route={{ page: "plugin", name: "a" }} go={() => undefined} />);
    expect(document.body.textContent).not.toContain("Row 1.");
  });
});

describe("a plugin that says itself what does not read", () => {
  const row = (text: string, when?: object) => ({ type: "row", pieces: [{ text }], ...(when ? { when } : {}) });
  const market = (more: object = {}) => pluginEntry("market", {
    title: "Market", groups: [{ name: "checks", description: "", shown: true }, { name: "deals", description: "", shown: true }],
    explains: [0],
    panel: [row("The pointer hides the name", { checks: true }), row("2 good deals", { deals: true }), row("No checks", { checks: false }), row("Last"), row("Too many")], ...more,
  });
  const shown = (plugin: object, page: "overview" | "plugin") => {
    const { unmount } = render(<App connection={new FakeConnection(view({ plugins: [plugin] }))} look={realLook()} route={page === "plugin" ? { page, name: "market" } : { page }} go={() => undefined} />);
    const scope = page === "plugin" ? document.querySelector("main")! : screen.getByRole("region", { name: "Market" });
    const found = [...within(scope as HTMLElement).queryAllByText(/./, { selector: ".lp-row *" })].map((one) => one.textContent);
    unmount();
    return [...new Set(found)];
  };

  it("leaves it out of its excerpt on the Overview, where \"What is read\" says it, and keeps it on its own page", () => {
    expect(shown(market(), "overview")).toEqual(["2 good deals", "Last", "Too many"]);
    expect(shown(market(), "plugin")).toEqual(["The pointer hides the name", "2 good deals", "Last", "Too many"]);
  });

  it("leaves out a marked row in no group too, such as the one about a shop's seller, and nothing else", () => {
    const seller = market({ explains: [1], panel: [row("Market Analyzer: 0 shop visits"), row("Seller's name not read, so nothing is recorded"), row("Another")] });
    expect(shown(seller, "overview")).toEqual(["Market Analyzer: 0 shop visits", "Another"]);
    expect(shown(seller, "plugin")).toEqual(["Market Analyzer: 0 shop visits", "Seller's name not read, so nothing is recorded", "Another"]);
  });

  it("is drawn whole from an older host, and where what it explains is odd", () => {
    for (const explains of [undefined, null, "x", { a: 1 }, [], [9, -1, "0", null, {}]]) {
      expect(shown(market({ explains }), "overview")).toEqual(["The pointer hides the name", "2 good deals", "Last"]);
    }
  });
});

describe("the view's `now`", () => {
  it("is read leniently, and is null from a host that does not say", () => {
    for (const now of [undefined, null, "x", 3, {}]) expect(readView({ now }).now).toBeNull();
    expect(readView({ now: [] }).now).toEqual([]);
    expect(readView({ now: [3, { title: "x" }, { panel: "a" }, { panel: "b", title: 3, reads: 4, unread: "x" },
      { panel: "c", title: "C", reads: "Read.", unread: [3, {}, { text: "" }, { text: "Not.", do: 1, short: 2, told_by: [1, "d", {}, { plugin: "e" }, { plugin: "f", at: [[1, "x", -1], [0, 2]] }, { plugin: "g", at: [[1], ["x"]] }, { plugin: "h", at: [[1], 3] }] }], more: 1 }] }).now).toEqual([
      { panel: "a", title: "a", reads: null, unread: [] }, { panel: "b", title: "b", reads: null, unread: [] },
      { panel: "c", title: "C", reads: "Read.", unread: [{ text: "Not.", do: "", short: "", told_by: [{ plugin: "f", at: [[1], [0, 2]] }] }] },
    ]);
  });
});
