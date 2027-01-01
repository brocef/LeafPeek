"use client";
// What each of the library's pages shows while the connection works and no game is shared: nothing is wrong, and there is nothing to draw. The page of a plugin that is of use without a game has the card alone above it.
import type { ReactNode } from "react";
import type { ViewPlugin } from "../read/view.js";
import { Named } from "./Named.js";
import type { Route } from "./routes.js";

/** "Manage plugins" is there without a game too. */
type Shown = Exclude<Route["page"], "plugins">;

/** Each page's heading, and what it shows once a game is shared. */
const PAGES: Record<Shown, [string, string]> = {
  overview: ["Overview", "Here you see what LeafPeek reads, and what your plugins make of it, while a game is shared."],
  settings: ["Settings", "Here you change LeafPeek's settings and your plugins', while a game is shared."],
  controls: ["Controls", "Here you control LeafPeek itself, while a game is shared."],
  // Without the name in the address: nobody has said that there is such a plugin, and anybody can write a link.
  plugin: ["Plugins", "Here you see a plugin's own page, while a game is shared."],
};

/** That no game is shared, and how to share one. */
export function NotSharedCard({ title, sentence, howToShare }: {
  /** The sentence that the sidebar says too. */
  title: string; sentence?: string; howToShare?: ReactNode;
}) {
  return (
    <section className="lp-card" aria-label={title}>
      <h2 className="lp-card-title">{title}</h2>
      {sentence !== undefined && <p className="lp-card-text">{sentence}</p>}
      {howToShare}
    </section>
  );
}

export function NotShared({ page, plugin, title, howToShare }: {
  page: Shown;
  /** The plugin whose page this is, where LeafPeek itself has named it. */
  plugin?: ViewPlugin; title: string; howToShare?: ReactNode;
}) {
  const [heading, sentence] = plugin ? [<Named plugin={plugin} />, `You see the ${plugin.title} here while a game is shared.`] : PAGES[page];
  return (
    <>
      <header className="lp-page-head"><h1>{heading}</h1></header>
      <NotSharedCard title={title} sentence={sentence} howToShare={howToShare} />
    </>
  );
}
