"use client";
// The app's shell: the sidebar and the page for the route, the connection's banner when it is not reading, and the view's
// notices. It reads no browser global, so Next.js can draw it on the server; the caller keeps the route and the look.
import { useMemo, type ReactNode } from "react";
import type { Connection } from "../connection/connection.js";
import type { Look } from "../look/look.js";
import { LookProvider } from "../look/LookContext.js";
import { readView } from "../read/view.js";
import { Banner } from "./Banner.js";
import { Controls } from "./Controls.js";
import { Missing } from "./Missing.js";
import { NavigationContext } from "./navigation.js";
import { Overview } from "./Overview.js";
import { PluginPage } from "./PluginPage.js";
import { hashFromRoute, type Route } from "./routes.js";
import { senderOf } from "./send.js";
import { Settings } from "./Settings.js";
import { connectionSentence, UNKNOWN } from "./sentence.js";
import { unsavedSettings } from "./ShutDown.js";
import { Brand, ConnectionLine, Sidebar } from "./Sidebar.js";
import { useSnapshot } from "./useSnapshot.js";
import { useStopping } from "./useStopping.js";

export interface AppProps {
  connection: Connection;
  /** The look's marks (`readLook`), or null until the caller has it. */
  look: Look | null;
  route: Route;
  /** Goes to another page; the caller changes `route`. */
  go(route: Route): void;
  /** The address a link to a route has (by default the local app's # part). */
  href?: (route: Route) => string;
  /** The sidebar's foot; when none is given it says whether LeafPeek runs on this computer or on another. */
  foot?: ReactNode;
}

export function App({ connection, look, route: asked, go, href = hashFromRoute, foot }: AppProps) {
  const snapshot = useSnapshot(connection);
  const view = useMemo(() => readView(snapshot.view), [snapshot.view]);
  // An address for Controls where the program has none shows the Overview.
  const route: Route = asked.page === "controls" && view.controls === null ? { page: "overview" } : asked;
  const sender = useMemo(() => senderOf(connection), [connection]);
  const navigation = useMemo(() => ({ go, href }), [go, href]);
  const own = view.controls;
  const { stopping, shuttingDown } = useStopping(snapshot, own?.stopping ?? false);
  const program = own === null ? UNKNOWN : { stopping, command: own.started_with, here: own.here };
  const sentence = connectionSentence(snapshot, look !== null, view.reading, program);
  const banner = sentence.reading ? null : <Banner text={sentence.text} tone={sentence.tone} />;

  if (look === null || snapshot.view === null) {
    return (
      <LookProvider look={look ?? {}}>
        <div className="lp-app">
          <nav className="lp-side" aria-label="LeafPeek"><Brand /><ConnectionLine sentence={sentence} /></nav>
          <main className="lp-main">{banner}</main>
        </div>
      </LookProvider>
    );
  }

  const usable = snapshot.state === "connected" && !stopping; // LeafPeek takes nothing once it is ending
  const send = usable ? sender : null;
  let page: ReactNode;
  if (route.page === "plugin") {
    const plugin = view.plugins.find((p) => p.name === route.name);
    // Keyed by name: another plugin's page keeps nothing of this one's (typed text, folded sections, its own page's frame).
    page = plugin ? <PluginPage key={plugin.name} plugin={plugin} send={send} /> : <Missing name={route.name} />;
  } else if (route.page === "settings") {
    page = <Settings owner={route.owner} view={view} send={send} />;
  } else if (route.page === "controls" && view.controls !== null) {
    page = <Controls controls={view.controls} unsaved={unsavedSettings(view)} send={send} shuttingDown={shuttingDown} />;
  } else {
    page = <Overview plugins={view.plugins} areas={view.areas} values={view.values} send={send} />;
  }
  return (
    <LookProvider look={look}>
      <NavigationContext.Provider value={navigation}>
        <div className="lp-app">
          <Sidebar plugins={view.plugins} route={route} sentence={sentence} controls={view.controls} foot={foot} />
          <main className={`lp-main${usable ? "" : " lp-dimmed"}`}>
            {banner}
            {view.notices.map((notice, place) => <Banner key={place} text={notice.text} tone={notice.tone} />)}
            {view.controls?.told.map((told, place) => <Banner key={`told ${place}`} text={told.text} tone={told.tone} />)}
            {page}
          </main>
        </div>
      </NavigationContext.Provider>
    </LookProvider>
  );
}
