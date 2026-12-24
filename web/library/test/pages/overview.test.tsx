// The Overview (C20): a card per plugin, and "What is read".
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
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
  it("lists the seven panels in order, in the picture only when one of their keys is in areas", () => {
    overview(new FakeConnection(view({ areas: { hp_text: [0, 0, 1, 1], nonsense: [0, 0, 1, 1] } })));
    const lines = [...card("What is read").querySelectorAll(".lp-read-line")].map((l) => l.textContent);
    expect(lines).toEqual([
      "✓Status barin the picture", "?Minimapnot in the picture", "?Gain messagesnot in the picture",
      "?Inventorynot in the picture", "?NPC shopnot in the picture", "?Player shopnot in the picture",
      "?Item descriptionsnot in the picture",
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
  it("is the first card, with six lines in order, whatever the plugins", () => {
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
