// The scroll bars' colours: the look's, on the library's own elements alone, so that a site the library is used in keeps its own.
// jsdom draws no scroll bar, so this reads the rules; the work item's implement round has the pictures from a browser.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";
import { REPOSITORY } from "./helpers.js";

/** Each rule of a style sheet that names a scroll bar or a colour scheme: its selectors and what it says. */
function rules(...file: string[]) {
  const css = readFileSync(join(REPOSITORY, "web", ...file), "utf-8").replace(/\/\*[\s\S]*?\*\//g, "");
  return [...css.matchAll(/([^{}]+)\{([^{}]*)\}/g)].filter(([, selectors, body]) => /scrollbar|color-scheme/.test(selectors + body))
    .map(([, selectors, body]) => ({ selectors: selectors.split(",").map((s) => s.trim()), body: body.trim() }));
}

it("takes its scroll bars' colours from the look, on the library's own elements alone", () => {
  const found = rules("library", "src", "styles.css");
  expect(found).toEqual([{ selectors: [".lp-app", ".lp-parts", ".lp-table", ".lp-row"], body: "scrollbar-color: var(--moss) transparent;" }]);
});

it("colours the window's own scroll bar in the local app, whose page is all LeafPeek's", () => {
  expect(rules("local-app", "src", "page.css")).toEqual([{ selectors: ["html"], body: "scrollbar-color: var(--moss) var(--loam);" }]);
});
