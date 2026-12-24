// What stands above every page from Start on, the profile too: how to stop and to share again, the log, and what is wrong with the shared window.
import { SaveLog } from "./SaveLog.tsx";
import { Deleted, Wrong } from "./ShareCard.tsx";
import type { Sharing, SharingState } from "./sharing.ts";
import { AGAIN, HAS_ENDED, STOP } from "./sharing-words.ts";

export function ShareStrip({ sharing, state }: { sharing: Sharing; state: SharingState }) {
  const ended = state.stage === "ended";
  return (
    <section className="site-strip" aria-label="Sharing the game">
      <div className="site-buttons">
        {ended && <span role="status">{HAS_ENDED}</span>}
        {ended ? <button type="button" className="lp-button" disabled={state.choosing} onClick={() => void sharing.share()}>{AGAIN}</button>
          : <button type="button" className="lp-button" onClick={() => sharing.stop()}>{STOP}</button>}
      </div>
      <SaveLog sharing={sharing} />
      <Deleted sharing={sharing} state={state} />
      <Wrong state={state} />
    </section>
  );
}
