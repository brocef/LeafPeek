"use client";
// A row: text pieces and buttons in order. One line with its spaces kept, unless it asks to wrap; a row the host converted from
// before UI parts keeps the colour it was sent with, and carries no mark.
import { useContext } from "react";
import { LookContext } from "../look/LookContext.js";
import type { ReadRow } from "../read/types.js";
import { useSender } from "./context.js";
import { markOf, toneClasses } from "./tone.js";

export function Row({ part }: { part: ReadRow }) {
  const look = useContext(LookContext);
  const send = useSender();
  const mark = markOf(look, part.tone, part.mark);
  const classes = ["lp-row", toneClasses(part.tone), part.mono ? "lp-mono" : "", part.wrap ? "lp-wrap" : ""].filter(Boolean);
  return (
    <div className={classes.join(" ")} style={part.colour ? { color: part.colour } : undefined}>
      {mark && <span className="lp-mark">{mark} </span>}
      {part.pieces.map((piece, place) => "button" in piece
        ? (
          <button key={place} type="button" className="lp-button lp-row-button" disabled={!send}
            onClick={() => send?.({ type: "click", id: piece.id })}>{piece.button}</button>
        )
        : <span key={place}>{piece.text}</span>)}
    </div>
  );
}
