// What the component tests share: the real look, drawing a part from JSON, and a send that records what it was given.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { ReactElement } from "react";
import { vi } from "vitest";
import { readLook, type Look } from "../src/look/look.js";
import { LookContext } from "../src/look/LookContext.js";
import { PartsContext, type Send } from "../src/parts/context.js";

export const REPOSITORY = join(import.meta.dirname, "..", "..", "..");

/** leafpeek/look/look.json, read as the app reads it. */
export function realLook(): Look {
  return readLook(JSON.parse(readFileSync(join(REPOSITORY, "leafpeek", "look", "look.json"), "utf-8")));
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

/** An element wrapped in the look and a plugin's sending, for a test of one component. */
export function within(element: ReactElement, { send = null, look = realLook() }: { send?: Send | null; look?: Look } = {}) {
  return (
    <LookContext.Provider value={look}>
      <PartsContext.Provider value={{ plugin: PLUGIN, send }}>{element}</PartsContext.Provider>
    </LookContext.Provider>
  );
}
