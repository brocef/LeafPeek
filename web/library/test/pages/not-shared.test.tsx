// A connection that works while no game is shared: the whole shell stands, and each page says so without a word of anything wrong.
import { act, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import type { Sentence } from "../../src/pages/sentence.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, threePlugins, view } from "./views.js";

const PAGES: [string, Route, string, RegExp][] = [
  ["the Overview", { page: "overview" }, "Overview", /what LeafPeek reads.*while a game is shared/],
  ["Settings", { page: "settings" }, "Settings", /settings.*while a game is shared/i],
  ["one owner's Settings", { page: "settings", owner: "kills" }, "Settings", /settings.*while a game is shared/i],
  ["a plugin's page", { page: "plugin", name: "Your password is wrong" }, "Plugins", /plugin.*while a game is shared/i],
];

function shell(route: Route, view: unknown = null, howToShare?: ReactNode, says?: Sentence) {
  const connection = new FakeConnection(view, "not_shared");
  render(<App connection={connection} look={realLook()} route={route} go={() => undefined} foot="The foot" howToShare={howToShare} says={says} />);
  return connection;
}

const line = () => document.querySelector(".lp-connection") as HTMLElement;

describe("while no game is shared", () => {
  it("the sidebar is whole, and its line says so calmly", () => {
    shell({ page: "settings" });
    const sidebar = within(screen.getByRole("navigation", { name: "LeafPeek" }));
    expect(sidebar.getAllByRole("link").map((link) => [link.textContent, link.getAttribute("aria-current")])).toEqual([["", null], ["Overview", null], ["Settings", "page"]]);
    for (const text of ["LeafPeek", "Plugins", "The foot"]) expect(sidebar.getByText(text)).toBeTruthy();
    expect(line().textContent).toBe("No game is shared");
    expect(line().classList.contains("lp-tone-neutral")).toBe(true);
  });

  for (const [name, route, heading, sentence] of PAGES) {
    it(`${name} says what it shows once one is, with no banner and nothing dimmed`, () => {
      shell(route);
      const main = within(screen.getByRole("main"));
      expect(main.getByRole("heading", { level: 1 }).textContent).toBe(heading);
      expect(main.getByText(sentence)).toBeTruthy();
      expect(document.querySelector(".lp-banner, .lp-dimmed")).toBeNull();
      expect(screen.queryByText(/password/)).toBeNull(); // a name out of an address, which anybody can write
    });

    it(`${name} says how to share one, where the app tells`, () => {
      shell(route, null, <button>Share the game</button>);
      expect(within(screen.getByRole("main")).getByRole("button", { name: "Share the game" })).toBeTruthy();
    });
  }

  it("the app's own sentence stands in the sidebar and heads the card, in place of the library's", () => {
    shell({ page: "overview" }, null, <button>Start</button>, { text: "Checking the window", tone: "info", banner: false });
    expect(line().textContent).toBe("Checking the window");
    expect(line().classList.contains("lp-tone-info")).toBe(true);
    const card = within(screen.getByRole("region", { name: "Checking the window" }));
    expect(card.getByRole("heading", { level: 2 }).textContent).toBe("Checking the window");
    expect(card.getByRole("button", { name: "Start" })).toBeTruthy();
    expect(screen.queryByText("No game is shared")).toBeNull();
    expect(document.querySelector(".lp-banner")).toBeNull();
  });

  it("a view from before is not drawn, and one that comes is", () => {
    const connection = shell({ page: "overview" }, threePlugins(), <p>How to</p>);
    expect(screen.queryByText("Kill Counter")).toBeNull();
    connection.set(threePlugins());
    expect(screen.getAllByText("Kill Counter").length).toBe(2);
    expect(document.querySelector(".lp-connection-text")?.textContent).toBe("Reading");
    expect(screen.queryByText("How to")).toBeNull();
    connection.set(null, "not_shared");
    expect(screen.queryByText("Kill Counter")).toBeNull();
  });
});

/** What a reader that looks at what is kept gives: the Market Analyzer runs, and the others are held back. */
const kept = (market: Record<string, unknown> = {}, more: Record<string, unknown> = {}) => view({
  reading: { state: "waiting", reason: null, per_second: null }, notices: [{ text: "A file was made anew.", tone: "warning" }], icons: {},
  plugins: [
    pluginEntry("debugger", { title: "Debugger", on: false }),
    pluginEntry("market", { title: "Market Analyzer", from: "leafpeek", without_game: true, ...market, web_panel: [
      { type: "input", id: "search", button: "Search", placeholder: "Search an item", value: "" },
      { type: "table", columns: ["Item", "Sold"], rows: [{ cells: [{ text: "Opal", item: 4020104 }, { price: 775 }] }] },
    ] }),
    pluginEntry("tracker", { title: "Progression Tracker", on: false, panel: [{ type: "stat", label: "EXP gained", value: 480 }] }),
  ],
  ...more,
});
const MARKET: Route = { page: "plugin", name: "market" };
const inSidebar = () => within(screen.getByRole("navigation", { name: "LeafPeek" })).getAllByRole("link").map((link) => link.textContent);

describe("while no game is shared and LeafPeek looks at what is kept", () => {
  it("the page of a plugin that is of use without a game is drawn, with how to share one and the view's notices above it, and nothing is dimmed", () => {
    shell(MARKET, kept(), <button>Share the game</button>);
    const main = screen.getByRole("main"), card = within(main).getByRole("region", { name: "No game is shared" });
    expect(within(main).getByRole("heading", { level: 1 }).textContent).toBe("Market Analyzer");
    expect(within(card).getByRole("button", { name: "Share the game" })).toBeTruthy();
    expect(within(main).getByText("Opal")).toBeTruthy();
    expect(within(main).queryByText(/while a game is shared/)).toBeNull();
    const order = [card, within(main).getByText("A file was made anew."), within(main).getByRole("heading", { level: 1 }), within(main).getByText("Opal")];
    for (const [at, one] of order.slice(1).entries()) expect(order[at].compareDocumentPosition(one) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(document.querySelector(".lp-dimmed")).toBeNull();
    expect([line().textContent, document.querySelector(".lp-pace")]).toEqual(["No game is shared", null]);
  });

  it("what is typed there and its switch reach LeafPeek", async () => {
    const connection = shell(MARKET, kept()), user = userEvent.setup();
    await user.type(screen.getByRole("textbox"), "Opal{Enter}");
    await user.click(screen.getByRole("switch", { name: "Run" }));
    expect(connection.sent.filter(({ type }) => type !== "icons")).toEqual([{ type: "input", plugin: "market", id: "search", text: "Opal" }, { type: "turn", plugin: "market", on: false }]);
  });

  it("items have their pictures where the view has them, and others are asked for", async () => {
    const connection = shell(MARKET, kept({}, { icons: { 4020104: "3f9a01bc" } }));
    expect(document.querySelector("img")?.getAttribute("src")).toBe("/item-icons/4020104-3f9a01bc.png");
    connection.set(kept(), "not_shared");
    await act(async () => undefined);
    expect(connection.sent).toEqual([{ type: "icons", ids: [4020104] }]);
  });

  it("one that the player has turned off has its page and its switch", async () => {
    const connection = shell(MARKET, kept({ on: false, started: false, settings: { started: false } }));
    expect(document.querySelector(".lp-nav-item .lp-state-off")).not.toBeNull();
    await userEvent.setup().click(screen.getByRole("switch", { name: "Run" }));
    expect(connection.sent.at(-1)).toEqual({ type: "turn", plugin: "market", on: true });
  });

  it("the sidebar lists that plugin alone", () => {
    shell({ page: "overview" }, kept());
    expect(inSidebar().filter((text) => /Debugger|Market|Tracker/.test(text ?? ""))).toHaveLength(1);
    expect(inSidebar().some((text) => text?.startsWith("Market Analyzer"))).toBe(true);
    expect(screen.queryByText("None while no game is shared")).toBeNull();
  });

  for (const [name, route, heading, sentence] of PAGES) {
    it(`${name} says what it does without one, and nothing of the view`, () => {
      shell(route, kept(), <button>Share the game</button>);
      const main = within(screen.getByRole("main"));
      expect(main.getByRole("heading", { level: 1 }).textContent).toBe(heading);
      expect(main.getByText(sentence)).toBeTruthy();
      expect(main.getByRole("button", { name: "Share the game" })).toBeTruthy();
      for (const text of [/Opal/, /anew/, /EXP gained/, /password/]) expect(main.queryByText(text)).toBeNull();
    });
  }

  it("the page of another plugin has its title and one line, and nothing of what it drew", () => {
    shell({ page: "plugin", name: "tracker" }, kept(), <button>Share the game</button>);
    const main = within(screen.getByRole("main"));
    expect(main.getByRole("heading", { level: 1 }).textContent).toBe("Progression Tracker");
    expect(main.getByText("You see the Progression Tracker here while a game is shared.")).toBeTruthy();
    expect(main.getByRole("button", { name: "Share the game" })).toBeTruthy();
    for (const text of [/EXP gained/, /anew/]) expect(main.queryByText(text)).toBeNull();
    expect(screen.queryByRole("switch")).toBeNull();
  });

  it("without a plugin of that kind in the view nothing of it is drawn, on any page", () => {
    for (const route of [...PAGES.map(([, one]) => one), MARKET, { page: "plugin", name: "tracker" } as const]) {
      const { unmount } = render(<App connection={new FakeConnection(kept({ without_game: undefined }), "not_shared")} look={realLook()} route={route} go={() => undefined} />);
      expect(screen.getByText("None while no game is shared")).toBeTruthy();
      for (const text of [/Opal/, /anew/, /Market Analyzer/, /Progression Tracker/]) expect(screen.queryByText(text)).toBeNull();
      unmount();
    }
  });

  it("once a game is shared everything is drawn as ever", () => {
    const connection = shell(MARKET, kept(), <p>How to</p>);
    connection.set(kept({ without_game: undefined }));
    expect(screen.queryByText("How to")).toBeNull();
    expect(inSidebar().filter((text) => /Debugger|Market|Tracker/.test(text ?? ""))).toHaveLength(3);
  });
});
