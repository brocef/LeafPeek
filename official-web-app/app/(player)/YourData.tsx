// The profile's part about deleting: two buttons, a question for each, and what is done (deleting.ts).
import { useId, type KeyboardEvent } from "react";
import { Alert } from "../Problem.tsx";
import type { Deleting, DeletingState } from "./deleting.ts";
import { ASKS, doingWords, KEEP, LEAVE_THEM, noAnswer, NOT_NOW, OPEN, questionWords, refusedWords, TITLE, TRY_AGAIN, YES } from "./deleting-words.ts";

type Given = { deleting: Deleting; state: DeletingState; account: string };

function Question({ deleting, state, account }: Given & { state: Extract<DeletingState, { step: "asks" }> }) {
  const { what, bytes } = state, title = useId();
  const onKeyDown = ({ key }: KeyboardEvent) => { if (key === "Escape") deleting.keep(); };
  return (
    <div className="site-share" role="group" aria-labelledby={title} onKeyDown={onKeyDown}>
      <h3 className="lp-card-title" id={title}>{ASKS[what]}</h3>
      {state.noAnswer && <Alert text={noAnswer(account)} />}
      {questionWords(what, bytes).map((text) => <p key={text} className="site-promise">{text}</p>)}
      <div className="site-buttons">
        <button type="button" className="lp-button" autoFocus onClick={() => deleting.keep()}>{state.noAnswer ? NOT_NOW : KEEP[what]}</button>
        <button type="button" className="lp-button" onClick={() => void deleting.goOn()}>{YES[what]}</button>
      </div>
    </div>
  );
}

/** The question, or what is done. Nothing while there is nothing to say. */
export function Doing({ deleting, state, account }: Given) {
  switch (state.step) {
    case "none": return null;
    case "asks": return <Question deleting={deleting} state={state} account={account} />;
    case "refused": return (
      <div className="site-share">
        <Alert text={refusedWords(state.what, state.why)} />
        <div className="site-buttons">
          <button type="button" className="lp-button" onClick={() => void deleting.goOn()}>{TRY_AGAIN}</button>
          <button type="button" className="lp-button" onClick={() => deleting.leaveThem()}>{LEAVE_THEM[state.what]}</button>
        </div>
      </div>
    );
    default: return <p className="site-promise" role="status">{doingWords(state)}</p>;
  }
}

/** @param leaves whether the page is about to be left already: then nothing can be begun */
export function YourData({ deleting, state, account, leaves }: Given & { leaves: boolean }) {
  return (
    <section className="lp-card site-profile" aria-label={TITLE}>
      <h2 className="lp-card-title">{TITLE}</h2>
      {state.step !== "none" ? <Doing deleting={deleting} state={state} account={account} /> : (
        <div className="site-buttons">
          {(["data", "account"] as const).map((what) => <button key={what} type="button" className="lp-button" disabled={leaves} onClick={() => deleting.begin(what)}>{OPEN[what]}</button>)}
        </div>
      )}
    </section>
  );
}
