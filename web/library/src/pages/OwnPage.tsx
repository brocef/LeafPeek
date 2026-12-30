"use client";
// The card "Plugin's own page": the plugin's web/index.html in a sandboxed frame, talking the messages of docs/displays.md
// ("On a web page"). On `ready` from the frame it is given the plugin's entry, and again on each new view; a `click` from the
// frame is sent for the plugin. A message from any other window is ignored: event.source is the only way to tell who sent it.
import { useEffect, useRef } from "react";
import type { Send } from "../parts/context.js";
import { isDict } from "../read/basics.js";
import type { ViewPlugin } from "../read/view.js";
import { namedInWords } from "./Named.js";

export function OwnPage({ plugin, send }: { plugin: ViewPlugin; send: Send | null }) {
  const frame = useRef<HTMLIFrameElement>(null);
  const ready = useRef(false);
  const entry = useRef(plugin.entry);
  entry.current = plugin.entry;
  const pass = () => {
    if (ready.current) frame.current?.contentWindow?.postMessage({ type: "view", plugin: entry.current }, "*");
  };

  useEffect(() => {
    const listen = (event: MessageEvent) => {
      if (!frame.current || event.source !== frame.current.contentWindow || !isDict(event.data)) return;
      if (event.data.type === "ready") {
        ready.current = true;
        pass();
      } else if (event.data.type === "click" && typeof event.data.id === "string") {
        send?.({ type: "click", plugin: plugin.name, id: event.data.id });
      }
    };
    window.addEventListener("message", listen);
    return () => window.removeEventListener("message", listen);
  }, [plugin.name, send]);

  useEffect(pass, [plugin.entry]);

  return (
    <section className="lp-card lp-w12" aria-label="Plugin's own page">
      <h2 className="lp-card-title">Plugin's own page</h2>
      <iframe ref={frame} className="lp-own-page" sandbox="allow-scripts" src={`/plugins/${encodeURIComponent(plugin.name)}`}
        title={`${namedInWords(plugin)}: its own page`} />
    </section>
  );
}
