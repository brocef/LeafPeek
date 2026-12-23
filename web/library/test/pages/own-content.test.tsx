// A page of the app's own beside the sidebar: `route` is null and the page is App's children.
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ConnectionState } from "../../src/connection/connection.js";
import { App } from "../../src/pages/App.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { threePlugins, view } from "./views.js";

const STATES: ConnectionState[] = ["connecting", "connected", "reconnecting", "lost", "not_shared"];

describe("a page of the app's own", () => {
  for (const state of STATES) {
    for (const [name, given] of [["no view", null], ["a view", view({ notices: [{ text: "A notice.", tone: "warning" }] })]] as const) {
      it(`stands alone beside the sidebar while the connection is ${state} with ${name}`, () => {
        render(<App connection={new FakeConnection(given, state)} look={realLook()} route={null} go={() => undefined} foot="The foot"><h1>About</h1></App>);
        expect(screen.getByRole("main").textContent).toBe("About");
        expect(document.querySelector(".lp-dimmed")).toBeNull();
        const links = within(screen.getByRole("navigation", { name: "LeafPeek" })).getAllByRole("link");
        expect(links.map((link) => [link.getAttribute("aria-label") ?? link.textContent, link.getAttribute("aria-current")])).toEqual([["LeafPeek on GitHub", null], ["Overview", null], ["Settings", null]]);
        expect(screen.getByText("The foot")).toBeTruthy();
      });
    }
  }

  it("has the plugins in the sidebar, and is not drawn on the library's pages", () => {
    const connection = new FakeConnection(threePlugins());
    const { rerender } = render(<App connection={connection} look={realLook()} route={null} go={() => undefined}><h1>About</h1></App>);
    expect(screen.getByRole("link", { name: "Kill Counter, On" })).toBeTruthy();
    rerender(<App connection={connection} look={realLook()} route={{ page: "overview" }} go={() => undefined}><h1>About</h1></App>);
    expect(screen.queryByText("About")).toBeNull();
  });
});

describe("before the first view", () => {
  it("a foot that was given stands, and the local app's own does not", () => {
    const connection = new FakeConnection(null);
    const app = (foot?: string) => <App connection={connection} look={realLook()} route={{ page: "overview" }} go={() => undefined} foot={foot} />;
    const { rerender } = render(app("The foot"));
    expect(screen.getByText("The foot")).toBeTruthy();
    rerender(app());
    expect(document.querySelector(".lp-foot")).toBeNull();
  });
});
