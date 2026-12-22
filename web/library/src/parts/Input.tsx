"use client";
// A text field and its button. The button or Enter sends the text as typed, even empty. At most 200 letters, counted as
// Unicode code points as the host counts them: typing or pasting past 200 keeps the first 200. A new view's value replaces
// the text only while the field does not have focus, so what is being typed is never lost. A tone is shown by its sign before
// the field and by the field's border; the field is described by the sign's word, and is never marked invalid for it.
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import type { ReadInput } from "../read/types.js";
import { useSender } from "./context.js";
import { toneClasses } from "./tone.js";
import { Sign } from "./Toned.js";

export const MOST_LETTERS = 200;

/** The text cut to its first 200 code points. */
export function cut(text: string): string {
  const letters = [...text];
  return letters.length > MOST_LETTERS ? letters.slice(0, MOST_LETTERS).join("") : text;
}

export function Input({ part }: { part: ReadInput }) {
  const send = useSender();
  const sign = useId();
  const field = useRef<HTMLInputElement>(null);
  const [text, setText] = useState(() => cut(part.value ?? ""));
  useEffect(() => {
    const focused = field.current !== null && field.current.ownerDocument.activeElement === field.current;
    if (!focused && part.value !== null) setText(cut(part.value));
  }, [part]);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    send?.({ type: "input", id: part.id, text });
  };
  return (
    <form className={part.tone === "neutral" ? "lp-input" : `lp-input ${toneClasses(part.tone)}`} onSubmit={submit}>
      <Sign tone={part.tone} id={sign} />
      <input ref={field} type="text" value={text} placeholder={part.placeholder ?? undefined} disabled={!send}
        aria-label={part.placeholder ?? part.button} aria-describedby={part.tone === "neutral" ? undefined : sign}
        onChange={(event) => setText(cut(event.target.value))} />
      <button type="submit" className="lp-button" disabled={!send}>{part.button}</button>
    </form>
  );
}
