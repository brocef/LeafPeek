// A connection that works while no game is shared: the whole shell stands, and each page says so without a word of anything wrong.
import { render, screen, within } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import type { Sentence } from "../../src/pages/sentence.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { threePlugins } from "./views.js";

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
    expect(document.querySelector(".lp-connection-text")?.textContent).toBe("Reading · 4 a second");
    expect(screen.queryByText("How to")).toBeNull();
    connection.set(null, "not_shared");
    expect(screen.queryByText("Kill Counter")).toBeNull();
  });
});
