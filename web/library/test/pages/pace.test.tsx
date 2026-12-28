// How many pictures a second are read, under the version at the top left: when it stands there, how often it changes, and that nothing moves with it.
import { act, render } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import { App } from "../../src/pages/App.js";
import type { Route } from "../../src/pages/routes.js";
import type { Sentence } from "../../src/pages/sentence.js";
import { Brand } from "../../src/pages/Sidebar.js";
import { realLook, REPOSITORY } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { controls, view } from "./views.js";

const reads = (per_second: number | null) => view({ reading: { state: "reading", reason: null, per_second } });
const pace = () => document.querySelector(".lp-pace")?.textContent ?? null;
const draw = (connection: FakeConnection, route: Route | null = { page: "overview" }) =>
  render(<App connection={connection} look={realLook()} route={route} go={() => undefined} version="0.4.0" />);
const later = (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms); });

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "performance"] });
});
afterEach(() => {
  vi.useRealTimers();
});

it("stands under the version, on the library's pages and on a page of the app's own", () => {
  for (const route of [{ page: "overview" }, { page: "settings" }, null] as const) {
    const { unmount } = draw(new FakeConnection(reads(4)), route);
    expect(pace()).toBe("4 FPS");
    expect(document.querySelector(".lp-version + .lp-pace")).not.toBeNull();
    unmount();
  }
});

it.each([[0, "<1 FPS"], [20, "20 FPS"]])("writes %s as %s", (per_second, text) => {
  draw(new FakeConnection(reads(per_second)));
  expect(pace()).toBe(text);
});

it("goes at once when the game is read and nobody knows how fast", () => {
  const connection = new FakeConnection(reads(4));
  draw(connection);
  expect(pace()).toBe("4 FPS");
  connection.set(reads(null));
  expect(pace()).toBeNull();
});

it("goes at once when reading or the connection stops, and comes back at once", () => {
  const connection = new FakeConnection(reads(4));
  draw(connection);
  const stops: [unknown, FakeConnection["snapshot"]["state"]][] = [
    [view({ reading: { state: "waiting", reason: null, per_second: null } }), "connected"],
    [view({ reading: { state: "no_picture", reason: "window_gone", per_second: null } }), "connected"],
    [reads(4), "reconnecting"], [reads(4), "lost"], [null, "not_shared"],
    [view({ ...reads(4), controls: controls({ stopping: true }) }), "connected"],
  ];
  for (const [last, state] of stops) {
    connection.set(last, state);
    expect(pace()).toBeNull();
    connection.set(reads(5));
    expect(pace()).toBe("5 FPS");
  }
});

it("is not there while the app says something else of reading, such as that sharing has ended", () => {
  const connection = new FakeConnection(reads(4));
  const app = (says: Sentence | null) => <App connection={connection} look={realLook()} route={{ page: "overview" }} go={() => undefined} says={says} />;
  const { rerender } = render(app(null));
  expect(pace()).toBe("4 FPS");
  rerender(app({ text: "Sharing has ended", tone: "warning", banner: false }));
  expect(pace()).toBeNull();
});

it("lets a number that is there from the beginning stand for its second", async () => {
  await later(5000); // the page was opened long before
  const connection = new FakeConnection(reads(4));
  draw(connection);
  await later(200);
  connection.set(reads(5));
  await later(700);
  expect(pace()).toBe("4 FPS");
  await later(200);
  expect(pace()).toBe("5 FPS");
});

it("changes at most once a second while the game is read, and then says the newest number", async () => {
  const connection = new FakeConnection(reads(4));
  draw(connection);
  await later(1000);
  let [before, changes] = [pace(), 0];
  for (let step = 0; step < 50; step += 1) {
    connection.set(reads(4 + (step % 7)));
    await later(200);
    if (pace() !== before) changes += 1;
    before = pace();
  }
  expect(changes).toBeGreaterThan(5);
  expect(changes).toBeLessThanOrEqual(11);
  connection.set(reads(20));
  await later(1000);
  expect(pace()).toBe("20 FPS");
});

it("has its room before it comes, and none on a page that never has it", () => {
  const brand = () => document.querySelector(".lp-brand")!.className;
  for (const given of [null, "4 FPS"]) {
    const { unmount } = render(<Brand version="0.4.0" pace={given} />);
    expect(brand()).toBe("lp-brand lp-brand-paced");
    unmount();
  }
  render(<Brand version="0.4.0" />);
  expect(brand()).toBe("lp-brand");
  const css = readFileSync(join(REPOSITORY, "web/library/src/styles.css"), "utf-8");
  expect(/\.lp-pace \{([^}]*)\}/.exec(css)![1]).toContain("position: absolute"); // so nothing moves with it
});
