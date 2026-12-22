import { expect, it } from "vitest";
import type { Route } from "@leafpeek/web";
import { pathOf, routeOf } from "../../app/(player)/routes.ts";

it.each<[string, Route]>([
  ["/", { page: "overview" }],
  ["/settings", { page: "settings" }],
  ["/settings/core", { page: "settings", owner: "core" }],
  ["/plugins/kill_counter", { page: "plugin", name: "kill_counter" }],
  ["/plugins/a%2Fb%20c%3F%23", { page: "plugin", name: "a/b c?#" }],
])("%s is read and written back", (path, route) => {
  expect(routeOf(path)).toEqual(route);
  expect(pathOf(route)).toBe(path);
});

it.each(["/profile", "/plugins", "/plugins/", "/plugins/a/b", "/settings/a/b", "/x/settings"])("%s is no page of the library's", (path) => {
  expect(routeOf(path)).toBeNull();
});

it("a name that is no text stays as it is", () => {
  expect(routeOf("/plugins/%E0%A4%A")).toEqual({ page: "plugin", name: "%E0%A4%A" });
});
