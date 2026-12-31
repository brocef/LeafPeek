// The local app: the library's shell over LeafPeek's host's /view and /send, with the page shown kept in the address's #
// part. The look's marks come from /look.json (look.css is linked by index.html), so a change of the look needs no Node.
import { App, hashFromRoute, PollingConnection, routeFromHash, type Look, type Route } from "@leafpeek/web";
import "@leafpeek/web/styles.css";
import { useCallback, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { fetchLook } from "./look.js";
import "./page.css";

const connection = new PollingConnection();
const clock = {
  setTimeout: (run: () => void, ms: number) => window.setTimeout(run, ms),
  clearTimeout: (timer: unknown) => window.clearTimeout(timer as number),
};

function Local() {
  const [look, setLook] = useState<Look | null>(null);
  const [route, setRoute] = useState<Route>(() => routeFromHash(window.location.hash));
  useEffect(() => fetchLook(setLook, window.fetch.bind(window), clock), []);
  useEffect(() => {
    const changed = () => setRoute(routeFromHash(window.location.hash));
    window.addEventListener("hashchange", changed);
    return () => window.removeEventListener("hashchange", changed);
  }, []);
  const go = useCallback((next: Route) => {
    window.location.hash = hashFromRoute(next);
  }, []);
  return <App connection={connection} look={look} route={route} go={go} />;
}

createRoot(document.getElementById("app") as HTMLElement).render(<Local />);
