// The page shown, and how the local app writes it in the address's # part: #/, #/plugin/<name>, #/settings,
// #/settings/<owner>, #/plugins and #/controls, with names percent-encoded. The shell takes a route and never reads the address itself, so another
// app can route its own way.

export type Route = { page: "overview" } | { page: "plugin"; name: string } | { page: "settings"; owner?: string } | { page: "controls" } | { page: "plugins" };

const OVERVIEW: Route = { page: "overview" };

function decoded(text: string): string | null {
  try {
    return decodeURIComponent(text);
  } catch {
    return null; // not valid percent-encoding, or not UTF-8
  }
}

/** The route an address's # part names; anything else is the Overview. */
export function routeFromHash(hash: string): Route {
  if (hash === "#/") return OVERVIEW;
  if (hash === "#/settings") return { page: "settings" };
  if (hash === "#/controls") return { page: "controls" };
  if (hash === "#/plugins") return { page: "plugins" };
  const found = /^#\/(plugin|settings)\/([^/]+)$/.exec(hash);
  const name = found ? decoded(found[2]) : null;
  if (!found || name === null) return OVERVIEW;
  return found[1] === "plugin" ? { page: "plugin", name } : { page: "settings", owner: name };
}

export function hashFromRoute(route: Route): string {
  if (route.page === "plugin") return `#/plugin/${encodeURIComponent(route.name)}`;
  if (route.page === "settings") return route.owner === undefined ? "#/settings" : `#/settings/${encodeURIComponent(route.owner)}`;
  if (route.page === "controls") return "#/controls";
  if (route.page === "plugins") return "#/plugins";
  return "#/";
}
