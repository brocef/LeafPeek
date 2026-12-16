import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { draw, recorder, toneColour, withStyles } from "../helpers.js";

const rowsOf = (count: number, from: number) => Array.from({ length: count }, (_, i) => ({ cells: [`Item ${from + i}`, { price: (from + i) * 100 }] }));
const paged = (offset: number, count: number) => ({
  type: "table", id: "market", columns: ["Item", "Price"], rows: rowsOf(count, offset), total: 1240, offset, sort: { column: 1 },
});
const texts = (container: HTMLElement, place = 0) => [...container.querySelectorAll("tbody tr:not(.lp-detail)")]
  .map((tr) => tr.querySelectorAll("td")[place].textContent);

describe("a paged table", () => {
  it("shows its pager, sends page with the next and the earlier offset, and is not re-sorted by its headers", () => {
    const send = recorder();
    const drawn = draw([paged(50, 50)], { send });
    expect(screen.getByText("51–100 of 1,240")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Later" }));
    expect(send).toHaveBeenLastCalledWith({ type: "page", plugin: "kill_counter", id: "market", offset: 100 });
    fireEvent.click(screen.getByRole("button", { name: "Earlier" }));
    expect(send).toHaveBeenLastCalledWith({ type: "page", plugin: "kill_counter", id: "market", offset: 0 });
    expect(screen.queryByRole("button", { name: /Price/ })).toBeNull();
    expect(screen.getByRole("columnheader", { name: /Price/ }).textContent).toBe("Price ▲");
    expect(texts(drawn.container)[0]).toBe("Item 50");
  });

  it("steps Earlier by the largest page seen after a short last page, and disables Later at the end and Earlier at 0", () => {
    const send = recorder();
    const drawn = draw([paged(50, 50)], { send });
    drawn.again([paged(1200, 40)]);
    expect(screen.getByText("1,201–1,240 of 1,240")).toBeTruthy();
    expect((screen.getByRole("button", { name: "Later" }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Earlier" }));
    expect(send).toHaveBeenLastCalledWith({ type: "page", plugin: "kill_counter", id: "market", offset: 1150 });
    drawn.again([paged(0, 50)]);
    expect((screen.getByRole("button", { name: "Earlier" }) as HTMLButtonElement).disabled).toBe(true);
  });

  it("never asks Later for an offset past the total after the total shrinks", () => {
    const send = recorder();
    const drawn = draw([paged(0, 50)], { send });
    drawn.again([{ ...paged(0, 10), total: 20 }]);
    expect(screen.getByText("1–10 of 20")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Later" }));
    expect(send).toHaveBeenLastCalledWith({ type: "page", plugin: "kill_counter", id: "market", offset: 10 });
    fireEvent.click(screen.getByRole("button", { name: "Earlier" }));
    expect((screen.getByRole("button", { name: "Earlier" }) as HTMLButtonElement).disabled).toBe(true);
    drawn.again([{ ...paged(10, 10), total: 20 }]);
    fireEvent.click(screen.getByRole("button", { name: "Earlier" }));
    expect(send).toHaveBeenLastCalledWith({ type: "page", plugin: "kill_counter", id: "market", offset: 0 });
  });

  it("disables Later when a page arrives with no rows", () => {
    draw([{ ...paged(0, 0), total: 5 }], { send: recorder() });
    expect(screen.getByText("0 of 5")).toBeTruthy();
    expect((screen.getByRole("button", { name: "Later" }) as HTMLButtonElement).disabled).toBe(true);
  });
});

describe("an unpaged table", () => {
  const view = (order: number[]) => [{
    type: "table", columns: ["Name", "Kills"],
    rows: order.map((n) => [{ cells: ["Snail", { number: 3 }] }, { cells: ["Slime", "many"] }, { cells: ["Stump", ""] },
      { cells: ["Mushroom", { number: 12 }] }][n]),
  }];

  it("sorts by a header click, numbers before text and empty cells last; a second click reverses it; and the sort holds", () => {
    const drawn = draw(view([0, 1, 2, 3]));
    expect(texts(drawn.container)).toEqual(["Snail", "Slime", "Stump", "Mushroom"]);
    fireEvent.click(screen.getByRole("button", { name: "Kills" }));
    expect(texts(drawn.container)).toEqual(["Snail", "Mushroom", "Slime", "Stump"]);
    expect(screen.getByRole("columnheader", { name: /Kills/ }).getAttribute("aria-sort")).toBe("ascending");
    fireEvent.click(screen.getByRole("button", { name: /Kills/ }));
    expect(texts(drawn.container)).toEqual(["Mushroom", "Snail", "Slime", "Stump"]);
    drawn.again(view([3, 2, 1, 0]));
    expect(texts(drawn.container)).toEqual(["Mushroom", "Snail", "Slime", "Stump"]);
  });

  it("starts in the order its sort gives", () => {
    const drawn = draw([{ ...view([0, 1, 2, 3])[0], sort: { column: 1, descending: true } }]);
    expect(texts(drawn.container)).toEqual(["Mushroom", "Snail", "Slime", "Stump"]);
  });

  it("drops a chosen sort whose column the next view no longer has, instead of failing", () => {
    const three = (rows: string[][]) => [{ type: "table", columns: ["A", "B", "C"].slice(0, rows[0].length), rows: rows.map((cells) => ({ cells })) }];
    const drawn = draw(three([["x", "1", "b"], ["y", "2", "a"]]));
    fireEvent.click(screen.getByRole("button", { name: "C" }));
    expect(texts(drawn.container)).toEqual(["y", "x"]);
    drawn.again(three([["x", "1"], ["y", "2"]]));
    expect(texts(drawn.container)).toEqual(["x", "y"]);
    expect(screen.getAllByRole("columnheader").map((th) => th.getAttribute("aria-sort"))).toEqual([null, null]);
  });

  it("shows its title, its columns, and empty when it has no rows", () => {
    draw([{ type: "table", title: "Drops", columns: ["Item"], rows: [], empty: "Nothing dropped yet" }]);
    expect(screen.getByText("Drops")).toBeTruthy();
    expect(screen.getByRole("columnheader", { name: "Item" })).toBeTruthy();
    expect(screen.getByText("Nothing dropped yet")).toBeTruthy();
  });
});

describe("table rows", () => {
  const view = (first: string) => [{
    type: "table", columns: ["Item"], rows: [
      { cells: [first], id: "hat", detail: [{ type: "row", pieces: [{ text: "Dropped by Snails" }] }] },
      { cells: ["Glove"], id: "glove" },
    ],
  }];

  it("unfolds a row's detail on a click, keeps it open when a new view with the same row id arrives, and folds it on a second", () => {
    const send = recorder();
    const drawn = draw(view("Hat"), { send });
    const row = () => screen.getByText(/^Hat/).closest("tr") as HTMLElement;
    expect(screen.queryByText("Dropped by Snails")).toBeNull();
    fireEvent.click(row());
    expect(screen.getByText("Dropped by Snails")).toBeTruthy();
    expect(row().getAttribute("aria-expanded")).toBe("true");
    expect(send).toHaveBeenLastCalledWith({ type: "click", plugin: "kill_counter", id: "hat" });
    drawn.again(view("Hat (2)"));
    expect(screen.getByText("Dropped by Snails")).toBeTruthy();
    fireEvent.click(row());
    expect(screen.queryByText("Dropped by Snails")).toBeNull();
  });

  it("sends click for a row with an id, by mouse and by Enter or Space", () => {
    const send = recorder();
    draw(view("Hat"), { send });
    const glove = screen.getByText("Glove").closest("tr") as HTMLElement;
    expect(glove.tabIndex).toBe(0);
    fireEvent.click(glove);
    fireEvent.keyDown(glove, { key: "Enter" });
    fireEvent.keyDown(glove, { key: " " });
    expect(send.mock.calls.map((call) => call[0])).toEqual(Array(3).fill({ type: "click", plugin: "kill_counter", id: "glove" }));
  });

  it("with no send, disables a row that only sends, and still unfolds a row with detail", () => {
    draw(view("Hat"));
    const glove = screen.getByText("Glove").closest("tr") as HTMLElement;
    expect(glove.getAttribute("aria-disabled")).toBe("true");
    expect(glove.hasAttribute("tabindex")).toBe(false);
    fireEvent.click(screen.getByText("Hat").closest("tr") as HTMLElement);
    expect(screen.getByText("Dropped by Snails")).toBeTruthy();
  });
});

describe("a toned table row", () => {
  it("draws its cells in the row's tone with the tone's mark once, unless a cell has a tone of its own", () => {
    withStyles();
    const { container } = draw([{ type: "table", columns: ["Item", "Price", "Change"], rows: [
      { cells: ["Hat", { price: 1200 }, { text: "up", tone: "good" }], tone: "bad" },
      { cells: ["Glove", { price: 900 }, "same"] },
    ] }]);
    const [bad, plain] = [...container.querySelectorAll("tbody tr")] as HTMLElement[];
    const cells = [...bad.querySelectorAll("td")];
    expect(getComputedStyle(cells[0].querySelector(".lp-figure")!).color).toBe(toneColour("bad"));
    expect(getComputedStyle(cells[1].querySelector(".lp-figure")!).color).toBe(toneColour("bad"));
    expect(getComputedStyle(cells[2].querySelector(".lp-figure")!).color).toBe(toneColour("good"));
    expect(bad.textContent).toBe("✕Hat1.20K✓up");
    expect(getComputedStyle(plain.querySelector(".lp-figure")!).color).toBe(toneColour("neutral"));
    expect(plain.textContent).toBe("Glove900same");
  });
});
