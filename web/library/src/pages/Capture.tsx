"use client";
// Capture: saves the game's newest picture at once, or after a wait that the program counts, since a browser slows down a page that is
// out of sight. The wait typed is in the message itself, and is also saved as the core's `capture_delay` when the field is left.
import { useContext, useEffect, useId, useRef, useState, type KeyboardEvent } from "react";
import { LookContext } from "../look/LookContext.js";
import { markOf, toneClasses } from "../parts/tone.js";
import type { Declaration, ReadView, ViewCapture, ViewControls } from "../read/view.js";
import { check } from "./allowed.js";
import { AskButton, openMessage, Refused, useAsk } from "./Ask.js";
import type { Sender } from "./send.js";
import { CORE } from "./Settings.js";

const DELAY = "capture_delay";

/** The field's text, which follows the setting until something is typed. */
function useDelay(setting: Declaration | null, value: unknown, send: Sender | null) {
  const held = typeof value === "number" ? String(value) : "0";
  const [text, setText] = useState(held);
  const [problem, setProblem] = useState<string | null>(null);
  const typed = useRef(false); // holds text not yet sent as the setting
  useEffect(() => {
    if (!typed.current) setText(held);
  }, [held]);
  /** The wait the field shows, or null when it does not fit, which the field then says. */
  const wait = (): number | null => {
    if (setting === null) return 0;
    const found = check(setting, text);
    setProblem("problem" in found ? found.problem : null);
    return "value" in found && typeof found.value === "number" ? found.value : null;
  };
  const save = async () => {
    if (!typed.current || !send) return;
    const found = wait();
    if (found === null) return;
    typed.current = false;
    if (String(found) === held) return;
    const answer = await send({ type: "setting", owner: CORE, name: DELAY, value: found });
    if (!answer.taken) setProblem(answer.reason);
  };
  const change = (next: string) => {
    typed.current = true;
    setProblem(null);
    setText(next);
  };
  return { text, problem, wait, save, change };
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

export function Capture({ controls, view, send }: { controls: ViewControls; view: ReadView; send: Sender | null }) {
  const setting = (Object.hasOwn(view.declarations, CORE) ? view.declarations[CORE] : []).find((d) => d.name === DELAY) ?? null;
  const { text, problem, wait, save, change } = useDelay(setting, view.settings[DELAY], send);
  const { ask, refused } = useAsk(send);
  const id = useId();
  // A countdown from a view that no longer arrives says nothing about now.
  const counting = send !== null && controls.capture?.state === "counting" ? controls.capture : null;
  const press = () => {
    if (counting) {
      void ask({ do: "cancel_capture" });
      return;
    }
    const delay = wait();
    if (delay !== null) void ask({ do: "capture", delay });
  };
  const keys = (event: KeyboardEvent) => {
    if (event.key === "Enter") void save();
  };
  return (
    <section className="lp-card lp-w6" aria-label="Capture">
      <h2 className="lp-card-title">Capture</h2>
      <p className="lp-card-text">
        Saves the game's newest picture. Set a wait, go back to the game, and put the mouse on what the picture should show, such as an
        item's description.
      </p>
      {setting !== null && (
        <div className="lp-card-actions">
          <label htmlFor={id}>Seconds to wait first</label>
          <input id={id} className="lp-field lp-field-number" type="text" inputMode="numeric" value={text} disabled={!send}
            aria-invalid={problem !== null} aria-describedby={`${id}-problem`} onChange={(event) => change(event.target.value)}
            onKeyDown={keys} onBlur={() => void save()} />
          <span id={`${id}-problem`} className="lp-refused" role="status">{problem}</span>
        </div>
      )}
      <div className="lp-card-actions">
        <button type="button" className="lp-button" disabled={!send} onClick={press}>{counting ? "Cancel capture" : "Capture"}</button>
        {controls.can.includes("screenshots") && <AskButton label="View screenshots" message={openMessage("screenshots")} send={send} />}
        <Refused reason={refused} />
      </div>
      {counting && <p className="lp-card-text">{`Capture in ${counting.left}`}</p>}
      <p className="lp-card-text lp-capture-told" role="status"><Told capture={controls.capture} folder={controls.captures_in} /></p>
    </section>
  );
}
