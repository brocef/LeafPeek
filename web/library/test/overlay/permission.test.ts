// @vitest-environment node
import { afterEach, expect, it, vi } from "vitest";
import { permission } from "../../src/overlay/index.js";

afterEach(() => vi.unstubAllGlobals());

it("asks for the one name that browsers know, and never for the one that makes older ones crash", async () => {
  const query = vi.fn(async () => ({ state: "denied" }));
  vi.stubGlobal("navigator", { permissions: { query } });
  expect(await permission()).toBe("denied");
  expect(query.mock.calls).toEqual([[{ name: "loopback-network" }]]);
});

it("counts a browser without it as one that has to ask", async () => {
  vi.stubGlobal("navigator", { permissions: { query: async () => Promise.reject(new TypeError("not a valid enum value")) } });
  expect(await permission()).toBe("prompt");
  vi.stubGlobal("navigator", {});
  expect(await permission()).toBe("prompt");
});
