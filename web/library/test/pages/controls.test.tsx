// LeafPeek's own controls (the web controls item): the Controls page and its place in the sidebar, the file buttons under Settings, and
// what the page says while LeafPeek shuts down and after.
import { render, screen, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it, vi } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import { realLook, REPOSITORY } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { controls, controlsElsewhere, settingsView, view } from "./views.js";

const CONTROLS: Route = { page: "controls" };

function shell(connection: FakeConnection, route: Route = CONTROLS) {
  const go = vi.fn();
  return { ...render(<App connection={connection} look={realLook()} route={route} go={go} />), go, connection };
}

/** The page with these controls in its view. */
function page(fields: Record<string, unknown> = {}, more: Record<string, unknown> = {}) {
  return shell(new FakeConnection({ ...settingsView(), ...more, controls: controls(fields) }));
}

const sidebar = () => screen.getByRole("navigation", { name: "LeafPeek" });

describe("the Controls page's place", () => {
  it("is after Settings in the sidebar, at #/controls, and marked when shown", () => {
    page();
    const links = within(sidebar()).getAllByRole("link").map((link) => [link.textContent, link.getAttribute("href")]);
    expect(links.slice(-2)).toEqual([["Settings", "#/settings"], ["Controls", "#/controls"]]);
    expect(within(sidebar()).getByRole("link", { name: "Controls" }).getAttribute("aria-current")).toBe("page");
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Controls");
  });

  it("is not there without the view's controls: its address shows the Overview", () => {
    shell(new FakeConnection(view()));
    expect(within(sidebar()).queryByRole("link", { name: "Controls" })).toBeNull();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Overview");
    expect(within(sidebar()).getByRole("link", { name: "Overview" }).getAttribute("aria-current")).toBe("page");
  });

  it("is not there for a reader inside the browser, before a game is shared and after", () => {
    const connection = new FakeConnection();
    connection.set(null, "not_shared", 0);
    shell(connection);
    expect(within(sidebar()).queryByRole("link", { name: "Controls" })).toBeNull();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Overview");
    connection.set(view());
    expect(within(sidebar()).queryByRole("link", { name: "Controls" })).toBeNull();
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Overview");
  });

  it("says at the sidebar's foot where LeafPeek runs", () => {
    const { connection } = page();
    expect(screen.getByText("On this computer")).toBeTruthy();
    connection.set(view({ controls: controlsElsewhere() }));
    expect(screen.queryByText("On this computer")).toBeNull();
    expect(screen.getByText("On another computer")).toBeTruthy();
  });
});

const press = async (name: string) => {
  await userEvent.setup().click(screen.getByRole("button", { name }));
};
const button = (name: string) => screen.getByRole("button", { name }) as HTMLButtonElement;

describe("the file buttons under Settings", () => {
  for (const owner of ["core", "settings"]) {
    it(`start ${owner}'s form and open that owner's files`, async () => {
      const { connection } = shell(new FakeConnection({ ...settingsView(), controls: controls() }), { page: "settings", owner });
      const first = document.querySelector(".lp-form")?.firstElementChild as HTMLElement;
      expect(within(first).getAllByRole("button").map((b) => b.textContent)).toEqual(["Open settings file", "Open log"]);
      await press("Open settings file");
      await press("Open log");
      expect(connection.sent).toEqual([
        { type: "control", do: "open", what: "configure", owner }, { type: "control", do: "open", what: "logs", owner },
      ]);
    });
  }

  it("are not there without the view's controls, nor on another computer", () => {
    const { connection } = shell(new FakeConnection(settingsView()), { page: "settings" });
    expect(screen.queryByRole("button", { name: /Open/ })).toBeNull();
    connection.set({ ...settingsView(), controls: controlsElsewhere() });
    expect(screen.queryByRole("button", { name: /Open/ })).toBeNull();
  });

  it("say why LeafPeek refused, until pressed again", async () => {
    const connection = new FakeConnection({ ...settingsView(), controls: controls() });
    connection.answer = () => ({ taken: false, reason: "This LeafPeek cannot do that." });
    shell(connection, { page: "settings" });
    await press("Open log");
    expect(screen.getByText("This LeafPeek cannot do that.").getAttribute("role")).toBe("status");
    connection.answer = () => ({ taken: true });
    await press("Open log");
    expect(screen.queryByText("This LeafPeek cannot do that.")).toBeNull();
  });

  it("are disabled while the connection is lost", () => {
    const { connection } = shell(new FakeConnection({ ...settingsView(), controls: controls() }), { page: "settings" });
    connection.set(connection.snapshot.view, "reconnecting", 1);
    expect(button("Open log").disabled && button("Open settings file").disabled).toBe(true);
  });
});

describe("a place that could not be opened", () => {
  it("is a banner at the top of whatever page is shown, as text and never as HTML", () => {
    const text = "~/LeafPeekData/<b>x</b> does not exist";
    shell(new FakeConnection(view({ controls: controls({ told: [{ text, tone: "warning" }] }) })), { page: "overview" });
    const banner = screen.getByText(text).closest(".lp-banner") as HTMLElement;
    expect(banner.classList.contains("lp-tone-warning")).toBe(true);
    expect(banner.querySelector("b")).toBeNull();
  });
});

const card = (name: string) => screen.queryByRole("region", { name });

describe("the report", () => {
  it("is a link to the issues page in a new tab that is told nothing of this one", () => {
    page();
    const link = screen.getByRole("link", { name: "Report an issue" });
    expect(link.getAttribute("href")).toBe("https://github.com/brocef/LeafPeek/issues");
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toBe("noopener noreferrer");
    expect(card("Report an issue")?.textContent).toContain("LeafPeek 0.1.0");
    expect(card("Report an issue")?.textContent).toContain("A capture shows other players' names and chat. Do not attach a whole one.");
  });

  it("says to look through the log before attaching it, only where the log can be opened", () => {
    const { connection } = page();
    const said = "The log can hold your character's name. Look through it before you attach it.";
    expect(card("Report an issue")?.textContent).toContain(said);
    connection.set({ ...settingsView(), controls: controls({ can: ["shut_down"] }) });
    expect(card("Report an issue")?.textContent).not.toContain(said);
  });

  it("is no link for an address that is not https", () => {
    page({ report: "javascript:alert(1)" });
    expect(screen.queryByRole("link", { name: "Report an issue" })).toBeNull();
  });

  it("opens LeafPeek's log beside it, where logs can be opened", async () => {
    const { connection } = page();
    await press("Open LeafPeek's log");
    expect(connection.sent).toEqual([{ type: "control", do: "open", what: "logs", owner: "core" }]);
    connection.set({ ...settingsView(), controls: controls({ can: ["shut_down"] }) });
    expect(screen.queryByRole("button", { name: "Open LeafPeek's log" })).toBeNull();
  });
});

describe("the page on another computer", () => {
  it("offers only the report, and says where the rest is", () => {
    shell(new FakeConnection(view({ controls: controlsElsewhere() })));
    expect(screen.getAllByRole("region").map((region) => region.getAttribute("aria-label"))).toEqual(["Report an issue"]);
    expect(screen.queryAllByRole("button")).toEqual([]);
    expect(screen.getByRole("link", { name: "Report an issue" })).toBeTruthy();
    expect(screen.getByText("LeafPeek runs on another computer. Its files and Shut down are there.")).toBeTruthy();
  });

  it("does not say so here", () => {
    page();
    expect(screen.queryByText(/LeafPeek runs on another computer/)).toBeNull();
  });
});

describe("Shut down", () => {
  const FIRST = "Shut down LeafPeek";
  const question = () => screen.queryByRole("group", { name: "Shut LeafPeek down?" });

  it("first asks, sends nothing, and puts the focus on Keep it running", async () => {
    const { connection } = page();
    await press(FIRST);
    expect(question()?.textContent).toContain("You start it again with leafpeek run.");
    expect(document.activeElement).toBe(button("Keep it running"));
    await userEvent.setup().keyboard("{Enter}"); // pressing Enter twice keeps it running
    expect(question()).toBeNull();
    expect(connection.sent).toEqual([]);
  });

  for (const [way, act] of [
    ["Keep it running", () => press("Keep it running")], ["Escape", () => userEvent.setup().keyboard("{Escape}")],
  ] as const) {
    it(`goes back to the first button with ${way}, sending nothing`, async () => {
      const { connection } = page();
      await press(FIRST);
      await act();
      expect(question()).toBeNull();
      expect(document.activeElement).toBe(button(FIRST));
      expect(connection.sent).toEqual([]);
    });
  }

  it("is sent only by the second button", async () => {
    const { connection } = page();
    await press(FIRST);
    await press("Shut down");
    expect(connection.sent).toEqual([{ type: "control", do: "shut_down" }]);
    expect(question()).toBeNull();
  });

  it("moves the focus to the sentence that takes the question's place, which stays there while LeafPeek ends and once it is back", async () => {
    const { connection } = page();
    const said = () => document.querySelector(".lp-ending") as HTMLElement;
    const last = connection.snapshot.view;
    expect(said().textContent).toBe("");
    await press(FIRST);
    await press("Shut down");
    expect(document.activeElement).toBe(said());
    expect(said().textContent).toBe("LeafPeek is shutting down…");
    connection.set(last, "lost", 9);
    expect(said().textContent).toBe("LeafPeek was shut down. Start it again with leafpeek run, and this page comes back by itself.");
    expect(document.activeElement).toBe(said());
    connection.set({ ...settingsView(), controls: controls() });
    expect(said().textContent).toBe("");
    expect(document.activeElement).toBe(said()); // Tab goes on from here, not from the top of the page
  });

  it("moves the focus there from Keep it running too, when something else has ended LeafPeek meanwhile", async () => {
    const { connection } = page();
    await press(FIRST);
    connection.set({ ...settingsView(), controls: controls({ stopping: true }) });
    expect(document.activeElement).toBe(button("Keep it running"));
    await press("Keep it running");
    expect(document.activeElement).toBe(document.querySelector(".lp-ending"));
  });

  it("does not take the focus on a page that did not ask", () => {
    const { connection } = page();
    connection.set({ ...settingsView(), controls: controls({ stopping: true }) });
    expect(document.querySelector(".lp-ending")?.textContent).toBe("LeafPeek is shutting down…");
    expect(document.activeElement).toBe(document.body);
  });

  it("describes the question to a screen reader by what stops and the settings that are lost", async () => {
    page({}, { unsaved: { core: ["font_set"] } });
    await press(FIRST);
    const about = document.getElementById(question()?.getAttribute("aria-describedby") ?? "")?.textContent;
    expect(about).toContain("Reading and every plugin stop");
    expect(about).toContain("Font set (LeafPeek)");
  });

  it("names the command LeafPeek was started with", async () => {
    page({ started_with: "leafpeek browser-app" });
    await press(FIRST);
    expect(question()?.textContent).toContain("You start it again with leafpeek browser-app.");
  });

  it("names the settings that could not be saved, and whose they are", async () => {
    page({}, { unsaved: { core: ["font_set"], settings: ["rows_shown", "started"], empty: [] } });
    await press(FIRST);
    expect(question()?.textContent).toContain(
      "These settings could not be saved, and are lost when LeafPeek stops: Font set (LeafPeek), Rows shown (Settings), Run (Settings).");
  });

  it("says nothing about settings when all are saved", async () => {
    page({}, { unsaved: { core: [] } });
    await press(FIRST);
    expect(question()?.textContent).not.toContain("could not be saved");
  });

  it("says why it was refused, still asking", async () => {
    const { connection } = page();
    connection.answer = () => ({ taken: false, reason: "LeafPeek did not answer." });
    await press(FIRST);
    await press("Shut down");
    expect(screen.getByText("LeafPeek did not answer.")).toBeTruthy();
    expect(question()).toBeTruthy();
  });

  it("is not offered where the program does not offer it", () => {
    page({ can: ["logs"] });
    expect(card("Shut down")).toBeNull();
  });
});

describe("the sources", () => {
  it("use no browser dialog and put no text in as HTML", () => {
    const folders = [join(REPOSITORY, "web", "library", "src"), join(REPOSITORY, "web", "local-app", "src")];
    const files = folders.flatMap((folder) => (readdirSync(folder, { recursive: true }) as string[])
      .filter((name) => /\.tsx?$/.test(name)).map((name) => join(folder, name)));
    expect(files.length).toBeGreaterThan(20);
    for (const file of files) {
      const code = readFileSync(file, "utf-8").replace(/^\s*(\/\/|\*|\/\*).*$/gm, "");
      expect(code, file).not.toMatch(/\b(alert|confirm|prompt)\(|dangerouslySetInnerHTML|innerHTML|insertAdjacentHTML/);
    }
  });
});

describe("what the page says about LeafPeek ending", () => {
  const line = () => document.querySelector(".lp-connection-text")?.textContent;
  const banner = () => document.querySelector(".lp-banner") as HTMLElement | null;
  const DOWN = "LeafPeek was shut down. Start it again with leafpeek run, and this page comes back by itself.";
  const GOING = "LeafPeek is shutting down…";
  const running = (fields: Record<string, unknown> = {}) => ({ ...settingsView(), controls: controls(fields) });

  async function shutDownHere(connection: FakeConnection) {
    await press("Shut down LeafPeek");
    await press("Shut down");
    return connection;
  }

  it("on the page that asked: shutting down, then shut down once the connection is lost, though no view ever said so", async () => {
    const { connection } = page();
    const last = connection.snapshot.view;
    await shutDownHere(connection);
    expect(line()).toBe(GOING);
    expect(banner()?.textContent).toBe(GOING);
    expect(banner()?.classList.contains("lp-tone-info")).toBe(true);
    expect(button("Shut down LeafPeek").disabled && button("Open LeafPeek's log").disabled).toBe(true);
    expect(screen.getByRole("link", { name: "Report an issue" })).toBeTruthy();
    connection.set(last, "reconnecting", 1);
    expect(line()).toBe(GOING); // one failed try is not the end
    connection.set(last, "lost", 9);
    expect(line()).toBe(DOWN);
    expect(banner()?.classList.contains("lp-tone-info")).toBe(true);
    connection.set(running());
    expect(line()).toBe("Reading · 4 a second");
    expect(banner()).toBeNull();
    expect(button("Shut down LeafPeek").disabled).toBe(false);
    connection.set(running(), "lost", 9); // a later loss is not that shutdown
    expect(line()).toBe("LeafPeek is not running. Start it with leafpeek run.");
  });

  it("is over even when the first view after the start is the same as the last before the end", async () => {
    const { connection } = page();
    const last = connection.snapshot.view;
    await shutDownHere(connection);
    connection.set(last, "lost", 9);
    connection.set(last);
    expect(line()).toBe("Reading · 4 a second");
  });

  it("is not ended by the one view that was on its way when the answer came, but by the next", async () => {
    const { connection } = page();
    await shutDownHere(connection);
    connection.set(running());
    expect(line()).toBe(GOING);
    connection.set(running({ stopping: true }));
    expect(line()).toBe(GOING);
    connection.set(connection.snapshot.view, "lost", 9);
    expect(line()).toBe(DOWN);
    connection.set(running());
    expect(line()).toBe("Reading · 4 a second");
  });

  it("goes by a later view without stopping: LeafPeek was started again", async () => {
    const { connection } = page();
    await shutDownHere(connection);
    connection.set(running());
    connection.set(running());
    expect(line()).toBe("Reading · 4 a second");
  });

  it("on another page that saw it stopping, also after Ctrl+C", () => {
    const { connection } = shell(new FakeConnection(running({ stopping: true })), { page: "settings" });
    expect(line()).toBe(GOING);
    expect(button("Open log").disabled).toBe(true);
    connection.set(connection.snapshot.view, "reconnecting", 2);
    expect(line()).toBe(GOING);
    connection.set(connection.snapshot.view, "lost", 9);
    expect(line()).toBe(DOWN);
    connection.set(running());
    expect(line()).toBe("Reading · 4 a second");
  });

  it("on a page that saw neither, says that it is not running", () => {
    const { connection } = page();
    connection.set(connection.snapshot.view, "lost", 9);
    expect(line()).toBe("LeafPeek is not running. Start it with leafpeek run.");
    expect(banner()?.classList.contains("lp-tone-bad")).toBe(true);
  });

  it("names browser-app where that was started", () => {
    const { connection } = page({ started_with: "leafpeek browser-app" });
    connection.set(connection.snapshot.view, "lost", 9);
    expect(line()).toBe("LeafPeek is not running. Start it with leafpeek browser-app.");
    connection.set(running({ started_with: "leafpeek browser-app", stopping: true }), "lost", 9);
    expect(line()).toBe("LeafPeek was shut down. Start it again with leafpeek browser-app, and this page comes back by itself.");
  });

  it("on another computer, says where to start it, and claims no more than it knows", () => {
    const { connection } = shell(new FakeConnection(view({ controls: controlsElsewhere() })));
    connection.set(connection.snapshot.view, "lost", 9);
    expect(line()).toBe("LeafPeek does not answer. If it is not running, start it with leafpeek browser-app on the computer it runs on.");
    connection.set(view({ controls: controlsElsewhere({ stopping: true }) }), "lost", 9);
    expect(line()).toBe("LeafPeek was shut down. Start it again with leafpeek browser-app on the computer it runs on, and this page comes back "
      + "by itself.");
  });

  it("does not say shutting down when the request was refused", async () => {
    const { connection } = page();
    connection.answer = () => ({ taken: false, reason: "No." });
    await shutDownHere(connection);
    expect(line()).toBe("Reading · 4 a second");
  });
});

describe("Capture", () => {
  const FOLDER = "~/LeafPeekData/recordings";
  const field = () => screen.getByLabelText("Seconds to wait first") as HTMLInputElement;
  const status = () => card("Capture")?.querySelector("[role=status].lp-capture-told") as HTMLElement;
  const seen = (capture: unknown, last = 0) => ({ ...settingsView(), controls: controls({ capture, wait: { last, most: 30 } }) });
  const captured = (delay: number) => ({ type: "control", do: "capture", delay });

  async function type(text: string) {
    const user = userEvent.setup();
    await user.clear(field());
    await user.type(field(), text);
  }

  it("sends the wait last asked for, and says how to capture what shows under the mouse", async () => {
    const { connection } = shell(new FakeConnection(seen(null, 7)));
    expect(field().value).toBe("7");
    expect(card("Capture")?.textContent).toContain(
      "Set a wait, go back to the game, and put the mouse on what the picture should show, such as an item's description.");
    await press("Capture");
    expect(connection.sent).toEqual([captured(7)]);
  });

  it("sends a wait typed just before the click, and nothing for typing it: it is no setting", async () => {
    const { connection } = page();
    await type("5{Enter}");
    expect(connection.sent).toEqual([]);
    await press("Capture");
    expect(connection.sent).toEqual([captured(5)]);
    connection.set(seen(null, 5));
    expect(field().value).toBe("5");
    connection.set(seen(null, 9)); // asked for on another page: what was typed here was used
    expect(field().value).toBe("9");
  });

  it("keeps a typed wait that was refused", async () => {
    const { connection } = page();
    connection.answer = () => ({ taken: false, reason: "A capture is already under way." });
    await type("5");
    await press("Capture");
    connection.set(seen(null, 9));
    expect(field().value).toBe("5");
  });

  it("says that the picture shows other players and stays on this computer", () => {
    page();
    expect(card("Capture")?.textContent).toContain(
      "The picture shows the whole game, with other players' names and chat, and stays on this computer.");
  });

  it("describes the field by its error, which is read out when it comes", async () => {
    page();
    const about = document.getElementById(field().getAttribute("aria-describedby") ?? "");
    expect(about?.getAttribute("role")).toBe("status"); // there before the error, or a screen reader may not say it
    expect(about?.textContent).toBe("");
    await type("31");
    await press("Capture");
    expect(about?.textContent).toBe("Must be a whole number from 0 to 30");
  });

  for (const wrong of ["31", "-1", "1.5", "five"]) {
    it(`sends nothing for ${wrong}, and says what fits`, async () => {
      const { connection } = page();
      await type(wrong);
      await press("Capture");
      expect(connection.sent).toEqual([]);
      expect(screen.getByText("Must be a whole number from 0 to 30")).toBeTruthy();
      expect(field().getAttribute("aria-invalid")).toBe("true");
      await type("3");
      expect(screen.queryByText("Must be a whole number from 0 to 30")).toBeNull();
    });
  }

  it("follows the wait asked for on another page, but not over what is being typed", async () => {
    const { connection } = page();
    connection.set(seen(null, 9));
    expect(field().value).toBe("9");
    await type("4");
    connection.set(seen(null, 12));
    expect(field().value).toBe("4");
  });

  it("counts down with the program, not read out each second, and can be cancelled with the same button", async () => {
    const { connection } = page();
    await press("Capture");
    const pressed = document.activeElement;
    connection.set(seen({ state: "counting", left: 5 }));
    expect(screen.getByText("Capture in 5").closest("[role=status]")).toBeNull();
    connection.set(seen({ state: "counting", left: 4 }));
    expect(screen.getByText("Capture in 4")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Capture" })).toBeNull();
    expect(document.activeElement).toBe(pressed);
    expect(button("Cancel capture")).toBe(pressed);
    connection.sent.length = 0;
    await press("Cancel capture");
    expect(connection.sent).toEqual([{ type: "control", do: "cancel_capture" }]);
    connection.set(seen(null));
    expect(button("Capture")).toBeTruthy();
    expect(screen.queryByText(/Capture in/)).toBeNull();
  });

  it("says what was saved and where, and why nothing was", () => {
    const { connection } = page();
    connection.set(seen({ state: "saving", text: "saving capture-x" }));
    expect(status().textContent).toBe("saving capture-x");
    connection.set(seen({ state: "saved", text: "saved capture-x" }));
    expect(status().textContent).toBe(`saved capture-x in ${FOLDER}`);
    connection.set(seen({ state: "failed", text: "there is no picture of the game to save" }));
    expect(status().textContent).toBe("✕there is no picture of the game to save");
    expect(status().querySelector(".lp-tone-bad")).toBeTruthy();
  });

  it("says why it was refused", async () => {
    const { connection } = page();
    connection.answer = () => ({ taken: false, reason: "A capture is already under way." });
    await press("Capture");
    expect(screen.getByText("A capture is already under way.").getAttribute("role")).toBe("status");
  });

  it("opens the captures' folder", async () => {
    const { connection } = page();
    await press("View screenshots");
    expect(connection.sent).toEqual([{ type: "control", do: "open", what: "screenshots", owner: "core" }]);
  });

  it("is disabled, and counts nothing down, while the connection is lost or LeafPeek is stopping", () => {
    const { connection } = shell(new FakeConnection(seen({ state: "counting", left: 4 })));
    connection.set(connection.snapshot.view, "reconnecting", 1);
    expect(screen.queryByText(/Capture in/)).toBeNull();
    expect(button("Capture").disabled && button("View screenshots").disabled && field().disabled).toBe(true);
    connection.set({ ...settingsView(), controls: controls({ stopping: true }) });
    expect(button("Capture").disabled && field().disabled).toBe(true);
  });

  it("is not there where the program keeps no pictures, as with browser-app", () => {
    page({ can: ["configure", "logs", "shut_down"], captures_in: null });
    expect(card("Capture")).toBeNull();
    expect(screen.queryByRole("button", { name: "View screenshots" })).toBeNull();
    expect(card("Shut down")).toBeTruthy();
  });
});
