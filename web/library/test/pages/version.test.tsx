// LeafPeek's version under its name at the top left: where it comes from, and that nothing is drawn for it where nobody knows it.
import { render, screen, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import { Brand } from "../../src/pages/Sidebar.js";
import { realLook, REPOSITORY } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { controls, controlsElsewhere, view } from "./views.js";

const app = (connection: FakeConnection, version?: string | null, route: Route | null = { page: "overview" }) =>
  <App connection={connection} look={realLook()} route={route} go={() => undefined} version={version} />;
const shown = () => within(screen.getByRole("navigation", { name: "LeafPeek" })).queryByText(/^Version/)?.textContent ?? null;
const drawn = () => document.querySelectorAll(".lp-version").length;

it("stands under the name when the logo is given one, and nothing is drawn for it otherwise", () => {
  const { rerender } = render(<Brand version="0.2.0" />);
  expect(screen.getByText("Version 0.2.0").parentElement).toBe(screen.getByText("LeafPeek"));
  for (const none of [undefined, null, ""]) {
    rerender(<Brand version={none} />);
    expect(drawn()).toBe(0);
    expect(document.querySelector(".lp-brand")?.textContent).toBe("LeafPeek");
  }
});

it.each([["on the computer that runs LeafPeek", controls], ["on another computer", controlsElsewhere]])("is the running LeafPeek's, from the view's controls, %s", (_, made) => {
  const connection = new FakeConnection(null, "connecting");
  const { rerender } = render(app(connection));
  expect(drawn()).toBe(0); // before the first view nobody knows it
  rerender(app(new FakeConnection(view({ controls: made({ version: "0.2.0" }) }))));
  expect(shown()).toBe("Version 0.2.0");
});

it.each([["no controls", {}], ["controls without a version", { controls: controls({ version: undefined }) }]])("is not there for a view with %s", (_, fields) => {
  render(app(new FakeConnection(view(fields))));
  expect(drawn()).toBe(0);
});

it("is the app's own where it gives one: before the first view, while no game is shared, on a page of its own, and before the view's", () => {
  for (const connection of [new FakeConnection(null, "connecting"), new FakeConnection(null, "not_shared"), new FakeConnection(view({ controls: controls({ version: "0.2.0" }) }))]) {
    for (const route of [{ page: "overview" }, null] as const) {
      const { unmount } = render(app(connection, "0.3.0", route));
      expect(shown()).toBe("Version 0.3.0");
      unmount();
    }
  }
});

it("takes no room of its own, and its colour and size are the look's", () => {
  const css = readFileSync(join(REPOSITORY, "web/library/src/styles.css"), "utf-8");
  const rule = /\.lp-version \{([^}]*)\}/.exec(css)![1];
  expect(rule).toContain("position: absolute"); // so nothing moves when it arrives
  expect(rule).toMatch(/color: var\(--lichen\)/);
  expect(rule).toMatch(/font: var\(--type-caption-weight\) var\(--type-caption-size\)/);
  expect(rule).not.toMatch(/#[0-9a-f]{3}|\dpx/i);
});
