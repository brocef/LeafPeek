import { expect, it } from "vitest";
import { hashFromRoute, type Route } from "@leafpeek/web";
import { FEEDBACK, OVERLAY, pageAt, PROFILE } from "../../app/(player)/pages.ts";

it.each<[string, Route]>([
  ["#/", { page: "overview" }],
  ["#/settings", { page: "settings" }],
  ["#/settings/core", { page: "settings", owner: "core" }],
  ["#/plugin/kill_counter", { page: "plugin", name: "kill_counter" }],
  ["#/plugin/a%2Fb%20c%3F%23", { page: "plugin", name: "a/b c?#" }],
])("%s is a page of the library's, and its own address", (hash, route) => {
  expect(pageAt(hash)).toEqual(route);
  expect(hashFromRoute(route)).toBe(hash);
});

it("#/profile is ours, and no address of the library's is written so", () => {
  expect(pageAt(PROFILE)).toBe("profile");
  expect(PROFILE).toBe("#/profile");
  for (const route of [{ page: "plugin", name: "profile" }, { page: "settings", owner: "profile" }] as const) expect(pageAt(hashFromRoute(route))).toEqual(route);
});

it("#/feedback is ours too", () => {
  expect([FEEDBACK, pageAt(FEEDBACK)]).toEqual(["#/feedback", "feedback"]);
  for (const route of [{ page: "plugin", name: "feedback" }, { page: "settings", owner: "feedback" }] as const) expect(pageAt(hashFromRoute(route))).toEqual(route);
});

it("and so is #/overlay, without a code behind it", () => {
  expect([OVERLAY, pageAt(OVERLAY)]).toEqual(["#/overlay", "overlay"]);
  for (const route of [{ page: "plugin", name: "overlay" }, { page: "settings", owner: "overlay" }] as const) expect(pageAt(hashFromRoute(route))).toEqual(route);
});

it.each(["", "#", "#/overlay/", "#/overlay/x", "#overlay", "#/constructor", "constructor", "#/feedback/", "#feedback", "#/profile/", "#/profile/x", "#profile", "#/Profile", "#/nowhere", "#/plugin", "#/plugin/", "#/plugin/a/b", "#/settings/a/b",
  "#/plugin/%E0%A4%A", "#/settings/%FF"])("%j is the Overview", (hash) => {
  expect(pageAt(hash)).toEqual({ page: "overview" });
});
