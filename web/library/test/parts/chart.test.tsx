import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { clockText } from "../../src/read/formats.js";
import { draw } from "../helpers.js";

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

describe("chart", () => {
  it("shows its legend with each series' mark", () => {
    const { container } = draw(view(100 * HOUR));
    expect([...container.querySelectorAll(".lp-chart-legend li")].map((li) => li.textContent)).toEqual(["✓Sold", "✕Asked", "Usual"]);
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
    expect(shop.querySelector("text")?.textContent).toBe("Shop ▲");
    expect(shop.querySelector("title")?.textContent).toBe("Shop: 9.00M");
    expect(floor.querySelector("line")?.getAttribute("y1")).toBe("188");
    expect(floor.querySelector("text")?.textContent).toBe("Floor ▼");
    const y = Number(usual.querySelector("line")?.getAttribute("y1"));
    expect(y > 12 && y < 188).toBe(true);
    expect(usual.querySelector("text")?.textContent).toBe("Usual");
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
