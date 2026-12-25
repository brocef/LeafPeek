// The Market Analyzer's page, from the drawings its Python tests write (tests/test_market_page.py, `page_drawings`): what the player
// opened and typed stays while shops open and close and listings arrive (criterion 7 of the page's work item), and what a deal looks
// like. Every seller, title and price is made up.
import { fireEvent, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import { REPOSITORY, realLook, withStyles } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, view } from "./views.js";

const NAME = "market_analyzer";
const DRAWINGS = JSON.parse(readFileSync(join(REPOSITORY, "tests", "data", "market-page.json"), "utf-8")) as Record<string, unknown[]>;

const viewOf = (what: string) => {
  if (!(what in DRAWINGS)) throw new Error(`no drawing named ${what}`);
  return view({ plugins: [pluginEntry(NAME, { title: "Market Analyzer", web_panel: DRAWINGS[what] })] });
};

function page(what: string) {
  const connection = new FakeConnection(viewOf(what));
  render(<App connection={connection} look={realLook()} route={{ page: "plugin", name: NAME }} go={() => undefined} />);
  const clicks = () => connection.sent.filter((message) => message.type === "click").map((message) => message.id);
  return { then: (next: string) => connection.set(viewOf(next)), clicks };
}

/** The page's four sections, by their place: the item under the mouse, the shop open now, the items recorded, the newest listings. */
const UNDER = 0, SHOP = 1, ITEMS = 2;
const section = (place: number) => [...document.querySelectorAll(".lp-grid > .lp-card > .lp-parts > .lp-part > .lp-section")][place] as HTMLElement;
const title = (place: number) => section(place).querySelector("h3")!.textContent!.replace("▾", "").trim();
/** The rows of a section's own table, not those of an item opened in it. */
const rows = (place: number) => [...section(place).querySelectorAll<HTMLElement>("tr.lp-table-row")].filter((row) => row.closest("tr.lp-detail") === null);
const names = (place: number) => rows(place).map((row) => row.querySelector(".lp-figure")!.textContent);
const rowOf = (place: number, item: string) => rows(place).find((row) => row.querySelector(".lp-figure")!.textContent === item)!;
/** What is open under a row, or null. */
const under = (row: HTMLElement) => (row.nextElementSibling?.classList.contains("lp-detail") ? row.nextElementSibling as HTMLElement : null);
const charts = (element: HTMLElement | null) => element?.querySelectorAll(".lp-chart").length;
const field = () => screen.getByRole<HTMLInputElement>("textbox");

it("shows the search, the figures, the item under the mouse, the open shop, the items and the newest listings, in this order", () => {
  page("a shop opens");
  expect([...document.querySelectorAll(".lp-grid > .lp-card > .lp-parts > .lp-part")].map((part) => part.className.replace("lp-part lp-part-", "")))
    .toEqual(["input", "pairs", "section", "section", "section", "section"]);
  expect([0, 1, 2, 3].map(title)).toEqual(["Under the mouse", "Larkmoor's shop · Scrolls and bits", "Items recorded", "Newest listings"]);
  expect(document.querySelector("iframe")).toBeNull();
});

it("says what was read of the item under the mouse, and has the section in its place without a shop too", () => {
  const { then } = page("a shop opens");
  const lines = () => [...section(UNDER).querySelectorAll(".lp-part-row")].map((line) => line.textContent);
  const blank = "\u00a0"; // four lines always, so that the tables below stay where they are
  expect(lines()).toEqual(["Hold the mouse on the right end of a row to read its item.", blank, blank, blank]);
  then("another shop is recorded");
  expect(lines()).toEqual(["Blue Avenger (+6)", "DEX 9 (+3), 0 enhancements left", "Kept for this row.", blank]);
  then("the shop closes");
  expect(lines()).toEqual(["No player shop in sight.", blank, blank, blank]);
  expect(title(UNDER)).toBe("Under the mouse");
});

it("opens an item under its row in the open shop once the plugin has sent it, and leaves it open when another shop is recorded", () => {
  const { then, clicks } = page("a shop opens");
  fireEvent.click(rowOf(SHOP, "Opal"));
  expect(clicks()).toEqual(["shop 1 Opal"]);
  expect(under(rowOf(SHOP, "Opal"))!.textContent).toBe("Opening…");
  then("its first row is clicked");
  expect(charts(under(rowOf(SHOP, "Opal")))).toBe(1);
  expect(rows(SHOP).filter((row) => under(row) !== null)).toHaveLength(1);
  then("another shop is recorded");
  expect(charts(under(rowOf(SHOP, "Opal")))).toBe(1);
  expect(section(SHOP).textContent).toContain("Blue Avenger: a verdict in words.");
});

it("leaves an item of the list open under its own row when a new listing moves the rows", () => {
  const { then, clicks } = page("its first row is clicked");
  fireEvent.click(rowOf(ITEMS, "Meat"));
  expect(clicks()).toEqual(["item 1 Meat"]);
  then("an item of the list is clicked");
  expect(charts(under(rowOf(ITEMS, "Meat")))).toBe(1);
  const before = names(ITEMS);
  then("another shop is recorded");
  expect(names(ITEMS)).not.toEqual(before);
  expect(charts(under(rowOf(ITEMS, "Meat")))).toBe(1);
  expect(rows(ITEMS).filter((row) => under(row) !== null)).toHaveLength(1);
});

it("sends the button of another piece of equipment, and leaves the item open with that piece's prices", () => {
  const { then, clicks } = page("equipment is opened");
  fireEvent.click(rowOf(ITEMS, "Work Gloves"));
  const details = () => within(under(rowOf(ITEMS, "Work Gloves"))!);
  expect(details().getAllByText("2.10K").length).toBeGreaterThan(0);
  expect(details().queryByRole("button", { name: "Back to clean, average" })).toBeNull();
  fireEvent.click(details().getByRole("button", { name: "Critical Rate 2" }));
  expect(clicks()).toHaveLength(2);
  expect(clicks()[1]).toMatch(/^set item 1 /);
  then("another piece of it is set");
  expect(details().getAllByText("Critical Rate 2, 5 enhancements left").length).toBeGreaterThan(0);
  expect(details().getAllByText("1.20M").length).toBeGreaterThan(0);
  fireEvent.click(details().getByRole("button", { name: "Back to clean, average" }));
  expect(clicks()[2]).toMatch(/^back item 1 /);
  expect(under(rowOf(ITEMS, "Work Gloves"))).not.toBeNull();
});

it("keeps the words typed in the search and the open rows while a shop opens and closes", async () => {
  const { then } = page("no shop");
  await userEvent.type(field(), "Mea");
  then("a shop opens");
  expect(field().value).toBe("Mea");
  fireEvent.click(rowOf(SHOP, "Opal"));
  fireEvent.click(rowOf(ITEMS, "Meat"));
  then("an item of the list is clicked");
  then("the shop closes");
  expect(field().value).toBe("Mea");
  expect(rows(SHOP)).toEqual([]);
  expect(section(SHOP).textContent).toContain("No player shop in sight.");
  expect(charts(under(rowOf(ITEMS, "Meat")))).toBe(1);
  then("an item of the list is clicked"); // the shop is opened again
  expect(charts(under(rowOf(SHOP, "Opal")))).toBe(1);
  expect(field().value).toBe("Mea");
});

it("marks a good deal ▼ in green and a bad one ▲ in red in another player's shop, and none in the player's own", () => {
  const { then } = page("a shop opens");
  const deals = () => rows(SHOP).map((row) => row.querySelectorAll(":scope > td")[1])
    .map((cell) => [cell.textContent, /lp-tone-(good|bad)/.exec(cell.innerHTML)?.[1] ?? ""]);
  expect(deals()).toEqual([["▼-12%", "good"], ["▲+20%", "bad"], ["SOLD", ""], ["–", ""], ["–", ""], ["–", ""]]);
  expect(within(section(SHOP)).getByText("Not read")).toBeTruthy();
  then("the player's own shop");
  expect(deals().slice(0, 3)).toEqual([["-12%", ""], ["+20%", ""], ["SOLD", ""]]);
});

it("draws names and titles with HTML in them as text", () => {
  page("the player's own shop");
  expect(title(SHOP)).toBe("Your shop · <i>Mine</i>"); // and no word of a tone before it
  expect(names(SHOP)).toContain("<b>Bold</b>");
  expect(document.querySelector(".lp-grid b, .lp-grid i")).toBeNull();
});

it("shows what is opened under a row in the part of the table that is in view, however wide the table is", () => {
  withStyles(); // the places themselves need a real browser: the work item's implement round has them
  page("no shop");
  const table = rowOf(ITEMS, "Meat").closest(".lp-table")!;
  const measured = () => getComputedStyle(table).getPropertyValue("container-type");
  expect(measured()).toBe("normal"); // a table with no open row takes its width as ever
  fireEvent.click(rowOf(ITEMS, "Meat"));
  expect(measured()).toBe("inline-size");
  const part = getComputedStyle(under(rowOf(ITEMS, "Meat"))!.querySelector(":scope > td > .lp-part")!);
  const cell = getComputedStyle(under(rowOf(ITEMS, "Meat"))!.querySelector(":scope > td")!);
  expect([part.position, part.left]).toEqual(["sticky", cell.paddingLeft]);
  // jsdom measures no container, so the width is read from the rule: the cell's own padding lies on both sides
  expect(readFileSync(join(REPOSITORY, "web", "library", "src", "styles.css"), "utf-8")).toMatch(/^\.lp-detail > td > \.lp-part \{.* max-width: calc\(100cqw - 2 \* var\(--s5\)\); \}$/m);
});

it("does not let an item opened under a row make the row's own table wider, so its columns stay in view", () => {
  withStyles(); // the widths themselves need a real browser: the work item's implement round 2 has them
  page("no shop");
  fireEvent.click(rowOf(ITEMS, "Meat"));
  const parts = [...under(rowOf(ITEMS, "Meat"))!.querySelectorAll(":scope > td > .lp-part")];
  expect(parts.length).toBeGreaterThan(0);
  expect(parts.map((part) => getComputedStyle(part).getPropertyValue("contain"))).toEqual(parts.map(() => "inline-size"));
});
