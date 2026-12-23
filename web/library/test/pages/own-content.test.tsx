// A page of the app's own beside the sidebar: `route` is null and the page is App's children.
import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import type { ConnectionState } from "../../src/connection/connection.js";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import { realLook, withStyles } from "../helpers.js";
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
        expect(links.map((link) => [link.textContent, link.getAttribute("aria-current")])).toEqual([["", null], ["Overview", null], ["Settings", null]]);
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

describe("the app's own strip", () => {
  const ROUTES: (Route | null)[] = [{ page: "overview" }, { page: "settings" }, { page: "plugin", name: "kills" }, null];

  it("stands first beside the sidebar, above the notices, on every page and whatever the connection does", () => {
    for (const state of STATES) {
      for (const given of [null, threePlugins()]) {
        for (const route of ROUTES) {
          const { unmount } = render(<App connection={new FakeConnection(given, state)} look={realLook()} route={route} go={() => undefined}
            top={<button>Stop sharing</button>} notices={[{ text: "There is news.", tone: "info" }]}><h1>About</h1></App>);
          const first = screen.getByRole("main").firstElementChild!;
          expect(first.textContent, `${state} ${route?.page}`).toBe("Stop sharing");
          expect(first.nextElementSibling!.textContent).toContain("There is news.");
          unmount();
        }
      }
    }
  });

  it("is not dimmed with the page, whose values are old", () => {
    withStyles();
    render(<App connection={new FakeConnection(threePlugins(), "reconnecting", 1)} look={realLook()} route={{ page: "overview" }} go={() => undefined} top="The strip" />);
    const main = screen.getByRole("main");
    const opacity = (part: Element) => getComputedStyle(part).opacity || "1";
    const [strip, ...rest] = main.children;
    expect([main, strip!].map(opacity)).toEqual(["1", "1"]);
    expect(rest.length).toBeGreaterThan(1);
    expect(new Set(rest.map(opacity))).toEqual(new Set(["0.4"]));
  });

  it("leaves nothing behind when there is none", () => {
    render(<App connection={new FakeConnection(threePlugins())} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
    expect(document.querySelector(".lp-top")).toBeNull();
  });
});

describe("the app's own sentence", () => {
  const ended = { text: "Sharing has ended", tone: "warning", banner: true } as const;
  const line = () => document.querySelector(".lp-connection-text")!.textContent;
  const banners = () => [...document.querySelectorAll(".lp-banner-text")].map((banner) => banner.textContent);

  it("takes the place of the library's in the sidebar and as the banner, also before the first view", () => {
    for (const given of [null, view({ reading: { state: "no_picture", reason: "stream_lost" } })]) {
      const app = (says?: typeof ended | null) => <App connection={new FakeConnection(given, "connected")} look={realLook()} route={{ page: "overview" }} go={() => undefined} says={says} />;
      const { rerender, unmount } = render(app(ended));
      expect([line(), banners()]).toEqual(["Sharing has ended", ["Sharing has ended"]]);
      for (const none of [null, undefined]) {
        rerender(app(none));
        expect(line()).not.toBe("Sharing has ended");
        expect(banners()).toEqual([line()]);
      }
      unmount();
    }
  });

  it("is no banner when it does not ask for one, nor on a page of the app's own", () => {
    const app = (route: Route | null, banner: boolean) => <App connection={new FakeConnection(view(), "lost")} look={realLook()} route={route} go={() => undefined} says={{ ...ended, banner }} />;
    const { rerender } = render(app({ page: "overview" }, false));
    expect([line(), banners()]).toEqual(["Sharing has ended", []]);
    rerender(app(null, true));
    expect([line(), banners()]).toEqual(["Sharing has ended", []]);
  });

  it("stands as a banner while no game is shared too, when it asks for one", () => {
    render(<App connection={new FakeConnection(null, "not_shared")} look={realLook()} route={{ page: "overview" }} go={() => undefined} says={ended} />);
    expect(banners()).toEqual(["Sharing has ended"]);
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
