import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { PartList } from "../../src/parts/Parts.js";
import { read } from "../../src/read/read.js";
import { draw, recorder, within } from "../helpers.js";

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

  it("keys a part of a PartList given a start by its place among the plugin's parts, so a table keeps its sort", () => {
    const table = (first: string) => read({ panel: [{ type: "table", columns: ["Item"], rows: [{ cells: [first] }, { cells: ["b"] }] }] }).panel;
    const list = (start: number, first: string) => within(<PartList parts={table(first)} start={start} />);
    const drawn = render(list(3, "c"));
    fireEvent.click(screen.getByRole("button", { name: "Item" }));
    expect([...drawn.container.querySelectorAll("td")].map((td) => td.textContent)).toEqual(["b", "c"]);
    drawn.rerender(list(3, "d"));
    expect([...drawn.container.querySelectorAll("td")].map((td) => td.textContent)).toEqual(["b", "d"]);
    drawn.rerender(list(4, "d"));
    expect([...drawn.container.querySelectorAll("td")].map((td) => td.textContent)).toEqual(["d", "b"]);
  });
});
