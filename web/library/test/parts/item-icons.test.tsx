// Items' icons in a table (the item-icons item, criterion 15 and the web halves of 5 and 13): the place, the picture, and which IDs
// are asked for. The look in a real browser is measured by hand, since jsdom lays nothing out.
import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ItemIconsProvider } from "../../src/parts/icons.js";
import { partsElement, recorder, toneColour, withStyles } from "../helpers.js";

const RED = 2000000;
const BLUE = 2000003;
const VERSIONS = { [RED]: "3f9a01bc" };

const cell = (text: string, item?: number, more = {}) => ({ text, ...(item === undefined ? {} : { item }), ...more });
const table = (more = {}) => ({
  type: "table", columns: ["Item", "Price"],
  rows: [{ cells: [cell("Red Potion", RED), { price: 50 }] }, { cells: [cell("Blue Potion", BLUE), { price: 200 }] }, { cells: ["Not read", ""] }], ...more,
});

type Versions = Record<string, string> | null;

/** Draws parts with icons as the app gives them. `asked` holds each message's IDs. */
function drawn(panel: unknown[], versions: Versions = {}, { asking = true, send = recorder() } = {}) {
  const asks = vi.fn(async (_: Record<string, unknown>) => ({ taken: true as const }));
  const element = (parts: unknown[], now: Versions, able: boolean) => (
    <ItemIconsProvider versions={now} send={able ? asks : null}>{partsElement(parts, { send })}</ItemIconsProvider>
  );
  const found = render(element(panel, versions, asking));
  return {
    ...found, send,
    again: (parts: unknown[], now: Versions = versions, able = true) => found.rerender(element(parts, now, able)),
    asked: async () => {
      await act(async () => {});
      for (const [message] of asks.mock.calls) expect(Object.keys(message).sort()).toEqual(["ids", "type"]);
      return asks.mock.calls.map(([message]) => message.ids);
    },
  };
}

const plain = (panel: unknown[]) => {
  const found = render(partsElement(panel, { send: recorder() }));
  const html = found.container.innerHTML;
  found.unmount();
  return html;
};
const rows = (container: HTMLElement) => [...container.querySelectorAll("tbody tr")] as HTMLElement[];
const places = (container: HTMLElement) => [...container.querySelectorAll(".lp-item-icon")] as HTMLElement[];

describe("an item's icon", () => {
  it("has the same place in every row of the column before and after it arrives, and none in another column", () => {
    withStyles();
    const found = drawn([table()]);
    const check = () => {
      expect(rows(found.container).map((row) => [...row.children].map((td) => td.querySelectorAll(".lp-item-icon").length))).toEqual([[1, 0], [1, 0], [1, 0]]);
      for (const place of places(found.container)) {
        const style = getComputedStyle(place);
        expect([style.width, style.height, style.flexShrink]).toEqual(["36px", "36px", "0"]);
      }
    };
    check();
    expect(found.container.querySelector("img")).toBeNull();
    found.again([table()], VERSIONS);
    check();
    expect(places(found.container).map((place) => place.children.length)).toEqual([1, 0, 0]);
  });

  it("is a picture with an empty alt, at the address with its version", () => {
    const { container } = drawn([table()], VERSIONS);
    const [icon, ...others] = container.querySelectorAll("img");
    expect(others).toEqual([]);
    expect([icon.getAttribute("src"), icon.getAttribute("alt")]).toEqual(["/item-icons/2000000-3f9a01bc.png", ""]);
    expect(screen.queryByRole("img")).toBeNull(); // nothing for a screen reader beside the name
  });

  it("takes a changed icon's new address, and never keeps one item's picture for another in the same place", () => {
    const { container, again } = drawn([table()], VERSIONS);
    const first = container.querySelector("img")!;
    again([table()], { [RED]: "00000001" });
    expect(container.querySelector("img")).toBe(first);
    expect(first.getAttribute("src")).toBe("/item-icons/2000000-00000001.png");
    again([table({ rows: [{ cells: [cell("Blue Potion", BLUE), ""] }] })], { [BLUE]: "00000002" });
    expect(container.querySelector("img")).not.toBe(first);
  });

  it("stands before the cell's mark, the row's mark and a chip, and the cell keeps its tone, hint and button", () => {
    withStyles();
    const { container, send } = drawn([table({ rows: [
      { cells: [cell("Red Potion", RED), "x"], tone: "bad" },
      { cells: [cell("Red Potion", RED, { tone: "good", chip: true, hint: "cheap" }), "x"] },
      { cells: [{ button: { text: "Open", id: "open" }, item: RED }, "x"] },
    ] })], VERSIONS);
    const [toned, chip, button] = rows(container).map((row) => row.children[0]);
    for (const td of [toned, chip, button]) {
      const place = td.querySelector(".lp-item-icon")!;
      for (const after of td.querySelectorAll(".lp-mark, .lp-value")) {
        expect(place.compareDocumentPosition(after) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      }
    }
    expect(toned.textContent).toBe("✕Red Potion");
    expect(toned.querySelectorAll(".lp-mark").length).toBe(1);
    expect(getComputedStyle(toned.querySelector(".lp-figure")!).color).toBe(toneColour("bad"));
    expect(chip.textContent).toBe("✓Red Potion");
    expect(chip.querySelector(".lp-chip .lp-item-icon")).toBeNull();
    expect(chip.querySelector(".lp-item-icon")!.closest("[title]")?.getAttribute("title")).toBe("cheap"); // the hint over the icon too
    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(send).toHaveBeenLastCalledWith({ type: "click", plugin: "kill_counter", id: "open" });
  });

  it("goes with its name when the table is sorted, and a click on it is the row's", () => {
    const { container, send } = drawn([table({ rows: [
      { cells: [cell("Red Potion", RED), { price: 50 }], id: "red" }, { cells: [cell("Blue Potion", BLUE), { price: 200 }], id: "blue" },
    ] })], { ...VERSIONS, [BLUE]: "00000002" });
    const shown = () => rows(container).map((row) => [row.querySelector(".lp-figure")!.textContent, row.querySelector("img")!.getAttribute("src")!.slice(12, 19)]);
    expect(shown()).toEqual([["Red Potion", "2000000"], ["Blue Potion", "2000003"]]);
    fireEvent.click(screen.getByRole("button", { name: "Item" }));
    expect(shown()).toEqual([["Blue Potion", "2000003"], ["Red Potion", "2000000"]]);
    fireEvent.click(container.querySelector("img")!);
    expect(send).toHaveBeenLastCalledWith({ type: "click", plugin: "kill_counter", id: "blue" });
  });

  it("leaves a toned table without a title its sign, before the first column's title", () => {
    const toned = table({ tone: "warning" });
    const { container } = drawn([toned], VERSIONS);
    const head = container.querySelector("thead")!;
    expect(head.querySelector("th .lp-sign")).toBeTruthy();
    const without = document.createElement("div");
    without.innerHTML = plain([toned]);
    expect(head.innerHTML).toBe(without.querySelector("thead")!.innerHTML);
  });
});

describe("tables without icons", () => {
  const items = [table()];
  const none = [table({ rows: [{ cells: ["Red Potion", { price: 50 }] }, { cells: ["Blue Potion", { price: 200 }] }, { cells: ["Not read", ""] }] })];

  it("are drawn as before when no cell names an item", () => {
    expect(drawn(none, VERSIONS).container.innerHTML).toBe(plain(none));
  });

  it("are drawn as without items while icons are off, and where a page gives no icons", async () => {
    const { container, asked } = drawn(items, null);
    expect(container.innerHTML).toBe(plain(none));
    expect(plain(items)).toBe(plain(none));
    expect(await asked()).toEqual([]);
  });
});

describe("asking for icons", () => {
  it("sends the missing IDs of one drawing in one message, each once however often it is drawn", async () => {
    const { again, asked } = drawn([table(), table()], VERSIONS);
    expect(await asked()).toEqual([[BLUE]]);
    again([table()], { ...VERSIONS });
    again([table({ rows: [{ cells: [cell("x", BLUE), ""] }, { cells: [cell("y", 4000001), ""] }] }), table({ rows: [{ cells: [cell("z", 4000002), ""] }] })]);
    expect(await asked()).toEqual([[BLUE], [4000001, 4000002]]);
  });

  it("sends at most 500 in a message, as the host takes", async () => {
    const many = table({ rows: Array.from({ length: 501 }, (_, i) => ({ cells: [cell("x", 4000000 + i), ""] })) });
    const sent = (await drawn([many]).asked()) as number[][];
    expect(sent.map((ids) => ids.length)).toEqual([500, 1]);
    expect(new Set(sent.flat()).size).toBe(501);
  });

  it("asks for a row's detail only once it is open, and for a folded section only once it is unfolded", async () => {
    const inside = (item: number) => table({ rows: [{ cells: [cell("x", item), ""] }] });
    const { asked } = drawn([
      { type: "table", columns: ["Name"], rows: [{ cells: ["More"], detail: [inside(4000001)] }] },
      { type: "section", title: "Folded", folded: true, parts: [{ type: "section", title: "Inner", parts: [inside(4000002)] }] },
    ]);
    expect(await asked()).toEqual([]);
    fireEvent.click(screen.getByText("More"));
    expect(await asked()).toEqual([[4000001]]);
    fireEvent.click(screen.getByRole("button", { name: /Folded/ }));
    expect(await asked()).toEqual([[4000001], [4000002]]);
  });

  it("asks again for what is still missing after the connection was lost, and after icons were off", async () => {
    const { again, asked, container } = drawn([table()]);
    expect(await asked()).toEqual([[RED, BLUE]]);
    again([table()], {}, false);
    expect(places(container).length).toBe(3); // the places stay while the connection is lost
    expect((await asked()).length).toBe(1);
    again([table()], VERSIONS);
    expect(await asked()).toEqual([[RED, BLUE], [BLUE]]);
    again([table()], null);
    expect((await asked()).length).toBe(2);
    again([table()], {});
    expect(await asked()).toEqual([[RED, BLUE], [BLUE], [RED, BLUE]]);
  });

  describe("after a minute", () => {
    afterEach(() => void vi.useRealTimers());
    const passed = (ms: number) => act(async () => void vi.advanceTimersByTime(ms));

    it("asks again for what is still missing, at most once a minute however often a view comes", async () => {
      vi.useFakeTimers();
      const { again, asked } = drawn([table()]);
      expect(await asked()).toEqual([[RED, BLUE]]);
      for (let at = 200; at <= 180_000; at += 200) { // a view every 0.2 seconds for 3 minutes; one icon comes after 90 seconds
        await passed(200);
        again([table()], at < 90_000 ? {} : { ...VERSIONS });
        if (at === 59_800) expect((await asked()).length).toBe(1);
        if (at === 60_000) expect(await asked()).toEqual([[RED, BLUE], [RED, BLUE]]);
      }
      expect(await asked()).toEqual([[RED, BLUE], [RED, BLUE], [BLUE], [BLUE]]);
    }, 30_000); // it draws the page 900 times, which takes more than the usual 5 seconds on a busy computer

    it("asks again when no view changes, in an open section and a row's detail too", async () => {
      vi.useFakeTimers();
      const inside = (item: number) => table({ rows: [{ cells: [cell("x", item), ""] }] });
      const { asked } = drawn([{ type: "section", title: "Open", parts: [inside(4000001)] }, { type: "section", title: "Folded", folded: true, parts: [inside(4000002)] }]);
      await passed(59_999);
      expect(await asked()).toEqual([[4000001]]);
      await passed(1);
      expect(await asked()).toEqual([[4000001], [4000001]]);
    });

    it("has one timer for the whole page, and none while nothing can be asked", async () => {
      vi.useFakeTimers();
      const { again, unmount } = drawn([table(), table({ rows: Array.from({ length: 50 }, (_, i) => ({ cells: [cell("x", 4000000 + i), ""] })) })]);
      const timers = () => vi.getTimerCount();
      const one = timers();
      again([table()], {}, false);
      expect(one - timers()).toBe(1);
      again([table()], null);
      expect(one - timers()).toBe(1);
      again([table()], {});
      expect(timers()).toBe(one);
      unmount();
      await passed(0);
      expect(timers()).toBe(0);
    });
  });
});
