"use client";
// Shut down: a button, then a question in the page (never the browser's own dialog, which stops the page), and only its second button
// sends. The question guards against a slip: the focus goes to Keep it running, so pressing Enter twice shuts nothing down.
import { useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import type { ReadView, ViewControls } from "../read/view.js";
import { Refused, useAsk } from "./Ask.js";
import type { Sender } from "./send.js";
import { CORE, labelOf } from "./Settings.js";

/** The settings every plugin has, by the names their switches have on the page. */
const SWITCHES: Readonly<Record<string, string>> = { started: "Run", shown: "Show on game" };

/** The settings LeafPeek holds but could not write to their files, each with whose it is: "Text size (LeafPeek)". */
export function unsavedSettings(view: Pick<ReadView, "unsaved" | "plugins">): string[] {
  return Object.entries(view.unsaved).flatMap(([owner, names]) => {
    const title = owner === CORE ? "LeafPeek" : view.plugins.find((plugin) => plugin.name === owner)?.title ?? owner;
    return names.map((name) => `${owner !== CORE && Object.hasOwn(SWITCHES, name) ? SWITCHES[name] : labelOf(name)} (${title})`);
  });
}

export function ShutDown({ controls, unsaved, send, ending, taken }: {
  controls: ViewControls; unsaved: string[]; send: Sender | null;
  /** What the page says while LeafPeek ends and once it has, or null. */
  ending: string | null;
  /** Called once LeafPeek has said that it shuts down. */
  taken(): void;
}) {
  const [asking, setAsking] = useState(false);
  const { ask, refused } = useAsk(send);
  const first = useRef<HTMLButtonElement>(null);
  const keep = useRef<HTMLButtonElement>(null);
  const said = useRef<HTMLParagraphElement>(null);
  const moves = useRef(false); // whether the focus was in the question, and goes elsewhere once it is gone
  const id = useId();
  useEffect(() => {
    if (asking) keep.current?.focus();
    else if (moves.current) (ending === null ? first : said).current?.focus(); // the first button is disabled while LeafPeek ends
    moves.current = false;
  }, [asking, ending]);
  const close = () => {
    moves.current = true;
    setAsking(false);
  };
  const shutDown = async () => {
    if (!await ask({ do: "shut_down" })) return;
    close();
    taken();
  };
  const keys = (event: KeyboardEvent) => {
    if (event.key === "Escape") close();
  };
  return (
    <section className="lp-card" aria-label="Shut down">
      <h2 className="lp-card-title">Shut down</h2>
      {!asking ? (
        <div className="lp-card-actions">
          <button ref={first} type="button" className="lp-button" disabled={!send} onClick={() => setAsking(true)}>Shut down LeafPeek</button>
        </div>
      ) : (
        <div className="lp-question" role="group" aria-labelledby={`${id}-question`} aria-describedby={`${id}-about`} onKeyDown={keys}>
          <strong id={`${id}-question`}>Shut LeafPeek down?</strong>
          <div id={`${id}-about`} className="lp-question">
            <p className="lp-card-text">
              Reading and every plugin stop, and whatever LeafPeek draws on the game goes. You start it again with {controls.started_with}.
            </p>
            {unsaved.length > 0 && (
              <p className="lp-card-text">These settings could not be saved, and are lost when LeafPeek stops: {unsaved.join(", ")}.</p>
            )}
          </div>
          <div className="lp-card-actions">
            <button type="button" className="lp-button" disabled={!send} onClick={() => void shutDown()}>Shut down</button>
            <button ref={keep} type="button" className="lp-button" onClick={close}>Keep it running</button>
            <Refused reason={refused} />
          </div>
        </div>
      )}
      {/* Always there, so that the focus it was given is not lost when LeafPeek is back and there is nothing more to say. */}
      <p ref={said} tabIndex={-1} className="lp-card-text lp-ending">{ending}</p>
    </section>
  );
}
