// The tone of a whole part (pairs, section, table, chart, input): its sign, its colour and what a screen reader is given. The
// overlay's side is in tests/test_overlay_layout.py, and both read tests/ui_parts/tones.json.
import { fireEvent, render, screen } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { Sign } from "../../src/parts/Toned.js";
import type { Tone } from "../../src/read/types.js";
import { draw, realLook, recorder, REPOSITORY, toneColour, within, withStyles } from "../helpers.js";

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

const TONED = CASES.filter((c) => c.tone !== "neutral");
const colourOf = (element: Element) => getComputedStyle(element).color;

const PAIRS = { type: "pairs", pairs: [
  { label: "Mesos", value: { price: 744000 } }, { label: "Map", value: { text: "Henesys", mark: "up" } },
  { label: "Level", value: { text: "up", tone: "good" } }, { label: "Deaths", value: { text: "2", tone: "bad" } },
] };
const SECTION = { type: "section", title: "Potions", parts: [
  { type: "row", pieces: [{ text: "White Potion" }] }, { type: "pairs", pairs: [{ label: "Left", value: "12" }] },
] };
const TABLE = { type: "table", columns: ["Item", "Price"], rows: [{ cells: ["Opal Ore", "5"] }, { cells: ["Steel Ore", "6"], tone: "bad" }] };
const TITLED = { ...TABLE, title: "Listed now" };
const CHART = { type: "chart", title: "Prices", series: [{ name: "Sold", points: [], tone: "good" }] };
const INPUT = { type: "input", id: "search", button: "Search", placeholder: "Item name" };

/** An element's HTML, with the ids React makes for each drawing written alike. */
const htmlOf = (element: Element) => element.innerHTML.replace(/"_r_\w+_"/g, '"ID"');

describe.each(TONED)("a whole part in the tone $tone", ({ tone, sign, word }) => {
  const oneSign = (container: Element) => {
    const signs = container.querySelectorAll(".lp-sign");
    expect(signs).toHaveLength(1);
    expect(colourOf(signs[0])).toBe(toneColour(tone));
    return signs[0];
  };

  it("draws pairs with the sign before the first label and the values in the tone", () => {
    withStyles();
    const { container } = draw([{ ...PAIRS, tone }]);
    const [labels, values] = ["dt", "dd"].map((tag) => [...container.querySelectorAll(tag)]);
    expect(labels[0].contains(oneSign(container))).toBe(true);
    expect(labels.map(seen)).toEqual([`${sign} Mesos`, "Map", "Level", "Deaths"]);
    expect(said(labels[0])).toBe(`${word} Mesos`);
    expect(labels.map(colourOf)).toEqual(labels.map(() => toneColour("lichen")));
    expect(values.map(seen)).toEqual(["744K", "▲Henesys", "✓up", "✕2"]);
    expect(values.map((v) => colourOf(v.querySelector(".lp-figure")!))).toEqual([tone, tone, "good", "bad"].map(toneColour));
  });

  it("draws a section with the sign and the tone on its title alone, and names its button by both", () => {
    withStyles();
    const { container } = draw([{ ...SECTION, tone }]);
    const title = screen.getByRole("button", { name: `${word} Potions` });
    expect(title.contains(oneSign(container))).toBe(true);
    expect(seen(title)).toBe(`▾${sign} Potions`);
    expect(colourOf(title.querySelector(".lp-chevron + span")!)).toBe(toneColour(tone));
    const inside = (drawn: Element) => htmlOf(drawn.querySelector(".lp-section-body")!);
    expect(inside(container)).toBe(inside(draw([SECTION]).container));
  });

  it("draws a table with the sign and the tone on its title alone", () => {
    withStyles();
    const { container } = draw([{ ...TITLED, tone }]);
    const title = container.querySelector(".lp-table-title")!;
    expect(title.contains(oneSign(container))).toBe(true);
    expect([seen(title), said(title)]).toEqual([`${sign} Listed now`, `${word} Listed now`]);
    expect(colourOf(title.firstElementChild!)).toBe(toneColour(tone));
    const table = (drawn: Element) => htmlOf(drawn.querySelector("table")!);
    expect(table(container)).toBe(table(draw([TITLED]).container));
  });

  it("draws a table without a title with the sign before the first column title and every column title in the tone", () => {
    withStyles();
    for (const paging of [{}, { id: "t", total: 2, offset: 0 }]) { // sorted by its headers, or paged with plain ones
      const { container, unmount } = draw([{ ...TABLE, ...paging, sort: { column: 0 }, tone }]);
      const titles = [...container.querySelectorAll("th")];
      expect(titles[0].contains(oneSign(container))).toBe(true);
      expect(titles.map(seen)).toEqual([`${sign} Item ▲`, "Price"]);
      expect(titles.map((t) => colourOf(t.querySelector(".lp-tone-" + tone)!))).toEqual([toneColour(tone), toneColour(tone)]);
      const body = (drawn: Element) => htmlOf(drawn.querySelector("tbody")!);
      expect(body(container)).toBe(body(draw([{ ...TABLE, ...paging, sort: { column: 0 } }]).container));
      unmount();
    }
  });

  it("draws a chart with the sign and the tone on its title, or the sign alone where it has none", () => {
    withStyles();
    const { container, unmount } = draw([{ ...CHART, tone }]);
    const title = container.querySelector("figcaption")!;
    expect(title.contains(oneSign(container))).toBe(true);
    expect([seen(title), said(title)]).toEqual([`${sign} Prices`, `${word} Prices`]);
    expect(colourOf(title.firstElementChild!)).toBe(toneColour(tone));
    expect(colourOf(container.querySelector(".lp-chart-legend li")!)).toBe(toneColour("good"));
    unmount();
    const untitled = draw([{ ...CHART, title: undefined, tone }]).container;
    expect(oneSign(untitled).closest("figcaption")).toBeTruthy();
    expect(seen(untitled.querySelector("figcaption")!)).toBe(sign);
  });
});

describe.each(TONED)("an input in the tone $tone", ({ tone, sign, word }) => {
  it("shows the sign before the field, whose border has the tone's colour, and describes the field by the word", () => {
    withStyles();
    const { container } = draw([{ ...INPUT, tone }], { send: recorder() });
    const field = screen.getByRole("textbox", { name: "Item name", description: word });
    expect(getComputedStyle(field).borderTopColor).toBe(toneColour(tone));
    expect(colourOf(field)).toBe(toneColour("vellum"));
    expect(field.hasAttribute("aria-invalid")).toBe(false);
    const signs = container.querySelectorAll(".lp-sign");
    expect(signs).toHaveLength(1);
    expect(seen(signs[0])).toBe(sign);
    expect(colourOf(signs[0])).toBe(toneColour(tone));
    expect(signs[0].compareDocumentPosition(field) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
  });

  it("is disabled when nothing can be sent, with the sign outside the field and the button", () => {
    const { container } = draw([{ ...INPUT, tone }]);
    const controls = [screen.getByRole("textbox"), screen.getByRole("button", { name: "Search" })];
    for (const control of controls) {
      expect((control as HTMLInputElement | HTMLButtonElement).disabled).toBe(true);
      expect(control.contains(container.querySelector(".lp-sign"))).toBe(false);
    }
    expect(seen(container.querySelector(".lp-sign")!)).toBe(sign);
  });

  it("sends what was typed as an input with no tone does", () => {
    const send = recorder();
    draw([{ ...INPUT, tone }], { send });
    fireEvent.change(screen.getByRole("textbox"), { target: { value: "opal" } });
    fireEvent.click(screen.getByRole("button", { name: "Search" }));
    expect(send).toHaveBeenCalledWith({ type: "input", id: "search", text: "opal", plugin: "kill_counter" });
  });
});

describe("whole parts with no tone", () => {
  // Written down from the page as it was before whole parts' tones were drawn.
  const WRITTEN: [string, object, string][] = [
    ["pairs", PAIRS, [
      '<div class="lp-parts"><div class="lp-part lp-part-pairs">',
      '<dl class="lp-pairs">',
      '<div class="lp-pair"><dt>Mesos</dt><dd><span class="lp-value lp-tone-neutral" title="744,000"><span class="lp-value-main"><span class="lp-figure">744K</span></span></span></dd></div>',
      '<div class="lp-pair"><dt>Map</dt><dd><span class="lp-value lp-tone-neutral"><span class="lp-value-main"><span class="lp-mark">▲</span><span class="lp-figure">Henesys</span></span></span></dd></div>',
      '<div class="lp-pair"><dt>Level</dt><dd><span class="lp-value lp-tone-good lp-strength-3"><span class="lp-value-main"><span class="lp-mark">✓</span><span class="lp-figure">up</span></span></span></dd></div>',
      '<div class="lp-pair"><dt>Deaths</dt><dd><span class="lp-value lp-tone-bad lp-strength-3"><span class="lp-value-main"><span class="lp-mark">✕</span><span class="lp-figure">2</span></span></span></dd></div></dl></div></div>',
    ].join("")],
    ["a section", SECTION, [
      '<div class="lp-parts"><div class="lp-part lp-part-section">',
      '<section class="lp-section"><h3 class="lp-section-title"><button type="button" aria-expanded="true" aria-controls="ID"><span class="lp-chevron" aria-hidden="true">▾</span>Potions</button></h3>',
      '<div id="ID" class="lp-section-body"><div class="lp-part lp-part-row"><div class="lp-row lp-tone-neutral"><span>White Potion</span></div></div><div class="lp-part lp-part-pairs">',
      '<dl class="lp-pairs">',
      '<div class="lp-pair"><dt>Left</dt><dd><span class="lp-value lp-tone-neutral"><span class="lp-value-main"><span class="lp-figure">12</span></span></span></dd></div></dl></div></div></section></div></div>',
    ].join("")],
    ["a table with a title", TITLED, [
      '<div class="lp-parts"><div class="lp-part lp-part-table"><div class="lp-table"><div class="lp-table-title">Listed now</div>',
      '<table><thead>',
      '<tr><th scope="col"><button type="button" class="lp-sort">Item</button></th><th scope="col"><button type="button" class="lp-sort">Price</button></th></tr></thead><tbody>',
      '<tr class="lp-table-row lp-tone-neutral"><td><span class="lp-value lp-tone-neutral"><span class="lp-value-main"><span class="lp-figure">Opal Ore</span></span></span></td><td><span class="lp-value lp-tone-neutral"><span class="lp-value-main"><span class="lp-figure">5</span></span></span></td></tr>',
      '<tr class="lp-table-row lp-tone-bad lp-strength-3"><td><span class="lp-mark lp-row-mark">✕</span><span class="lp-value lp-tone-bad lp-strength-3"><span class="lp-value-main"><span class="lp-figure">Steel Ore</span></span></span></td><td><span class="lp-value lp-tone-bad lp-strength-3"><span class="lp-value-main"><span class="lp-figure">6</span></span></span></td></tr></tbody></table></div></div></div>',
    ].join("")],
    ["a table without a title", TABLE, [
      '<div class="lp-parts"><div class="lp-part lp-part-table"><div class="lp-table">',
      '<table><thead>',
      '<tr><th scope="col"><button type="button" class="lp-sort">Item</button></th><th scope="col"><button type="button" class="lp-sort">Price</button></th></tr></thead><tbody>',
      '<tr class="lp-table-row lp-tone-neutral"><td><span class="lp-value lp-tone-neutral"><span class="lp-value-main"><span class="lp-figure">Opal Ore</span></span></span></td><td><span class="lp-value lp-tone-neutral"><span class="lp-value-main"><span class="lp-figure">5</span></span></span></td></tr>',
      '<tr class="lp-table-row lp-tone-bad lp-strength-3"><td><span class="lp-mark lp-row-mark">✕</span><span class="lp-value lp-tone-bad lp-strength-3"><span class="lp-value-main"><span class="lp-figure">Steel Ore</span></span></span></td><td><span class="lp-value lp-tone-bad lp-strength-3"><span class="lp-value-main"><span class="lp-figure">6</span></span></span></td></tr></tbody></table></div></div></div>',
    ].join("")],
    ["a chart", CHART, [
      '<div class="lp-parts"><div class="lp-part lp-part-chart">',
      '<figure class="lp-chart"><figcaption class="lp-chart-title">Prices</figcaption><div class="lp-empty">Nothing in this range</div><div class="lp-chart-readout" aria-live="polite"></div>',
      '<ul class="lp-chart-legend"><li class="lp-tone-good lp-strength-3"><span class="lp-mark">✓</span><span class="lp-legend-name">Sold</span></li></ul></figure></div></div>',
    ].join("")],
    ["a chart without a title", { ...CHART, title: undefined }, [
      '<div class="lp-parts"><div class="lp-part lp-part-chart">',
      '<figure class="lp-chart"><div class="lp-empty">Nothing in this range</div><div class="lp-chart-readout" aria-live="polite"></div>',
      '<ul class="lp-chart-legend"><li class="lp-tone-good lp-strength-3"><span class="lp-mark">✓</span><span class="lp-legend-name">Sold</span></li></ul></figure></div></div>',
    ].join("")],
    ["an input", INPUT, [
      '<div class="lp-parts"><div class="lp-part lp-part-input">',
      '<form class="lp-input"><input placeholder="Item name" disabled="" aria-label="Item name" type="text" value="">',
      '<button type="submit" class="lp-button" disabled="">Search</button></form></div></div>',
    ].join("")],
  ];
  it.each(WRITTEN)("%s: the HTML is as it was", (_name, part, html) => {
    for (const tone of [{}, { tone: "neutral" }]) {
      const { container, unmount } = draw([{ ...part, ...tone }]);
      expect(htmlOf(container)).toBe(html);
      unmount();
    }
  });
});
