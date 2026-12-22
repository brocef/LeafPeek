// The addresses of the library's pages in this app. Each has a page.tsx beside this file.
import type { Route } from "@leafpeek/web";

export const PROFILE = "/profile";

export function pathOf(route: Route): string {
  if (route.page === "plugin") return `/plugins/${encodeURIComponent(route.name)}`;
  if (route.page === "settings") return route.owner === undefined ? "/settings" : `/settings/${encodeURIComponent(route.owner)}`;
  return "/";
}

/** The library's page at a path, or null where a page of our own is. */
export function routeOf(path: string): Route | null {
  if (path === "/") return { page: "overview" };
  if (path === "/settings") return { page: "settings" };
  const [, folder, written] = path.match(/^\/(plugins|settings)\/([^/]+)$/) ?? [];
  if (!written) return null;
  let name = written;
  try {
    name = decodeURIComponent(written);
  } catch {
    // No text that was written as an address: it stays as it is, and names nothing.
  }
  return folder === "plugins" ? { page: "plugin", name } : { page: "settings", owner: name };
}
