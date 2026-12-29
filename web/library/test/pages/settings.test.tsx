// Settings (C18, the web half): the core's and tests/plugins/settings' forms, what each change sends, the page's own check,
// and what a field says after sending.
import { act, cleanup, fireEvent, render, screen, within } from "@testing-library/react";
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
    expect(labels).toContain("Log files kept");
    expect(row("Font set").textContent).toContain("Applies when LeafPeek next starts.");
    expect(row("Screenshots kept").textContent).not.toContain("Applies when LeafPeek next starts.");
    expect(row("Screenshots kept").textContent).toContain("Capture-button pictures without a category");
  });

  it("offers font_set as a list of exactly auto, crossover and windows, and sends the one chosen", () => {
    const connection = settings();
    const list = within(form()).getByLabelText("Font set") as HTMLSelectElement;
    expect([...list.options].map((o) => o.value)).toEqual(["auto", "crossover", "windows"]);
    fireEvent.change(list, { target: { value: "windows" } });
    expect(connection.sent).toEqual([{ type: "setting", owner: "core", name: "font_set", value: "windows" }]);
  });

  it("does not send log_files_kept 99, and says what fits", async () => {
    const connection = settings();
    await enter("Log files kept", "99");
    expect(connection.sent).toEqual([]);
    expect(status("Log files kept")).toBe("Must be a whole number from 0 to 20");
  });

  it("does not send a whole number too large for JavaScript", async () => {
    const connection = settings();
    await enter("Log file kb", "9007199254740992");
    expect(connection.sent).toEqual([]);
    expect(status("Log file kb")).toBe("Too large for this page; change it in the settings file.");
  });

  it("sends a number as a JSON number, says Saving… and then Saved once a view holds it", async () => {
    const connection = settings();
    await enter("Screenshots kept", "15");
    expect(connection.sent).toEqual([{ type: "setting", owner: "core", name: "screenshots_kept", value: 15 }]);
    expect(status("Screenshots kept")).toBe("Saving…");
    connection.set(settingsView({ screenshots_kept: 12 })); // a view holding another value is not the one sent
    expect(status("Screenshots kept")).toBe("Saving…");
    connection.set(settingsView({ screenshots_kept: 15 }));
    expect(status("Screenshots kept")).toBe("Saved");
  });

  it("shows the host's reason when it refuses", async () => {
    const connection = settings();
    connection.answer = () => ({ taken: false, reason: "core's screenshots_kept must be a whole number from 1 to 100000, not 0" });
    await enter("Data folder", "/somewhere");
    expect(connection.sent).toEqual([{ type: "setting", owner: "core", name: "data_folder", value: "/somewhere" }]);
    expect(status("Data folder")).toBe("core's screenshots_kept must be a whole number from 1 to 100000, not 0");
  });

  it("says Not saved when the host took it and no view holds it 5 seconds later", async () => {
    const connection = settings();
    vi.useFakeTimers({ shouldAdvanceTime: true });
    await enter("Log files kept", "5");
    expect(status("Log files kept")).toBe("Saving…");
    await act(async () => { await vi.advanceTimersByTimeAsync(4900); });
    expect(status("Log files kept")).toBe("Saving…");
    await act(async () => { await vi.advanceTimersByTimeAsync(200); });
    expect(status("Log files kept")).toBe("Not saved; see the notices.");
    connection.set(settingsView({ log_files_kept: 5 }));
    expect(status("Log files kept")).toBe("Not saved; see the notices.");
  });

  it("sends nothing when the field's text is the value shown", async () => {
    const connection = settings();
    await enter("Log files kept", "3");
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

describe("the pictures a second", () => {
  const DESCRIPTION = "The most pictures read each second. -1 reads as many as the computer can, and a higher number uses more of the processor.";
  const PACE = { name: "pictures_per_second", type: "integer", default: 10, description: DESCRIPTION, minimum: 1, maximum: 20, no_limit: -1, restart: false };
  const paced = (pace: number) => {
    const shown = settingsView({ pictures_per_second: pace });
    return { ...shown, declarations: { ...(shown.declarations as object), core: [PACE, ...coreDeclarations] } };
  };
  const drawn = (pace: number) => {
    const connection = new FakeConnection(paced(pace));
    render(<App connection={connection} look={realLook()} route={{ page: "settings" }} go={() => undefined} />);
    return { connection, field: within(form()).getByLabelText("Pictures per second") as HTMLInputElement };
  };

  it("shows no limit for -1, and says what it does", () => {
    expect(drawn(-1).field.value).toBe("no limit");
    expect(row("Pictures per second").textContent).toContain(DESCRIPTION);
  });

  it("sends -1 for either way of writing it, and shows no limit once a view holds it", async () => {
    for (const text of ["-1", "no limit"]) {
      const { connection, field } = drawn(10);
      expect(field.value).toBe("10");
      await enter("Pictures per second", text);
      expect(connection.sent).toEqual([{ type: "setting", owner: "core", name: "pictures_per_second", value: -1 }]);
      connection.set(paced(-1));
      expect(status("Pictures per second")).toBe("Saved");
      act(() => field.blur());
      connection.set(paced(20));
      expect(field.value).toBe("20");
      connection.set(paced(-1));
      expect(field.value).toBe("no limit");
      cleanup();
    }
  });

  it("does not send 21, and says what fits", async () => {
    const { connection } = drawn(10);
    await enter("Pictures per second", "21");
    expect(connection.sent).toEqual([]);
    expect(status("Pictures per second")).toBe("Must be a whole number from 1 to 20, or -1 for no limit");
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
    expect(within(form()).getAllByRole("switch").map((s) => s.textContent)).toEqual(["Run"]);
  });
});

describe("a value the host took but could not write", () => {
  const unsaved = (view: Record<string, unknown>, names: Record<string, string[]>) => ({ ...view, unsaved: names });

  it("says Not saved once a view holds it and names it as unsaved", async () => {
    const connection = settings();
    await enter("Screenshots kept", "15");
    connection.set(unsaved(settingsView({ screenshots_kept: 15 }), { core: ["screenshots_kept"] }));
    expect(status("Screenshots kept")).toBe("Not saved; see the notices.");
  });

  it("says Not saved when that view came before the answer to the message", async () => {
    const connection = settings();
    let answer: (given: { taken: true }) => void = () => undefined;
    connection.answer = () => new Promise((resolve) => { answer = resolve; });
    await enter("Screenshots kept", "15");
    connection.set(unsaved(settingsView({ screenshots_kept: 15 }), { core: ["screenshots_kept"] }));
    expect(status("Screenshots kept")).toBe("Saving…");
    await act(async () => answer({ taken: true }));
    expect(status("Screenshots kept")).toBe("Not saved; see the notices.");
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
    await enter("Screenshots kept", "15");
    connection.set(unsaved(settingsView({ screenshots_kept: 15 }), { core: ["screenshots_kept"] }));
    expect(status("Screenshots kept")).toBe("Not saved; see the notices.");
    await enter("Log files kept", "5");
    connection.set(unsaved(settingsView({ screenshots_kept: 15, log_files_kept: 5 }), {}));
    expect(status("Log files kept")).toBe("Saved");
    expect(status("Screenshots kept")).toBe("Saved");
  });

  it("says Not saved once a later view names a value that was saved", async () => {
    const connection = settings();
    await enter("Screenshots kept", "15");
    connection.set(unsaved(settingsView({ screenshots_kept: 15 }), {}));
    expect(status("Screenshots kept")).toBe("Saved");
    connection.set(unsaved(settingsView({ screenshots_kept: 15 }), { core: ["screenshots_kept"] }));
    expect(status("Screenshots kept")).toBe("Not saved; see the notices.");
  });

  it("goes on saying whether the value shown is in the file when that value is changed elsewhere", async () => {
    const connection = settings();
    await enter("Screenshots kept", "15");
    const field = within(form()).getByLabelText("Screenshots kept") as HTMLInputElement;
    act(() => field.blur());
    connection.set(unsaved(settingsView({ screenshots_kept: 15 }), {}));
    connection.set(unsaved(settingsView({ screenshots_kept: 12 }), {}));
    expect([field.value, status("Screenshots kept")]).toEqual(["12", "Saved"]);
    connection.set(unsaved(settingsView({ screenshots_kept: 13 }), { core: ["screenshots_kept"] }));
    expect([field.value, status("Screenshots kept")]).toEqual(["13", "Not saved; see the notices."]);
  });

  it("says nothing beside a text that is no longer the value, and speaks again once the field shows the value", async () => {
    const connection = settings();
    await enter("Screenshots kept", "015"); // the field keeps the focus, so it goes on showing what was typed
    const field = within(form()).getByLabelText("Screenshots kept") as HTMLInputElement;
    connection.set(unsaved(settingsView({ screenshots_kept: 15 }), {}));
    expect([field.value, status("Screenshots kept")]).toEqual(["015", "Saved"]);
    connection.set(unsaved(settingsView({ screenshots_kept: 12 }), {}));
    expect([field.value, status("Screenshots kept")]).toEqual(["015", ""]);
    act(() => field.blur());
    expect([field.value, status("Screenshots kept")]).toEqual(["12", "Saved"]);
  });

  it("leaves a refusal, the page's own check and Saving… as they are, whatever a view names", async () => {
    const connection = settings();
    connection.answer = () => ({ taken: false, reason: "refused" });
    await enter("Data folder", "/somewhere");
    await enter("Log files kept", "99");
    connection.answer = () => new Promise(() => undefined);
    await enter("Screenshots kept", "15");
    for (const names of [["data_folder", "log_files_kept", "screenshots_kept"], []]) {
      connection.set(unsaved(settingsView({ screenshots_kept: 15 }), { core: names }));
      expect([status("Data folder"), status("Log files kept"), status("Screenshots kept")])
        .toEqual(["refused", "Must be a whole number from 0 to 20", "Saving…"]);
    }
  });
});

describe("a plugin's form", () => {
  it("begins with Run, then every setting but started", () => {
    settings("settings");
    expect(within(form()).getAllByRole("switch").slice(0, 1).map((s) => s.textContent)).toEqual(["Run"]);
    expect([...form().querySelectorAll(".lp-setting-label")].map((l) => l.textContent)).toEqual([
      "Rows shown", "Scale", "Enabled", "Greeting", "Lookback days", "Show deals",
    ]);
  });

  it("sends each kind as its JSON type", async () => {
    const connection = settings("settings");
    within(form()).getByRole("switch", { name: "Run" }).click();
    await enter("Rows shown", "12");
    await enter("Scale", "2.5");
    within(form()).getByRole("switch", { name: "Enabled" }).click();
    await enter("Greeting", "hi there");
    expect(connection.sent).toEqual([
      { type: "turn", plugin: "settings", on: false },
      { type: "setting", owner: "settings", name: "rows_shown", value: 12 },
      { type: "setting", owner: "settings", name: "scale", value: 2.5 },
      { type: "setting", owner: "settings", name: "enabled", value: false },
      { type: "setting", owner: "settings", name: "greeting", value: "hi there" },
    ]);
    expect(typeof connection.sent[1].value).toBe("number");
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
