"use client";
// One button per choice, with its count. The chosen one carries a check mark and aria-pressed, never colour alone. A click
// sends the choice's id.
import { useContext } from "react";
import { LookContext } from "../look/LookContext.js";
import { numberText } from "../read/formats.js";
import type { ReadChips } from "../read/types.js";
import { useSender } from "./context.js";
import { markOf, toneClasses } from "./tone.js";

export function Chips({ part }: { part: ReadChips }) {
  const send = useSender();
  const mark = markOf(useContext(LookContext), part.tone, "auto");
  return (
    <div className={`lp-chips ${toneClasses(part.tone)}`} role="group">
      {mark && <span className="lp-mark">{mark}</span>}
      {part.choices.map((choice) => {
        const chosen = choice.id === part.chosen;
        return (
          <button key={choice.id} type="button" className={`lp-choice${chosen ? " lp-chosen" : ""}`} aria-pressed={chosen}
            disabled={!send} onClick={() => send?.({ type: "click", id: choice.id })}>
            {chosen && <span className="lp-check" aria-hidden="true">✓</span>}
            <span>{choice.text}</span>
            {choice.count !== null && <span className="lp-count">{numberText(choice.count)}</span>}
          </button>
        );
      })}
    </div>
  );
}
