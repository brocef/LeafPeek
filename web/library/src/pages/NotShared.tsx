"use client";
// What each of the library's pages shows while the connection works and no game is shared: nothing is wrong, and there is nothing to draw.
import type { ReactNode } from "react";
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

export function NotShared({ page, title, howToShare }: {
  page: Shown;
  /** The sentence that the sidebar says too. */
  title: string; howToShare?: ReactNode;
}) {
  const [heading, sentence] = PAGES[page];
  return (
    <>
      <header className="lp-page-head"><h1>{heading}</h1></header>
      <section className="lp-card" aria-label={title}>
        <h2 className="lp-card-title">{title}</h2>
        <p className="lp-card-text">{sentence}</p>
        {howToShare}
      </section>
    </>
  );
}
