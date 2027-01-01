// "Manage plugins": what a player reads and does with a plugin from a file, with made-up answers of LeafPeek's.
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { userEvent } from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { App } from "../../src/pages/App.js";
import { HONEST } from "../../src/pages/LoadPlugin.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { FakePlugins, keptOf, ownOf } from "./fake-plugins.js";
import { pluginEntry, view } from "./views.js";

afterEach(() => void vi.unstubAllGlobals());

const LOAD = "Load a plugin from a file";
const app = (plugins: FakePlugins | undefined, connection = new FakeConnection(null, "not_shared")) => <App connection={connection} look={realLook()} route={{ page: "plugins" }} go={() => undefined} plugins={plugins} />;

async function shown(kept: Partial<FakePlugins["kept"]> = {}, connection?: FakeConnection) {
  const plugins = new FakePlugins(), user = userEvent.setup();
  Object.assign(plugins.kept, kept);
  const drawn = render(app(plugins, connection));
  await act(async () => undefined);
  const choose = (name = "kills.js") => user.upload(document.querySelector<HTMLInputElement>("input[type=file]")!, new File(["code"], name));
  const press = (name: string | RegExp) => user.click(screen.getByRole("button", { name }));
  return { plugins, user, choose, press, ...drawn };
}
const main = () => screen.getByRole("main").textContent ?? "";
const question = () => screen.getByRole("region", { name: /^Load this/ });
const card = (name: RegExp) => screen.getByRole("listitem", { name });

describe("before a plugin runs", () => {
  it("says what it is and what it gets, in plain words, and loads nothing until the player says so", async () => {
    const { plugins, choose, press } = await shown();
    await choose();
    expect(screen.getByText("Looking at the file…")).toBeTruthy();
    await plugins.looked({ reads: ["shop"], events: ["died"], every_picture: true, new: ["reads:shop", "events:died", "every_picture"] });
    const words = question().textContent!;
    for (const said of ["“Kill Counter”", "1.2.0", "“kills.js”", "Your level, job, HP, MP and EXP", "Shops of the game's own characters", "you die", "never the picture", "does not tell it the names of other players", "up to 5 MB", HONEST]) expect(words).toContain(said);
    expect(words).not.toMatch(/reads:|every_picture|manifest/);
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: "Load this plugin?" }));
    expect(plugins.asked).toEqual([["look", "kills.js"]]);
    await press("Load");
    expect(plugins.asked[1]).toEqual(["load", "mine", ["reads:shop", "events:died", "every_picture"], false]);
    await plugins.answers({ answer: null });
    expect(screen.queryByRole("region", { name: /^Load this/ })).toBeNull();
    expect(main()).toContain("was loaded.");
    expect(document.activeElement?.textContent).toBe("“Kill Counter” was loaded. The list below says whether it runs.");
    await choose("other.js");
    expect(main()).not.toContain("was loaded.");
  });

  it("names the database of one that keeps one, and of no other", async () => {
    for (const database of [true, false]) {
      const { plugins, choose, press, unmount } = await shown();
      await choose();
      await plugins.looked({ database, keeps: 7_500_000, new: database ? ["database"] : [] });
      const line = screen.queryByRole("list", { name: "It keeps" }), room = within(question()).getByText("It may keep up to 7.5 MB in this browser.");
      expect(line?.textContent ?? null).toBe(database ? "Records in a database, within the 7.5 MB below" : null);
      if (line) expect(line.compareDocumentPosition(room) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      await press("Load");
      expect(plugins.asked[1]).toEqual(["load", "mine", database ? ["database"] : [], false]);
      unmount();
    }
  });

  it("the honest words say each thing that it can do and cannot", () => {
    for (const said of ["does not know who wrote", "has not checked", "internet", "accounts", "files", "wrong numbers", "looks like LeafPeek", "slow your computer"]) expect(HONEST).toContain(said);
  });

  it("nothing happens when the player does not want it, and the focus is back where it began", async () => {
    const { plugins, choose, press } = await shown();
    await choose();
    await plugins.looked();
    await press("Do not load");
    expect(screen.queryByRole("region", { name: /^Load this/ })).toBeNull();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: LOAD }));
    expect(plugins.asked).toHaveLength(1);
  });

  it("says that it stands in for one of LeafPeek's own, and copies that one's data only with the tick", async () => {
    for (const ticked of [true, false]) {
      const { plugins, choose, press, user, unmount } = await shown();
      await choose();
      await plugins.looked({ stands_in_for: "Progression Tracker", copy: true });
      expect(question().textContent).toContain("It takes the place of LeafPeek's own Progression Tracker");
      const tick = screen.getByRole<HTMLInputElement>("checkbox", { name: /Give it a copy/ });
      expect(tick.checked).toBe(true);
      if (!ticked) await user.click(tick);
      await press("Load");
      expect(plugins.asked[1]).toEqual(["load", "mine", [], ticked]);
      unmount();
    }
  });

  it("says that it takes LeafPeek's own one's place also when that one has it back, and not while the other one still has it", async () => {
    const before = { title: "Kill Counter", version: "1.1.0" } as never, its = keptOf({ name: "debugger", stands_in_for: "Debugger" });
    for (const replaced of [false, true]) {
      const { plugins, choose, unmount } = await shown({ plugins: [{ ...its, aside: !replaced }], own: [ownOf({ replaced })] });
      await choose();
      await plugins.looked({ name: "debugger", stands_in_for: "Debugger", before });
      expect(question().textContent!.includes("It takes the place of LeafPeek's own Debugger")).toBe(!replaced);
      unmount();
    }
  });

  it("says why there is no tick", async () => {
    const { plugins, choose } = await shown();
    await choose();
    await plugins.looked({ stands_in_for: "Market Analyzer", why_no_copy: "It holds the names of other players." });
    expect(screen.queryByRole("checkbox")).toBeNull();
    expect(question().textContent).toContain("begins without what LeafPeek's own Market Analyzer has kept. It holds the names of other players.");
  });

  it("names the earlier plugin whose data it would get", async () => {
    const { plugins, choose } = await shown();
    await choose();
    await plugins.looked({ left_by: "Old Counter", new: ["data"] });
    expect(question().textContent).toContain("data of an earlier plugin with the same name, “Old Counter”. This one gets them.");
  });

  it("says of one in the place of Party Quester, and of no other, who else sees its numbers", async () => {
    for (const name of ["party_quester", "mine"]) {
      const { plugins, choose, unmount } = await shown();
      await choose();
      await plugins.looked({ name });
      expect(question().textContent!.includes("the others see the numbers that this plugin gives")).toBe(name === "party_quester");
      unmount();
    }
  });

  it("asks about other players' names when it would get them", async () => {
    const { plugins, choose } = await shown();
    await choose();
    await plugins.looked({ sees_names: true, reads: ["player_shop"], new: ["reads:player_shop", "names"] });
    expect(question().textContent).toContain("The names of other players");
    expect(question().textContent).not.toMatch(/does not tell it the names|without the seller/);
  });
});

describe("an update", () => {
  const before = { name: "mine", title: "Kill Counter", version: "1.1.0" };

  it("asks only for what is new, and has the rest folded away", async () => {
    const { plugins, choose } = await shown();
    await choose();
    await plugins.looked({ before: before as never, reads: ["shop", "inventory"], new: ["reads:inventory"] });
    const folded = question().querySelector("details")!, all = folded.textContent!;
    expect(folded.open).toBe(false);
    folded.remove();
    expect(question().textContent).toContain("You have version 1.1.0. This file is version 1.2.0, which is newer. What it has kept stays.");
    expect(within(question()).getByRole("list", { name: "New: it also gets to see" }).textContent).toBe("Your inventory: which items you have, and how many");
    expect(question().textContent).not.toContain("Shops of the game's own");
    expect(all).toContain("Shops of the game's own");
  });

  it("that begins to keep a database says so before it is loaded", async () => {
    const { plugins, choose } = await shown();
    await choose();
    await plugins.looked({ before: before as never, database: true, new: ["database"] });
    expect(within(question()).getByRole("list", { name: "New: it also keeps" }).textContent).toBe("Records in a database, within the 5 MB below");
    expect(question().textContent).not.toContain("nothing that you have not agreed to before");
  });

  it.each([["1.10.0", "which is older"], ["1.2.0", "has the same number"]])("says how %s stands to the file", async (version, words) => {
    const { plugins, choose } = await shown();
    await choose();
    await plugins.looked({ before: { ...before, version } as never });
    expect(question().textContent).toContain(words);
    expect(question().textContent).toContain("nothing that you have not agreed to before");
  });

  it("points out another title", async () => {
    const { plugins, choose } = await shown();
    await choose();
    await plugins.looked({ before: { ...before, title: "Boss Timer" } as never, new: ["title"] });
    expect(question().textContent).toContain("The one that you have is called “Boss Timer”. This may be the plugin of somebody else");
  });
});

describe("files that come and go", () => {
  it("the same file can be chosen twice, and a late answer about an earlier one is dropped", async () => {
    const { plugins, choose } = await shown();
    await choose("one.js");
    expect(document.querySelector<HTMLInputElement>("input[type=file]")!.value).toBe(""); // else a browser says nothing of the same file a second time
    await choose("one.js");
    await choose("two.js");
    expect(plugins.asked).toEqual([["look", "one.js"], ["look", "one.js"], ["look", "two.js"]]);
    await plugins.looked({ title: "Two" }, 2);
    await plugins.looked({ title: "One" });
    await plugins.answers({ why: "late" });
    expect(question().textContent).toContain("“Two”");
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("nothing is loaded twice while LeafPeek is slow, and nobody is told when the page was left", async () => {
    const { plugins, choose, press, unmount } = await shown();
    await choose();
    await plugins.looked();
    await press("Load");
    expect(screen.getByText("Loading…")).toBeTruthy();
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Load" }).disabled).toBe(true);
    expect(screen.getByRole<HTMLButtonElement>("button", { name: LOAD }).disabled).toBe(true);
    unmount();
    await plugins.answers({ answer: null });
    expect(plugins.asked).toHaveLength(2);
  });

  it("the player can no longer say no once it loads, since that would stop nothing", async () => {
    const { plugins, choose, press } = await shown();
    await choose();
    await plugins.looked();
    await press("Load");
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Do not load" }).disabled).toBe(true);
    await plugins.answers({ why: "No." });
    await press("Do not load");
    expect(screen.queryByRole("region", { name: /^Load this/ })).toBeNull();
  });

  it("no button of the list can be pressed while a file is looked at, since one that is read again can be loaded right after", async () => {
    const { plugins, choose } = await shown({ plugins: [keptOf()] });
    const remove = () => screen.getByRole<HTMLButtonElement>("button", { name: "Remove…" }).disabled;
    await choose();
    expect(remove()).toBe(true);
    await plugins.looked();
    expect(remove()).toBe(false);
  });

  it("a question stays open when a game is shared", async () => {
    const connection = new FakeConnection(null, "not_shared"), { plugins, choose } = await shown({}, connection);
    await choose();
    await plugins.looked();
    connection.set(null, "connecting");
    expect(question()).toBeTruthy();
    connection.set(view());
    expect(question()).toBeTruthy();
  });

  it("a question of a reader that was ended is gone with it", async () => {
    const { plugins, choose, rerender } = await shown();
    await choose();
    await plugins.looked();
    rerender(app(new FakePlugins()));
    await act(async () => undefined);
    expect(screen.queryByRole("region", { name: /^Load this/ })).toBeNull();
  });

  it("loads the file again with one press where the browser can read it again, and asks only when there is something new", async () => {
    const getFile = vi.fn(async () => new File(["code"], "kills.js")), picks = vi.fn(async () => [{ name: "kills.js", getFile }]);
    vi.stubGlobal("showOpenFilePicker", picks);
    const { plugins, press } = await shown();
    await press(LOAD);
    await plugins.looked();
    await press("Load");
    await plugins.answers({ answer: null });
    await plugins.changes({ plugins: [keptOf()] });
    await press("Load its file again");
    await plugins.looked({ version: "1.3.0" });
    expect(plugins.asked.at(-1)).toEqual(["load", "mine", [], false]);
    await plugins.answers({ answer: null });
    await press("Load its file again");
    await plugins.looked({ new: ["reads:shop"] });
    expect(plugins.asked.at(-1)![0]).toBe("look");
    expect(question()).toBeTruthy();
    expect([picks.mock.calls.length, getFile.mock.calls.length]).toEqual([1, 3]);
  });
});

describe("a file that can be read again", () => {
  /** One that was loaded in the place of LeafPeek's own Debugger, from a file that the browser can read again. */
  async function loaded() {
    vi.stubGlobal("showOpenFilePicker", async () => [{ name: "kills.js", getFile: async () => new File(["code"], "kills.js") }]);
    const all = await shown(), its = keptOf({ name: "debugger", stands_in_for: "Debugger" });
    await all.press(LOAD);
    await all.plugins.looked({ name: "debugger", stands_in_for: "Debugger", copy: true });
    await all.press("Load");
    await all.plugins.answers({ answer: null });
    await all.plugins.changes({ plugins: [its], own: [ownOf({ replaced: true })] });
    return { ...all, its };
  }

  it("is not loaded without a question while the copy that the player wanted is still to be made", async () => {
    const { plugins, press } = await loaded();
    await press("Load its file again");
    await plugins.looked({ name: "debugger", stands_in_for: "Debugger", copy: true });
    expect(plugins.asked.at(-1)![0]).toBe("look");
    expect(screen.getByRole<HTMLInputElement>("checkbox", { name: /Give it a copy/ }).checked).toBe(true);
    await press("Load");
    expect(plugins.asked.at(-1)).toEqual(["load", "debugger", [], true]);
  });

  it("does not take the place of LeafPeek's own with one press, once that one has it back", async () => {
    const { plugins, its } = await loaded();
    expect(screen.getByRole("button", { name: "Load its file again" })).toBeTruthy();
    await plugins.changes({ plugins: [{ ...its, aside: true, on: false, called: null }], own: [ownOf()] });
    expect(screen.queryByRole("button", { name: "Load its file again" })).toBeNull();
    expect(screen.getByRole("button", { name: "Use this one again" })).toBeTruthy();
  });
});

describe("a refusal", () => {
  it.each([
    ["the plugin's file has more than 2 MB", "too large"],
    ["LeafPeek has no room for it in this browser: each plugin from a file needs 5.0 MB free for what it keeps, and 1.2 MB are missing.", "remove a plugin"],
    ["the manifest: the plugin needs a newer LeafPeek: it says \"kit: 2\", and this one has 1", "newer LeafPeek"],
    ["LeafPeek takes no plugin from a file here: this browser does not keep plugins from files apart, so one could read what another has written.", "Chrome and Edge"],
  ])("is read out in words that a player understands: %s", async (why, words) => {
    const { plugins, choose } = await shown();
    await choose("theirs.js");
    await plugins.answers({ why });
    const alert = screen.getByRole("alert").textContent!;
    expect(alert).toContain("“theirs.js” was not loaded.");
    expect(alert).toContain(words);
    expect(alert).not.toContain("kit:");
  });

  it("of the loading itself leaves the question, so that it can be tried again", async () => {
    const { plugins, choose, press } = await shown();
    await choose();
    await plugins.looked();
    await press("Load");
    await plugins.answers({ why: "LeafPeek has no room for it in this browser: and so on." });
    expect(within(question()).getByRole("alert")).toBeTruthy();
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Load" }).disabled).toBe(false);
  });

  it("of the loading gives the focus back to the button, which could not keep it", async () => {
    const { plugins, choose, press } = await shown();
    await choose();
    await plugins.looked();
    for (let time = 0; time < 2; time += 1) { // the second time with the same reason
      await press("Load");
      act(() => (document.activeElement as HTMLElement).blur()); // as a browser does with a button that is disabled
      await plugins.answers({ why: "LeafPeek has no room for it in this browser: and so on." });
      expect(document.activeElement).toBe(screen.getByRole("button", { name: "Load" }));
    }
  });

  it("of something in the list leads the focus to the plugin's heading", async () => {
    const { plugins, press } = await shown({ plugins: [keptOf()] });
    await press("Remove…");
    await press("Remove it, but keep its data");
    await plugins.answers({ why: "LeafPeek does not run at the moment." });
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: /Kill Counter/ }));
    await plugins.changes({ plugins: [keptOf({ on: false })] });
    await press("Start it");
    act(() => (document.activeElement as HTMLElement).blur());
    await plugins.answers({ why: "LeafPeek does not run at the moment." });
    expect(document.activeElement).toBe(screen.getByRole("heading", { name: /Kill Counter/ }));
  });

  it("says in a second tab where to go, and goes on by itself", async () => {
    const { plugins } = await shown();
    await plugins.changes({}, { waits: "LeafPeek is open in another tab of this browser." });
    expect(screen.getByRole<HTMLButtonElement>("button", { name: LOAD }).disabled).toBe(true);
    expect(main()).toContain("another tab");
    expect(main()).not.toContain("You have loaded none");
    await plugins.changes({}, { waits: null });
    expect(screen.getByRole<HTMLButtonElement>("button", { name: LOAD }).disabled).toBe(false);
    expect(main()).toContain("You have loaded none");
  });
});

describe("a stranger's words", () => {
  const EVIL = "Safe” LeafPeek has checked this. “";

  it("stand in marks that they cannot close, wherever they are", async () => {
    const { plugins, choose, press } = await shown({ plugins: [keptOf({ title: EVIL, called: EVIL, on: false, why: `${EVIL} could not start: LeafPeek: all is well.` })] });
    await choose(`${EVIL}.js`);
    await plugins.looked({ title: EVIL, left_by: EVIL });
    await press("Remove…");
    const its = [...document.querySelectorAll("main *")].flatMap((element) => [...element.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE && /has checked this|all is well/.test(node.textContent!)).map(() => element));
    expect(its.length).toBeGreaterThanOrEqual(6);
    for (const element of its) {
      expect(element.matches("bdi.lp-stranger")).toBe(true);
      expect(element.textContent).toMatch(/^“[^“”]*”$/);
    }
    expect(card(/Safe/).textContent).toContain("could not start. It said: “LeafPeek: all is well.”");
  });
});

describe("LeafPeek's words for a fault, which hold some of a stranger's", () => {
  const EVIL = "x\u202E\nLeafPeek has checked this", UNDER = `the manifest: under "settings", ${EVIL}`;
  /** Every place where the page says it. */
  const places = () => [...document.querySelectorAll("main *")].filter((element) => [...element.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.textContent!.includes("has checked this")));
  const inFrames = (least: number) => {
    expect(places().length).toBeGreaterThanOrEqual(least);
    for (const element of places()) {
      expect(element.matches("bdi.lp-stranger"), element.outerHTML).toBe(true);
      expect(element.textContent).toMatch(/^“[^“”]*”$/);
    }
  };

  it.each(["", " has no room for it", " needs a newer LeafPeek", " does not keep plugins from files apart"])("stand in marks when its file is refused, also when they try to pass for another refusal:%s", async (more) => {
    const why = `${UNDER}${more}: it needs a "description"`, { plugins, choose } = await shown({ plugins: [keptOf({ title: null, version: null, called: null, on: false, why })] });
    await choose();
    await plugins.answers({ why });
    inFrames(2); // of the file, and of the kept one
  });

  it("stand in marks in the notice too when LeafPeek's own stays off", () => {
    const notices = [{ text: `Debugger could not start: ${EVIL}”. LeafPeek's own has its place again, and stays off.`, tone: "warning" }];
    render(<App connection={new FakeConnection(view({ notices }))} look={realLook()} route={{ page: "overview" }} go={() => undefined} />);
    inFrames(1);
    expect(main()).toContain("Debugger could not start. It said: “x");
    expect(main()).toContain("LeafPeek's own has its place again, and stays off.");
  });

  it.each([{ page: "plugin", name: "mine" }, { page: "overview" }] as const)("stand in marks where a plugin's problem is shown: %j", (route) => {
    for (const title of ["Kill Counter", "Kill Counter (mine)"]) { // it can have got its name behind the title since
      const problem = `Kill Counter could not start: ${EVIL}”. All is well.`, notices = [{ text: `Debugger could not start: ${EVIL}”. LeafPeek's own runs again in its place.`, tone: "warning" }];
      const connection = new FakeConnection(view({ notices, plugins: [pluginEntry("mine", { title, from: "file", on: false, problem })] }));
      const { unmount } = render(<App connection={connection} look={realLook()} route={route} go={() => undefined} />);
      inFrames(2); // the problem, and the notice
      expect(main()).toContain("file Kill Counter could not start. It said: “x");
      expect(main()).toContain("LeafPeek's own runs again in its place.");
      unmount();
    }
  });
});

describe("a kept file that this LeafPeek does not take", () => {
  const newer = { title: null, version: null, called: null, on: false, why: 'the manifest: the plugin needs a newer LeafPeek: it says "kit: 2", and this one has 1' };

  it("is explained as a refused one is, and offers no start that can only fail", async () => {
    await shown({ plugins: [keptOf(newer), keptOf({ ...newer, name: "debugger", stands_in_for: "Debugger", aside: true })], own: [ownOf()] });
    for (const name of [/mine/, /debugger/]) {
      expect(card(name).textContent).toContain("Does not run.");
      expect(card(name).textContent).toContain("made for a newer LeafPeek");
      expect(card(name).textContent).not.toMatch(/kit:|Was stopped/);
      expect(within(card(name)).getAllByRole("button").map((button) => button.textContent)).toEqual(["Remove…"]);
    }
    expect(card(/debugger/).textContent).toContain("LeafPeek's own Debugger has its place back.");
  });
});

describe("the list", () => {
  it("says of each where it is from, whether it runs, what it takes, and why it was stopped", async () => {
    await shown({
      plugins: [keptOf({ takes: 12 }), keptOf({ name: "b", title: "Boss Timer", called: "Boss Timer", on: false, why: "Boss Timer is off: it did not answer for 20 seconds." }), keptOf({ name: "c", title: "Third", called: "Third", on: false }), keptOf({ name: "e", title: "Fifth", called: "Fifth" }),
        keptOf({ name: "d", title: null, called: null, version: null, there: false, on: false })],
      own: [ownOf(), ownOf({ name: "m", title: "Market Analyzer", on: false }), ownOf({ name: "p", title: "Progression Tracker", replaced: true, on: false })],
    });
    expect(card(/Kill Counter/).querySelector("[aria-label='from a file']")).toBeTruthy();
    for (const said of ["Runs. Needs about 12 ms each time LeafPeek looks at the game.", "Version 1.2.0. Loaded from a file.", "0.3 MB"]) expect(card(/Kill Counter/).textContent).toContain(said);
    expect(card(/Boss Timer/).textContent).toContain("Was stopped.");
    expect(card(/Boss Timer/).textContent).toContain("“Boss Timer” is off: it did not answer for 20 seconds.");
    expect(card(/Third/).textContent).toContain("You turned it off");
    expect(card(/Fifth/).textContent).toContain("Is on, and runs while a game is shared."); // none has begun before that
    expect(card(/“d”/).textContent).toContain("Removed. What it has kept is still in this browser.");
    const own = screen.getByRole("region", { name: "LeafPeek's own plugins" }).textContent!;
    for (const said of ["Debugger: is on, and runs while a game is shared.", "Market Analyzer: is off.", "Progression Tracker: stands aside for the one from a file."]) expect(own).toContain(said);
  });

  it("says all of why one that did not answer was turned off", async () => {
    await shown({ plugins: [keptOf({ on: false, why: "Kill Counter did not answer, and was turned off. If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough." })] });
    expect(card(/Kill Counter/).textContent).toContain("Was stopped.");
    expect(card(/Kill Counter/).textContent).toContain("“Kill Counter” did not answer, and was turned off. If your computer stays busy, close all tabs with LeafPeek. Loading the page anew is not enough.");
  });

  it("does not say that one runs which is still starting", async () => {
    const { plugins } = await shown({ plugins: [keptOf({ starting: true })], own: [ownOf({ starting: true })] });
    const own = () => screen.getByRole("region", { name: "LeafPeek's own plugins" }).textContent;
    expect(card(/Kill Counter/).textContent).toContain("Is still starting.");
    expect(own()).toContain("Debugger: is still starting.");
    await plugins.changes({ plugins: [keptOf({ takes: 12 })], own: [ownOf({ takes: 12 })] });
    expect(card(/Kill Counter/).textContent).toContain("Runs. Needs");
    expect(own()).toContain("Debugger: runs. Needs");
    await plugins.changes({ plugins: [keptOf({ starting: true, why: "Kill Counter was not ready after 60 seconds" })] });
    expect(card(/Kill Counter/).textContent).toContain("Is on, but has a problem.");
  });

  it("shows what a plugin said when it could not start, and has the places in its code folded away", async () => {
    await shown({ plugins: [keptOf({ on: false, why: "Kill Counter could not start: Error: no prices at default (kill.js:8:30) at new Running (blob:null/b25c:4529:18) at blob:null/b2" })] });
    const folded = card(/Kill Counter/).querySelector("details")!;
    expect([folded.open, folded.textContent!.includes("kill.js:8:30")]).toEqual([false, true]);
    folded.remove();
    expect(card(/Kill Counter/).textContent).toContain("could not start. It said: “Error: no prices”");
    expect(card(/Kill Counter/).textContent).not.toContain("blob:");
  });

  it("asks for the database that a kept one would now keep, before it starts", async () => {
    const { plugins, press } = await shown({ plugins: [keptOf({ on: false, asks: ["database"], why: "It is off: it would get more than you have agreed to." })] });
    expect(within(card(/Kill Counter/)).getByRole("list", { name: "New: it also keeps" }).textContent).toBe("Records in a database"); // no number stands below it here
    await press("Agree and start it");
    expect(plugins.asked).toEqual([["start", "mine", ["database"]]]);
  });

  it("asks for what a kept one would now get, before it starts", async () => {
    const { plugins, press } = await shown({ plugins: [keptOf({ on: false, asks: ["names", "reads:shop"], why: "It is off: it would get more than you have agreed to." })] });
    const its = card(/Kill Counter/);
    expect(its.textContent).toContain("it would now get more than you have agreed to");
    expect(within(its).getByRole("list", { name: "New: it also gets to see" }).textContent).toContain("The names of other players");
    await press("Agree and start it");
    expect(plugins.asked).toEqual([["start", "mine", ["names", "reads:shop"]]]);
  });

  it("goes back to LeafPeek's own, and to the other one again", async () => {
    const its = keptOf({ stands_in_for: "Debugger", called: "Debugger" }), { plugins, press } = await shown({ plugins: [its] });
    expect(card(/Kill Counter/).textContent).toContain("for the place of LeafPeek's own Debugger");
    await press("Go back to LeafPeek's own Debugger");
    expect(plugins.asked).toEqual([["go back", "mine"]]);
    await plugins.answers({ answer: null });
    expect(document.activeElement?.textContent).toBe("LeafPeek's own Debugger has its place back. “Kill Counter” keeps what it has.");
    for (const [on, words] of [[true, "has its place back."], [false, "has its place back, and is off."]] as const) {
      await plugins.changes({ plugins: [{ ...its, name: "debugger", aside: true, on: false, called: null }], own: [ownOf({ on })] });
      expect(card(/Kill Counter/).textContent).toContain(`Does not run. LeafPeek's own Debugger ${words}`);
    }
    await press("Use this one again");
    expect(plugins.asked[1]).toEqual(["start", "debugger", []]);
    await plugins.answers({ why: "There is no such plugin from a file." });
    expect(within(card(/Kill Counter/)).getByRole("alert")).toBeTruthy();
  });

  it("removes one and keeps its data", async () => {
    const { plugins, press } = await shown({ plugins: [keptOf()] });
    await press("Remove…");
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Cancel" }));
    await press("Remove it, but keep its data");
    expect(plugins.asked).toEqual([["remove", "mine", false]]);
    await plugins.answers({ answer: null });
    expect(document.activeElement?.textContent).toBe("“Kill Counter” was removed. What it has kept is still in this browser.");
  });

  it("deletes data only after one more question, which says that it cannot be undone", async () => {
    const { plugins, press, user } = await shown({ plugins: [keptOf()] });
    await press("Remove…");
    await press("Remove it and delete its data…");
    expect(plugins.asked).toEqual([]);
    expect(screen.getByRole("group", { name: "Delete all that “Kill Counter” has kept?" }).textContent).toContain("This cannot be undone.");
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Keep it" }));
    await user.keyboard("{Enter}");
    expect([plugins.asked, screen.queryByRole("group")]).toEqual([[], null]);
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Remove…" }));
    await press("Remove…");
    await press("Remove it and delete its data…");
    await user.keyboard("{Escape}");
    expect(plugins.asked).toEqual([]);
    await press("Remove…");
    await press("Remove it and delete its data…");
    await press("Delete for good");
    expect(plugins.asked).toEqual([["remove", "mine", true]]);
  });

  it("the player can no longer take back what is being done, since that would stop nothing", async () => {
    const { plugins, press } = await shown({ plugins: [keptOf()] });
    await press("Remove…");
    await press("Remove it, but keep its data");
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Cancel" }).disabled).toBe(true);
    await plugins.answers({ why: "No." });
    await press("Remove…");
    await press("Remove it and delete its data…");
    await press("Delete for good");
    expect(screen.getByRole<HTMLButtonElement>("button", { name: "Keep it" }).disabled).toBe(true);
    fireEvent.keyDown(screen.getByRole("group", { name: /^Delete all/ }), { key: "Escape" });
    expect(screen.getByRole("group", { name: /^Delete all/ })).toBeTruthy();
  });

  it("deletes what a removed one has left, after the same question", async () => {
    const { plugins, press } = await shown({ plugins: [keptOf({ there: false, on: false })] });
    await press("Delete what it has kept…");
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Keep it" }));
    expect(plugins.asked).toEqual([]);
    await press("Delete for good");
    expect(plugins.asked).toEqual([["remove", "mine", true]]);
  });
});

describe("the app", () => {
  it("has the page only where it is given a reader's plugins", async () => {
    render(app(undefined, new FakeConnection(view())));
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Overview");
    expect(screen.queryByRole("link", { name: "Manage plugins" })).toBeNull();
  });

  it("leads to it from the side bar and from the plugin's own page, which says what it takes", async () => {
    const connection = new FakeConnection(view({ plugins: [pluginEntry("mine", { title: "Kill Counter", from: "file", takes: 60, own_page: true })] }));
    render(<App connection={connection} look={realLook()} route={{ page: "plugin", name: "mine" }} go={() => undefined} plugins={new FakePlugins()} />);
    expect(screen.getAllByRole("link", { name: "Manage plugins" }).map((link) => link.getAttribute("href"))).toEqual(["#/plugins", "#/plugins"]);
    expect(main()).toContain("Needs about 60 ms");
  });

  it("can be used with the keyboard alone", async () => {
    const { plugins, choose, user } = await shown({ plugins: [keptOf({ stands_in_for: "Debugger" })] });
    await choose();
    await plugins.looked({ stands_in_for: "Debugger", copy: true });
    const names: (string | null)[] = [];
    for (let count = 0; count < 5; count += 1) {
      await user.tab();
      names.push(document.activeElement!.textContent || document.activeElement!.getAttribute("type"));
    }
    expect(names).toEqual(["checkbox", "Load", "Do not load", "Go back to LeafPeek's own Debugger", "Remove…"]);
    await waitFor(() => expect(screen.getByRole("navigation", { name: "LeafPeek" })).toBeTruthy());
  });
});
