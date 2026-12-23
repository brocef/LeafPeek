// What stands on each of the library's pages while nothing is drawn from the game: the way from the button to Start (sharing.ts).
import type { ReactNode } from "react";
import { Alert } from "../Problem.tsx";
import { SaveLog } from "./SaveLog.tsx";
import type { Sharing, SharingState } from "./sharing.ts";
import { ANOTHER_WINDOW, BEFORE_THE_PRESS, CANNOT, ELSEWHERE, loadingWords, NO_PICTURE_LEAVES, NOTHING_IS_KEPT, seenWords, SHARE, START, STOP, troubleWords, WHAT_IT_SEES, windowWords } from "./sharing-words.ts";

/** Each text about what is wrong, as an element of its own. */
export function Wrong({ state }: { state: SharingState }): ReactNode {
  const trouble = state.trouble === null ? [] : troubleWords(state.trouble, navigator.platform.startsWith("Mac"));
  return [...trouble, ...windowWords(state)].map((text) => <Alert key={text} text={text} />);
}

export function ShareCard({ sharing, state }: { sharing: Sharing; state: SharingState }) {
  const { stage, cannot, elsewhere, choosing, trouble } = state;
  const share = () => void sharing.share();
  if (stage === "loading") return <p className="lp-card-text" role="status">{loadingWords(state.loading)}</p>;
  if (stage === "checking") {
    return (
      <div className="site-share">
        <h3 className="lp-card-title">{WHAT_IT_SEES}</h3>
        <dl className="site-seen">
          {seenWords(state.seen).map(([about, seen]) => <div key={about}><dt>{about}</dt><dd>{seen}</dd></div>)}
        </dl>
        <Wrong state={state} />
        <div className="site-buttons">
          <button type="button" className="lp-button" disabled={!state.canBegin} onClick={() => sharing.begin()}>{START}</button>
          <button type="button" className="lp-button" disabled={choosing} onClick={share}>{ANOTHER_WINDOW}</button>
          <button type="button" className="lp-button" onClick={() => sharing.stop()}>{STOP}</button>
        </div>
      </div>
    );
  }
  return (
    <div className="site-share">
      <p className="site-promise">{NO_PICTURE_LEAVES}</p>
      <p className="lp-card-text">{NOTHING_IS_KEPT}</p>
      <Wrong state={state} />
      {cannot || elsewhere ? <p className="site-promise" role="status">{cannot ? CANNOT[cannot] : ELSEWHERE}</p> : (
        <>
          <div className="site-buttons"><button type="button" className="lp-button" disabled={choosing} onClick={share}>{SHARE}</button></div>
          <p className="lp-card-text">{BEFORE_THE_PRESS}</p>
        </>
      )}
      {trouble?.what === "reader stopped" && <SaveLog sharing={sharing} />}
    </div>
  );
}
