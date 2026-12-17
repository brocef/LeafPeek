// The connection line and its banner (C19, the web half): each row of the parent's table, the three forms of per_second, and
// recovery to Reading; then PollingConnection with a fake fetch that refuses, holds an answer 3 seconds, and answers waiting.
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PollingConnection } from "../../src/connection/polling.js";
import type { Look } from "../../src/look/look.js";
import { App } from "../../src/pages/App.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { view } from "./views.js";

const ROWS: [string, Record<string, unknown>, string][] = [
  ["Reading", { state: "reading", reason: null, per_second: 7 }, "Reading · 7 a second"],
  ["Waiting", { state: "waiting", reason: null, per_second: null }, "Waiting for the first picture of the game"],
  ["No game window", { state: "no_picture", reason: "window_gone" }, "No game window. Open the game, and LeafPeek finds it."],
  ["Minimised", { state: "no_picture", reason: "minimized" }, "The game is minimised or off the screen. Bring it back to read it."],
  ["Off the screen", { state: "no_picture", reason: "off_screen" }, "The game is minimised or off the screen. Bring it back to read it."],
  ["No permission", { state: "no_picture", reason: "permission_missing" },
    "LeafPeek may not record the screen. Allow it in the system's settings, then start LeafPeek again."],
  ["Sharing stopped", { state: "no_picture", reason: "stream_lost" }, "Sharing stopped. Share the game again on the share's page."],
  ["Timed out", { state: "no_picture", reason: "timed_out" }, "No pictures of the game are arriving."],
  ["Failed", { state: "no_picture", reason: "failed" }, "No pictures of the game are arriving."],
  ["A reason not in the table", { state: "no_picture", reason: "eclipse" }, "No pictures of the game are arriving."],
];

function line(): string {
  return document.querySelector(".lp-connection-text")?.textContent ?? "";
}

function bannerTexts(): string[] {
  return [...document.querySelectorAll(".lp-banner .lp-banner-text")].map((b) => b.textContent ?? "");
}

function draw(connection: FakeConnection | PollingConnection, look: Look | null = realLook()) {
  return render(<App connection={connection} look={look} route={{ page: "overview" }} go={() => undefined} />);
}

describe("the connection line", () => {
  for (const [name, reading, sentence] of ROWS) {
    it(`says ${name}, and recovers to Reading on the next snapshot`, () => {
      const connection = new FakeConnection(view({ reading }));
      draw(connection);
      expect(line()).toBe(sentence);
      expect(bannerTexts()).toEqual(sentence.startsWith("Reading") ? [] : [sentence]);
      connection.set(view({ reading: { state: "reading", reason: null, per_second: 3 } }));
      expect(line()).toBe("Reading · 3 a second");
      expect(bannerTexts()).toEqual([]);
    });
  }

  it("writes per_second null, 0 and 7 in their three forms", () => {
    const connection = new FakeConnection(view({ reading: { state: "reading", per_second: null } }));
    draw(connection);
    expect(line()).toBe("Reading");
    connection.set(view({ reading: { state: "reading", per_second: 0 } }));
    expect(line()).toBe("Reading · less than 1 a second");
    connection.set(view({ reading: { state: "reading", per_second: 7 } }));
    expect(line()).toBe("Reading · 7 a second");
  });

  it("says Connecting, Reconnecting and Not running from the connection's own state, before the view's reading", () => {
    const connection = new FakeConnection(null, "connecting");
    draw(connection);
    expect(line()).toBe("Connecting to LeafPeek…");
    connection.set(view(), "reconnecting", 4);
    expect(line()).toBe("Reconnecting (4)…");
    expect(bannerTexts()).toEqual(["Reconnecting (4)…"]);
    expect(document.querySelector(".lp-main")?.classList.contains("lp-dimmed")).toBe(true);
    connection.set(view(), "lost", 9);
    expect(line()).toBe("LeafPeek is not running. Start it with leafpeek run.");
    expect(document.querySelector(".lp-banner")?.classList.contains("lp-tone-bad")).toBe(true);
    connection.set(view());
    expect(line()).toBe("Reading · 4 a second");
    expect(document.querySelector(".lp-main")?.classList.contains("lp-dimmed")).toBe(false);
  });

  it("says its own sentence for lost and reconnecting with no look, not Connecting", () => {
    draw(new FakeConnection(null, "lost", 3), null);
    expect(line()).toBe("LeafPeek is not running. Start it with leafpeek run.");
  });

  it("says Reconnecting with no look", () => {
    draw(new FakeConnection(view(), "reconnecting", 2), null);
    expect(line()).toBe("Reconnecting (2)…");
  });

  it("says Connecting while connected with no look yet", () => {
    draw(new FakeConnection(view()), null);
    expect(line()).toBe("Connecting to LeafPeek…");
  });

  it("disables what sends while reconnecting", () => {
    const connection = new FakeConnection(view({
      plugins: [{ name: "a", title: "A", on: false, problem: "", panel: [] }],
    }), "reconnecting", 1);
    draw(connection);
    expect((screen.getByRole("switch", { name: "Run" }) as HTMLButtonElement).disabled).toBe(true);
  });
});

describe("the connection line over PollingConnection", () => {
  type Answer = { status: number; body: string } | "refuse" | "hold";
  let answers: Answer[];
  const VIEW = (state: string) => JSON.stringify(view({ reading: { state, reason: null, per_second: state === "reading" ? 5 : null } }));
  const fetch = vi.fn((_: string, init?: RequestInit) => new Promise<Response>((resolve, reject) => {
    const next = answers.length > 1 ? answers.shift()! : answers[0];
    if (next === "refuse") reject(new TypeError("connection refused"));
    else if (next === "hold") init?.signal?.addEventListener("abort", () => reject(new DOMException("aborted", "AbortError")));
    else resolve({ status: next.status, text: async () => next.body } as Response);
  })) as unknown as typeof globalThis.fetch;
  const tick = (ms: number) => act(async () => { await vi.advanceTimersByTimeAsync(ms); });

  beforeEach(() => {
    vi.useFakeTimers({ now: 0 });
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("says Reconnecting when LeafPeek refuses, Not running after 10 seconds, and Reading once it answers", async () => {
    answers = [{ status: 200, body: VIEW("reading") }, "refuse"];
    const connection = new PollingConnection({ fetch });
    draw(connection);
    await tick(0);
    expect(line()).toBe("Reading · 5 a second");
    await tick(200);
    expect(line()).toBe("Reconnecting (1)…");
    await tick(10_000);
    expect(line()).toBe("LeafPeek is not running. Start it with leafpeek run.");
    answers = [{ status: 200, body: VIEW("reading") }];
    await tick(1000);
    expect(line()).toBe("Reading · 5 a second");
    connection.close();
  });

  it("says Reconnecting when an answer is held 3 seconds", async () => {
    answers = [{ status: 200, body: VIEW("reading") }, "hold"];
    const connection = new PollingConnection({ fetch });
    draw(connection);
    await tick(0);
    await tick(200);
    expect(line()).toBe("Reading · 5 a second");
    await tick(2000);
    expect(line()).toBe("Reconnecting (1)…");
    answers = [{ status: 200, body: VIEW("reading") }];
    await tick(1000);
    expect(line()).toBe("Reading · 5 a second");
    connection.close();
  });

  it("says Waiting when LeafPeek answers that no picture has come, and Reading after", async () => {
    answers = [{ status: 200, body: VIEW("waiting") }];
    const connection = new PollingConnection({ fetch });
    draw(connection);
    await tick(0);
    expect(line()).toBe("Waiting for the first picture of the game");
    answers = [{ status: 200, body: VIEW("reading") }];
    await tick(200);
    expect(line()).toBe("Reading · 5 a second");
    connection.close();
  });

  it("says Not running, never Connecting for ever, when LeafPeek is stopped as the page opens", async () => {
    answers = ["refuse"];
    const connection = new PollingConnection({ fetch });
    draw(connection, null);
    await tick(0);
    expect(line()).toBe("Connecting to LeafPeek…");
    await tick(3000);
    expect(line()).toBe("LeafPeek is not running. Start it with leafpeek run.");
    connection.close();
  });
});
