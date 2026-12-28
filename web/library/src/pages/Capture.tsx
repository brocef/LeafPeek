"use client";
// Capture: saves the game's newest picture at once, or after a wait that the program counts, since a browser slows down a page that is
// out of sight. The wait typed is in the message itself. LeafPeek remembers the last one asked for until it ends; the overlay's own wait
// is another (docs/displays.md, "The overlay's own settings").
import { useContext, useEffect, useId, useRef, useState } from "react";
import { LookContext } from "../look/LookContext.js";
import { markOf, toneClasses } from "../parts/tone.js";
import type { Declaration, ViewCapture, ViewControls } from "../read/view.js";
import { check } from "./allowed.js";
import { AskButton, openMessage, Refused, useAsk } from "./Ask.js";
import type { Sender } from "./send.js";

/** The rules of the field, in the form that `check` takes for a setting's. */
function rules(most: number): Declaration {
  return { name: "wait", type: "integer", default: 0, description: "", minimum: 0, maximum: most, no_limit: null, choices: null, restart: false };
}

/** The field's text, which follows the wait last asked for until something is typed. */
function useWait(wait: ViewControls["wait"]) {
  const held = String(wait?.last ?? 0);
  const [text, setText] = useState(held);
  const [problem, setProblem] = useState<string | null>(null);
  const typed = useRef(false); // holds text that no capture was asked for with
  useEffect(() => {
    if (!typed.current) setText(held);
  }, [held]);
  /** The seconds the field shows, or null when they do not fit, which the field then says. */
  const seconds = (): number | null => {
    if (wait === null) return 0;
    const found = check(rules(wait.most), text);
    setProblem("problem" in found ? found.problem : null);
    return "value" in found && typeof found.value === "number" ? found.value : null;
  };
  const change = (next: string) => {
    typed.current = true;
    setProblem(null);
    setText(next);
  };
  const taken = () => {
    typed.current = false;
  };
  return { text, problem, seconds, change, taken };
}

function Told({ capture, folder }: { capture: ViewCapture | null; folder: string | null }) {
  const look = useContext(LookContext);
  if (capture === null || capture.state === "counting") return null;
  if (capture.state === "failed") {
    return (
      <span className={toneClasses("bad")}>
        <span className="lp-mark" aria-hidden="true">{markOf(look, "bad", "auto")}</span><span className="lp-banner-text">{capture.text}</span>
      </span>
    );
  }
  return <>{capture.state === "saved" && folder !== null ? `${capture.text} in ${folder}` : capture.text}</>;
}

export function Capture({ controls, send }: { controls: ViewControls; send: Sender | null }) {
  const { text, problem, seconds, change, taken } = useWait(controls.wait);
  const { ask, refused } = useAsk(send);
  const id = useId();
  // A countdown from a view that no longer arrives says nothing about now.
  const counting = send !== null && controls.capture?.state === "counting" ? controls.capture : null;
  const press = async () => {
    if (counting) {
      await ask({ do: "cancel_capture" });
      return;
    }
    const delay = seconds();
    if (delay !== null && await ask({ do: "capture", delay })) taken();
  };
  return (
    <section className="lp-card lp-w6 lp-control" aria-label="Capture">
      <h2 className="lp-card-title">Capture</h2>
      <p className="lp-card-text">
        Saves the game's newest picture. Set a wait, go back to the game, and put the mouse on what the picture should show, such as an
        item's description.
      </p>
      <p className="lp-card-text">The picture shows the whole game, with other players' names and chat, and stays on this computer.</p>
      {controls.wait !== null && (
        <div className="lp-card-actions">
          <label htmlFor={id}>Seconds to wait first</label>
          <input id={id} className="lp-field lp-field-number" type="text" inputMode="numeric" value={text} disabled={!send}
            aria-invalid={problem !== null} aria-describedby={`${id}-problem`} onChange={(event) => change(event.target.value)} />
          <span id={`${id}-problem`} className="lp-refused" role="status">{problem}</span>
        </div>
      )}
      <div className="lp-card-actions">
        <button type="button" className="lp-button" disabled={!send} onClick={() => void press()}>{counting ? "Cancel capture" : "Capture"}</button>
        {controls.can.includes("screenshots") && <AskButton label="View screenshots" message={openMessage("screenshots")} send={send} />}
        <Refused reason={refused} />
      </div>
      {counting && <p className="lp-card-text">{`Capture in ${counting.left}`}</p>}
      <p className="lp-card-text lp-capture-told" role="status"><Told capture={controls.capture} folder={controls.captures_in} /></p>
    </section>
  );
}
