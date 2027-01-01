// The Overview (C20): a card per plugin, and "What is read". The cards that plugins give themselves, their order and the line beside the heading.
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, view } from "./views.js";

function overview(connection: FakeConnection) {
  render(<App connection={connection} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
}

function card(name: string): HTMLElement {
  return screen.getByRole("region", { name });
}

describe("the Overview", () => {
  it("lists the eleven panels in order, in the picture only when one of their keys is in areas", () => {
    overview(new FakeConnection(view({ areas: { hp_text: [0, 0, 1, 1], nonsense: [0, 0, 1, 1] } })));
    const lines = [...card("What is read").querySelectorAll(".lp-read-line")].map((l) => l.textContent);
    expect(lines).toEqual([
      "✓Status barin the picture", "?Minimapnot in the picture", "?Change channelnot in the picture", "?Gain messagesnot in the picture",
      "?Inventorynot in the picture", "?NPC shopnot in the picture", "?Player shopnot in the picture", "?Character Infonot in the picture", "?To sellnot in the picture",
      "?Item descriptionsnot in the picture", "?Dragged itemnot in the picture",
    ]);
    expect(card("What is read").textContent).not.toContain("nonsense");
  });

  it("draws a running plugin's first stat or section, whichever comes first, and links its title to its page", () => {
    overview(new FakeConnection(view({
      plugins: [
        pluginEntry("a", { title: "A", panel: [{ type: "row", pieces: [{ text: "row" }] }, { type: "section", title: "Sec", parts: [] },
          { type: "stat", label: "Later stat", value: 1 }] }),
        pluginEntry("b", { title: "B", panel: [{ type: "stat", label: "Kills", value: 3 }, { type: "section", title: "S", parts: [] }] }),
      ],
    })));
    expect(within(card("A")).getByRole("button", { name: /Sec/ })).toBeTruthy();
    expect(card("A").textContent).not.toContain("row");
    expect(card("A").textContent).not.toContain("Later stat");
    expect(card("B").textContent).toContain("Kills");
    expect(card("B").textContent).not.toContain("S");
    expect(within(card("A")).getByRole("link", { name: "A" }).getAttribute("href")).toBe("#/plugin/a");
  });

  it("draws the panel, never the parts for web pages alone, which are for the plugin's own page", () => {
    overview(new FakeConnection(view({
      plugins: [pluginEntry("a", { title: "A", panel: [{ type: "row", pieces: [{ text: "from the panel" }] }],
        web_panel: [{ type: "stat", label: "From the page", value: 1 }] })],
    })));
    expect(card("A").textContent).toContain("from the panel");
    expect(card("A").textContent).not.toContain("From the page");
  });

  it("draws the first 3 parts of a plugin with no stat and no section, and a line when it draws nothing", () => {
    const rows = ["1", "2", "3", "4"].map((text) => ({ type: "row", pieces: [{ text: `row ${text}` }] }));
    overview(new FakeConnection(view({
      plugins: [pluginEntry("a", { title: "A", panel: rows }), pluginEntry("b", { title: "B" })],
    })));
    expect([...card("A").querySelectorAll(".lp-row")].map((r) => r.textContent)).toEqual(["row 1", "row 2", "row 3"]);
    expect(card("B").textContent).toContain("Nothing to show here.");
  });

  it("says in the place of its empty panel that a plugin still starts, and nothing of the kind of one that waits for nothing", () => {
    overview(new FakeConnection(view({ plugins: [pluginEntry("a", { title: "A", starting: true }), pluginEntry("b", { title: "B" })] })));
    expect(card("A").textContent).toBe("AIt is still starting. With many records this can take up to a minute.");
    expect([card("A").querySelector(".lp-banner"), card("A").querySelector(".lp-tone-bad")]).toEqual([null, null]);
    expect(card("B").textContent).toBe("BNothing to show here.");
  });

  it("says Off with a Run switch for a plugin that is off, which sends turn", () => {
    const connection = new FakeConnection(view({ plugins: [pluginEntry("debugger", { title: "Debugger", on: false, started: false })] }));
    overview(connection);
    expect(card("Debugger").textContent).toContain("Off");
    const run = within(card("Debugger")).getByRole("switch", { name: "Run" });
    expect(run.getAttribute("aria-checked")).toBe("false");
    run.click();
    expect(connection.sent).toEqual([{ type: "turn", plugin: "debugger", on: true }]);
  });

  it("says that a plugin which waits for the player's Start is not started, with the switch of its setting", () => {
    overview(new FakeConnection(view({ plugins: [pluginEntry("debugger", { title: "Debugger", on: false })] })));
    expect(card("Debugger").textContent).toContain("Not started");
    expect(within(card("Debugger")).getByRole("switch", { name: "Run" }).getAttribute("aria-checked")).toBe("true");
  });

  it("shows a plugin's problem first in its card, as a bad line", () => {
    overview(new FakeConnection(view({
      plugins: [pluginEntry("m", { title: "M", problem: "It stopped.", panel: [{ type: "stat", label: "Kills", value: 3 }] })],
    })));
    const parts = [...card("M").children].map((e) => e.className);
    expect(parts.slice(0, 2)).toEqual(["lp-card-title", "lp-banner lp-tone-bad lp-strength-3"]);
  });
});

const row = (text: string) => ({ type: "row", pieces: [{ text }] });
const stat = (label: string, value: number) => ({ type: "stat", label, value: { number: value } });

describe("a plugin's own card", () => {
  it("is drawn from `overview`, with nothing of the panel or of the parts for the plugin's own page", () => {
    overview(new FakeConnection(view({
      plugins: [pluginEntry("a", { title: "A", panel: [stat("From the panel", 1)], web_panel: [stat("From the page", 2)], overview: [row("one"), stat("Kills", 3), stat("Per hour", 4), row("two"), row("three")] })],
    })));
    expect([...card("A").querySelectorAll(".lp-part")].map((part) => part.textContent)).toEqual(["one", "Kills3", "Per hour4", "two", "three"]);
    expect(card("A").classList.contains("lp-own-card") && card("A").querySelector(".lp-parts")!.classList.contains("lp-overview")).toBe(true);
  });

  it("is today's card without the key, or with something else than a list in it", () => {
    for (const fields of [{}, { overview: null }, { overview: "x" }, { overview: { type: "row" } }]) {
      const { unmount } = render(<App connection={new FakeConnection(view({ plugins: [pluginEntry("a", { title: "A", panel: [row("first"), stat("Kills", 1)], ...fields })] }))} look={realLook()}
        route={{ page: "overview" }} go={() => undefined} />);
      expect(card("A").querySelector(".lp-parts")!.textContent).toBe("Kills1");
      expect(document.querySelector(".lp-own-card, .lp-overview")).toBeNull();
      unmount();
    }
  });

  it("says so when the list is empty", () => {
    overview(new FakeConnection(view({ plugins: [pluginEntry("a", { title: "A", panel: [stat("Kills", 1)], overview: [] })] })));
    expect(card("A").textContent).toBe("ANothing to show here.");
  });

  it("sends a click on its button for its plugin", () => {
    const connection = new FakeConnection(view({ plugins: [pluginEntry("a", { title: "A", overview: [{ type: "row", pieces: [{ button: "Pause", id: "pause it" }] }] })] }));
    overview(connection);
    within(card("A")).getByRole("button", { name: "Pause" }).click();
    expect(connection.sent).toEqual([{ type: "click", plugin: "a", id: "pause it" }]);
  });
});

describe("the cards' order", () => {
  /** The cards in the document's order, by their names. */
  const order = () => [...document.querySelector(".lp-grid")!.children].map((one) => one.getAttribute("aria-label"));
  const own = (name: string, more: object = {}) => pluginEntry(name, { title: name, overview: [row(name)], ...more });
  const plain = (name: string, more: object = {}) => pluginEntry(name, { title: name, panel: [row(name)], ...more });
  const off = { on: false, started: false, settings: { started: false } };
  const CORE = ["Status bar", "What is read"];
  const shows = (plugins: object[]) => view({ values: {}, plugins });

  it("begins with the cards that plugins give, then the core's, then the other plugins', then those that are turned off", () => {
    overview(new FakeConnection(shows([plain("Off", off), plain("Debugger"), own("Market"), plain("Development"), own("Tracker"), plain("Off too", off)])));
    expect(order()).toEqual(["Market", "Tracker", ...CORE, "Debugger", "Development", "Off", "Off too"]);
  });

  it("begins with the status bar with an older host, whose plugins give no card", () => {
    overview(new FakeConnection(shows([plain("Debugger"), plain("Market"), plain("Off", off)])));
    expect(order()).toEqual([...CORE, "Debugger", "Market", "Off"]);
  });

  it("stays while a plugin that has given a card has a problem, also once LeafPeek stopped starting it, and one that gives none stays where it is", () => {
    const connection = new FakeConnection(shows([plain("Debugger"), own("Market"), own("Tracker")]));
    overview(connection);
    const before = order();
    expect(before).toEqual(["Market", "Tracker", ...CORE, "Debugger"]);
    const element = card("Market");
    for (const crashed of [{ overview: null, problem: "Market stopped" }, { overview: null, on: false, problem: "Market stopped, and was turned off" }]) {
      connection.set(shows([plain("Debugger", { panel: [], problem: "Debugger stopped" }), own("Market", crashed), own("Tracker")]));
      expect(order()).toEqual(before);
      expect(card("Market")).toBe(element);
    }
    connection.set(shows([plain("Debugger"), own("Market"), own("Tracker")]));
    expect(order()).toEqual(before);
  });

  it("stays when LeafPeek was started again while the page is open, before any plugin has drawn", () => {
    const connection = new FakeConnection(shows([plain("Debugger"), own("Market"), own("Tracker")]));
    overview(connection);
    const element = card("Market");
    connection.set(shows([plain("Debugger", { panel: [] }), own("Market", { overview: null }), own("Tracker", { overview: null })]));
    expect(order()).toEqual(["Market", "Tracker", ...CORE, "Debugger"]);
    expect(card("Market")).toBe(element);
  });

  it("remembers who gave a card while another page is shown", () => {
    const connection = new FakeConnection(shows([own("Market")]));
    const page = (route: Route) => <App connection={connection} look={realLook()} route={route} go={() => undefined} />;
    const { rerender } = render(page({ page: "plugin", name: "Market" }));
    connection.set(shows([own("Market", { overview: null, problem: "Market stopped" })]));
    rerender(page({ page: "overview" }));
    expect(order()).toEqual(["Market", ...CORE]);
  });

  it("puts a plugin whose problem was there when the page was opened among the others, until it gives its card", () => {
    const connection = new FakeConnection(shows([own("Market", { overview: null, problem: "Market stopped" }), plain("Debugger")]));
    overview(connection);
    expect(order()).toEqual([...CORE, "Market", "Debugger"]);
    connection.set(shows([own("Market"), plain("Debugger")]));
    expect(order()).toEqual(["Market", ...CORE, "Debugger"]);
  });

  it("puts one that the player turned off last, though it gave a card, and back in its place as soon as it is turned on, before it has drawn", () => {
    const connection = new FakeConnection(shows([own("Market"), own("Tracker"), plain("Debugger")]));
    overview(connection);
    connection.set(shows([own("Market", { ...off, overview: null }), own("Tracker", { on: false, overview: null }), plain("Debugger", off)]));
    expect(order()).toEqual(["Tracker", ...CORE, "Market", "Debugger"]); // the Tracker waits for its start
    connection.set(shows([own("Market", { overview: null }), own("Tracker"), plain("Debugger", { panel: [] })]));
    expect(order()).toEqual(["Market", "Tracker", ...CORE, "Debugger"]); // the Debugger never gave a card
    connection.set(shows([own("Market", { ...off, overview: null, problem: "Market stopped" }), own("Tracker"), plain("Debugger")]));
    expect(order()).toEqual(["Tracker", ...CORE, "Debugger", "Market"]);
  });
});

describe("the line beside the heading", () => {
  const part = (short: string, more: object = {}) => ({ text: `${short} at length.`, do: "", short, told_by: [], ...more });
  const line = (now: unknown) => {
    const { unmount } = render(<App connection={new FakeConnection(view({ now }))} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
    const said = document.querySelector(".lp-page-head .lp-unread")?.textContent ?? null;
    unmount();
    return said;
  };
  const shop = (unread: object[]) => ({ panel: "player_shop", title: "Player shop", reads: null, unread });
  const bar = (unread: object[]) => ({ panel: "status_bar", title: "Status bar", reads: null, unread });

  it("says what does not read, first what the player can do something about", () => {
    expect(line([shop([part("Row 5 of the shop does not read")])])).toBe("! Row 5 of the shop does not read");
    expect(line([bar([part("The level does not read")]), shop([part("Row 5"), part("Row 6", { do: "Move the mouse." }), part("Row 7", { do: "Move the mouse." })])])).toBe("! Row 6");
  });

  it("says it also when a plugin tells it on its panel, which this page does not draw", () => {
    expect(line([shop([part("Row 5", { told_by: [{ plugin: "market_analyzer", at: [[0]] }] })])])).toBe("! Row 5");
  });

  it("is not there when all reads, when what does not read has no short form, and with an older host", () => {
    for (const now of [undefined, null, [], [shop([])], [shop([part("")])]]) expect(line(now)).toBeNull();
    expect(line([shop([part("", { do: "Move the mouse." }), part("Row 5")])])).toBe("! Row 5");
  });

  it("stays while a picture is missing, as the lines of \"What is read\" do, and goes once there is no picture", () => {
    const reading = (more: object) => ({ state: "reading", reason: null, per_second: 4, ...more });
    const nothing = { areas: {}, now: [] };
    const connection = new FakeConnection(view({ areas: { player_shop: [0, 0, 1, 1] }, now: [shop([part("Row 5")])], reading: reading({ missed: false }) }));
    overview(connection);
    const says = () => [document.querySelector(".lp-unread")?.textContent ?? null, card("What is read").textContent!.includes("Row 5 at length.")];
    expect(says()).toEqual(["! Row 5", true]);
    for (let missed = 0; missed < 2; missed += 1) {
      connection.set(view({ ...nothing, reading: reading({ missed: true }) }));
      expect(says()).toEqual(["! Row 5", true]);
    }
    connection.set(view({ ...nothing, reading: reading({ missed: false }) }));
    expect(says()).toEqual([null, false]);
    connection.set(view({ now: [shop([part("Row 5")])], reading: reading({ missed: false }) }));
    connection.set(view({ ...nothing, reading: { state: "no_picture", reason: "minimized", per_second: null, missed: false } }));
    expect(says()).toEqual([null, false]);
  });
});

/** Every value as the host gives it while all of them are current, for an invented character. */
const CURRENT = {
  level: { value: 41, age: null }, exp: { value: 244913, age: null }, exp_percent: { value: 75.53, age: null },
  hp: { value: 1381, age: null }, hp_max: { value: 1381, age: null }, mp: { value: 985, age: null }, mp_max: { value: 1140, age: null },
  character_name: { value: "Fernmoss", age: null }, character_name_folded: { value: "Fernmoss", age: null },
  job: { value: "Bandit", age: null },
};

/** The card's lines for these values: what each says, its note, and whether it has a tone. */
function statusBar(values: Record<string, unknown>): Record<string, { text: string; note: string | null; tone: string }> {
  const connection = new FakeConnection(view({ values }));
  const { unmount } = render(<App connection={connection} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
  const lines = [...card("Status bar").querySelectorAll(".lp-pair")].map((line) => [line.querySelector("dt")!.textContent, {
    text: line.querySelector(".lp-value-main")!.textContent,
    note: line.querySelector(".lp-note")?.textContent ?? null,
    tone: [...line.querySelector(".lp-value")!.classList].find((c) => c.startsWith("lp-tone-")),
  }]);
  unmount();
  return Object.fromEntries(lines);
}

const plain = (text: string) => ({ text, note: null, tone: "lp-tone-neutral" });
const old = (text: string, ago: string) => ({ text, note: `last known ${ago}`, tone: "lp-tone-remembered" });
const NOT_READ = { text: "?Not read", note: null, tone: "lp-tone-unknown" };
const SAME_LETTERS = "I and l look the same";

describe("the Overview's status bar", () => {
  it("is the first card while no plugin gives a card of its own, with six lines in order", () => {
    for (const plugins of [[], [pluginEntry("a", { title: "A", on: false })], [pluginEntry("a", { title: "A" })]]) {
      const connection = new FakeConnection(view({ values: CURRENT, plugins }));
      const { unmount } = render(<App connection={connection} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
      expect(document.querySelector(".lp-grid")!.firstElementChild).toBe(card("Status bar"));
      unmount();
    }
    const lines = statusBar(CURRENT);
    expect(Object.keys(lines)).toEqual(["Name", "Job", "Level", "EXP", "HP", "MP"]);
    expect(lines).toEqual({
      Name: plain("Fernmoss"), Job: plain("Bandit"), Level: plain("41"), EXP: plain("244,913 (75.53%)"),
      HP: plain("1,381 / 1,381"), MP: plain("985 / 1,140"),
    });
  });

  it("shows a value less than a second old as a current one, and an older one with its age", () => {
    const aged = (name: keyof typeof CURRENT, age: number) => ({ [name]: { ...CURRENT[name], age } });
    expect(statusBar({ ...CURRENT, ...aged("level", 0) }).Level).toEqual(plain("41"));
    const lines = statusBar({ ...CURRENT, ...aged("level", 12), ...aged("hp", 3), ...aged("hp_max", 5), ...aged("exp", 70) });
    expect(lines.Level).toEqual(old("41", "12 s ago"));
    expect(lines.HP).toEqual(old("1,381 / 1,381", "5 s ago")); // the older of the two
    expect(lines.EXP).toEqual(old("244,913 (75.53%)", "1 min ago"));
    expect(lines.MP).toEqual(plain("985 / 1,140"));
    expect(statusBar({ ...CURRENT, ...aged("level", 1) }).Level).toEqual(old("41", "1 s ago"));
  });

  it("says Not read for a line whose values are not all there", () => {
    const none = statusBar({});
    expect(Object.keys(none)).toEqual(["Name", "Job", "Level", "EXP", "HP", "MP"]);
    for (const line of Object.values(none)) expect(line).toEqual(NOT_READ);
    const { hp_max: _, ...noMaximum } = CURRENT;
    expect(statusBar(noMaximum).HP).toEqual(NOT_READ);
    expect(statusBar(noMaximum).MP).toEqual(plain("985 / 1,140"));
  });

  it("shows the newer of the two names, and says so when it is the one with its letters folded", () => {
    const names = (name: number | null | undefined, folded: number | null | undefined) => statusBar({
      ...(name === undefined ? {} : { character_name: { value: "Fernmoss", age: name } }),
      ...(folded === undefined ? {} : { character_name_folded: { value: "Wlllow", age: folded } }),
    }).Name;
    const foldedNow = { text: "Wlllow", note: SAME_LETTERS, tone: "lp-tone-neutral" };
    expect(names(undefined, null)).toEqual(foldedNow);
    expect(names(0, null)).toEqual(foldedNow);
    expect(names(40, null)).toEqual(foldedNow);
    expect(names(40, 3)).toEqual({ text: "Wlllow", note: `last known 3 s ago; ${SAME_LETTERS}`, tone: "lp-tone-remembered" });
    expect(names(null, null)).toEqual(plain("Fernmoss"));
    expect(names(7, 7)).toEqual(old("Fernmoss", "7 s ago"));
    expect(names(null, 40)).toEqual(plain("Fernmoss"));
    expect(names(null, undefined)).toEqual(plain("Fernmoss"));
  });

  it("is left out when the view has no values, as from an older host, and the rest of the page is drawn", () => {
    overview(new FakeConnection(view({ plugins: [pluginEntry("a", { title: "A" })] })));
    expect(screen.queryByRole("region", { name: "Status bar" })).toBeNull();
    expect(card("A")).toBeTruthy();
    expect(card("What is read")).toBeTruthy();
  });
});
