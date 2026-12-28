// The page about the overlay on the game: how it is started, how it stands with it, and the press that joins the two (overlay.ts).
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { Alert } from "../Problem.tsx";
import type { Overlay, OverlayNow, Refusal } from "./overlay.ts";
import { ADDRESS, CONNECT, CONNECT_WITH, FORGET, HOW_TO_COPY, HOW_TO_INSTALL, HOW_TO_UPDATE, INSTALL, NOT_HERE, NOT_NOW, overlaySays, PASTE_IT, REFUSED, startIt, startLine, TITLE, UPDATE_IT, UPDATING, WHAT_IT_IS, WHERE_IT_GOES } from "./overlay-words.ts";
import type { SharingState } from "./sharing.ts";
import { CANNOT } from "./sharing-words.ts";

/** What the player types. Only between two words does it go on in the next line, so that nobody types `-- join`. */
const Typed = ({ text }: { text: string }) => <pre className="site-line"><code>{text.split(/(\s+)/).map((word, index) => (word.trim() ? <span key={index}>{word}</span> : word))}</code></pre>;

/** Edge can send what is typed to a program of its maker that suggests words. React has no name for this attribute. */
const NO_HELP = { writingsuggestions: "false" };

/** For the address that the overlay printed. The browser alone holds what stands in the field: React would write it into the page's HTML. Without a name the field is no part of what a form sends. */
function Address({ overlay, onMac, pressed }: { overlay: Overlay; onMac: boolean; pressed: () => void }) {
  const [refused, setRefused] = useState<{ why: Refusal; time: number } | null>(null);
  const id = useId(), field = useRef<HTMLInputElement>(null);
  const connect = (event: FormEvent) => {
    event.preventDefault();
    const pasted = field.current!.value;
    field.current!.value = "";
    const why = overlay.connectWith(pasted);
    if (why === null) return pressed(); // the field goes
    setRefused({ why, time: (refused?.time ?? 0) + 1 }); // it is said again each time
    field.current!.focus();
  };
  return (
    <form className="site-address" onSubmit={connect}>
      <p className="site-promise">{PASTE_IT}</p>
      {!onMac && <p className="site-promise">{HOW_TO_COPY}</p>}
      <label htmlFor={id}>{ADDRESS}</label>
      <input id={id} ref={field} className="lp-field" type="text" autoComplete="off" autoCapitalize="off" autoCorrect="off" spellCheck={false} {...NO_HELP} />
      <button className="lp-button">{CONNECT_WITH}</button>
      {refused && <Alert key={refused.time} text={REFUSED[refused.why](location.origin)} />}
    </form>
  );
}

function State({ overlay, now, reading }: { overlay: Overlay; now: OverlayNow; reading: boolean }) {
  const { says, warns, press, busy, drops, field, joins, updates } = overlaySays(now, reading);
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
            <p className="lp-card-text"><a href={UPDATING} target="_blank" rel="noopener noreferrer">{HOW_TO_UPDATE}</a></p>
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
        {field && <Address overlay={overlay} onMac={onMac} pressed={() => { pressed.current = true; }} />}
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
