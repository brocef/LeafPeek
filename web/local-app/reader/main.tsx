// The small page of LeafPeek's reader, for developers and to try it with the game (docs/displays.md, "LeafPeek's reader in a page of your own"): it starts
// the reader, hands it the window that the player chooses, and shows the library's pages below a strip with numbers. It sends nothing. What LeafPeek keeps, plugins from files among it, stays in this browser.
import { App, hashFromRoute, readLook, routeFromHash, type Route } from "@leafpeek/web";
import "@leafpeek/web/look.css";
import lookData from "@leafpeek/web/look.json";
import { BrowserReader } from "@leafpeek/web/reader";
import "@leafpeek/web/styles.css";
import { useCallback, useEffect, useState, useSyncExternalStore } from "react";
import { createRoot } from "react-dom/client";
import "./page.css";
import { Strip } from "./strip.js";

const look = readLook(lookData);
/** This page has one player, so there is one part in the browser's storage. */
const KEEP = "small-page";
const readerAt = (address: string) => new BrowserReader(address, { keep: KEEP });

function Page({ address }: { address: string }) {
  const [reader, setReader] = useState(() => readerAt(address));
  const { keeping } = useSyncExternalStore(reader.subscribe, useCallback(() => reader.current(), [reader]));
  const [route, setRoute] = useState<Route>(() => routeFromHash(window.location.hash));
  useEffect(() => {
    const changed = () => setRoute(routeFromHash(window.location.hash));
    window.addEventListener("hashchange", changed);
    return () => window.removeEventListener("hashchange", changed);
  }, []);
  const go = useCallback((next: Route) => {
    window.location.hash = hashFromRoute(next);
  }, []);
  const anew = () => {
    reader.end();
    setReader(readerAt(address));
  };
  return (
    <>
      <Strip reader={reader} address={address} anew={anew} />
      <App connection={reader.connection} look={look} route={route} go={go} foot="Read in this browser" plugins={reader.plugins} heldBack={keeping?.heldBack}
        howToShare={<p className="lp-card-text">Press "Share the game's window" at the top of this page.</p>} />
    </>
  );
}

const root = createRoot(document.getElementById("page") as HTMLElement);
// reader.json stands beside this page and names the reader's files: {"worker": "reader/<version>/worker.js"}.
fetch("reader.json", { cache: "no-store" })
  .then(async (answer) => {
    if (!answer.ok) throw new Error(`reader.json could not be loaded (${answer.status}).`);
    const { worker } = (await answer.json()) as { worker: string };
    root.render(<Page address={new URL(worker, window.location.href).href} />);
  })
  .catch((error: unknown) => root.render(<p className="strip">{String(error)}</p>));
