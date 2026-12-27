// The party (party.ts): what stands on every page while the player is in one, and on Party Quester's page how to make and join one. The members and their numbers are drawn by Party Quester, on its page and on the
// game.
import { useId, useState, type FormEvent } from "react";
import { codeText } from "../../shared/party.ts";
import { Alert } from "../Problem.tsx";
import type { PartyNews, PartySharing, PartyState } from "./party.ts";
import { CLOSE, CODE, inAParty, IS_CLOSED, IS_OFF, JOIN, LEAVE, MAKE, NAME, noCode, OK, PARTY_NEWS, PARTY_TITLE, REFUSED, TELL_THE_CODE, TRY_AGAIN, WAITS, WAS_IN_A_PARTY, WHAT_CLOSING_DOES, WHAT_THEY_SEE } from "./party-words.ts";

/** After these a press asks the site once more. "unshared" goes by sharing again, and the rest once it was read. */
const CAN_TRY = new Set<PartyNews>(["account", "site", "no answer", "not left"]);
/** These stay for as long as they are true, so nobody can put them away. */
const STAYS = new Set<PartyNews>(["unshared", "no answer", "not left"]);

/** Whether there is anything to say of a party on each page. */
export const hasParty = ({ party, was, news, doing }: PartyState): boolean => party !== null || was || news !== null || doing === "leaves";

/** On every page: how to leave, and what the player should know. */
export function PartyStrip({ sharing, state: { party, was, news, doing } }: { sharing: PartySharing; state: PartyState }) {
  return (
    <section className="site-strip" aria-label="Your party">
      {(party || was) && (
        <div className="site-buttons">
          <span>{party ? inAParty(party.members, party.minutes) : WAS_IN_A_PARTY}</span>
          <button type="button" className="lp-button" disabled={doing !== null} onClick={() => void sharing.leave()}>{LEAVE}</button>
        </div>
      )}
      {doing === "leaves" && <span role="status">{WAITS}</span>}
      {news && (
        <>
          <Alert text={PARTY_NEWS[news]} />
          <div className="site-buttons">
            {CAN_TRY.has(news) && <button type="button" className="lp-button" disabled={doing !== null} onClick={() => sharing.again()}>{TRY_AGAIN}</button>}
            {!STAYS.has(news) && <button type="button" className="lp-button" onClick={() => sharing.seen()}>{OK}</button>}
          </div>
        </>
      )}
    </section>
  );
}

/** Above Party Quester's own page. */
export function PartyCard({ sharing, state }: { sharing: PartySharing; state: PartyState }) {
  const { party, code, doing } = state;
  return (
    <section className="lp-card site-feedback" aria-label={PARTY_TITLE}>
      <h2 className="lp-card-title">{PARTY_TITLE}</h2>
      {!state.counts && <Alert text={IS_OFF} />}
      {!party ? <Forms sharing={sharing} state={state} /> : (
        <>
          {!party.open ? <p className="lp-card-text">{IS_CLOSED}</p> : code === null ? <p className="lp-card-text">{noCode(party.members)}</p>
            : <><p className="site-code">{codeText(code)}</p><p className="lp-card-text">{TELL_THE_CODE}</p></>}
          {party.open && party.maker && (
            <div className="site-buttons">
              <button type="button" className="lp-button" disabled={doing !== null} onClick={() => void sharing.close()}>{CLOSE}</button>
              <span className="lp-note">{WHAT_CLOSING_DOES}</span>
            </div>
          )}
        </>
      )}
    </section>
  );
}

function Forms({ sharing, state: { name, doing, refused } }: { sharing: PartySharing; state: PartyState }) {
  const [typed, setTyped] = useState(""), nameField = useId(), codeField = useId();
  const join = (event: FormEvent) => { event.preventDefault(); void sharing.join(typed); };
  return (
    <form onSubmit={join}>
      <p className="site-promise">{WHAT_THEY_SEE}</p>
      <label htmlFor={nameField}>{NAME}</label>
      <input id={nameField} className="lp-field" value={name} maxLength={60} autoComplete="off" spellCheck={false} disabled={doing !== null} onChange={({ target }) => sharing.write(target.value)} />
      <button type="button" className="lp-button" disabled={doing !== null} onClick={() => void sharing.make()}>{MAKE}</button>
      <label htmlFor={codeField}>{CODE}</label>
      <div className="site-buttons">
        <input id={codeField} className="lp-field" value={typed} maxLength={20} autoComplete="off" spellCheck={false} disabled={doing !== null} onChange={({ target }) => setTyped(target.value)} />
        <button className="lp-button" disabled={doing !== null}>{JOIN}</button>
      </div>
      {(doing === "makes" || doing === "joins") && <p className="lp-card-text" role="status">{WAITS}</p>}
      {refused && <Alert text={REFUSED[refused]} />}
    </form>
  );
}
