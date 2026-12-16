import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { displayCase, draw, recorder } from "../helpers.js";

function row(drawn: { container: HTMLElement }) {
  return drawn.container.querySelector(".lp-row") as HTMLElement;
}

describe("row", () => {
  it("keeps the spaces of a monospaced row on one line", () => {
    const drawn = row(draw([{ type: "row", pieces: [{ text: "EXP    12,345" }], mono: true }]));
    expect(drawn.className).toContain("lp-mono");
    expect(drawn.className).not.toContain("lp-wrap");
    expect(drawn.textContent).toBe("EXP    12,345");
  });

  it("may break a row that asks to wrap", () => {
    expect(row(draw([{ type: "row", pieces: [{ text: "a long line" }], wrap: true }])).className).toContain("lp-wrap");
  });

  it("draws a converted row in its own colour, with no mark", () => {
    const converted = displayCase("a row the host converted keeps its colour");
    const drawn = row(draw(converted.plugin.panel));
    const expected = document.createElement("div");
    expected.style.color = converted.read.panel[0].colour;
    expect(drawn.style.color).toBe(expected.style.color);
    expect(drawn.querySelector(".lp-mark")).toBeNull();
    expect(drawn.textContent).toBe("x");
  });

  it("shows its tone's mark before its pieces, and its buttons send click", () => {
    const send = recorder();
    const drawn = row(draw([{ type: "row", tone: "good", pieces: [{ text: "Saved" }, { button: "Undo", id: "undo" }] }], { send }));
    expect(drawn.textContent).toBe("✓ SavedUndo");
    fireEvent.click(screen.getByRole("button", { name: "Undo" }));
    expect(send).toHaveBeenCalledWith({ type: "click", plugin: "kill_counter", id: "undo" });
  });
});
