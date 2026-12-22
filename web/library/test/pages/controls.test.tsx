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

  it("names the command LeafPeek was started with", async () => {
    page({ started_with: "leafpeek browser-app" });
    await press(FIRST);
    expect(question()?.textContent).toContain("You start it again with leafpeek browser-app.");
  });

  it("names the settings that could not be saved, and whose they are", async () => {
    page({}, { unsaved: { core: ["text_size"], settings: ["rows_shown", "shown"], empty: [] } });
    await press(FIRST);
    expect(question()?.textContent).toContain(
      "These settings could not be saved, and are lost when LeafPeek stops: Text size (LeafPeek), Rows shown (Settings), Show on game (Settings).");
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
