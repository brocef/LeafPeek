// @vitest-environment node
// Every part draws with react-dom/server in Node's own environment, with no DOM, as a server page would draw it.
import { renderToString } from "react-dom/server";
import { describe, expect, it } from "vitest";
import { Value } from "../src/parts/Value.js";
import { readValue } from "../src/read/values.js";
import { within } from "./helpers.js";

describe("drawing on a server", () => {
  it("has no DOM", () => {
    expect(typeof window).toBe("undefined");
    expect(typeof document).toBe("undefined");
  });

  it("draws a value", () => {
    const html = renderToString(within(<Value value={readValue({ price: 1380000, tone: "good" })} />));
    expect(html).toContain("1.38M");
    expect(html).toContain("✓");
  });
});
