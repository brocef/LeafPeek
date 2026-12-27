import { fireEvent, screen } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { clockText } from "../../src/read/formats.js";
import { HEIGHT } from "../../src/parts/chart-geometry.js";
import { NAME_HEIGHT } from "../../src/parts/chart-names.js";
import { draw, REPOSITORY } from "../helpers.js";

const HOUR = 3600;
const view = (latest: number) => [{
  type: "chart", title: "Hat price", kind: "price", clip: { high: 2000000 },
  ranges: [{ text: "1 h", seconds: HOUR }, { text: "1 d", seconds: 24 * HOUR }],
  series: [
    { name: "Sold", tone: "good", style: "dots", points: [[latest - 2 * HOUR, 900000], [latest - 600, 1380000]] },
    { name: "Asked", tone: "bad", points: [[latest - 300, 5000000], [latest, 1500000]] },
    { name: "Usual", points: [[latest - 20 * HOUR, 1000000]] },
  ],
}];

const pointTitles = (container: HTMLElement) => [...container.querySelectorAll(".lp-chart-point title")].map((t) => t.textContent);

const names = (container: HTMLElement) => [...container.querySelectorAll<HTMLElement>(".lp-chart-name")];
const topOf = (name: HTMLElement) => parseFloat(name.style.marginTop);

describe("chart", () => {
  it("shows its legend with each series' mark", () => {
    const { container } = draw(view(100 * HOUR));
    expect([...container.querySelectorAll(".lp-chart-legend li")].map((li) => li.textContent)).toEqual(["✓Sold", "✕Asked", "Usual"]);
  });

  it("shows a dot in the legend for a series that is drawn as plain dots, as large as in the chart, and none beside a mark or a line", () => {
    const { container } = draw([{ type: "chart", series: [
      { name: "Listed", style: "dots", points: [[0, 1]] },
      { name: "Sold", style: "dots", tone: "info", mark: "up", points: [[0, 2]] },
      { name: "Usual", points: [[0, 3]] },
    ] }]);
    const legend = [...container.querySelectorAll(".lp-chart-legend li")];
    expect(legend.map((li) => [li.textContent, li.querySelectorAll("circle").length])).toEqual([["Listed", 1], ["▲Sold", 0], ["Usual", 0]]);
    const drawn = container.querySelector(".lp-chart-point circle")!;
    const dot = legend[0].querySelector("circle")!;
    expect(dot.getAttribute("r")).toBe(drawn.getAttribute("r"));
    expect(legend[0].className).toBe("lp-tone-neutral"); // its colour is the series' own, as in the chart
    expect(dot.closest("svg")!.getAttribute("aria-hidden")).toBe("true");
  });

  it("shows only the chosen range's points, and keeps the chosen range across views", () => {
    const drawn = draw(view(100 * HOUR));
    expect(pointTitles(drawn.container)).toHaveLength(3);
    fireEvent.click(screen.getByRole("button", { name: "1 d" }));
    expect(screen.getByRole("button", { name: "1 d" }).getAttribute("aria-pressed")).toBe("true");
    expect(pointTitles(drawn.container)).toHaveLength(5);
    drawn.again(view(101 * HOUR));
    expect(screen.getByRole("button", { name: "1 d" }).getAttribute("aria-pressed")).toBe("true");
    expect(pointTitles(drawn.container)).toHaveLength(5);
  });

  it("shows empty when the chosen range holds no points", () => {
    draw([{ type: "chart", series: [{ name: "a", points: [[0, 1]] }], ranges: [{ text: "1 h", seconds: 3600 }], end: 1e6 }]);
    expect(screen.getByText("Nothing in this range")).toBeTruthy();
    draw([{ type: "chart", series: [], empty: "No sales yet" }]);
    expect(screen.getByText("No sales yet")).toBeTruthy();
  });

  it("draws a point beyond clip at the edge with ▲, with its true value on hover", () => {
    const latest = 100 * HOUR;
    const { container } = draw(view(latest));
    const clipped = container.querySelector(".lp-clipped") as SVGTextElement;
    expect(clipped.textContent).toBe("▲");
    expect(clipped.getAttribute("y")).toBe("12");
    expect(clipped.parentElement?.querySelector("title")?.textContent).toBe(`Asked: ${clockText(latest - 300)}, 5.00M`);
  });

  it("draws a reference line beyond clip at the edge, with ▲ or ▼ by its name and its true value on hover", () => {
    const latest = 100 * HOUR;
    const [chart] = view(latest);
    const { container } = draw([{ ...chart, clip: { low: 800000, high: 2000000 },
      references: [{ name: "Shop", value: 9000000, tone: "bad" }, { name: "Floor", value: 100000 }, { name: "Usual", value: 1000000 }] }]);
    const [shop, floor, usual] = [...container.querySelectorAll(".lp-chart-reference")];
    expect(shop.querySelector("line")?.getAttribute("y1")).toBe("12");
    expect(shop.querySelector("title")?.textContent).toBe("Shop: 9.00M");
    expect(floor.querySelector("line")?.getAttribute("y1")).toBe(String(HEIGHT - 12));
    const y = Number(usual.querySelector("line")?.getAttribute("y1"));
    expect(y > 12 && y < HEIGHT - 12).toBe(true);
    expect(names(container).map((n) => n.textContent)).toEqual(["Shop ▲", "Usual", "Floor ▼"]);
    expect(names(container).map((n) => n.title)).toEqual(["Shop: 9.00M", "Usual: 1.00M", "Floor: 100K"]);
  });

  const priced = (...lines: [string, number][]) => [{ type: "chart", kind: "price", series: [{ name: "Listed", style: "dots", points: [[0, lines[0][1]]] }],
    references: lines.map(([name, value]) => ({ name, value })) }];

  it("gives lines of one value one name that says both", () => {
    const { container } = draw(priced(["Highest 45.82", 45.82], ["Lowest 45.82", 45.82]));
    expect(names(container).map((n) => n.textContent)).toEqual(["Highest and Lowest 45.82"]);
    expect(names(container)[0].title).toBe("Highest 45.82: 46\nLowest 45.82: 46");
    expect(container.querySelectorAll(".lp-chart-reference")).toHaveLength(2);
  });

  it("keeps the names of close values apart, each joined to its own line", () => {
    const { container } = draw(priced(["Highest", 1500], ["Usual", 1001], ["Lowest", 1000]));
    const tops = names(container).map(topOf);
    expect(tops[1] - tops[0]).toBeGreaterThanOrEqual(NAME_HEIGHT);
    expect(tops[2] - tops[1]).toBeGreaterThanOrEqual(NAME_HEIGHT);
    expect(tops[2] + NAME_HEIGHT).toBeLessThanOrEqual(HEIGHT);
    const usual = container.querySelectorAll(".lp-chart-reference")[1];
    const leader = usual.querySelector(".lp-chart-leader")!;
    expect(leader.getAttribute("y1")).toBe(usual.querySelector("line")!.getAttribute("y1"));
    expect(Number(leader.getAttribute("y2"))).toBe(tops[1] + NAME_HEIGHT / 2);
  });

  it("grows when its names need more height than it has", () => {
    const many = Array.from({ length: 40 }, (_, place): [string, number] => [`Line ${place}`, 1000 + place]);
    const { container } = draw(priced(...many));
    const plot = container.querySelector<SVGElement>(".lp-chart-plot")!;
    expect(parseFloat(plot.style.height)).toBe(40 * NAME_HEIGHT);
    const tops = names(container).map(topOf);
    expect(tops[0]).toBeGreaterThanOrEqual(0);
    expect(tops[39] + NAME_HEIGHT).toBeLessThanOrEqual(40 * NAME_HEIGHT + 1e-6);
  });

  it("draws at the same size at any width: only places across are shares of the width, and no word is inside what stretches", () => {
    const { container } = draw(view(100 * HOUR));
    const plot = container.querySelector<SVGElement>(".lp-chart-plot")!;
    expect(plot.hasAttribute("viewBox")).toBe(false);
    expect(plot.style.height).toBe(`${HEIGHT}px`);
    for (const mark of plot.querySelectorAll("text, circle")) {
      expect(mark.closest("svg")).toBe(plot);
      expect(mark.getAttribute("x") ?? mark.getAttribute("cx")).toMatch(/%$/);
    }
    // jsdom lays nothing out: a name's height is the look's small type, which must fit in the room kept for it.
    const small = JSON.parse(readFileSync(join(REPOSITORY, "leafpeek", "look", "look.json"), "utf-8")).steps.small.web;
    expect(small.size * small.line).toBeLessThanOrEqual(NAME_HEIGHT);
  });

  it("shows the point nearest to the pointer, at any width", () => {
    const { container } = draw([{ type: "chart", series: [{ name: "a", points: [[0, 1], [3600, 2], [7200, 3]] }] }]);
    const plot = container.querySelector(".lp-chart-plot") as SVGElement;
    for (const width of [900, 250]) {
      plot.getBoundingClientRect = () => ({ left: 50, width, top: 0, height: HEIGHT }) as DOMRect;
      fireEvent(plot, new MouseEvent("pointermove", { bubbles: true, clientX: 50 + width * 0.52 }));
      expect(container.querySelector(".lp-chart-readout")?.textContent).toBe(`a: ${clockText(3600)}, 2`);
      fireEvent(plot, new MouseEvent("pointermove", { bubbles: true, clientX: 50 + width * 0.9 }));
      expect(container.querySelector(".lp-chart-readout")?.textContent).toBe(`a: ${clockText(7200)}, 3`);
    }
  });

  it("shows the latest point on keyboard focus, and Left and Right step through the points in time order", () => {
    const latest = 100 * HOUR;
    const { container } = draw(view(latest));
    const plot = container.querySelector(".lp-chart-plot") as SVGElement;
    const readout = () => container.querySelector(".lp-chart-readout")?.textContent;
    expect(plot.getAttribute("tabindex")).toBe("0");
    fireEvent.focus(plot);
    expect(readout()).toBe(`Asked: ${clockText(latest)}, 1.50M`);
    fireEvent.keyDown(plot, { key: "ArrowLeft" });
    expect(readout()).toBe(`Asked: ${clockText(latest - 300)}, 5.00M`);
    fireEvent.keyDown(plot, { key: "ArrowLeft" });
    expect(readout()).toBe(`Sold: ${clockText(latest - 600)}, 1.38M`);
    fireEvent.keyDown(plot, { key: "ArrowRight" });
    expect(readout()).toBe(`Asked: ${clockText(latest - 300)}, 5.00M`);
  });

  it("writes values as numbers with the unit when the kind is not price", () => {
    const { container } = draw([{ type: "chart", unit: "EXP", series: [{ name: "EXP", points: [[0, 1234]] }] }]);
    expect(pointTitles(container)).toEqual([`EXP: ${clockText(0)}, 1,234 EXP`]);
  });
});
