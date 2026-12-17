// The card "Plugin's own page" (C23).
import { render, screen } from "@testing-library/react";
import { act } from "react";
import { describe, expect, it, vi } from "vitest";
import { App } from "../../src/pages/App.js";
import { realLook } from "../helpers.js";
import { FakeConnection } from "./fake-connection.js";
import { pluginEntry, view } from "./views.js";

function drawOwn() {
  const entry = pluginEntry("market analyzer", { title: "Market Analyzer", own_page: true });
  const connection = new FakeConnection(view({ plugins: [entry] }));
  render(<App connection={connection} look={realLook()} route={{ page: "plugin", name: "market analyzer" }} go={() => undefined} />);
  const card = screen.getByRole("region", { name: "Plugin's own page" });
  const frame = card.querySelector("iframe") as HTMLIFrameElement;
  const post = vi.spyOn(frame.contentWindow as Window, "postMessage");
  const from = (source: Window | null, data: unknown) => act(() => {
    window.dispatchEvent(new MessageEvent("message", { data, source }));
  });
  return { connection, entry, frame, post, from };
}

describe("a plugin's own page", () => {
  it("is a frame sandboxed with allow-scripts exactly, at /plugins/<name> encoded", () => {
    const { frame } = drawOwn();
    expect(frame.getAttribute("sandbox")).toBe("allow-scripts");
    expect(frame.getAttribute("src")).toBe("/plugins/market%20analyzer");
  });

  it("is given the plugin's entry on ready, and again on each new view", () => {
    const { connection, entry, frame, post, from } = drawOwn();
    expect(post).not.toHaveBeenCalled();
    from(frame.contentWindow, { type: "ready" });
    expect(post).toHaveBeenCalledWith({ type: "view", plugin: entry }, "*");
    const next = pluginEntry("market analyzer", { title: "Market Analyzer", own_page: true, panel: [{ type: "row", pieces: [] }] });
    connection.set(view({ plugins: [next] }));
    expect(post).toHaveBeenLastCalledWith({ type: "view", plugin: next }, "*");
  });

  it("sends a click from its frame, and not one from any other window", () => {
    const { connection, frame, from } = drawOwn();
    from(frame.contentWindow, { type: "click", id: "search" });
    from(window, { type: "click", id: "elsewhere" });
    from(null, { type: "click", id: "nobody" });
    expect(connection.sent).toEqual([{ type: "click", plugin: "market analyzer", id: "search" }]);
  });
});
