// What the component tests share: the real look, drawing a part from JSON, and a send that records what it was given.
import { render } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { ReactElement } from "react";
import { vi } from "vitest";
import { readLook, type Look } from "../src/look/look.js";
import { LookContext } from "../src/look/LookContext.js";
import { PartsContext, type Send } from "../src/parts/context.js";
import { Parts } from "../src/parts/Parts.js";
import { read } from "../src/read/read.js";

export const REPOSITORY = join(import.meta.dirname, "..", "..", "..");

/** leafpeek/look/look.json, read as the app reads it. */
export function realLook(): Look {
  return readLook(JSON.parse(readFileSync(join(REPOSITORY, "leafpeek", "look", "look.json"), "utf-8")));
}

/** Puts look.css and styles.css into the test's document, so getComputedStyle gives the colours a browser would (jsdom
 * resolves var(), inherit and currentColor). test/setup.ts takes them out after each test. */
export function withStyles(): void {
  for (const file of [join(REPOSITORY, "web", "library", "look", "look.css"), join(REPOSITORY, "web", "library", "src", "styles.css")]) {
    const style = document.createElement("style");
    style.dataset.lpTest = "";
    style.textContent = readFileSync(file, "utf-8");
    document.head.append(style);
  }
}

/** A tone's colour as getComputedStyle writes it, from look.css. */
export function toneColour(tone: string): string {
  const css = readFileSync(join(REPOSITORY, "web", "library", "look", "look.css"), "utf-8");
  const hex = new RegExp(`--${tone}: #([0-9A-Fa-f]{6});`).exec(css)![1];
  const [r, g, b] = [0, 2, 4].map((at) => parseInt(hex.slice(at, at + 2), 16));
  return `rgb(${r}, ${g}, ${b})`;
}

/** A shared case of tests/ui_parts/display.json, by its name. */
export function displayCase(name: string): { plugin: any; read: any } {
  const cases = JSON.parse(readFileSync(join(REPOSITORY, "tests", "ui_parts", "display.json"), "utf-8")).cases;
  const found = cases.find((c: { name: string }) => c.name === name);
  if (!found) throw new Error(`no case named ${name}`);
  return found;
}

/** A send that records every message. */
export function recorder() {
  return vi.fn<Send>();
}

export const PLUGIN = "kill_counter";

/** The JSON parts as one plugin's panel, read with `read` and drawn by Parts, in both contexts. */
export function partsElement(panel: unknown[], { send = null, look = realLook() }: { send?: Send | null; look?: Look } = {}) {
  return (
    <LookContext.Provider value={look}>
      <Parts plugin={PLUGIN} parts={read({ panel }).panel} send={send} />
    </LookContext.Provider>
  );
}

/** Draws the JSON parts; `again` draws a new view of the same plugin in the same place. */
export function draw(panel: unknown[], options: { send?: Send | null; look?: Look } = {}) {
  const drawn = render(partsElement(panel, options));
  return { ...drawn, again: (next: unknown[]) => drawn.rerender(partsElement(next, options)) };
}

/** An element wrapped in the look and a plugin's sending, for a test of one component. */
export function within(element: ReactElement, { send = null, look = realLook() }: { send?: Send | null; look?: Look } = {}) {
  return (
    <LookContext.Provider value={look}>
      <PartsContext.Provider value={{ plugin: PLUGIN, send }}>{element}</PartsContext.Provider>
    </LookContext.Provider>
  );
}
