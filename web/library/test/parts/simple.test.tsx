import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { draw } from "../helpers.js";

describe("pairs, stat, progress, notice and section", () => {
  it("draws pairs as labels and their values", () => {
    const { container } = draw([{ type: "pairs", pairs: [{ label: "Kills", value: { number: 1234 } }, { label: "Map", value: "Henesys" }] }]);
    expect([...container.querySelectorAll("dt")].map((e) => e.textContent)).toEqual(["Kills", "Map"]);
    expect([...container.querySelectorAll("dd")].map((e) => e.textContent)).toEqual(["1,234", "Henesys"]);
  });

  it("draws a stat's label, figure, unit and note", () => {
    const { container } = draw([{ type: "stat", label: "EXP per hour", value: { number: 52000, unit: "EXP", note: "last 10 min" } }]);
    expect(container.querySelector(".lp-stat-label")?.textContent).toBe("EXP per hour");
    expect(container.querySelector(".lp-figure")?.textContent).toBe("52,000");
    expect(container.querySelector(".lp-unit")?.textContent).toBe("EXP");
    expect(container.querySelector(".lp-note")?.textContent).toBe("last 10 min");
  });

  it("draws progress as a bar, and a fraction not known as an empty bar with Not known", () => {
    const { container } = draw([
      { type: "progress", label: "To level 31", fraction: 0.25, text: "25%" },
      { type: "progress", label: "To level 32", fraction: null },
    ]);
    const [known, unknown] = [...container.querySelectorAll(".lp-progress")] as HTMLElement[];
    expect(known.textContent).toBe("To level 3125%");
    expect((known.querySelector(".lp-progress-fill") as HTMLElement).style.width).toBe("25%");
    expect(unknown.textContent).toBe("To level 32Not known");
    expect((unknown.querySelector(".lp-progress-fill") as HTMLElement).style.width).toBe("0%");
  });

  it("draws a notice with its tone's mark", () => {
    const { container } = draw([{ type: "notice", tone: "warning", text: "The game is small" }]);
    expect(container.querySelector(".lp-notice")?.className).toContain("lp-tone-warning");
    expect(container.querySelector(".lp-notice")?.textContent).toBe("!The game is small");
  });

  it("opens a folded section on a click of its title, and keeps it open across a new view", () => {
    const view = [{ type: "section", title: "Details", folded: true, parts: [{ type: "row", pieces: [{ text: "inside" }] }] }];
    const drawn = draw(view);
    const shown = () => !(drawn.container.querySelector(".lp-section-body") as HTMLElement).hidden;
    const title = screen.getByRole("button", { name: /Details/ });
    expect(title.getAttribute("aria-expanded")).toBe("false");
    expect(shown()).toBe(false);
    fireEvent.click(title);
    expect(shown()).toBe(true);
    expect(screen.getByText("inside")).toBeTruthy();
    drawn.again(view);
    expect(shown()).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: /Details/ }));
    expect(shown()).toBe(false);
  });
});
