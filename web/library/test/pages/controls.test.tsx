// LeafPeek's own controls (the web controls item): the Controls page and its place in the sidebar, the file buttons under Settings, and
// what the page says while LeafPeek shuts down and after.
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { controls, controlsElsewhere, settingsView, view } from "./views.js";

const CONTROLS: Route = { page: "controls" };

function shell(connection: FakeConnection, route: Route = CONTROLS) {
  const go = vi.fn();
  return { ...render(<App connection={connection} look={realLook()} route={route} go={go} />), go, connection };
}

/** The page with these controls in its view. */
function page(fields: Record<string, unknown> = {}, more: Record<string, unknown> = {}) {
  return shell(new FakeConnection({ ...settingsView(), ...more, controls: controls(fields) }));
}

const sidebar = () => screen.getByRole("navigation", { name: "LeafPeek" });

describe("the Controls page's place", () => {
  it("is after Settings in the sidebar, at #/controls, and marked when shown", () => {
    page();
    const links = within(sidebar()).getAllByRole("link").map((link) => [link.textContent, link.getAttribute("href")]);
    expect(links.slice(-2)).toEqual([["Settings", "#/settings"], ["Controls", "#/controls"]]);
    expect(within(sidebar()).getByRole("link", { name: "Controls" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Controls");
  });

  it("is not there without the view's controls: its address shows the Overview", () => {
    shell(new FakeConnection(view()));
    expect(within(sidebar()).queryByRole("link", { name: "Controls" })).toBeNull();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Overview");
    expect(within(sidebar()).getByRole("link", { name: "Overview" }).getAttribute("aria-current")).toBe("page");
  });

  it("says at the sidebar's foot where LeafPeek runs", () => {
    const { connection } = page();
    expect(screen.getByText("On this computer")).toBeTruthy();
    connection.set(view({ controls: controlsElsewhere() }));
    expect(screen.queryByText("On this computer")).toBeNull();
    expect(screen.getByText("On another computer")).toBeTruthy();
  });
});
