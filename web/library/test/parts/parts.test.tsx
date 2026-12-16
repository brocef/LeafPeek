import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { draw, recorder } from "../helpers.js";

describe("Parts", () => {
  it("shows a part of an unknown type as Needs a newer LeafPeek, in the unknown tone", () => {
    const { container } = draw([{ type: "hologram", text: "?" }]);
    const notice = container.querySelector(".lp-notice") as HTMLElement;
    expect(notice.className).toContain("lp-tone-unknown");
    expect(notice.textContent).toBe("?Needs a newer LeafPeek");
  });

  it("keeps a button drawn again with the same text in the same place as the same element", () => {
    const send = recorder();
    const view = (kills: number) => [{ type: "row", pieces: [{ text: `Kills ${kills} ` }, { button: "Reset", id: "reset" }] }];
    const drawn = draw(view(1), { send });
    const before = screen.getByRole("button", { name: "Reset" });
    drawn.again(view(2));
    const after = screen.getByRole("button", { name: "Reset" });
    expect(after).toBe(before);
    fireEvent.click(after);
    expect(send).toHaveBeenCalledTimes(1);
  });

  it("draws the parts in the order sent", () => {
    const { container } = draw([
      { type: "notice", text: "first" }, { type: "row", pieces: [{ text: "second" }] }, { type: "stat", label: "third", value: "3" },
    ]);
    expect([...container.querySelectorAll(".lp-part")].map((e) => e.className)).toEqual([
      "lp-part lp-part-notice", "lp-part lp-part-row", "lp-part lp-part-stat",
    ]);
  });
});
