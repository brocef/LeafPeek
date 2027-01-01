// The routes the local app keeps in the address's # part.
import { describe, expect, it } from "vitest";
import { hashFromRoute, routeFromHash, type Route } from "../../src/pages/routes.js";

describe("routes", () => {
  const forms: [string, Route][] = [
    ["#/", { page: "overview" }],
    ["#/plugin/kill_counter", { page: "plugin", name: "kill_counter" }],
    ["#/plugin/own%20page", { page: "plugin", name: "own page" }],
    ["#/settings", { page: "settings" }],
    ["#/plugins", { page: "plugins" }],
    ["#/controls", { page: "controls" }],
    ["#/settings/core", { page: "settings", owner: "core" }],
  ];

  for (const [hash, route] of forms) {
    it(`reads ${hash} and writes it back`, () => {
      expect(routeFromHash(hash)).toEqual(route);
      expect(hashFromRoute(route)).toBe(hash);
    });
  }

  it("decodes a name holding an encoded slash", () => {
    expect(routeFromHash("#/plugin/a%2Fb")).toEqual({ page: "plugin", name: "a/b" });
    expect(hashFromRoute({ page: "plugin", name: "a/b" })).toBe("#/plugin/a%2Fb");
  });

  it("shows the Overview for anything else, and for a name that does not decode", () => {
    for (const hash of ["", "#", "#/nonsense", "#/plugin/", "#/plugin/a/b", "#/plugin/%E0%A4%A", "#/settings/", "#/controls/", "#/controls/x", "#/plugins/x", "plugin/x"]) {
      expect(routeFromHash(hash)).toEqual({ page: "overview" });
    }
  });
});
