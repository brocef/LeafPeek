// The tone of a whole part (pairs, section, table, chart, input): its sign, its colour and what a screen reader is given. The
// overlay's side is in tests/test_overlay_layout.py, and both read tests/ui_parts/tones.json.
import { render } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { Sign } from "../../src/parts/Toned.js";
import type { Tone } from "../../src/read/types.js";
import { realLook, REPOSITORY, within } from "../helpers.js";

interface Case { tone: Tone; sign: string; word: string }
const CASES: Case[] = JSON.parse(readFileSync(join(REPOSITORY, "tests", "ui_parts", "tones.json"), "utf-8")).cases;

/** What is seen of an element: its text without what is only for a screen reader. */
function seen(element: Element): string {
  const copy = element.cloneNode(true) as Element;
  for (const hidden of copy.querySelectorAll(".lp-unseen")) hidden.remove();
  return (copy.textContent ?? "").trim();
}

/** What a screen reader is given of an element: its text without what is hidden from it. */
function said(element: Element): string {
  const copy = element.cloneNode(true) as Element;
  for (const hidden of copy.querySelectorAll("[aria-hidden=true]")) hidden.remove();
  return (copy.textContent ?? "").trim();
}

describe("the sign", () => {
  it("has a shared case for every tone", () => {
    expect(CASES.map((c) => c.tone).sort()).toEqual(Object.keys(realLook()).sort());
  });

  it.each(CASES)("of $tone is drawn and said as the shared case gives", ({ tone, sign, word }) => {
    const { container } = render(within(<Sign tone={tone} />));
    expect(seen(container)).toBe(sign);
    expect(said(container)).toBe(word);
  });
});
