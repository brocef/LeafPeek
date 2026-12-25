// The page about the overlay on the game: how it is started, how it stands with it, and the press that joins the two (overlay.ts).
import { Alert } from "../Problem.tsx";
import type { Overlay, OverlayNow } from "./overlay.ts";
import { CONNECT, HOW_TO_INSTALL, INSTALL, NOT_HERE, overlaySays, START_IT, startLine, TITLE, UPDATE_IT, updateLines, WHAT_IT_IS, WHERE_IT_GOES } from "./overlay-words.ts";
import type { SharingState } from "./sharing.ts";
import { CANNOT } from "./sharing-words.ts";

function State({ overlay, now, reading }: { overlay: Overlay; now: OverlayNow; reading: boolean }) {
  const { says, wrong, press, joins, updates } = overlaySays(now, reading);
  return (
    <>
      <section className="lp-card site-profile" aria-label="Start it">
        <h2 className="lp-card-title">Start it</h2>
        <p className="site-promise">{START_IT}</p>
        <pre className="site-line"><code>{startLine(location.origin, joins)}</code></pre>
        <p className="lp-card-text"><a href={INSTALL} target="_blank" rel="noopener noreferrer">{HOW_TO_INSTALL}</a></p>
      </section>
      <section className="lp-card site-profile" aria-label="This browser">
        <h2 className="lp-card-title">This browser</h2>
        {wrong ? says.map((text) => <Alert key={text} text={text} />) : <div className="site-says" role="status">{says.map((text) => <p key={text} className="site-promise">{text}</p>)}</div>}
        {updates && (
          <>
            <p className="site-promise">{UPDATE_IT}</p>
            <pre className="site-line"><code>{updateLines(navigator.platform.startsWith("Mac")).join("\n")}</code></pre>
          </>
        )}
        {press && <div className="site-buttons"><button type="button" className="lp-button" onClick={() => overlay.connect()}>{CONNECT}</button></div>}
      </section>
    </>
  );
}

export function OverlayPage({ overlay, now, sharing: { cannot, stage } }: { overlay: Overlay; now: OverlayNow; sharing: SharingState }) {
  return (
    <>
      <header className="lp-page-head"><h1>{TITLE}</h1></header>
      <section className="lp-card site-profile" aria-label="What it is">
        <h2 className="lp-card-title">What it is</h2>
        <p className="site-promise">{WHAT_IT_IS}</p>
        <p className="lp-card-text">{WHERE_IT_GOES}</p>
        {cannot && <p className="site-promise" role="status">{cannot === "browser" ? NOT_HERE : CANNOT[cannot]}</p>}
      </section>
      {!cannot && now.known !== null && <State overlay={overlay} now={now} reading={stage === "reading"} />}
    </>
  );
}
