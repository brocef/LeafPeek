// The keyboard (C21): Tab reaches every control of a page drawn from every part type in document order; the focus ring is
// styles.css's rule with look.css's sizes; and every toned value, row, chip and state has a mark or a word beside its colour.
import { render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import { realLook, REPOSITORY } from "../helpers.js";
import everyPart from "./every-part.json" with { type: "json" };
import { FakeConnection } from "./fake-connection.js";
import { controls, pluginEntry, settingsView, view } from "./views.js";

const FOCUSABLE = "a[href], button:not(:disabled), input:not(:disabled), [tabindex]:not([tabindex='-1'])";

it("leads to LeafPeek's source in a tab of its own, so that a page that reads the game stays", () => {
  draw();
  const link = screen.getByRole("link", { name: "LeafPeek on GitHub" });
  expect(link.getAttribute("href")).toBe("https://github.com/brocef/LeafPeek");
  expect(link.getAttribute("target")).toBe("_blank");
  expect(link.getAttribute("rel")).toBe("noopener noreferrer");
});

function draw() {
  const plugins = [pluginEntry("every_part", { title: "Every Part", panel: everyPart }), pluginEntry("off", { on: false })];
  render(<App connection={new FakeConnection(view({ plugins }))} look={realLook()} route={{ page: "plugin", name: "every_part" }}
    go={() => undefined} />);
}

describe("the keyboard", () => {
  it("reaches every control in document order with Tab", async () => {
    draw();
    const user = userEvent.setup();
    // A folded section's body is hidden, so what it holds is not reached, as in a browser.
    const expected = [...document.querySelectorAll(FOCUSABLE)].filter((e) => !e.closest("[hidden]"));
    const reached: Element[] = [];
    for (let n = 0; n < expected.length; n++) {
      await user.tab();
      reached.push(document.activeElement as Element);
    }
    expect(reached).toEqual(expected);
    const names = (selector: string) => expected.filter((e) => e.matches(selector)).map((e) => e.getAttribute("aria-label") ?? e.textContent?.trim());
    expect(names("[role=switch]")).toEqual(["Run"]);
    expect(names(".lp-choice[aria-pressed]")).toEqual(expect.arrayContaining(["✓All3", "Hats1", "1 hour", "All"]));
    expect(names(".lp-sort")).toEqual(["Name", "Kills"]);
    expect(names(".lp-pager .lp-button")).toEqual(["Earlier", "Later"]);
    expect(names("tr[aria-expanded]")).toHaveLength(1);
    expect(names(".lp-chart-plot")).toEqual(["Prices"]);
    expect(names(".lp-section-title button")).toEqual(["▸More"]);
    expect(names("input")).toHaveLength(1);
    expect(names(".lp-row-button")).toEqual(["Reset"]);
  });

  it("reaches every control of Controls in document order, with the question before shutting down open", async () => {
    render(<App connection={new FakeConnection({ ...settingsView(), controls: controls() })} look={realLook()} route={{ page: "controls" }}
      go={() => undefined} />);
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Shut down LeafPeek" }));
    (document.activeElement as HTMLElement).blur();
    const expected = [...document.querySelectorAll(FOCUSABLE)];
    const reached: Element[] = [];
    for (let n = 0; n < expected.length; n++) {
      await user.tab();
      reached.push(document.activeElement as Element);
    }
    expect(new Set(reached)).toEqual(new Set(expected));
    const start = reached.indexOf(expected[0]); // Tab goes on from where the focus was
    expect([...reached.slice(start), ...reached.slice(0, start)]).toEqual(expected);
    expect(expected.filter((e) => e.closest(".lp-main")).map((e) => e.getAttribute("aria-label") ?? (e.textContent || e.tagName))).toEqual([
      "INPUT", "Capture", "View screenshots", "Report an issue", "Open LeafPeek's log", "Shut down", "Keep it running",
    ]);
  });

  it("draws the focus ring from styles.css with look.css's sizes", () => {
    const styles = readFileSync(join(REPOSITORY, "web", "library", "src", "styles.css"), "utf-8");
    expect(styles).toContain(":where(.lp-app) :focus-visible { outline: var(--focus-width) solid var(--lantern); outline-offset: var(--focus-offset); }");
    const look = readFileSync(join(REPOSITORY, "leafpeek", "look", "look.css"), "utf-8");
    expect(look).toContain("--focus-width: 2px;");
    expect(look).toContain("--focus-offset: 2px;");
  });

  it("gives every toned value, row, chip and state a mark or a word beside its colour", () => {
    draw();
    const toned = [...document.querySelectorAll(".lp-main [class*='lp-tone-']")].filter((e) => !e.closest("svg"));
    const marked = (e: Element) => [e, e.closest("tr.lp-table-row"), e.closest(".lp-chips")].some(
      (holder) => holder !== null && (holder.matches(".lp-mark") || (holder.querySelector(".lp-mark")?.textContent ?? "") !== ""));
    const silent = toned.filter((e) => /lp-tone-(good|bad|warning|unknown)/.test(e.className) && !marked(e));
    expect(silent.map((e) => e.outerHTML.slice(0, 80))).toEqual([]);
    expect(toned.length).toBeGreaterThan(5);
    for (const state of document.querySelectorAll(".lp-side .lp-state")) {
      expect(state.closest("a")?.getAttribute("aria-label")).toMatch(/, (On|Off|Problem)$/);
    }
  });
});
