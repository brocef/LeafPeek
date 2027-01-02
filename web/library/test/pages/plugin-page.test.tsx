// A plugin's page: Run (C13), old rows (C14), a paged and an unpaged table (C15), a row's detail (C16), an
// input and chips (C17), and nothing kept from one plugin to the next.
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import type { HeldBack } from "../../src/reader/messages.js";
import { realLook, withStyles } from "../helpers.js";
import everyPart from "./every-part.json" with { type: "json" };
import killCounter from "./kill-counter.json" with { type: "json" };
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, threePlugins, view } from "./views.js";

const NAME = "every_part";

function page(panel: unknown[], name = NAME, fields: Record<string, unknown> = {}) {
  const connection = new FakeConnection(view({ plugins: [pluginEntry(name, { title: "Every Part", panel, ...fields })] }));
  const drawn = render(<App connection={connection} look={realLook()} route={{ page: "plugin", name }} go={() => undefined} />);
  const again = () => connection.set(view({ plugins: [pluginEntry(name, { title: "Every Part", panel, ...fields })] }));
  return { connection, drawn, again };
}

function table(title: string): HTMLElement {
  return screen.getByText(title).closest(".lp-table") as HTMLElement;
}

function cells(element: HTMLElement, column = 0): string[] {
  return [...element.querySelectorAll("tbody tr.lp-table-row")].map((row) => row.querySelectorAll("td")[column].textContent ?? "");
}

describe("a plugin from a file", () => {
  const SENTENCE = "The overlay on your computer is too old to show plugins from files. Get the new one.";
  const shown = (from: string, tooOld?: boolean) => {
    const connection = new FakeConnection(view({ elements: 1, plugins: [pluginEntry(NAME, { from })] }));
    const { unmount } = render(<App connection={connection} look={realLook()} route={{ page: "plugin", name: NAME }} go={() => undefined} overlayTooOldForFiles={tooOld} />);
    const found = screen.queryByText(SENTENCE) !== null;
    unmount();
    return found;
  };

  it("says that the overlay is too old for it, and for no other plugin or overlay", () => {
    expect([shown("file", true), shown("file", false), shown("file"), shown("leafpeek", true)]).toEqual([true, false, false, false]);
  });
});

describe("the time that a plugin takes", () => {
  it.each([["file", true], ["leafpeek", false]])("is said of one from a file alone, so that no page changes that lets nobody load any: %s", (from, says) => {
    page([], NAME, { from, takes: 60 });
    expect(screen.queryByText("Needs about 60 ms each time LeafPeek looks at the game.") !== null).toBe(says);
  });
});

describe("a plugin that has no room for a file", () => {
  it("says so on its page until there is room, and claims nothing of what else is saved", () => {
    const { connection } = page([], NAME, { no_room: true });
    expect(screen.getByText(/^This plugin has no room for more files\. If it can delete something of its own, that makes room\.$/)).toBeTruthy();
    act(() => connection.set(view({ plugins: [pluginEntry(NAME)] })));
    expect(screen.queryByText(/no room/)).toBeNull();
  });

  it("says of its database that new records are not being kept, and what the player can do", () => {
    page([], NAME, { no_room: true, no_room_for_records: true });
    expect(document.querySelector(".lp-banner-text")?.textContent).toBe("There is no room for new records of this plugin, so they are not being kept. To make room, delete older records on this page, if the plugin lets you.");
    expect(screen.queryByText(/more files/)).toBeNull();
  });
});

describe("a plugin whose last records were lost for want of room", () => {
  it("says since when, until the player has said that they have seen it", () => {
    const { connection } = page([], NAME, { not_kept: { since: 1_798_000_000 } });
    expect(document.querySelector(".lp-banner")?.textContent).toMatch(/There was no room\. What came in after \d{4}-\d\d-\d\d \d\d:\d\d was not kept\. OK$/);
    screen.getByRole("button", { name: "OK" }).click();
    expect(connection.sent).toEqual([{ type: "seen", plugin: NAME }]);
    expect(screen.queryByText(/There was no room/)).not.toBeNull(); // LeafPeek says when it goes
    act(() => connection.set(view({ plugins: [pluginEntry(NAME)] })));
    expect(screen.queryByText(/There was no room/)).toBeNull();
  });

  it("says that nothing was kept where nothing ever was", () => {
    page([], NAME, { not_kept: { since: null } });
    expect(screen.queryByText(/^There was no room\. Nothing that came in was kept\./)).not.toBeNull();
  });
});

describe("a plugin that opens many records", () => {
  const WORDS = "It is still starting. With many records this can take up to a minute.", NOTHING = "Nothing to show here.";
  it.each([["file"], ["leafpeek"]])("says so in the place of its empty panel until it is ready, and not as a problem: %s", (from) => {
    const { connection } = page([], NAME, { from, starting: true });
    expect(screen.getByText(WORDS)).toBeTruthy();
    expect([screen.queryByText(NOTHING), document.querySelector(".lp-banner"), document.querySelector(".lp-tone-bad")]).toEqual([null, null, null]);
    act(() => connection.set(view({ plugins: [pluginEntry(NAME, { from, panel: [] })] })));
    expect([screen.queryByText(WORDS), screen.queryByText(NOTHING) !== null]).toEqual([null, true]);
  });

  it("says why it stays off, and can be turned on again", () => {
    const { connection } = page([], NAME, { from: "file", on: false, started: true, problem: "Its records could not be opened in time. They are kept as they are." });
    expect(document.querySelector(".lp-banner")?.textContent).toContain("Every Part: Its records could not be opened in time. They are kept as they are.");
    screen.getByRole("switch", { name: "Run" }).click();
    expect(connection.sent).toEqual([{ type: "turn", plugin: NAME, on: true }]);
  });
});

describe("what gets no more room in the browser", () => {
  const RECORDS = { what: "databases", plugin: "market" } as const, WORDS = /^The Market Analyzer's records are full and get no new ones\./;
  it.each([[{ page: "overview" }], [{ page: "plugin", name: "kills" }], [{ page: "settings" }]] as Route[][])("is said on every page, by the plugin's title: %j", (route) => {
    const shown = (heldBack?: HeldBack[]) => <App connection={connection} look={realLook()} route={route} go={() => undefined} heldBack={heldBack} />;
    const connection = new FakeConnection(threePlugins()), { rerender } = render(shown([RECORDS]));
    expect(screen.getAllByText(WORDS)).toHaveLength(1);
    rerender(shown([]));
    expect(screen.queryByText(WORDS)).toBeNull();
    rerender(shown());
    expect(screen.queryByText(WORDS)).toBeNull();
  });

  it("is said also while there is nothing to show yet", () => {
    render(<App connection={new FakeConnection(null)} look={null} route={{ page: "overview" }} go={() => undefined} heldBack={[RECORDS]} />);
    expect(screen.getAllByText(/records are full/)).toHaveLength(1);
  });
});

describe("a plugin that was started again", () => {
  it.each([[undefined, null], [1, "Started again once."], [6, "Started again 6 times."]])("says how often: %s", (started_again, words) => {
    page([], NAME, { started_again });
    expect(screen.queryByText(/^Started again/)?.textContent ?? null).toBe(words);
  });

  it("says why one from a file was stopped, after its name", () => {
    page([], NAME, { from: "file", on: false, problem: "Stopped, because other plugins ended while it ran. It may have used too much memory. Start it again if you trust it." });
    expect(document.querySelector(".lp-banner")?.textContent).toContain("Every Part: Stopped, because other plugins ended while it ran. It may have used too much memory. Start it again if you trust it.");
  });

  it("says all of why one that did not answer was turned off, in LeafPeek's words", () => {
    const why = "Every Part did not answer, and was turned off. If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough.";
    page([], NAME, { from: "file", on: false, problem: why });
    const said = document.querySelector(".lp-banner")?.textContent;
    expect([said?.endsWith(why), said?.split("Every Part").length]).toEqual([true, 2]); // its name once, and no marks around it
  });
});

describe("Run", () => {
  it("sends turn, and is the only switch: whether a plugin is drawn on the game is the overlay's own", () => {
    const { connection } = page([]);
    expect(screen.getByRole("heading", { name: "Every Part", level: 1 })).toBeTruthy();
    const run = screen.getByRole("switch", { name: "Run" });
    expect(screen.getAllByRole("switch")).toEqual([run]);
    expect(run.getAttribute("aria-checked")).toBe("true");
    run.click();
    expect(connection.sent).toEqual([{ type: "turn", plugin: NAME, on: false }]);
  });

  it("shows a plugin that LeafPeek turned off for its problem as off, though its setting is on", () => {
    page([], NAME, { on: false, started: true, problem: "It crashed, and was turned off" });
    expect(screen.getByRole("switch", { name: "Run" }).getAttribute("aria-checked")).toBe("false");
  });

  it("shows what will be while plugins wait for the player's Start, so that one can be turned off before", () => {
    const { connection } = page([], NAME, { on: false, started: true });
    const run = screen.getByRole("switch", { name: "Run" });
    expect(run.getAttribute("aria-checked")).toBe("true");
    run.click();
    expect(connection.sent).toEqual([{ type: "turn", plugin: NAME, on: false }]);
  });

  it("shows the plugin's problem as a bad banner", () => {
    page([], NAME, { problem: "Its drawing was refused." });
    const banner = screen.getByText("Its drawing was refused.").closest(".lp-banner") as HTMLElement;
    expect(banner.classList.contains("lp-tone-bad")).toBe(true);
  });
});

describe("parts for web pages alone", () => {
  const panel = [{ type: "stat", label: "On the game", value: 1 }];
  const searching = [{ type: "input", id: "search", button: "Search" }, { type: "section", title: "Items", parts: [{ type: "table", columns: ["Item"],
    rows: [{ cells: ["Opal"], id: "opal", detail: [{ type: "notice", text: "Looking" }] }] }] }];

  it("are drawn in place of the panel, and what is done in them is sent as from the panel", async () => {
    const { connection } = page(panel, NAME, { web_panel: searching });
    expect(screen.queryByText("On the game")).toBeNull();
    fireEvent.click(screen.getByText("Opal"));
    expect(screen.getByText("Looking")).toBeTruthy();
    await userEvent.type(screen.getByRole("textbox"), "Topaz{Enter}");
    expect(connection.sent.filter((m) => (m as { type: string }).type !== "icons")).toEqual([
      { type: "click", plugin: NAME, id: "opal" }, { type: "input", plugin: NAME, id: "search", text: "Topaz" }]);
  });

  it("leave the page empty when the plugin sends an empty list of them", () => {
    page(panel, NAME, { web_panel: [] });
    expect(screen.queryByText("On the game")).toBeNull();
    expect(screen.getByText("Nothing to show here.")).toBeTruthy();
  });

  it("keep an open row and the typed text over the next view", async () => {
    const { again } = page(panel, NAME, { web_panel: searching });
    fireEvent.click(screen.getByText("Opal"));
    await userEvent.type(screen.getByRole("textbox"), "Top");
    act(() => again());
    expect(screen.getByText("Looking")).toBeTruthy();
    expect((screen.getByRole("textbox") as HTMLInputElement).value).toBe("Top");
  });

  it("change nothing for a plugin that sends none", () => {
    for (const fields of [{}, { web_panel: null }]) {
      const { drawn } = page(panel, NAME, fields);
      expect(screen.getByText("On the game")).toBeTruthy();
      drawn.unmount();
    }
  });
});

describe("old rows", () => {
  it("are one untitled card of monospaced rows in order, with their spaces kept, whose button sends click", () => {
    withStyles();
    const { connection } = page(killCounter, "kill_counter_rows");
    const cards = document.querySelectorAll(".lp-main .lp-card");
    expect(cards).toHaveLength(1);
    expect(cards[0].querySelector("h1, h2, h3")).toBeNull();
    const rows = [...cards[0].querySelectorAll(".lp-row")] as HTMLElement[];
    expect(rows.map((row) => row.textContent)).toEqual(["0 kills, 0 EXP from the last ones", "Reset"]);
    expect(rows.every((row) => row.classList.contains("lp-mono") && getComputedStyle(row).whiteSpace === "pre")).toBe(true);
    within(cards[0] as HTMLElement).getByRole("button", { name: "Reset" }).click();
    expect(connection.sent).toEqual([{ type: "click", plugin: "kill_counter_rows", id: "Reset" }]);
  });

  it("keep the spaces a row was sent with", () => {
    page(everyPart);
    expect(document.querySelector(".lp-mono")?.textContent).toBe("Kills  12   Reset");
  });
});

describe("tables", () => {
  it("a paged one shows its place, sends page for Later, and is not re-sorted by its header", () => {
    const { connection } = page(everyPart);
    const listings = table("Listings");
    expect(within(listings).getByText("51–100 of 1,240")).toBeTruthy();
    within(listings).getByRole("button", { name: "Later" }).click();
    expect(connection.sent).toEqual([{ type: "page", plugin: NAME, id: "listings", offset: 100 }]);
    const before = cells(listings);
    fireEvent.click(within(listings).getByRole("columnheader", { name: "Price" }));
    expect(within(listings).queryAllByRole("button", { name: /Item|Price/ })).toEqual([]);
    expect(cells(listings)).toEqual(before);
  });

  it("an unpaged one sorts by a header's click and keeps the sort when the next view arrives", () => {
    const { again } = page(everyPart);
    const monsters = () => table("Monsters");
    fireEvent.click(within(monsters()).getByRole("button", { name: "Kills" }));
    const sorted = cells(monsters());
    expect(sorted).not.toEqual(["Snail", "Slime", "Mushroom"]);
    again();
    expect(cells(monsters())).toEqual(sorted);
  });

  it("a row with detail opens on a click and stays open when a new view with the same row id arrives", () => {
    const { again, connection } = page(everyPart);
    const row = screen.getByText("Mushroom").closest("tr") as HTMLElement;
    fireEvent.click(row);
    expect(screen.getByText("Seen in Henesys")).toBeTruthy();
    expect(connection.sent).toEqual([{ type: "click", plugin: NAME, id: "mushroom" }]);
    again();
    expect(screen.getByText("Seen in Henesys")).toBeTruthy();
    expect((screen.getByText("Mushroom").closest("tr") as HTMLElement).getAttribute("aria-expanded")).toBe("true");
  });
});

describe("an input and chips", () => {
  it("the input sends on Enter and on its button; a chip sends its id", async () => {
    const user = userEvent.setup();
    const { connection } = page(everyPart);
    const field = screen.getByRole("textbox", { name: "Item name" });
    await user.type(field, "Hat{Enter}");
    await user.click(screen.getByRole("button", { name: "Search" }));
    await user.click(screen.getByRole("button", { name: /Hats/ }));
    expect(connection.sent).toEqual([
      { type: "input", plugin: NAME, id: "search", text: "Hat" }, { type: "input", plugin: NAME, id: "search", text: "Hat" },
      { type: "click", plugin: NAME, id: "hats" },
    ]);
  });
});

describe("moving to another plugin", () => {
  it("keeps nothing of the last one: typed text, a section unfolded, or its own page's frame", async () => {
    const user = userEvent.setup();
    const panel = [
      { type: "input", id: "search", button: "Search", placeholder: "Item name" },
      { type: "section", title: "More", folded: true, parts: [{ type: "notice", text: "Inside." }] },
    ];
    const both = view({ plugins: ["first", "second"].map((name) => pluginEntry(name, { title: name, panel, own_page: true })) });
    const connection = new FakeConnection(both);
    const shown = (name: string) => <App connection={connection} look={realLook()} route={{ page: "plugin", name }} go={() => undefined} />;
    const { rerender } = render(shown("first"));
    await user.type(screen.getByRole("textbox", { name: "Item name" }), "Hat");
    await user.click(screen.getByRole("button", { name: "More" }));
    const frame = document.querySelector("iframe") as HTMLIFrameElement;
    act(() => {
      window.dispatchEvent(new MessageEvent("message", { data: { type: "ready" }, source: frame.contentWindow }));
    });

    rerender(shown("second"));
    expect((screen.getByRole("textbox", { name: "Item name" }) as HTMLInputElement).value).toBe("");
    expect(screen.getByRole("button", { name: "More" }).getAttribute("aria-expanded")).toBe("false");
    const second = document.querySelector("iframe") as HTMLIFrameElement;
    expect(second).not.toBe(frame);
    const post = vi.spyOn(second.contentWindow as Window, "postMessage");
    connection.set(view({ plugins: ["first", "second"].map((name) => pluginEntry(name, { title: name, panel: [...panel], own_page: true })) }));
    expect(post).not.toHaveBeenCalled(); // not before the second plugin's own page says it is ready
    await user.type(screen.getByRole("textbox", { name: "Item name" }), "Cap{Enter}");
    expect(connection.sent).toEqual([{ type: "input", plugin: "second", id: "search", text: "Cap" }]);
  });
});

describe("the grid", () => {
  it("places stats as tiles, a notice as a banner, a section with a table at 12 columns, and the rest in one card each", () => {
    page(everyPart);
    const grid = document.querySelector(".lp-main .lp-grid") as HTMLElement;
    expect([...grid.children].map((child) => child.className)).toEqual([
      "lp-w3", "lp-w3", "lp-w12", "lp-card lp-w12", "lp-card lp-w12", "lp-card lp-w12",
    ]);
  });

  it("says Nothing to show here for an empty panel and no own page", () => {
    page([]);
    expect(screen.getByText("Nothing to show here.")).toBeTruthy();
  });
});
