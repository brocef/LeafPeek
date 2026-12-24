// The page on which a player reports a problem or suggests something (send-feedback.ts), and the profile's list of what they sent.
import { useId, useState, type FormEvent } from "react";
import { KINDS } from "../../shared/feedback.ts";
import { Alert, Good } from "../Problem.tsx";
import { AI_NOTICE, AI_READS, ASKS, dayText, DETAILS, detailsText, GOES_ALONG, KIND, LOADS, NOT_LOADED, NOT_SENT, NOTHING_YET, SEND, SENDS, SENT, SENT_KIND, SHOW_IT, STATE, TITLE, WHAT, WHAT_YOU_SENT, WHO_READS, wrongWords } from "./feedback-words.ts";
import { whatWasSent, type Feedback, type FeedbackState, type Sent } from "./send-feedback.ts";

export function FeedbackPage({ feedback, state }: { feedback: Feedback; state: FeedbackState }) {
  const { kind, words, details, step, wrong } = state, field = useId();
  const sends = step === "sends", tooMuch = wrongWords(wrong);
  const send = (event: FormEvent) => { event.preventDefault(); void feedback.send(); };
  return (
    <>
      <header className="lp-page-head"><h1>{TITLE}</h1></header>
      <section className="lp-card site-feedback" aria-label={TITLE}>
        <form onSubmit={send}>
          <div className="site-buttons" role="group" aria-label={WHAT}>
            {KINDS.map((one) => <button key={one} type="button" className={`lp-choice${one === kind ? " lp-chosen" : ""}`} aria-pressed={one === kind} disabled={sends} onClick={() => feedback.choose(one)}>{KIND[one]}</button>)}
          </div>
          <label htmlFor={field}>{ASKS[kind]}</label>
          <textarea id={field} className="lp-field" rows={7} value={words} disabled={sends} onChange={({ target }) => feedback.write(target.value)} />
          {tooMuch && <Alert text={tooMuch} />}
          <p className="site-promise">{GOES_ALONG[kind]}</p>
          {kind === "problem" && <pre className="site-details" tabIndex={0} role="region" aria-label={DETAILS}>{detailsText(details)}</pre>}
          <p className="lp-card-text">{WHO_READS}</p>
          {kind === "problem" && details.ai_may_read && <p className="lp-card-text">{AI_READS} <a href="/privacy" target="_blank" rel="noopener">{AI_NOTICE}</a></p>}
          <button className="lp-button" disabled={sends || wrong !== null}>{SEND}</button>
          {sends && <p className="lp-card-text" role="status">{SENDS}</p>}
          {step === "sent" && <Good text={SENT} />}
          {(step === "account" || step === "site" || step === "failed") && <Alert text={NOT_SENT[step]} />}
        </form>
      </section>
    </>
  );
}

/** Going to a page asks the server for nothing, so the list waits for its button. */
export function WhatYouSent({ account }: { account: string }) {
  const [sent, setSent] = useState<Sent[] | "not asked" | "loads" | "failed">("not asked");
  const show = () => { setSent("loads"); void whatWasSent(account).then((list) => setSent(list ?? "failed")); };
  return (
    <section className="lp-card site-profile" aria-label={WHAT_YOU_SENT}>
      <h2 className="lp-card-title">{WHAT_YOU_SENT}</h2>
      {sent === "failed" && <Alert text={NOT_LOADED} />}
      {sent === "loads" ? <p className="lp-card-text" role="status">{LOADS}</p>
        : typeof sent === "string" ? <div className="site-buttons"><button type="button" className="lp-button" onClick={show}>{SHOW_IT}</button></div>
          : sent.length === 0 ? <p className="lp-card-text" role="status">{NOTHING_YET}</p> : (
            <ul className="site-sent">
              {sent.map(({ day, kind, words, state }, index) => <li key={index}><p className="lp-card-text">{dayText(day)} · {SENT_KIND[kind]} · <b>{STATE[state]}</b></p><p className="site-words">{words}</p></li>)}
            </ul>
          )}
    </section>
  );
}
