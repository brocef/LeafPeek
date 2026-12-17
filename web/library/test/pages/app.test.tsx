// The shell: the sidebar's plugins and their states (C12), notices and problems as banners (C22), and a view that cannot be
// read (C25).
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { Look } from "../../src/look/look.js";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, threePlugins, view } from "./views.js";

function shell(connection: FakeConnection, route: Route = { page: "overview" }, look: Look | null = realLook()) {
  const go = vi.fn();
  const drawn = render(<App connection={connection} look={look} route={route} go={go} />);
  return { ...drawn, go };
}

describe("the sidebar", () => {
  it("lists the plugins in the view's order with On, Off and Problem in each entry's name, and a dot, a ring and ✕", () => {
    shell(new FakeConnection(threePlugins()));
    const sidebar = screen.getByRole("navigation", { name: "LeafPeek" });
    const links = within(sidebar).getAllByRole("link").filter((link) => link.getAttribute("href")?.startsWith("#/plugin/"));
    expect(links.map((link) => link.getAttribute("aria-label"))).toEqual(["Kill Counter, On", "Debugger, Off", "Market Analyzer, Problem"]);
    expect(links.map((link) => link.getAttribute("title"))).toEqual(["On", "Off", "Problem"]);
    const marks = links.map((link) => link.querySelector(".lp-state") as HTMLElement);
    expect(marks.map((mark) => mark.classList.contains("lp-state-on"))).toEqual([true, false, false]);
    expect(marks[1].classList.contains("lp-state-off")).toBe(true);
    expect(marks[2].textContent).toBe("✕");
    expect(marks[2].classList.contains("lp-tone-bad")).toBe(true);
  });

  it("marks the page shown, and says On this computer at its foot unless given a foot", () => {
    const { rerender, go } = shell(new FakeConnection(threePlugins()), { page: "plugin", name: "debugger" });
    expect(screen.getByRole("link", { name: "Debugger, Off" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByRole("link", { name: "Overview" }).getAttribute("aria-current")).toBeNull();
    expect(screen.getByText("On this computer")).toBeTruthy();
    rerender(<App connection={new FakeConnection(threePlugins())} look={realLook()} route={{ page: "overview" }} go={go} foot="Signed in" />);
    expect(screen.queryByText("On this computer")).toBeNull();
    expect(screen.getByText("Signed in")).toBeTruthy();
  });

  it("goes to a page through the caller's go, with the route in the link's address", () => {
    const { go } = shell(new FakeConnection(threePlugins()));
    const settings = screen.getByRole("link", { name: "Settings" });
    expect(settings.getAttribute("href")).toBe("#/settings");
    settings.click();
    expect(go).toHaveBeenCalledWith({ page: "settings" });
  });
});

describe("banners", () => {
  it("shows the view's notices and a plugin's problem with their tone's mark from the look", () => {
    shell(new FakeConnection(view({
      notices: [{ text: "Saved, but later.", tone: "warning" }, { text: "Hello.", tone: "info" }],
      plugins: [pluginEntry("market", { title: "Market Analyzer", problem: "It stopped." })],
    })));
    const banners = [...document.querySelectorAll(".lp-banner")].map((b) => [b.querySelector(".lp-mark")?.textContent, b.textContent]);
    expect(banners).toEqual([["!", "!Saved, but later."], ["", "Hello."], ["✕", "✕It stopped."]]);
  });

  it("draws no mark when the look gives none, but still the words", () => {
    shell(new FakeConnection(view({ notices: [{ text: "Careful.", tone: "warning" }] })), { page: "overview" }, {});
    expect(screen.getByText("Careful.")).toBeTruthy();
    expect(document.querySelector(".lp-banner .lp-mark")?.textContent).toBe("");
  });
});

describe("a view it cannot read", () => {
  for (const [name, broken] of [
    ["{}", {}], ["[]", []],
    ["every key wrong", { plugins: "x", reading: 4, declarations: [], settings: "s", notices: {}, areas: 3 }],
  ] as const) {
    it(`draws the shell for ${name} without throwing`, () => {
      shell(new FakeConnection(broken));
      expect(screen.getByRole("navigation", { name: "LeafPeek" })).toBeTruthy();
      expect(screen.getByRole("heading", { name: "Overview" })).toBeTruthy();
    });
  }

  it("says there is no plugin it does not have, with a link to the Overview", () => {
    shell(new FakeConnection(threePlugins()), { page: "plugin", name: "nobody" });
    expect(screen.getByText(/There is no plugin nobody\./)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Go to the Overview" }).getAttribute("href")).toBe("#/");
  });
});
