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

  it("draws the first 3 parts of a plugin with no stat and no section, and a line when it draws nothing", () => {
    const rows = ["1", "2", "3", "4"].map((text) => ({ type: "row", pieces: [{ text: `row ${text}` }] }));
    overview(new FakeConnection(view({
      plugins: [pluginEntry("a", { title: "A", panel: rows }), pluginEntry("b", { title: "B" })],
    })));
    expect([...card("A").querySelectorAll(".lp-row")].map((r) => r.textContent)).toEqual(["row 1", "row 2", "row 3"]);
    expect(card("B").textContent).toContain("Nothing to show here.");
  });

  it("says Off with a Run switch for a plugin that is off, which sends turn", () => {
    const connection = new FakeConnection(view({ plugins: [pluginEntry("debugger", { title: "Debugger", on: false })] }));
    overview(connection);
    expect(card("Debugger").textContent).toContain("Off");
    const run = within(card("Debugger")).getByRole("switch", { name: "Run" });
    expect(run.getAttribute("aria-checked")).toBe("false");
    run.click();
    expect(connection.sent).toEqual([{ type: "turn", plugin: "debugger", on: true }]);
  });

  it("shows a plugin's problem first in its card, as a bad line", () => {
    overview(new FakeConnection(view({
      plugins: [pluginEntry("m", { title: "M", problem: "It stopped.", panel: [{ type: "stat", label: "Kills", value: 3 }] })],
    })));
    const parts = [...card("M").children].map((e) => e.className);
    expect(parts.slice(0, 2)).toEqual(["lp-card-title", "lp-banner lp-tone-bad lp-strength-3"]);
  });
});
