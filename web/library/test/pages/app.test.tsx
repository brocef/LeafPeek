// The shell: the sidebar's plugins and their states (C12), notices and problems as banners (C22), and a view that cannot be
// read (C25).
import { act, render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ConnectionState } from "../../src/connection/connection.js";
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

describe("the app's own notices", () => {
  const notices = [{ text: "There is news.", tone: "info" }, { text: "Take care.", tone: "warning" }] as const;
  const STATES: ConnectionState[] = ["connecting", "connected", "reconnecting", "lost", "not_shared"];
  const ROUTES: [string, Route | null][] = [["the Overview", { page: "overview" }], ["Settings", { page: "settings" }],
    ["a plugin's page", { page: "plugin", name: "kills" }], ["the app's own page", null]];
  const draw = (connection: FakeConnection, route: Route | null, given?: typeof notices, look: Look | null = realLook()) =>
    render(<App connection={connection} look={look} route={route} go={() => undefined} notices={given}><h1>About</h1></App>);
  const first = () => [...screen.getByRole("main").children].slice(0, 2).map((child) => [child.className.split(" ")[0], child.querySelector(".lp-banner-text")?.textContent]);
  const BANNERS = [["lp-banner", "There is news."], ["lp-banner", "Take care."]];

  for (const state of STATES) {
    for (const [name, route] of ROUTES) {
      it(`stand above ${name} while the connection is ${state}, before the first view and after it`, () => {
        for (const given of [null, threePlugins()]) {
          const { unmount } = draw(new FakeConnection(given, state), route, notices);
          expect(first()).toEqual(BANNERS);
          unmount();
        }
      });
    }

    it(`change nothing while the connection is ${state} and there are none`, () => {
      for (const [, route] of ROUTES) {
        const { container, unmount } = draw(new FakeConnection(threePlugins(), state), route);
        const without = container.innerHTML;
        expect(without).not.toContain("There is news.");
        unmount();
        const none = render(<App connection={new FakeConnection(threePlugins(), state)} look={realLook()} route={route} go={() => undefined} notices={[]}><h1>About</h1></App>);
        expect(none.container.innerHTML).toBe(without);
        none.unmount();
      }
    });
  }

  it("stand there before the look has come, and beside the view's own", () => {
    const { unmount } = draw(new FakeConnection(null), { page: "overview" }, notices, null);
    expect(first()).toEqual(BANNERS);
    unmount();
    draw(new FakeConnection(view({ notices: [{ text: "Saved, but later.", tone: "warning" }] })), { page: "overview" }, notices);
    expect([...document.querySelectorAll(".lp-banner-text")].map((text) => text.textContent)).toEqual(["There is news.", "Take care.", "Saved, but later."]);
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

describe("items' icons", () => {
  const shop = (icons: unknown, page: Record<string, unknown> = {}) => view({
    icons, plugins: [pluginEntry("shop", { title: "Shop", panel: [
      { type: "section", title: "First", parts: [{ type: "table", columns: ["Item"], rows: [{ cells: [{ text: "Red Potion", item: 2000000 }] }] }] },
      { type: "table", columns: ["Item"], rows: [{ cells: [{ text: "Blue Potion", item: 2000003 }] }], ...page },
    ] })],
  });
  const wanted = async (connection: FakeConnection) => {
    await act(async () => {});
    return connection.sent.filter((message) => message.type === "icons");
  };

  it("are asked for only by the page that draws their table, through the connection", async () => {
    const connection = new FakeConnection(shop({}));
    const { rerender, go } = shell(connection); // the Overview's card draws the first section only
    expect(await wanted(connection)).toEqual([{ type: "icons", ids: [2000000] }]);
    rerender(<App connection={connection} look={realLook()} route={{ page: "plugin", name: "shop" }} go={go} />);
    expect(await wanted(connection)).toEqual([{ type: "icons", ids: [2000000] }, { type: "icons", ids: [2000003] }]);
    connection.set(shop({ 2000000: "3f9a01bc" }));
    expect(document.querySelector("img")?.getAttribute("src")).toBe("/item-icons/2000000-3f9a01bc.png");
    expect((await wanted(connection)).length).toBe(2);
  });

  it("are asked for once more after the connection was lost and found", async () => {
    const connection = new FakeConnection(shop({}));
    shell(connection);
    await wanted(connection);
    connection.set(shop({}), "reconnecting", 1);
    connection.set(shop({}), "lost", 5);
    expect((await wanted(connection)).length).toBe(1);
    connection.set(shop({}));
    expect(await wanted(connection)).toEqual(Array(2).fill({ type: "icons", ids: [2000000] }));
  });

  it("are not asked for from an older host, or while they are off", async () => {
    for (const icons of [undefined, null]) {
      const connection = new FakeConnection(shop(icons));
      shell(connection);
      expect(await wanted(connection)).toEqual([]);
    }
  });
});
