import { act, fireEvent, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { draw, recorder, toneColour, withStyles } from "../helpers.js";

const CHIPS = { type: "chips", chosen: "hats", choices: [{ id: "all", text: "All", count: 1240 }, { id: "hats", text: "Hats", count: 31 }] };
const INPUT = { type: "input", id: "search", button: "Search", placeholder: "Item name", value: "" };

describe("chips", () => {
  it("sends click with a chip's id", () => {
    const send = recorder();
    draw([CHIPS], { send });
    fireEvent.click(screen.getByRole("button", { name: /All/ }));
    expect(send).toHaveBeenCalledWith({ type: "click", plugin: "kill_counter", id: "all" });
  });

  it("marks the chosen chip with aria-pressed and a check mark, with its count", () => {
    draw([CHIPS], { send: recorder() });
    const chosen = screen.getByRole("button", { name: /Hats/ });
    expect(chosen.getAttribute("aria-pressed")).toBe("true");
    expect(chosen.textContent).toBe("✓Hats31");
    const other = screen.getByRole("button", { name: /All/ });
    expect(other.getAttribute("aria-pressed")).toBe("false");
    expect(other.textContent).toBe("All1,240");
  });

  it("draws every chip of a toned group in the group's tone, after the group's mark", () => {
    withStyles();
    const { container } = draw([{ ...CHIPS, tone: "good" }, CHIPS]);
    const [toned, plain] = [...container.querySelectorAll(".lp-chips")] as HTMLElement[];
    expect(toned.querySelector(".lp-mark")?.textContent).toBe("✓");
    for (const chip of toned.querySelectorAll(".lp-choice")) {
      expect(getComputedStyle(chip).color).toBe(toneColour("good"));
      expect(getComputedStyle(chip).borderTopColor).toBe(toneColour("good"));
    }
    expect(plain.querySelector(".lp-mark")).toBeNull();
    expect(getComputedStyle(plain.querySelector(".lp-choice:not(.lp-chosen)")!).color).toBe(toneColour("lichen"));
  });
});

describe("input", () => {
  it("sends the text on Enter and on its button, even empty", async () => {
    const send = recorder();
    draw([INPUT], { send });
    const user = userEvent.setup();
    await user.click(screen.getByRole("button", { name: "Search" }));
    expect(send).toHaveBeenLastCalledWith({ type: "input", plugin: "kill_counter", id: "search", text: "" });
    await user.type(screen.getByRole("textbox"), "Maple Hat{Enter}");
    expect(send).toHaveBeenLastCalledWith({ type: "input", plugin: "kill_counter", id: "search", text: "Maple Hat" });
    expect(send).toHaveBeenCalledTimes(2);
  });

  it("keeps the first 200 code points of 250 typed, letters outside the basic range among them", async () => {
    draw([INPUT], { send: recorder() });
    const field = screen.getByRole("textbox") as HTMLInputElement;
    const letters = Array.from({ length: 250 }, (_, i) => (i % 5 === 0 ? "🍁" : "a")).join("");
    fireEvent.change(field, { target: { value: letters } });
    expect([...field.value]).toHaveLength(200);
    expect(field.value).toBe([...letters].slice(0, 200).join(""));
    await userEvent.setup().type(field, "b");
    expect([...field.value]).toHaveLength(200);
  });

  it("starts with the view's value, keeps typed text while the field has focus, and takes the view's value without it", () => {
    const drawn = draw([{ ...INPUT, value: "Hat" }], { send: recorder() });
    const field = screen.getByRole("textbox") as HTMLInputElement;
    expect(field.value).toBe("Hat");
    act(() => field.focus());
    fireEvent.change(field, { target: { value: "Hat of" } });
    drawn.again([{ ...INPUT, value: "Hat" }]);
    expect(field.value).toBe("Hat of");
    act(() => field.blur());
    drawn.again([{ ...INPUT, value: "Glove" }]);
    expect(field.value).toBe("Glove");
  });
});

describe("with no send", () => {
  it("disables every chip, input, button and clickable row, and folding, sorting and a row's detail still work", () => {
    draw([
      CHIPS, INPUT, { type: "row", pieces: [{ button: "Reset", id: "reset" }] },
      { type: "table", columns: ["Item"], rows: [{ cells: ["Hat"], id: "hat" }, { cells: ["Glove"], detail: [{ type: "notice", text: "open" }] }] },
      { type: "section", title: "More", folded: true, parts: [{ type: "pairs", pairs: [{ label: "Go", value: { button: { text: "Go", id: "go" } } }] }] },
    ]);
    const section = screen.getByRole("button", { name: /More/ });
    fireEvent.click(section);
    expect(section.getAttribute("aria-expanded")).toBe("true");
    const sorter = screen.getByRole("button", { name: "Item" });
    fireEvent.click(sorter);
    expect(screen.getByRole("columnheader", { name: /Item/ }).getAttribute("aria-sort")).toBe("ascending");
    const controls = [...document.querySelectorAll("button, input")].filter((e) => e !== section && e !== sorter) as (HTMLButtonElement | HTMLInputElement)[];
    expect(controls.length).toBe(6);
    for (const control of controls) expect(control.disabled, control.outerHTML).toBe(true);
    expect(screen.getByText("Hat").closest("tr")?.getAttribute("aria-disabled")).toBe("true");
    fireEvent.click(screen.getByText("Glove").closest("tr") as HTMLElement);
    expect(screen.getByText("open")).toBeTruthy();
  });
});
