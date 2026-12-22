// LeafPeek's own controls (the web controls item): the Controls page and its place in the sidebar, the file buttons under Settings, and
// what the page says while LeafPeek shuts down and after.
import { render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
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

const press = async (name: string) => {
  await userEvent.setup().click(screen.getByRole("button", { name }));
};
const button = (name: string) => screen.getByRole("button", { name }) as HTMLButtonElement;

describe("the file buttons under Settings", () => {
  for (const owner of ["core", "settings"]) {
    it(`start ${owner}'s form and open that owner's files`, async () => {
      const { connection } = shell(new FakeConnection({ ...settingsView(), controls: controls() }), { page: "settings", owner });
      const first = document.querySelector(".lp-form")?.firstElementChild as HTMLElement;
      expect(within(first).getAllByRole("button").map((b) => b.textContent)).toEqual(["Open settings file", "Open log"]);
      await press("Open settings file");
      await press("Open log");
      expect(connection.sent).toEqual([
        { type: "control", do: "open", what: "configure", owner }, { type: "control", do: "open", what: "logs", owner },
      ]);
    });
  }

  it("are not there without the view's controls, nor on another computer", () => {
    const { connection } = shell(new FakeConnection(settingsView()), { page: "settings" });
    expect(screen.queryByRole("button", { name: /Open/ })).toBeNull();
    connection.set({ ...settingsView(), controls: controlsElsewhere() });
    expect(screen.queryByRole("button", { name: /Open/ })).toBeNull();
  });

  it("say why LeafPeek refused, until pressed again", async () => {
    const connection = new FakeConnection({ ...settingsView(), controls: controls() });
    connection.answer = () => ({ taken: false, reason: "This LeafPeek cannot do that." });
    shell(connection, { page: "settings" });
    await press("Open log");
    expect(screen.getByText("This LeafPeek cannot do that.").getAttribute("role")).toBe("status");
    connection.answer = () => ({ taken: true });
    await press("Open log");
    expect(screen.queryByText("This LeafPeek cannot do that.")).toBeNull();
  });

  it("are disabled while the connection is lost", () => {
    const { connection } = shell(new FakeConnection({ ...settingsView(), controls: controls() }), { page: "settings" });
    connection.set(connection.snapshot.view, "reconnecting", 1);
    expect(button("Open log").disabled && button("Open settings file").disabled).toBe(true);
  });
});

describe("a place that could not be opened", () => {
  it("is a banner at the top of whatever page is shown, as text and never as HTML", () => {
    const text = "~/LeafPeekData/<b>x</b> does not exist";
    shell(new FakeConnection(view({ controls: controls({ told: [{ text, tone: "warning" }] }) })), { page: "overview" });
    const banner = screen.getByText(text).closest(".lp-banner") as HTMLElement;
    expect(banner.classList.contains("lp-tone-warning")).toBe(true);
    expect(banner.querySelector("b")).toBeNull();
  });
});

const card = (name: string) => screen.queryByRole("region", { name });

describe("the report", () => {
  it("is a link to the issues page in a new tab that is told nothing of this one", () => {
    page();
    const link = screen.getByRole("link", { name: "Report an issue" });
    expect(link.getAttribute("href")).toBe("https://github.com/brocef/LeafPeek/issues");
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toBe("noopener noreferrer");
    expect(card("Report an issue")?.textContent).toContain("LeafPeek 0.1.0");
    expect(card("Report an issue")?.textContent).toContain("A capture shows other players' names and chat. Do not attach a whole one.");
  });

  it("is no link for an address that is not https", () => {
    page({ report: "javascript:alert(1)" });
    expect(screen.queryByRole("link", { name: "Report an issue" })).toBeNull();
  });

  it("opens LeafPeek's log beside it, where logs can be opened", async () => {
    const { connection } = page();
    await press("Open LeafPeek's log");
    expect(connection.sent).toEqual([{ type: "control", do: "open", what: "logs", owner: "core" }]);
    connection.set({ ...settingsView(), controls: controls({ can: ["shut_down"] }) });
    expect(screen.queryByRole("button", { name: "Open LeafPeek's log" })).toBeNull();
  });
});

describe("the page on another computer", () => {
  it("offers only the report, and says where the rest is", () => {
    shell(new FakeConnection(view({ controls: controlsElsewhere() })));
    expect(screen.getAllByRole("region").map((region) => region.getAttribute("aria-label"))).toEqual(["Report an issue"]);
    expect(screen.queryAllByRole("button")).toEqual([]);
    expect(screen.getByRole("link", { name: "Report an issue" })).toBeTruthy();
    expect(screen.getByText("LeafPeek runs on another computer. Its files and Shut down are there.")).toBeTruthy();
  });

  it("does not say so here", () => {
    page();
    expect(screen.queryByText(/LeafPeek runs on another computer/)).toBeNull();
  });
});
