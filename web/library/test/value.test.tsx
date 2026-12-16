import { act, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Value } from "../src/parts/Value.js";
import { clockText } from "../src/read/formats.js";
import { readValue } from "../src/read/values.js";
import { recorder, within } from "./helpers.js";

function value(json: unknown, options: Parameters<typeof within>[1] = {}) {
  return render(within(<Value value={readValue(json)} />, options)).container.firstElementChild as HTMLElement;
}

describe("Value", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("shows a good tone's ✓ and a bad tone's ✕, taken from the real look", () => {
    const good = value({ text: "fine", tone: "good" });
    expect(good.textContent).toBe("✓fine");
    expect(good.className).toContain("lp-tone-good");
    expect(value({ text: "broken", tone: "bad" }).textContent).toBe("✕broken");
  });

  it("shows ▼ for mark down, ▲ for up, and no mark for none", () => {
    expect(value({ text: "x", tone: "good", mark: "down" }).textContent).toBe("▼x");
    expect(value({ text: "x", tone: "bad", mark: "up" }).textContent).toBe("▲x");
    expect(value({ text: "x", tone: "good", mark: "none" }).textContent).toBe("x");
  });

  it("draws strength 0 neutral, with no mark", () => {
    const drawn = value({ text: "x", tone: "good", strength: 0 });
    expect(drawn.textContent).toBe("x");
    expect(drawn.className).toContain("lp-tone-neutral");
    expect(drawn.className).not.toContain("lp-tone-good");
  });

  it("fills a chip by its tone and strength", () => {
    expect(value({ text: "x", tone: "bad", strength: 2, chip: true }).className).toBe("lp-value lp-tone-bad lp-strength-2 lp-chip");
  });

  it("draws no mark when no look is given, and does not throw", () => {
    expect(value({ text: "x", tone: "good" }, { look: {} }).textContent).toBe("x");
  });

  it("shows a price in its short form, with the exact figure on hover, and hint in its place", () => {
    const price = value({ price: 1380000 });
    expect(price.textContent).toBe("1.38M");
    expect(price.title).toBe("1,380,000");
    expect(value({ price: 1380000, hint: "the usual price" }).title).toBe("the usual price");
    expect(value({ price: 744000, approx: true }).textContent).toBe("~744K");
    const range = value({ price_range: [744000, 1380000] });
    expect(range.textContent).toBe("744K – 1.38M");
    expect(range.title).toBe("744,000 – 1,380,000");
  });

  it("writes a number with its decimals, its unit after it and its note under it", () => {
    const drawn = value({ number: 1234.5, decimals: 1, unit: "EXP/h", note: "last 10 min" });
    expect(drawn.querySelector(".lp-figure")?.textContent).toBe("1,234.5");
    expect(drawn.querySelector(".lp-unit")?.textContent).toBe("EXP/h");
    expect(drawn.querySelector(".lp-note")?.textContent).toBe("last 10 min");
  });

  it("keeps an age current, once a second", () => {
    vi.useFakeTimers({ now: 100_000 });
    const drawn = value({ time: 47, time_form: "age" });
    expect(drawn.textContent).toBe("53 s ago");
    expect(drawn.title).toBe(clockText(47)); // in the time zone of the computer running the test
    act(() => {
      vi.advanceTimersByTime(7000);
    });
    expect(drawn.textContent).toBe("1 min ago");
  });

  it("shows a clock with its age on hover", () => {
    vi.useFakeTimers({ now: 100_000 });
    expect(value({ time: 47 }).title).toBe("53 s ago");
  });

  it("sends click with a button's id, and is disabled with no send", () => {
    const send = recorder();
    value({ button: { text: "Reset", id: "reset" } }, { send });
    fireEvent.click(screen.getByRole("button", { name: "Reset" }));
    expect(send).toHaveBeenCalledWith({ type: "click", id: "reset", plugin: "kill_counter" });
    const drawn = value({ button: { text: "Reset", id: "reset" } });
    expect(drawn.querySelector("button")?.disabled).toBe(true);
  });

  it("draws a spark with the value's text as its name", () => {
    const drawn = value({ spark: [1, 3, 2], text: "last hour" });
    expect(drawn.querySelector("svg")?.getAttribute("aria-label")).toBe("last hour");
  });
});
