// @vitest-environment jsdom
// The question of the small page when files cannot be read: its texts, and what each button does when it is pressed.
import type { BrowserReader, ReaderState } from "@leafpeek/web/reader";
import { act, createElement } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Strip } from "../reader/strip.js";

type Keeping = NonNullable<ReaderState["keeping"]>;
const DATABASE = "plugin-data/market_analyzer/scans.sqlite3";
const KEEPING: Keeping = { state: "damaged", why: null, lost: [DATABASE], other: null, empty: false, heldBack: [], files: 3, bytes: 0, savedAt: null };
const OLDER = { savedAt: Date.UTC(2026, 11, 31, 14, 5), newest: Date.UTC(2026, 11, 31, 16, 20), has: [DATABASE] };

let root: Root, page: HTMLElement;
const goOn = vi.fn(), anew = vi.fn();
function draw(keeping: Partial<Keeping>): void {
  const state: ReaderState = { stage: "loading", loading: "leafpeek", why: null, sharing: false, keeping: { ...KEEPING, ...keeping }, leaving: false, restarted: false, look: null };
  const connection = { subscribe: () => () => undefined, current: () => CONNECTED };
  const reader = { subscribe: () => () => undefined, current: () => state, connection, silent: () => 0, goOn } as unknown as BrowserReader;
  act(() => root.render(createElement(Strip, { reader, address: "https://a.example/reader/worker.js", anew })));
}
const CONNECTED = { view: null };
/** Each button of the question with the text beside it. The first line of the strip has the buttons of every state. */
const offered = () => [...page.querySelectorAll("header > p:not(:first-child)")].filter((line) => line.querySelector("button")).map((line) => line.textContent);
const press = (name: string) => act(() => [...page.querySelectorAll("button")].find(({ textContent }) => textContent === name)!.click());

beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  page = document.body.appendChild(document.createElement("div"));
  root = createRoot(page);
  goOn.mockClear();
  anew.mockClear();
});
afterEach(() => {
  act(() => root.unmount());
  page.remove();
  vi.unstubAllGlobals();
});

describe("with an older whole copy", () => {
  beforeEach(() => draw({ other: OLDER }));

  it("says what is known of it, and beside each button what it does, Try again first", () => {
    expect(page.textContent).toContain("This browser cannot read 1 file that LeafPeek had kept.");
    expect(page.textContent).toContain("It holds the Market Analyzer's records.");
    expect(page.textContent).toMatch(/There is an older copy, and LeafPeek can read every file in it\. It is from .+, 2 hours older than the newest one/);
    expect(page.textContent).toContain("Nothing changes until you choose.");
    expect(offered()).toEqual([expect.stringMatching(/^Try again LeafPeek looks at both copies once more/), expect.stringMatching(/^Use the older copy Everything is as it was then/),
      expect.stringMatching(/^Go on without these files What was in the files .+ since the older copy is overwritten too/), "Go on and keep nothing Both copies stay as they are, and nothing new is kept."]);
  });

  it.each([["Use the older copy", "the older copy"], ["Go on without these files", "without the lost files"], ["Go on and keep nothing", "keep nothing"]])("%s: the reader gets its answer", (name, answer) => {
    press(name);
    expect([goOn.mock.calls, anew.mock.calls.length]).toEqual([[[answer]], 0]);
  });

  it("Try again: a new reader is made, and this one gets no answer", () => {
    press("Try again");
    expect([goOn.mock.calls.length, anew.mock.calls.length]).toEqual([0, 1]);
  });
});

it("with a second copy that did not open it warns, and offers no older one", () => {
  draw({ other: "did not open" });
  expect(page.textContent).toContain("LeafPeek may have a second copy here, but could not look into it now.");
  expect(offered()).toEqual([expect.stringMatching(/^Try again /), expect.stringMatching(/^Go on without these files .+ also if it is whole in the second copy/), expect.stringMatching(/^Go on and keep nothing /)]);
});

it.each([["null", { other: null }], ["absent, as from a reader of before", { other: undefined as unknown as null }], ["not asked for, since the files are of a newer LeafPeek", { state: "newer" as const, other: OLDER }]])(
  "it looks as before when `other` is %s", (_, keeping) => {
    draw(keeping);
    expect(offered()).toEqual([keeping.other === OLDER ? "Go on and keep nothing" : "Go on without these filesGo on and keep nothing"]);
    expect(page.textContent).not.toMatch(/older copy|second copy|until you choose/);
  });
