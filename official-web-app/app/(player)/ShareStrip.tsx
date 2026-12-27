// What stands above every page from Start on, the profile too: how to stop and to share again, the log, and what is wrong with the shared window.
import { SLOW } from "@leafpeek/web/reader";
import { Alert } from "../Problem.tsx";
import { WHAT_TO_DO } from "./overlay-words.ts";
import { OVERLAY } from "./pages.ts";
import { SaveLog } from "./SaveLog.tsx";
import { Deleted, Silent, Wrong } from "./ShareCard.tsx";
import type { Sharing, SharingState } from "./sharing.ts";
import { AGAIN, HAS_ENDED, INSTALLED_IS_FASTER, LEAFPEEK_ITSELF, START_PLUGINS, STOP, WITHOUT_PLUGINS } from "./sharing-words.ts";

/** @param overlay what is wrong with the overlay on the game, or null
 * @param stop ends the share at the player's press */
export function ShareStrip({ sharing, state, overlay, stop }: { sharing: Sharing; state: SharingState; overlay: string | null; stop: () => void }) {
  const ended = state.stage === "ended";
  return (
    <section className="site-strip" aria-label="Sharing the game">
      <div className="site-buttons">
        {ended && <span role="status">{HAS_ENDED}</span>}
        {ended ? <button type="button" className="lp-button" disabled={state.choosing} onClick={() => void sharing.share()}>{AGAIN}</button>
          : <button type="button" className="lp-button" onClick={stop}>{STOP}</button>}
      </div>
      <Silent sharing={sharing} state={state} />
      {state.withoutPlugins && (
        <div className="site-buttons">
          <Alert text={WITHOUT_PLUGINS} />
          <button type="button" className="lp-button" onClick={() => sharing.startPlugins()}>{START_PLUGINS}</button>
        </div>
      )}
      <SaveLog sharing={sharing} />
      <Deleted sharing={sharing} state={state} />
      <Wrong state={state} />
      {overlay !== null && <><Alert text={overlay} /><p className="lp-card-text"><a href={OVERLAY}>{WHAT_TO_DO}</a></p></>}
      {state.slow && <Alert text={SLOW[state.slow]} />}
      {state.slow === "too slow" && <p className="lp-card-text"><a href={LEAFPEEK_ITSELF} target="_blank" rel="noopener noreferrer">{INSTALLED_IS_FASTER}</a></p>}
    </section>
  );
}
