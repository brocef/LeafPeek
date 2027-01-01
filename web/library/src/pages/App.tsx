"use client";
// The app's shell: the sidebar and the page for the route, the app's own notices, the connection's banner when it is not reading, and the
// view's notices. It reads no browser global, so Next.js can draw it on the server; the caller keeps the route and the look. An app can put
// pages of its own in the page's place.
import { useMemo, useRef, type ReactNode } from "react";
import type { Connection } from "../connection/connection.js";
import type { Look } from "../look/look.js";
import { LookProvider } from "../look/LookContext.js";
import { ItemIconsProvider } from "../parts/icons.js";
import { heldBackWords } from "../read/held-back.js";
import { readView, type ViewNotice } from "../read/view.js";
import type { HeldBack } from "../reader/messages.js";
import type { PluginsFromFiles } from "../reader/plugins/from-files.js";
import { Banner } from "./Banner.js";
import { Controls } from "./Controls.js";
import { ManagePlugins } from "./ManagePlugins.js";
import { Missing } from "./Missing.js";
import { noticeOf } from "./Named.js";
import { NavigationContext } from "./navigation.js";
import { NotShared, NotSharedCard } from "./NotShared.js";
import { Overview } from "./Overview.js";
import { PluginPage } from "./PluginPage.js";
import { hashFromRoute, type Route } from "./routes.js";
import { senderOf } from "./send.js";
import { Settings } from "./Settings.js";
import { connectionSentence, UNKNOWN, type Sentence } from "./sentence.js";
import { Brand, ConnectionLine, Sidebar } from "./Sidebar.js";
import { paceText, usePace } from "./usePace.js";
import { useSnapshot } from "./useSnapshot.js";
import { useStopping } from "./useStopping.js";

export interface AppProps {
  connection: Connection;
  /** The look's marks (`readLook`), or null until the caller has it. */
  look: Look | null;
  /** The library's page to draw, or null for a page of the app's own: `children`. */
  route: Route | null;
  /** Goes to another page; the caller changes `route`. */
  go(route: Route): void;
  /** The address a link to a route has (by default the local app's # part). */
  href?: (route: Route) => string;
  /** The sidebar's foot; when none is given it says whether LeafPeek runs on this computer or on another. The place for a link to a page of the app's own. */
  foot?: ReactNode;
  /** LeafPeek's version, which stands under its name. Without one it is the version that the view's `controls` name, and with neither nothing stands there. */
  version?: string | null;
  /** How a game is shared in this app: stands on each of the library's pages while none is (the connection's state `not_shared`), also above the page of a plugin that is of use without one. */
  howToShare?: ReactNode;
  /** What the app says of the connection and of reading, in place of the library's own sentence: in the sidebar, over the library's pages when it
   * is a banner, and as the heading while no game is shared. */
  says?: Sentence | null;
  /** The app's own strip above everything else beside the sidebar, on every page and whatever the connection does. It is never dimmed. */
  top?: ReactNode;
  /** What the app itself has to say, such as that a new version of it is out. It stands above every page, whatever the connection does. */
  notices?: readonly ViewNotice[];
  /** Whether the overlay joined to this page is too old to get plugins from files (`OverlayState.leavesOutFiles` of `@leafpeek/web/overlay`): the page of such a plugin then says so. */
  overlayTooOldForFiles?: boolean;
  /** What gets no more room in the browser (`current().keeping.heldBack` of `@leafpeek/web/reader`): every page then says what is full, what still works and what the player can do. Leave it out where the app says so itself, with `heldBackWords`. */
  heldBack?: readonly HeldBack[];
  /** `plugins` of a `BrowserReader`: the app then has the page "Manage plugins", on which the player loads plugins from files, updates and removes them. Leave it out, and nothing of that is shown. */
  plugins?: PluginsFromFiles;
  /** The app's own page, drawn while `route` is null, whatever the connection does. */
  children?: ReactNode;
}

export function App({ connection, look, route: asked, go, href = hashFromRoute, foot, version: ofApp, howToShare, says, top, notices = [], overlayTooOldForFiles, heldBack = [], plugins, children }: AppProps) {
  const snapshot = useSnapshot(connection);
  const shared = snapshot.state !== "not_shared";
  const view = useMemo(() => readView(snapshot.view), [snapshot.view]);
  // An address for Controls where the program has none, as in a reader inside the browser, shows the Overview, and so does one for plugins from files where the app takes none.
  const route: Route | null = (asked?.page === "controls" && view.controls === null) || (asked?.page === "plugins" && !plugins) ? { page: "overview" } : asked;
  // While no game is shared, a reader that looks at what is kept names the plugins that are of use without one. Of its view nothing else is drawn
  const ofUse = shared ? [] : view.plugins.filter((plugin) => plugin.without_game);
  const looked = route?.page === "plugin" ? ofUse.find((plugin) => plugin.name === route.name) : undefined; // its page is the one shown
  const manages = route?.page === "plugins"; // it needs no game, and what is begun on it goes on when one is shared
  const given = useRef(new Set<string>()); // the plugins that have given a card since the page was opened, whatever page was shown then
  for (const plugin of view.plugins) if (plugin.overview !== null) given.current.add(plugin.name);
  const sender = useMemo(() => senderOf(connection), [connection]);
  const navigation = useMemo(() => ({ go, href }), [go, href]);
  const own = view.controls;
  const version = ofApp || own?.version;
  const { stopping, shuttingDown } = useStopping(snapshot, own?.stopping ?? false);
  const program = own === null ? UNKNOWN : { stopping, command: own.started_with, here: own.here };
  const sentence = says ?? connectionSentence(snapshot, look !== null, view.reading, program);
  const usable = snapshot.state === "connected" && !stopping; // LeafPeek takes nothing once it is ending
  const pace = usePace(usable && says == null ? paceText(view.reading) : null); // an app that says something else of reading knows better than the last view
  const banner = sentence.banner ? <Banner text={sentence.text} tone={sentence.tone} /> : null;
  const strip = top == null ? null : <div className="lp-top">{top}</div>;
  const full = heldBackWords(heldBack, (name) => view.plugins.find((one) => one.name === name)?.title ?? name).map((text): ViewNotice => ({ text, tone: "warning" }));
  const banners = (list: readonly ViewNotice[], drawn: (text: string) => ReactNode = (text) => text) => list.map(({ text, tone }, place) => <Banner key={place} text={drawn(text)} tone={tone} />);

  if (route !== null && (look === null || (shared && snapshot.view === null && !manages))) {
    return (
      <LookProvider look={look ?? {}}>
        <div className="lp-app">
          <nav className="lp-side" aria-label="LeafPeek">
            <Brand version={version} pace={null} /><ConnectionLine sentence={sentence} />{foot !== undefined && <div className="lp-foot">{foot}</div>}
          </nav>
          <main className="lp-main">{strip}{banners(notices)}{banners(full)}{banner}</main>
        </div>
      </LookProvider>
    );
  }

  const send = usable || looked ? sender : null;
  let page: ReactNode;
  if (route === null) {
    page = children;
  } else if (route.page === "plugins") {
    page = plugins && <ManagePlugins plugins={plugins} listed={shared ? view.plugins : []} />;
  } else if (!shared && !looked) {
    const named = route.page === "plugin" && ofUse.length > 0 ? view.plugins.find((p) => p.name === route.name) : undefined;
    page = <NotShared page={route.page} plugin={named} title={sentence.text} howToShare={howToShare} />;
  } else if (route.page === "plugin") {
    const plugin = looked ?? view.plugins.find((p) => p.name === route.name);
    // Keyed by name: another plugin's page keeps nothing of this one's (typed text, folded sections, its own page's frame).
    page = plugin ? <PluginPage key={plugin.name} plugin={plugin} send={send} overlayTooOldForFiles={overlayTooOldForFiles} manages={plugins !== undefined} /> : <Missing name={route.name} />;
  } else if (route.page === "settings") {
    page = <Settings owner={route.owner} view={view} send={send} />;
  } else if (route.page === "controls" && view.controls !== null) {
    page = <Controls controls={view.controls} view={view} send={send} ending={stopping ? sentence.text : null} shuttingDown={shuttingDown} />;
  } else {
    page = <Overview plugins={view.plugins} given={given.current} areas={view.areas} now={view.now} not_needed={view.not_needed} silent={view.silent} reading={view.reading} values={view.values} send={send} />;
  }
  const live = route !== null && (shared || looked !== undefined) && !manages; // a page drawn from the view
  return (
    <LookProvider look={look ?? {}}>
      <NavigationContext.Provider value={navigation}>
        <div className="lp-app">
          <Sidebar plugins={shared ? view.plugins : ofUse.length > 0 ? ofUse : null} manages={plugins !== undefined} route={route} sentence={sentence} controls={view.controls} foot={foot} version={version} pace={pace} />
          <main className={`lp-main${live && shared && !usable ? " lp-dimmed" : ""}`}>
            {strip}
            {banners(notices)}
            {banners(full)}
            {route !== null && !manages && banner}
            {looked && <NotSharedCard title={sentence.text} howToShare={howToShare} />}
            {live && banners(view.notices, noticeOf)}
            {live && banners(view.controls?.told ?? [])}
            {live ? <ItemIconsProvider versions={view.icons} send={send}>{page}</ItemIconsProvider> : page}
          </main>
        </div>
      </NavigationContext.Provider>
    </LookProvider>
  );
}
