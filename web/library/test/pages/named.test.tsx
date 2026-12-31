// Whose plugin it is: wherever a page says the title of a plugin that was loaded from a file, the sign stands before it. Every page is drawn and searched, so a new place without the sign is found here.
import { act, fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { FakePlugins, keptOf, ownOf } from "./fake-plugins.js";
import { controls, pluginEntry, view } from "./views.js";

const NAME = "zanzibar", TITLE = "Zanzibar Prices";
/** An address of each page; a new page does not compile without one here. */
const ROUTES: Record<Route["page"], Route> = { overview: { page: "overview" }, plugin: { page: "plugin", name: NAME }, settings: { page: "settings", owner: NAME }, controls: { page: "controls" }, plugins: { page: "plugins" } };
const HEARD = ["aria-label", "title", "alt", "placeholder", "aria-description"];

/** Every place of the page that says the title, and whether the sign is there. On "Manage plugins", which is about plugins from files, a stranger's words stand in marks and a frame of their own (Stranger.tsx). */
function places(): { where: string; signed: boolean }[] {
  const found: { where: string; signed: boolean }[] = [];
  for (const element of document.body.querySelectorAll("*")) {
    for (const name of HEARD) {
      const said = element.getAttribute(name);
      if (said?.includes(TITLE)) found.push({ where: `${name}="${said}"`, signed: said.includes(`from a file: ${TITLE}`) });
    }
    for (const node of element.childNodes) {
      if (node.nodeType !== Node.TEXT_NODE || !node.textContent?.includes(TITLE)) continue;
      const before = (node as Text).previousSibling?.previousSibling; // between them stands the space
      const signed = element.matches(".lp-stranger") || (before instanceof Element && before.matches(".lp-from-file[aria-label='from a file']")) || node.textContent.includes(`from a file: ${TITLE}`);
      found.push({ where: `<${element.tagName.toLowerCase()} class="${element.className}">${node.textContent}`, signed });
    }
  }
  return found;
}

async function shown(from: "file" | "leafpeek", problem: string, route: Route) {
  const plugins = [pluginEntry(NAME, { title: TITLE, short_title: "Prices", from, problem, own_page: true })];
  const given = view({ elements: 1, plugins, silent: [NAME], unsaved: { [NAME]: ["started"] }, controls: controls(), declarations: { core: [], [NAME]: [] } });
  const listed = new FakePlugins();
  if (from === "file") listed.kept.plugins = [keptOf({ name: NAME, title: TITLE, called: TITLE, on: false, why: problem })];
  else listed.kept.own = [ownOf({ name: NAME, title: TITLE, problem })];
  const drawn = render(<App connection={new FakeConnection(given)} look={realLook()} route={route} go={() => undefined} plugins={route.page === "plugins" ? listed : undefined} />);
  await act(async () => undefined); // the list of "Manage plugins"
  if (route.page === "controls") fireEvent.click(screen.getByRole("button", { name: "Shut down LeafPeek" })); // its question names the settings that are not saved
  return drawn;
}

describe("the title of a plugin", () => {
  const problems = ["", "It stopped.", `${TITLE} stopped.`];

  it("has the sign before it wherever a page says it, when the plugin was loaded from a file", async () => {
    // The side bar says it twice on each page. The least number of places in which each page itself says it
    const least = { overview: 3, plugin: 2, settings: 1, controls: 1, plugins: 1 };
    for (const route of Object.values(ROUTES)) {
      for (const problem of problems) {
        const { unmount } = await shown("file", problem, route), found = places();
        expect(found.filter(({ signed }) => !signed), `${route.page}, ${problem}`).toEqual([]);
        expect(found.length, `${route.page}: ${found.map(({ where }) => where).join("\n")}`).toBeGreaterThanOrEqual(2 + least[route.page] + (problem && (route.page === "overview" || route.page === "plugin") ? 1 : 0));
        unmount();
      }
    }
  });

  it("stands alone when the plugin came with LeafPeek", async () => {
    for (const route of Object.values(ROUTES)) {
      for (const problem of problems) {
        const { unmount } = await shown("leafpeek", problem, route);
        expect(document.querySelector(".lp-from-file, .lp-loaded")).toBeNull();
        if (route.page !== "plugins") expect(document.body.innerHTML).not.toContain("from a file"); // that page speaks of files with every plugin
        expect(places().length).toBeGreaterThan(2);
        unmount();
      }
    }
  });

  it("is heard after the words from a file, and the plugin's own page says where it is from", async () => {
    await shown("file", `${TITLE} stopped.`, ROUTES.plugin);
    expect(screen.getByRole("heading", { level: 1, name: `from a file ${TITLE}` })).toBeTruthy();
    expect(screen.getByRole("link", { name: `from a file: ${TITLE}, Problem` })).toBeTruthy();
    expect(screen.getByText("Loaded from a file")).toBeTruthy();
    expect(document.querySelector(".lp-banner-text")?.textContent).toBe(`file ${TITLE} stopped.`);
  });

  it("is said with a problem that does not name the plugin", async () => {
    await shown("file", "It stopped.", ROUTES.plugin);
    expect(document.querySelector(".lp-banner-text")?.textContent).toBe(`file ${TITLE}: It stopped.`);
  });
});
