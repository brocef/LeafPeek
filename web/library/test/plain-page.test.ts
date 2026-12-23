// The plain page for one plugin (leafpeek/host/web/panel.html), run as it is: what it leaves out of the panel.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";
import { REPOSITORY } from "./helpers.js";

it("shows each group of a plugin's drawings as the plugin declares it", () => {
  const page = readFileSync(join(REPOSITORY, "leafpeek", "host", "web", "panel.html"), "utf-8");
  document.body.innerHTML = '<div id="problem"></div><div id="panel"></div>';
  new Function(/<script>([\s\S]*)<\/script>/.exec(page)?.[1] ?? "")();
  const line = (text: string, when?: unknown) => ({ type: "row", pieces: [{ text }], ...(when === undefined ? {} : { when }) });
  const panel = [line("always"), line("shown", { list: true }), line("hidden", { more: true }), line("in place of hidden", { more: false }), line("both", { list: true, more: true }),
    line("unknown group", { other: true }), line("odd", 5)];
  const groups = [{ name: "list", description: "", shown: true }, { name: "more", description: "", shown: false }];
  const said = (plugin: object) => {
    window.dispatchEvent(new MessageEvent("message", { source: window, data: { type: "view", plugin: { title: "A", problem: "", panel, ...plugin } } }));
    return [...document.querySelectorAll("#panel > div")].map((row) => row.textContent);
  };
  expect(said({ groups })).toEqual(["always", "shown", "in place of hidden", "unknown group", "odd"]);
  expect(said({ groups: "x" })).toEqual(["always", "shown", "hidden", "both", "unknown group", "odd"]);
});
