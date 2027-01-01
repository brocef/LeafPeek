// What stands on each of the library's pages while nothing is drawn from the game: the way from the button to Start (sharing.ts).
import { BROKE_AT_ITS_END, otherCopyWords } from "@leafpeek/web/reader";
import { useId, type ReactNode } from "react";
import { Alert } from "../Problem.tsx";
import { SaveLog } from "./SaveLog.tsx";
import type { Sharing, SharingState } from "./sharing.ts";
import { ANOTHER_WINDOW, BEFORE_TAKING_OVER, BEFORE_THE_PRESS, CANNOT, DELETED, elsewhereWords, GO_ON, GO_ON_WITHOUT, HANDS_OVER, KEEP_NOTHING, keepingWords, keptQuestion, LEAVE_UNSAVED, LET_GO_UNSAVED,
  LOADING, LOOK_UP, LOST_BY_IT, NO_ANSWER, NO_PICTURE_LEAVES, notSaved, RELOAD, SAVING, SEEN, seenWords, SHARE, SHARE_UNSAVED, silentWords, START, START_AGAIN, START_WITHOUT, STOP, troubleWords, TRY_AGAIN, USE_IT_HERE, USE_OLDER,
  WAITS_FOR_THE_SAVE, WHAT_IS_KEPT, WHAT_IT_SEES, windowWords } from "./sharing-words.ts";

/** Each text about what is wrong, as an element of its own. */
export function Wrong({ state }: { state: SharingState }): ReactNode {
  const trouble = state.trouble === null ? [] : troubleWords(state.trouble, navigator.platform.startsWith("Mac"), state.stage === "checking");
  return [...trouble, ...(state.silent === null ? windowWords(state) : []), ...keepingWords(state.keeping)].map((text) => <Alert key={text} text={text} />);
}

/** The way out while the reader says nothing. Only a press ends it. */
export function Silent({ sharing, state }: { sharing: Sharing; state: SharingState }): ReactNode {
  if (state.silent === null) return null;
  const plugins = state.stage !== "checking" && !state.withoutPlugins;
  return (
    <>
      <Alert role="timer" text={silentWords(state.silent, plugins)} />
      <div className="site-buttons">
        <button type="button" className="lp-button" disabled={state.choosing} onClick={() => void sharing.again()}>{START_AGAIN}</button>
        {plugins && <button type="button" className="lp-button" disabled={state.choosing} onClick={() => void sharing.again(false)}>{START_WITHOUT}</button>}
        {state.stage !== "checking" && <span className="lp-note" role="status">{LOST_BY_IT}</span>}
      </div>
    </>
  );
}

/** That the browser deleted what was kept, until the player has read it. */
export const Deleted = ({ sharing, state }: { sharing: Sharing; state: SharingState }) => state.deleted && (
  <div className="site-buttons">
    <Alert text={DELETED} />
    <button type="button" className="lp-button" onClick={() => sharing.seenDeleted()}>{SEEN}</button>
  </div>
);

/** In the strip's place on every page while the last save is made, before the page is left, or another tab or a share goes on. */
export function LeaveCard({ sharing, leaving, handsOver, startsShare }: { sharing: Sharing; leaving: NonNullable<SharingState["leaving"]> } & Pick<SharingState, "handsOver" | "startsShare">) {
  if (!leaving.asks) return <section className="site-strip" aria-label="Saving"><span role="status">{SAVING}</span></section>;
  const broke = leaving.why === BROKE_AT_ITS_END; // nothing is left to save or to lose, and the player has only to read it
  return (
    <section className="site-strip" aria-label="Saving">
      {handsOver && <p>{HANDS_OVER}</p>}
      <Alert text={notSaved(leaving.why)} />
      <div className="site-buttons">
        {leaving.why !== null && !broke && <button type="button" className="lp-button" onClick={() => sharing.save()}>{TRY_AGAIN}</button>}
        <button type="button" className="lp-button" onClick={() => sharing.leaveNow()}>{broke ? GO_ON : handsOver ? LET_GO_UNSAVED : startsShare ? SHARE_UNSAVED : LEAVE_UNSAVED}</button>
      </div>
    </section>
  );
}

/** A button with what it does beside it. */
function Choice({ name, does, disabled, press }: { name: string; does: string; disabled?: boolean; press: () => void }) {
  const text = useId();
  return (
    <>
      <button type="button" className="lp-button" aria-describedby={text} disabled={disabled} onClick={press}>{name}</button>
      <p className="lp-card-text" id={text}>{does}</p>
    </>
  );
}

/** @param stop ends the share at the player's press, in the check and while LeafPeek waits for another tab
 * @param lookUp shows what this browser keeps, at the player's press */
export function ShareCard({ sharing, state, stop, lookUp }: { sharing: Sharing; state: SharingState; stop: () => void; lookUp: () => void }) {
  const { stage, cannot, elsewhere, choosing, trouble } = state;
  const share = () => void sharing.share();
  if (state.leaving) return null;
  const question = keptQuestion(state.keeping);
  if (question !== null) {
    const newer = state.keeping!.state === "newer", words = newer ? null : otherCopyWords(state.keeping!);
    if (words) {
      return (
        <div className="site-share">
          <Alert text={question} />
          {words.about.map((text) => <p key={text} className="site-promise">{text}</p>)}
          <div className="site-choices">
            <Choice name={TRY_AGAIN} does={words.tryAgain} disabled={choosing} press={() => void sharing.again()} />
            {words.useOlder !== null && <Choice name={USE_OLDER} does={words.useOlder} press={() => sharing.goOn("the older copy")} />}
            <Choice name={GO_ON_WITHOUT} does={words.goOn} press={() => sharing.goOn("without the lost files")} />
          </div>
        </div>
      );
    }
    return (
      <div className="site-share">
        <Alert text={question} />
        <div className="site-buttons">
          <button type="button" className="lp-button" disabled={choosing} onClick={() => (newer ? location.reload() : void sharing.again())}>{newer ? RELOAD : TRY_AGAIN}</button>
          <button type="button" className="lp-button" onClick={() => sharing.goOn(newer ? "keep nothing" : "without the lost files")}>{newer ? KEEP_NOTHING : GO_ON_WITHOUT}</button>
        </div>
      </div>
    );
  }
  if (stage === "loading" && state.waitsFor) {
    return (
      <div className="site-share">
        {state.waitsFor === "the player" ? <Alert text={NO_ANSWER} /> : <p className="lp-card-text" role="status">{WAITS_FOR_THE_SAVE}</p>}
        <div className="site-buttons"><button type="button" className="lp-button" onClick={stop}>{STOP}</button></div>
      </div>
    );
  }
  if (stage === "loading") return <p className="lp-card-text" role="status">{LOADING}</p>;
  if (stage === "checking") {
    return (
      <div className="site-share">
        <h3 className="lp-card-title">{WHAT_IT_SEES}</h3>
        <dl className="site-seen">
          {seenWords(state.seen).map(([about, seen]) => <div key={about}><dt>{about}</dt><dd>{seen}</dd></div>)}
        </dl>
        <Deleted sharing={sharing} state={state} />
        <Silent sharing={sharing} state={state} />
        <Wrong state={state} />
        <div className="site-buttons">
          <button type="button" className="lp-button" disabled={!state.canBegin} onClick={() => sharing.begin()}>{START}</button>
          <button type="button" className="lp-button" disabled={choosing} onClick={share}>{ANOTHER_WINDOW}</button>
          <button type="button" className="lp-button" onClick={stop}>{STOP}</button>
        </div>
      </div>
    );
  }
  if (state.looks !== null) { // it stands above the page that the player looks at
    return (
      <div className="site-share">
        <Deleted sharing={sharing} state={state} />
        <Wrong state={state} />
        <div className="site-buttons"><button type="button" className="lp-button" disabled={choosing} onClick={share}>{SHARE}</button></div>
        <p className="lp-card-text">{BEFORE_THE_PRESS}</p>
      </div>
    );
  }
  const where = cannot ? CANNOT[cannot] : elsewhereWords(state);
  return (
    <div className="site-share">
      <p className="site-promise">{NO_PICTURE_LEAVES}</p>
      <p className="lp-card-text">{WHAT_IS_KEPT}</p>
      <Wrong state={state} />
      {where !== null && <p className="site-promise" role="status">{where}</p>}
      {!cannot && (
        <>
          <div className="site-buttons"><button type="button" className="lp-button" disabled={choosing} onClick={share}>{elsewhere ? USE_IT_HERE : SHARE}</button></div>
          <p className="lp-card-text">{elsewhere ? BEFORE_TAKING_OVER : BEFORE_THE_PRESS}</p>
          {!elsewhere && <div className="site-buttons"><button type="button" className="lp-button" disabled={choosing} onClick={lookUp}>{LOOK_UP}</button></div>}
        </>
      )}
      {trouble?.what === "reader stopped" && <SaveLog sharing={sharing} />}
    </div>
  );
}
