// What a part keeps (typed text with its cursor and focus, an open row, a sort, a folded section, a pressed button) stays when
// other parts come, go or change their order around it: on a plugin's page, whose grid puts parts in cards, and in a plain list.
import { fireEvent, render, screen } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { App } from "../../src/pages/App.js";
import { draw, realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, view } from "./views.js";

const row = (text: string) => ({ type: "row", pieces: [{ text }] });
const button = (id: string) => ({ type: "row", pieces: [{ button: id, id }] });
const input = (id: string) => ({ type: "input", id, button: "Set", placeholder: id });
const section = (title: string, ...parts: unknown[]) => ({ type: "section", title, parts });
const table = (...items: string[]) => ({ type: "table", columns: ["Item"], rows: items.map((item) => ({ cells: [item] })) });

function page(panel: unknown[]) {
  const shown = (now: unknown[]) => view({ plugins: [pluginEntry("p", { title: "P", panel: now })] });
  const connection = new FakeConnection(shown(panel));
  render(<App connection={connection} look={realLook()} route={{ page: "plugin", name: "p" }} go={() => undefined} />);
  return (next: unknown[]) => connection.set(shown(next));
}

const field = (id: string, at = 0) => screen.getAllByRole<HTMLInputElement>("textbox", { name: id })[at];

/** Types into a field, and puts the cursor between the letters. */
async function type(element: HTMLInputElement, text: string) {
  await userEvent.type(element, text);
  element.setSelectionRange(1, 1);
}

function stays(element: HTMLInputElement, id: string, text: string, at = 0) {
  expect(field(id, at)).toBe(element);
  expect([element.value, element.selectionStart, element.selectionEnd]).toEqual([text, 1, 1]);
  expect(document.activeElement).toBe(element);
}

describe.each([["a plugin's page", page], ["a list of parts", (panel: unknown[]) => draw(panel, { send: () => undefined }).again]])("%s", (_, start) => {
  it.each([
    ["a field by itself", [input("a")]],
    ["a field below a row", [row("r"), input("a")]],
    ["a field in a section", [section("Pass", row("r"), input("a")), section("Coupon", input("b"))]],
  ])("keeps %s, its text, cursor and focus, while a section above it comes and goes", async (_name, panel) => {
    const again = start(panel);
    const typed = field("a");
    await type(typed, "123");
    again([section("Your party", row("no budget")), ...panel]);
    stays(typed, "a", "123");
    again(panel);
    stays(typed, "a", "123");
  });

  it("keeps a field while rows and a section come and go right above it, which joins and parts its card", async () => {
    const again = start([row("r"), section("Your party", row("x")), input("a")]);
    const typed = field("a");
    await type(typed, "123");
    for (const panel of [[row("r"), input("a")], [row("new"), row("r"), input("a")], [row("r"), section("Your party", row("x")), input("a")], [input("a")]]) {
      again(panel);
      stays(typed, "a", "123");
    }
  });

  it("keeps a field while the section around it changes a number in its title, or its order", async () => {
    const again = start([section("Ann (1)", input("ann")), section("Items", input("b"))]);
    const typed = field("ann");
    await type(typed, "123");
    again([section("Ann (2)", input("ann")), section("Items", input("b"))]);
    stays(typed, "ann", "123");
    again([section("Items", input("b")), section("Ann", input("ann"))]);
    stays(typed, "ann", "123");
  });

  it("keeps a field while the number in its section's title changes and a section above it goes or comes", async () => {
    const again = start([section("New", row("x")), section("Ann (1)", input("ann"))]);
    const typed = field("ann");
    await type(typed, "123");
    again([section("Ann (2)", input("ann"))]);
    stays(typed, "ann", "123");
    again([section("New", input("new")), row("r"), section("Ann (3)", input("ann"))]);
    stays(typed, "ann", "123");
    expect(field("new").value).toBe("");
  });

  it("finds a section by its fields before its title, where numbered titles move on to other sections", async () => {
    const again = start([section("Shop 1", input("ann")), section("Shop 2", input("bob"))]);
    const typed = field("ann");
    await type(typed, "123");
    again([section("Shop 1", input("carl")), section("Shop 2", input("ann")), section("Shop 3", input("bob"))]);
    stays(typed, "ann", "123");
    expect([field("carl").value, field("bob").value]).toEqual(["", ""]);
  });

  it("finds the right one of two sections with one title by their fields", async () => {
    const again = start([section("Shop", input("ann")), section("Shop", input("bob"))]);
    const typed = field("bob");
    await type(typed, "123");
    again([section("Shop", input("bob"))]);
    stays(typed, "bob", "123");
  });

  it.each([
    ["in its place", [section("Bob", input("price"))]],
    ["below a new row", [row("r"), section("Bob", input("price"))]],
    ["above a section without a field", [section("Bob", input("price")), section("More", row("x"))]],
    ["with a number in its name", [section("Ann2", input("price"))]],
    ["with the field deeper inside", [section("Bob", section("Offer", input("price")))]],
  ])("rather loses a text than gives it to a section with other words in its title and the same field id: %s", async (_name, next) => {
    const again = start([section("Ann", input("price"))]);
    await userEvent.type(field("price"), "500");
    again(next);
    expect(field("price").value).toBe("");
  });

  it("gives a text typed under a table's row to no table with another title", async () => {
    const offers = (title: string) => ({ type: "table", title, columns: ["Item"], rows: [{ cells: ["Meat"], detail: [input("price")] }] });
    const again = start([offers("Ann")]);
    fireEvent.click(screen.getByText("Meat"));
    await userEvent.type(field("price"), "500");
    again([row("r"), offers("Bob")]);
    expect(screen.queryByRole("textbox")).toBeNull();
  });

  it("keeps a section without fields unfolded while its title changes", () => {
    const again = start([{ ...section("Nothing yet", row("x")), folded: true }]);
    fireEvent.click(screen.getByRole("button", { name: /Nothing yet/ }));
    again([{ ...section("Found some", row("y")), folded: true }]);
    expect(screen.getByRole("button", { name: /Found some/ }).getAttribute("aria-expanded")).toBe("true");
  });

  it("keeps apart two fields with one id in two sections", async () => {
    const one = section("One", input("a"));
    const two = section("Two", input("a"));
    const again = start([one, two]);
    await userEvent.type(field("a", 0), "first");
    const typed = field("a", 1);
    await type(typed, "second");
    again([row("new"), one, two]);
    stays(typed, "a", "second", 1);
    expect(field("a", 0).value).toBe("first");
    again([two]);
    stays(typed, "a", "second");
  });

  it("gives the text of a field that goes to no other, nor to itself when it comes back", async () => {
    const again = start([input("a"), input("b")]);
    await userEvent.type(field("a"), "123");
    again([input("b")]);
    expect(field("b").value).toBe("");
    again([input("c"), input("b")]);
    expect(field("c").value).toBe("");
    again([input("a"), input("b")]);
    expect(field("a").value).toBe("");
  });

  it("keeps a field opened under a table's row while the rows change their order", async () => {
    const rows = (...ids: string[]) => [{ type: "table", id: "t", columns: ["Item"], rows: ids.map((id) => ({ cells: [`Item ${id}`], id, detail: [input(id)] })) }];
    const again = start(rows("a", "b", "c"));
    for (const id of ["a", "b"]) fireEvent.click(screen.getByText(`Item ${id}`));
    const typed = field("a");
    await type(typed, "123");
    again(rows("b", "c", "a"));
    stays(typed, "a", "123");
    expect(field("b").value).toBe("");
    again(rows("new", "a", "b"));
    stays(typed, "a", "123");
  });

  it("keeps a button pressed, a section unfolded and a sort while a notice, a row and a section come above them", () => {
    const panel = [button("Reset"), { ...section("More", row("inside")), folded: true }, table("c", "b")];
    const again = start(panel);
    const pressed = screen.getByRole("button", { name: "Reset" });
    pressed.focus();
    fireEvent.click(screen.getByRole("button", { name: /More/ }));
    fireEvent.click(screen.getByRole("button", { name: "Item" }));
    const holds = () => {
      expect(screen.getByRole("button", { name: "Reset" })).toBe(pressed);
      expect(document.activeElement).toBe(pressed);
      expect(screen.getByRole("button", { name: /More/ }).getAttribute("aria-expanded")).toBe("true");
      expect([...document.querySelectorAll("td")].map((cell) => cell.textContent)).toEqual(["b", "c"]);
    };
    holds();
    again([{ type: "notice", text: "n" }, row("new"), section("New", row("x")), ...panel]);
    holds();
    again(panel);
    holds();
  });

  it("keeps each table its own sort when something comes above two of them without a name", () => {
    const again = start([table("c", "b"), row("between"), table("e", "d")]);
    fireEvent.click(screen.getAllByRole("button", { name: "Item" })[0]);
    again([{ type: "notice", text: "n" }, table("c", "b"), row("between"), table("e", "d")]);
    expect([...document.querySelectorAll("td")].map((cell) => cell.textContent)).toEqual(["b", "c", "e", "d"]);
  });
});
