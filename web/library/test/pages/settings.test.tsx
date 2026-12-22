// Settings (C18, the web half): the core's and tests/plugins/settings' forms, what each change sends, the page's own check,
// and what a field says after sending.
import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import { realLook, REPOSITORY } from "../helpers.js";
import coreDeclarations from "./core-declarations.json" with { type: "json" };
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, settingsView, view } from "./views.js";

function settings(owner?: string) {
  const connection = new FakeConnection(settingsView());
  const route: Route = owner === undefined ? { page: "settings" } : { page: "settings", owner };
  render(<App connection={connection} look={realLook()} route={route} go={() => undefined} />);
  return connection;
}

const form = () => document.querySelector(".lp-form") as HTMLElement;
const row = (label: string) => within(form()).getByText(label, { selector: ".lp-setting-label" }).closest(".lp-setting") as HTMLElement;
const status = (label: string) => row(label).querySelector(".lp-setting-status")?.textContent;

async function enter(label: string, text: string) {
  const field = within(form()).getByLabelText(label) as HTMLInputElement;
  await userEvent.setup().clear(field);
  await userEvent.setup().type(field, `${text}{Enter}`);
}

afterEach(() => {
  vi.useRealTimers();
});

describe("the owners", () => {
  it("are LeafPeek, then each plugin by title, LeafPeek's form shown first", () => {
    settings();
    const owners = screen.getByRole("navigation", { name: "Whose settings" });
    expect(within(owners).getAllByRole("link").map((l) => [l.textContent, l.getAttribute("href")])).toEqual([
      ["LeafPeek", "#/settings/core"], ["Settings", "#/settings/settings"],
    ]);
    expect(within(owners).getByRole("link", { name: "LeafPeek" }).getAttribute("aria-current")).toBe("page");
  });

  it("says there is no plugin it does not have", () => {
    settings("nobody");
    expect(screen.getByText(/There is no plugin nobody\./)).toBeTruthy();
  });
});

describe("the credit for item icons", () => {
  const CREDIT = "Item icons: the game's artwork, © Nexon.";
  const shown = (given: Record<string, unknown>, owner?: string) => {
    const drawn = render(<App connection={new FakeConnection(given)} look={realLook()} route={{ page: "settings", owner }} go={() => undefined} />);
    const found = screen.queryByText(CREDIT) !== null;
    drawn.unmount();
    return found;
  };

  it("stands at the foot of LeafPeek's own settings, whether icons are on or off, and nowhere else", () => {
    expect(shown(settingsView(), "settings")).toBe(false);
    expect(shown(settingsView({ item_icons: false }))).toBe(true);
    settings();
    expect(form().nextElementSibling?.textContent).toBe(CREDIT);
  });

  it("is left out where there are no icons, and stands where a server gives them without the setting", () => {
    expect(shown(view())).toBe(false);
    expect(shown(view({ icons: {} }))).toBe(true);
  });
});

describe("the core's form", () => {
  it("shows every declared setting with its label, description and the restart line", () => {
    settings();
    const labels = [...form().querySelectorAll(".lp-setting-label")].map((l) => l.textContent);
    expect(labels).toEqual(coreDeclarations.map((d) => d.name.replaceAll("_", " ").replace(/^./, (c) => c.toUpperCase())));
    expect(labels).toContain("Capture delay");
    expect(row("Font set").textContent).toContain("Applies when LeafPeek next starts.");
    expect(row("Text size").textContent).not.toContain("Applies when LeafPeek next starts.");
    expect(row("Text size").textContent).toContain("Size of the overlay's text");
  });

  it("offers font_set as a list of exactly auto, crossover and windows, and sends the one chosen", () => {
    const connection = settings();
    const list = within(form()).getByLabelText("Font set") as HTMLSelectElement;
    expect([...list.options].map((o) => o.value)).toEqual(["auto", "crossover", "windows"]);
    fireEvent.change(list, { target: { value: "windows" } });
    expect(connection.sent).toEqual([{ type: "setting", owner: "core", name: "font_set", value: "windows" }]);
  });

  it("does not send capture_delay 99, and says what fits", async () => {
    const connection = settings();
    await enter("Capture delay", "99");
    expect(connection.sent).toEqual([]);
    expect(status("Capture delay")).toBe("Must be a whole number from 0 to 30");
  });

  it("does not send a whole number too large for JavaScript", async () => {
    const connection = settings();
    await enter("Log file kb", "9007199254740992");
    expect(connection.sent).toEqual([]);
    expect(status("Log file kb")).toBe("Too large for this page; change it in the settings file.");
  });

  it("sends a number as a JSON number, says Saving… and then Saved once a view holds it", async () => {
    const connection = settings();
    await enter("Text size", "1.5");
    expect(connection.sent).toEqual([{ type: "setting", owner: "core", name: "text_size", value: 1.5 }]);
    expect(status("Text size")).toBe("Saving…");
    connection.set(settingsView({ text_size: 1.2 })); // a view holding another value is not the one sent
    expect(status("Text size")).toBe("Saving…");
    connection.set(settingsView({ text_size: 1.5 }));
    expect(status("Text size")).toBe("Saved");
  });

  it("shows the host's reason when it refuses", async () => {
    const connection = settings();
    connection.answer = () => ({ taken: false, reason: "core's text_size must be a number from 0.6 to 2.5, not 7" });
    await enter("Data folder", "/somewhere");
    expect(connection.sent).toEqual([{ type: "setting", owner: "core", name: "data_folder", value: "/somewhere" }]);
    expect(status("Data folder")).toBe("core's text_size must be a number from 0.6 to 2.5, not 7");
  });

  it("says Not saved when the host took it and no view holds it 5 seconds later", async () => {
    const connection = settings();
    vi.useFakeTimers({ shouldAdvanceTime: true });
    await enter("Capture delay", "5");
    expect(status("Capture delay")).toBe("Saving…");
    await act(async () => { await vi.advanceTimersByTimeAsync(4900); });
    expect(status("Capture delay")).toBe("Saving…");
    await act(async () => { await vi.advanceTimersByTimeAsync(200); });
    expect(status("Capture delay")).toBe("Not saved; see the notices.");
    connection.set(settingsView({ capture_delay: 5 }));
    expect(status("Capture delay")).toBe("Not saved; see the notices.");
  });

  it("sends nothing when the field's text is the value shown", async () => {
    const connection = settings();
    await enter("Capture delay", "0");
    expect(connection.sent).toEqual([]);
  });

  it("shows a value changed elsewhere, unless the field has focus", () => {
    const connection = settings();
    connection.set(settingsView({ screenshots_kept: 50 }));
    const field = within(form()).getByLabelText("Screenshots kept") as HTMLInputElement;
    expect(field.value).toBe("50");
    field.focus();
    connection.set(settingsView({ screenshots_kept: 60 }));
    expect(field.value).toBe("50");
    field.blur();
    connection.set(settingsView({ screenshots_kept: 70 }));
    expect(field.value).toBe("70");
  });
});

describe("review round 1's cases", () => {
  it("sends -0 as 0, and says Saved once a view holds 0", async () => {
    const connection = settings();
    await enter("Log files kept", "-0");
    expect(connection.sent.map((m) => Object.is(m.value, 0))).toEqual([true]);
    connection.set(settingsView({ log_files_kept: 0 }));
    expect(status("Log files kept")).toBe("Saved");
  });

  it("shows a value changed elsewhere while the field had focus, once it is left with nothing typed", () => {
    const connection = settings();
    const field = within(form()).getByLabelText("Screenshots kept") as HTMLInputElement;
    act(() => field.focus());
    connection.set(settingsView({ screenshots_kept: 60 }));
    expect(field.value).toBe("1000");
    act(() => field.blur());
    expect(field.value).toBe("60");
    expect(connection.sent).toEqual([]);
  });

  it("keeps a sent value in its field when left before a view holds it, even after a change elsewhere it missed", async () => {
    const connection = settings();
    const field = within(form()).getByLabelText("Screenshots kept") as HTMLInputElement;
    act(() => field.focus());
    connection.set(settingsView({ screenshots_kept: 60 }));
    await enter("Screenshots kept", "5");
    act(() => field.blur());
    expect(field.value).toBe("5");
    expect(connection.sent).toEqual([{ type: "setting", owner: "core", name: "screenshots_kept", value: 5 }]);
  });

  it("draws the form of a plugin named like a built-in name of JavaScript's objects, with no declarations in the view", () => {
    const connection = new FakeConnection(view({ plugins: [pluginEntry("constructor", { title: "Odd" })], declarations: { core: [] } }));
    render(<App connection={connection} look={realLook()} route={{ page: "settings", owner: "constructor" }} go={() => undefined} />);
    expect(within(form()).getAllByRole("switch").map((s) => s.textContent)).toEqual(["Run", "Show on game"]);
  });
});

describe("a value the host took but could not write", () => {
  const unsaved = (view: Record<string, unknown>, names: Record<string, string[]>) => ({ ...view, unsaved: names });

  it("says Not saved once a view holds it and names it as unsaved", async () => {
    const connection = settings();
    await enter("Text size", "1.5");
    connection.set(unsaved(settingsView({ text_size: 1.5 }), { core: ["text_size"] }));
    expect(status("Text size")).toBe("Not saved; see the notices.");
  });

  it("says Not saved when that view came before the answer to the message", async () => {
    const connection = settings();
    let answer: (given: { taken: true }) => void = () => undefined;
    connection.answer = () => new Promise((resolve) => { answer = resolve; });
    await enter("Text size", "1.5");
    connection.set(unsaved(settingsView({ text_size: 1.5 }), { core: ["text_size"] }));
    expect(status("Text size")).toBe("Saving…");
    await act(async () => answer({ taken: true }));
    expect(status("Text size")).toBe("Not saved; see the notices.");
  });

  it("goes by the field's own name and owner, and says Saved for the rest", async () => {
    const connection = settings("settings");
    await enter("Rows shown", "12");
    connection.set(unsaved(settingsView({}, { rows_shown: 12 }), { core: ["rows_shown"], settings: ["scale"] }));
    expect(status("Rows shown")).toBe("Saved");
    await enter("Rows shown", "13");
    connection.set(unsaved(settingsView({}, { rows_shown: 13 }), { settings: ["scale", "rows_shown"] }));
    expect(status("Rows shown")).toBe("Not saved; see the notices.");
  });

  it("says Saved once a later write of the same file worked", async () => {
    const connection = settings();
    await enter("Text size", "1.5");
    connection.set(unsaved(settingsView({ text_size: 1.5 }), { core: ["text_size"] }));
    expect(status("Text size")).toBe("Not saved; see the notices.");
    await enter("Capture delay", "5");
    connection.set(unsaved(settingsView({ text_size: 1.5, capture_delay: 5 }), {}));
    expect(status("Capture delay")).toBe("Saved");
    expect(status("Text size")).toBe("Saved");
  });

  it("says Not saved once a later view names a value that was saved", async () => {
    const connection = settings();
    await enter("Text size", "1.5");
    connection.set(unsaved(settingsView({ text_size: 1.5 }), {}));
    expect(status("Text size")).toBe("Saved");
    connection.set(unsaved(settingsView({ text_size: 1.5 }), { core: ["text_size"] }));
    expect(status("Text size")).toBe("Not saved; see the notices.");
  });

  it("goes on saying whether the value shown is in the file when that value is changed elsewhere", async () => {
    const connection = settings();
    await enter("Text size", "1.5");
    const field = within(form()).getByLabelText("Text size") as HTMLInputElement;
    act(() => field.blur());
    connection.set(unsaved(settingsView({ text_size: 1.5 }), {}));
    connection.set(unsaved(settingsView({ text_size: 1.2 }), {}));
    expect([field.value, status("Text size")]).toEqual(["1.2", "Saved"]);
    connection.set(unsaved(settingsView({ text_size: 1.3 }), { core: ["text_size"] }));
    expect([field.value, status("Text size")]).toEqual(["1.3", "Not saved; see the notices."]);
  });

  it("says nothing beside a text that is no longer the value, and speaks again once the field shows the value", async () => {
    const connection = settings();
    await enter("Text size", "1.50"); // the field keeps the focus, so it goes on showing what was typed
    const field = within(form()).getByLabelText("Text size") as HTMLInputElement;
    connection.set(unsaved(settingsView({ text_size: 1.5 }), {}));
    expect([field.value, status("Text size")]).toEqual(["1.50", "Saved"]);
    connection.set(unsaved(settingsView({ text_size: 1.2 }), {}));
    expect([field.value, status("Text size")]).toEqual(["1.50", ""]);
    act(() => field.blur());
    expect([field.value, status("Text size")]).toEqual(["1.2", "Saved"]);
  });

  it("leaves a refusal, the page's own check and Saving… as they are, whatever a view names", async () => {
    const connection = settings();
    connection.answer = () => ({ taken: false, reason: "refused" });
    await enter("Data folder", "/somewhere");
    await enter("Capture delay", "99");
    connection.answer = () => new Promise(() => undefined);
    await enter("Text size", "1.5");
    for (const names of [["data_folder", "capture_delay", "text_size"], []]) {
      connection.set(unsaved(settingsView({ text_size: 1.5 }), { core: names }));
      expect([status("Data folder"), status("Capture delay"), status("Text size")])
        .toEqual(["refused", "Must be a whole number from 0 to 30", "Saving…"]);
    }
  });
});

describe("a plugin's form", () => {
  it("begins with Run and Show on game, then every setting but started and shown", () => {
    settings("settings");
    expect(within(form()).getAllByRole("switch").slice(0, 2).map((s) => s.textContent)).toEqual(["Run", "Show on game"]);
    expect([...form().querySelectorAll(".lp-setting-label")].map((l) => l.textContent)).toEqual([
      "Rows shown", "Scale", "Enabled", "Greeting", "Lookback days", "Show deals",
    ]);
  });

  it("sends each kind as its JSON type", async () => {
    const connection = settings("settings");
    within(form()).getByRole("switch", { name: "Run" }).click();
    within(form()).getByRole("switch", { name: "Show on game" }).click();
    await enter("Rows shown", "12");
    await enter("Scale", "2");
    within(form()).getByRole("switch", { name: "Enabled" }).click();
    await enter("Greeting", "hi there");
    expect(connection.sent).toEqual([
      { type: "turn", plugin: "settings", on: false },
      { type: "setting", owner: "settings", name: "shown", value: false },
      { type: "setting", owner: "settings", name: "rows_shown", value: 12 },
      { type: "setting", owner: "settings", name: "scale", value: 2 },
      { type: "setting", owner: "settings", name: "enabled", value: false },
      { type: "setting", owner: "settings", name: "greeting", value: "hi there" },
    ]);
    expect(typeof connection.sent[2].value).toBe("number");
  });

  it("sends a field's text when the field is left", async () => {
    const connection = settings("settings");
    const field = within(form()).getByLabelText("Greeting") as HTMLInputElement;
    const user = userEvent.setup();
    await user.clear(field);
    await user.type(field, "bye");
    await user.tab();
    expect(connection.sent).toEqual([{ type: "setting", owner: "settings", name: "greeting", value: "bye" }]);
  });
});

describe("in a narrow window", () => {
  it("has the owners above the form, and no field wider than a number's", () => {
    // jsdom does not lay a page out, so this reads the rules; the item's implement round holds the widths measured in a browser.
    const styles = readFileSync(join(REPOSITORY, "web", "library", "src", "styles.css"), "utf-8");
    const narrow = /@media \(max-width: 999px\) \{\n([\s\S]*?)\n\}/.exec(styles)?.[1] ?? "";
    expect(narrow).toContain(".lp-settings { grid-template-columns: minmax(0, 1fr); }");
    const width = /\.lp-field-number \{ width: ([^;]+);/.exec(styles)?.[1];
    expect(narrow).toContain(`.lp-field, .lp-select { width: ${width}; }`);
  });
});
