// The page about the overlay on the game: how it is started, how it stands with it, and the press that joins the two (overlay.ts).
import { useEffect, useRef } from "react";
import { Alert } from "../Problem.tsx";
import type { Overlay, OverlayNow } from "./overlay.ts";
import { CONNECT, FORGET, HOW_TO_INSTALL, INSTALL, NOT_HERE, NOT_NOW, overlaySays, startIt, startLine, TITLE, UPDATE_IT, updateLines, WHAT_IT_IS, WHERE_IT_GOES } from "./overlay-words.ts";
import type { SharingState } from "./sharing.ts";
import { CANNOT } from "./sharing-words.ts";

/** What the player types. Only between two words does it go on in the next line, so that nobody types `-- join`. */
const Typed = ({ text }: { text: string }) => <pre className="site-line"><code>{text.split(/(\s+)/).map((word, index) => (word.trim() ? <span key={index}>{word}</span> : word))}</code></pre>;

function State({ overlay, now, reading }: { overlay: Overlay; now: OverlayNow; reading: boolean }) {
  const { says, warns, press, busy, drops, joins, updates } = overlaySays(now, reading);
  const onMac = navigator.platform.startsWith("Mac");
  const title = useRef<HTMLHeadingElement>(null), pressed = useRef(false);
  // A button that was pressed can go with what it did. The keyboard's place is then at the part's title, and not at the page's beginning.
  useEffect(() => {
    if (!pressed.current || document.activeElement !== document.body) return;
    pressed.current = false;
    title.current!.focus({ preventScroll: true });
  });
  const does = (what: () => void) => () => { pressed.current = true; what(); };
  return (
    <>
      <section className="lp-card site-profile" aria-label="Start it">
        <h2 className="lp-card-title">Start it</h2>
        <p className="site-promise">{startIt(onMac)}</p>
        <Typed text={startLine(location.origin, joins, onMac)} />
        <p className="lp-card-text"><a href={INSTALL} target="_blank" rel="noopener noreferrer">{HOW_TO_INSTALL}</a></p>
      </section>
      <section className="lp-card site-profile" aria-label="This browser">
        <h2 className="lp-card-title" ref={title} tabIndex={-1}>This browser</h2>
        <div className="site-says" role="status">{says.map((text) => <p key={text} className="site-promise">{text}</p>)}</div>
        {warns !== null && <Alert key={warns} text={warns} />}
        {updates && (
          <>
            <p className="site-promise">{UPDATE_IT}</p>
            <Typed text={updateLines(onMac).join("\n")} />
          </>
        )}
        {(press || drops || now.known) && (
          // Whoever goes elsewhere in the page after the press keeps that place. In another window, as for the browser's question, the button is still the page's active element.
          <div className="site-buttons" onBlur={({ target }) => { if (document.activeElement !== target) pressed.current = false; }}>
            {press && <button key="connect" type="button" className="lp-button" aria-disabled={busy || undefined} onClick={busy ? undefined : does(() => overlay.connect())}>{CONNECT}</button>}
            {drops && <button key="drop" type="button" className="lp-button" onClick={does(() => overlay.dropCode())}>{NOT_NOW}</button>}
            {now.known && <button key="forget" type="button" className="lp-button" onClick={does(() => overlay.forget())}>{FORGET}</button>}
          </div>
        )}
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
      {now.known !== null && <State overlay={overlay} now={now} reading={stage === "reading"} />}
    </>
  );
}
